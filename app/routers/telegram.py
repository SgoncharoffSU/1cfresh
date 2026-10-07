"""Telegram Bot integration — webhook receiver + message relay, backed by chat_messages.

Each firm runs its own bot (token set via PUT /settings) so one firm's Telegram
inbox can never leak into another's — see migrate_add_firm_telegram_bot.py for
the incident this replaced (one shared bot/tenant_id for the whole deployment).
"""
from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import _first_tenant_id, get_current_user
from app.db.database import AsyncSessionLocal, get_db
from app.models.chat_message import ChatMessage
from app.models.client_channel import ClientChannel
from app.models.firm import Firm, User
from app.models.telegram_state import TelegramPollState
from app.services.activity_log import log_activity

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/telegram", tags=["telegram"])


# ──────────────────────────────────────────────────────────────────────────────
# Pydantic models
# ──────────────────────────────────────────────────────────────────────────────

class SendRequest(BaseModel):
    chat_id: int | str
    text:    str


class SettingsIn(BaseModel):
    bot_token: str


# ──────────────────────────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────────────────────────

def _tg_api(token: str, method: str) -> str:
    return f"https://api.telegram.org/bot{token}/{method}"


async def _firm_bot_token(db: AsyncSession, firm_id: int) -> str | None:
    firm = await db.get(Firm, firm_id)
    return firm.telegram_bot_token if firm and firm.telegram_bot_token else None


def _to_api_msg(m: ChatMessage) -> dict:
    return {
        "id":          m.id,
        "chat_id":     int(m.tg_chat_id) if m.tg_chat_id else 0,
        "sender_id":   m.sender_id,
        "sender_name": m.sender_name,
        "username":    m.username or "",
        "text":        m.text,
        "timestamp":   m.timestamp.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "channel":     "TG",
        "read":        m.is_read,
    }


async def _store_message(update: dict, firm_id: int, tenant_id: int) -> dict | None:
    """Persist one inbound Telegram update, scoped to the firm whose bot received it."""
    msg = update.get("message") or update.get("edited_message")
    if not msg:
        return None
    chat = msg.get("chat", {})
    sender = msg.get("from", {})
    msg_id = f"tg-{msg['message_id']}-{chat['id']}"

    async with AsyncSessionLocal() as db:
        existing = await db.get(ChatMessage, msg_id)
        if existing:
            logger.debug("TG duplicate skipped: %s", msg_id)
            return None

        chat_id = str(chat["id"])
        ch_res = await db.execute(
            select(ClientChannel).where(
                ClientChannel.tenant_id == tenant_id,
                ClientChannel.channel   == "TG",
                ClientChannel.channel_ref == chat_id,
            )
        )
        link = ch_res.scalar_one_or_none()

        record = ChatMessage(
            id           = msg_id,
            tenant_id    = tenant_id,
            channel      = "TG",
            client_id    = link.client_id if link else None,
            sender_id    = str(sender.get("id", "")),
            sender_name  = (
                f"{sender.get('first_name', '')} {sender.get('last_name', '')}".strip()
                or sender.get("username", "Unknown")
            ),
            username     = sender.get("username", ""),
            text         = msg.get("text", ""),
            timestamp    = datetime.utcfromtimestamp(msg["date"]),
            is_read      = False,
            tg_chat_id   = chat_id,
        )
        db.add(record)
        await log_activity(db, actor_type="system", firm_id=firm_id,
                            action="telegram.inbound",
                            description=f"Входящее TG-сообщение от {record.sender_name}",
                            entity_type="chat_message", entity_id=msg_id)
        await db.commit()
        logger.info("TG message stored: %s (firm_id=%s)", msg_id, firm_id)
        return _to_api_msg(record)


# ──────────────────────────────────────────────────────────────────────────────
# Firm settings — set/inspect this firm's own bot token
# ──────────────────────────────────────────────────────────────────────────────

@router.get("/settings")
async def get_settings(
    user: User = Depends(get_current_user),
    db:   AsyncSession = Depends(get_db),
) -> dict:
    token = await _firm_bot_token(db, user.firm_id)
    return {"configured": token is not None}


@router.put("/settings")
async def set_settings(
    data: SettingsIn,
    user: User = Depends(get_current_user),
    db:   AsyncSession = Depends(get_db),
) -> dict:
    firm = await db.get(Firm, user.firm_id)
    if not firm:
        raise HTTPException(status_code=404, detail="Firm not found")
    firm.telegram_bot_token = data.bot_token.strip() or None
    await log_activity(db, actor_type="user", actor_id=user.id, actor_name=user.name,
                        firm_id=user.firm_id, action="telegram.settings.update",
                        description="Обновлён токен Telegram-бота",
                        entity_type="firm", entity_id=user.firm_id)
    await db.commit()
    return {"ok": True, "configured": firm.telegram_bot_token is not None}


# ──────────────────────────────────────────────────────────────────────────────
# Webhook endpoint (needs HTTPS; set per firm with /setWebhook once a domain+TLS
# is available — the active delivery path today is the poll_once() loop below)
# ──────────────────────────────────────────────────────────────────────────────

@router.post("/webhook/{token}")
async def telegram_webhook(token: str, request: Request) -> dict:
    """Telegram calls this per-bot URL for each update. `token` identifies which
    firm's bot this is — never trust a firm_id path param instead, it's guessable."""
    payload: dict[str, Any] = await request.json()

    async with AsyncSessionLocal() as db:
        firm_res = await db.execute(select(Firm.id).where(Firm.telegram_bot_token == token))
        firm_id = firm_res.scalar_one_or_none()
        if firm_id is None:
            raise HTTPException(status_code=404, detail="Unknown bot")
        tenant_id = await _first_tenant_id(db, firm_id)

    if tenant_id is not None:
        await _store_message(payload, firm_id, tenant_id)
    return {"ok": True}


# ──────────────────────────────────────────────────────────────────────────────
# REST API for the frontend — all scoped to the caller's own firm
# ──────────────────────────────────────────────────────────────────────────────

@router.get("/messages")
async def get_messages(
    limit: int = 50,
    since_id: str | None = None,
    user: User = Depends(get_current_user),
    db:   AsyncSession = Depends(get_db),
) -> dict:
    """Return stored *inbound* Telegram messages for the caller's own firm (frontend
    polls this every few seconds). Outbound (accountant-sent) messages are excluded —
    the frontend already adds them to the chat optimistically on send.
    """
    tenant_id = await _first_tenant_id(db, user.firm_id)
    if tenant_id is None:
        return {"messages": [], "total": 0}

    q = select(ChatMessage).where(
        ChatMessage.tenant_id == tenant_id,
        ChatMessage.channel   == "TG",
        ChatMessage.sender_id != "u1",
    )
    if since_id:
        since = await db.get(ChatMessage, since_id)
        if since:
            q = q.where(ChatMessage.timestamp > since.timestamp)
    q = q.order_by(ChatMessage.timestamp.desc()).limit(limit)
    result = await db.execute(q)
    msgs = list(reversed(result.scalars().all()))

    total_res = await db.execute(
        select(ChatMessage.id).where(
            ChatMessage.tenant_id == tenant_id,
            ChatMessage.channel   == "TG",
            ChatMessage.sender_id != "u1",
        )
    )
    total = len(total_res.all())

    return {"messages": [_to_api_msg(m) for m in msgs], "total": total}


@router.post("/send")
async def send_message(
    body: SendRequest,
    user: User = Depends(get_current_user),
    db:   AsyncSession = Depends(get_db),
) -> dict:
    """Send a message from the accountant back to the Telegram user, via this firm's own bot."""
    token = await _firm_bot_token(db, user.firm_id)
    if not token:
        raise HTTPException(status_code=503, detail="Telegram-бот не настроен для этой фирмы")
    tenant_id = await _first_tenant_id(db, user.firm_id)
    if tenant_id is None:
        raise HTTPException(status_code=404, detail="Tenant not configured")

    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.post(
            _tg_api(token, "sendMessage"),
            json={"chat_id": body.chat_id, "text": body.text},
        )
    data = resp.json()
    if not data.get("ok"):
        raise HTTPException(status_code=502, detail=data.get("description", "Telegram error"))
    tg_msg_id = data["result"]["message_id"]

    chat_id = str(body.chat_id)
    ch_res = await db.execute(
        select(ClientChannel).where(
            ClientChannel.tenant_id == tenant_id,
            ClientChannel.channel   == "TG",
            ClientChannel.channel_ref == chat_id,
        )
    )
    link = ch_res.scalar_one_or_none()
    db.add(ChatMessage(
        id          = f"sent-{tg_msg_id}-{chat_id}",
        tenant_id   = tenant_id,
        channel     = "TG",
        client_id   = link.client_id if link else None,
        sender_id   = "u1",
        sender_name = "Бухгалтер",
        text        = body.text,
        timestamp   = datetime.utcnow(),
        is_read     = True,
        tg_chat_id  = chat_id,
    ))
    await log_activity(db, actor_type="user", actor_id=user.id, actor_name=user.name,
                        firm_id=user.firm_id, action="telegram.send",
                        description=f"Отправлено TG-сообщение в чат {chat_id}",
                        entity_type="chat_message", entity_id=f"sent-{tg_msg_id}-{chat_id}")
    await db.commit()

    return {"ok": True, "message_id": tg_msg_id}


@router.get("/sent-messages")
async def get_sent_messages(
    limit: int = 50,
    user: User = Depends(get_current_user),
    db:   AsyncSession = Depends(get_db),
) -> dict:
    """Return outbound messages with TG message_id for delivery tracking."""
    tenant_id = await _first_tenant_id(db, user.firm_id)
    if tenant_id is None:
        return {"messages": [], "total": 0}

    result = await db.execute(
        select(ChatMessage)
        .where(ChatMessage.tenant_id == tenant_id, ChatMessage.sender_id == "u1")
        .order_by(ChatMessage.timestamp.desc())
        .limit(limit)
    )
    msgs = list(reversed(result.scalars().all()))
    return {
        "messages": [
            {
                "id":        m.id,
                "chat_id":   int(m.tg_chat_id) if m.tg_chat_id else 0,
                "text":      m.text,
                "tg_msg_id": m.id.split("-")[1] if m.id.startswith("sent-") else None,
                "sent_at":   m.timestamp.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "delivered": True,
            }
            for m in msgs
        ],
        "total": len(msgs),
    }


@router.get("/recent-chats")
async def recent_chats(
    user: User = Depends(get_current_user),
    db:   AsyncSession = Depends(get_db),
) -> dict:
    """Return unique recent TG senders for the caller's own firm — used in the
    schedule modal to pick a chat."""
    tenant_id = await _first_tenant_id(db, user.firm_id)
    if tenant_id is None:
        return {"chats": []}

    result = await db.execute(
        select(ChatMessage)
        .where(
            ChatMessage.tenant_id == tenant_id,
            ChatMessage.channel   == "TG",
            ChatMessage.sender_id != "u1",
        )
        .order_by(ChatMessage.timestamp.desc())
        .limit(200)
    )
    msgs = result.scalars().all()

    seen: dict[str, dict] = {}
    for m in msgs:
        cid = m.tg_chat_id
        if cid and cid not in seen:
            seen[cid] = {
                "chat_id":     int(cid),
                "sender_name": m.sender_name or "",
                "username":    m.username or "",
            }
    return {"chats": list(seen.values())[:20]}


@router.get("/status")
async def bot_status(
    user: User = Depends(get_current_user),
    db:   AsyncSession = Depends(get_db),
) -> dict:
    """Check if this firm's own bot token is configured and the bot is alive."""
    token = await _firm_bot_token(db, user.firm_id)
    if not token:
        return {"configured": False, "hint": "Настройте токен своего бота в интеграциях"}

    async with httpx.AsyncClient(timeout=8) as client:
        try:
            resp = await client.get(_tg_api(token, "getMe"))
            data = resp.json()
            if data.get("ok"):
                bot = data["result"]
                return {
                    "configured": True,
                    "bot_username": bot.get("username"),
                    "bot_name":     bot.get("first_name"),
                }
        except Exception as exc:
            return {"configured": True, "error": str(exc)}
    return {"configured": True, "error": "Unexpected response"}


# ──────────────────────────────────────────────────────────────────────────────
# Long-poll loop — called every 5s from app.main's lifespan task
# ──────────────────────────────────────────────────────────────────────────────

async def _poll_firm(firm_id: int, token: str, long_poll_timeout: int) -> int:
    async with AsyncSessionLocal() as db:
        state_res = await db.execute(
            select(TelegramPollState).where(TelegramPollState.firm_id == firm_id)
        )
        state = state_res.scalar_one_or_none()
        offset = state.last_offset if state else 0
        tenant_id = await _first_tenant_id(db, firm_id)

    if tenant_id is None:
        return 0  # firm has a bot token but no tenant yet (shouldn't happen post-registration)

    http_timeout = long_poll_timeout + 5
    async with httpx.AsyncClient(timeout=http_timeout) as client:
        try:
            resp = await client.get(
                _tg_api(token, "getUpdates"),
                params={"offset": offset, "timeout": long_poll_timeout, "limit": 100},
            )
        except Exception as exc:
            logger.warning("Telegram poll error (firm_id=%s): %s", firm_id, exc)
            return 0

    data = resp.json()
    if not data.get("ok"):
        return 0

    updates: list[dict] = data.get("result", [])
    count = 0
    for upd in updates:
        await _store_message(upd, firm_id, tenant_id)
        offset = upd["update_id"] + 1
        count += 1

    if updates:
        async with AsyncSessionLocal() as db:
            state_res = await db.execute(
                select(TelegramPollState).where(TelegramPollState.firm_id == firm_id)
            )
            state = state_res.scalar_one_or_none()
            if state:
                state.last_offset = offset
            else:
                db.add(TelegramPollState(firm_id=firm_id, last_offset=offset))
            await db.commit()

    return count


async def poll_once(long_poll_timeout: int = 0) -> int:
    """Poll every firm's own bot once; return total new messages across all firms.

    Use long_poll_timeout=0 for the tight 5s loop in app.main (each firm's call
    returns immediately). A dedicated per-firm long-poll worker could pass 25,
    but that would serialize badly across many firms in a single loop — fine
    for a handful of firms, revisit (per-firm asyncio tasks or webhooks once
    HTTPS is available) if the firm count grows.
    """
    async with AsyncSessionLocal() as db:
        firms_res = await db.execute(
            select(Firm.id, Firm.telegram_bot_token).where(
                Firm.telegram_bot_token.isnot(None), Firm.telegram_bot_token != ""
            )
        )
        firms = firms_res.all()

    total = 0
    for firm_id, token in firms:
        total += await _poll_firm(firm_id, token, long_poll_timeout)
    return total
