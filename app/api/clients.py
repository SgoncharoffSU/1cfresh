"""Client contacts and channel bindings — shared across devices for one tenant."""
import logging
from typing import Optional
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from requests.exceptions import ConnectionError as OneCConnectionError, Timeout as OneCTimeout
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import get_current_tenant, get_current_user
from app.db.database import get_db
from app.models.chat_message import ChatMessage
from app.models.client_channel import ClientChannel
from app.models.client_contact import ClientContact
from app.models.firm import User
from app.models.portal_message import PortalMessage
from app.models.tenant import Tenant, OneCDocument
from app.services.abonent_service import next_abonent_number
from app.services.activity_log import log_activity
from app.services.auth_service import hash_password

router = APIRouter(prefix="/clients", tags=["clients"])
logger = logging.getLogger(__name__)

_DEFAULT_CLIENT_COLOR = "bg-blue-100 text-blue-700"


def _initials_from_name(name: str) -> str:
    words = name.strip().split()
    return "".join(w[0] for w in words[:2]).upper() or "??"


# ─── Payloads ──────────────────────────────────────────────────────────────────

class ClientIn(BaseModel):
    id:              str
    name:            str
    shortName:       str
    inn:             Optional[str] = None
    initials:        str
    color:           str
    activeChannels:  list[str] = []
    channelIds:      dict[str, str] = {}
    portalLogin:     Optional[str] = None
    portalPassword:  Optional[str] = None


class ChannelIn(BaseModel):
    channelRef: str


class PortalCredentialsIn(BaseModel):
    login:    str
    password: str


class MergeIn(BaseModel):
    keepId:   str
    removeId: str


class OnecConnectIn(BaseModel):
    client_id:      Optional[str] = None   # None → create a new client along with the connection
    name:           Optional[str] = None   # required when client_id is None
    shortName:      Optional[str] = None
    inn:            Optional[str] = None
    initials:       Optional[str] = None
    color:          Optional[str] = None
    odata_url:      str
    odata_login:    str
    odata_password: str


class OnecConnectOut(BaseModel):
    ok:        bool
    client_id: str
    connected: bool
    error:     Optional[str] = None


class OnecActiveIn(BaseModel):
    active: bool


# ─── Helpers ───────────────────────────────────────────────────────────────────

def _extract_1c_error_descr(exc: Exception) -> str | None:
    """1C:Enterprise error responses are JSON with a nested exception/inner/inner...
    chain. The outermost "descr" is usually a short human summary (e.g. "wrong
    username or password"); the innermost often carries the actually actionable
    detail (e.g. the exact timestamp an account unlocks) — keep both in full rather
    than truncating to first lines, which was silently dropping that detail."""
    response = getattr(exc, "response", None)
    if response is None:
        return None
    try:
        # 1C's JSON responses are routinely prefixed with a UTF-8 BOM, which
        # response.json() (plain utf-8 decode + json.loads) chokes on — utf-8-sig
        # strips it.
        import json as _json
        data = _json.loads(response.content.decode("utf-8-sig"))
    except Exception:
        return None
    raw_descrs: list[str] = []
    node = data.get("exception") if isinstance(data, dict) else None
    while isinstance(node, dict):
        descr = node.get("descr")
        if descr:
            raw_descrs.append(str(descr))
        node = node.get("inner")
    if not raw_descrs:
        return None
    outer_summary = raw_descrs[0].splitlines()[0].strip()
    innermost = " ".join(raw_descrs[-1].split())  # collapse embedded newlines for display
    if innermost == outer_summary:
        return outer_summary
    return f"{outer_summary}. {innermost}" if outer_summary else innermost


async def _client_dict(db: AsyncSession, tenant_id: int, c: ClientContact) -> dict:
    res = await db.execute(
        select(ClientChannel).where(
            ClientChannel.tenant_id == tenant_id,
            ClientChannel.client_id == c.id,
        )
    )
    channels = res.scalars().all()

    # The "1C" ClientChannel row is written as soon as a connection is *attempted*
    # (connect_onec keeps it even when the test ping fails, so a client can be
    # reconnected with corrected credentials instead of starting over) — it does
    # NOT mean the base is actually reachable. The real, up-to-date health lives on
    # the linked Tenant.is_active flag, which is also what sync_tasks.py itself
    # gates the periodic 1C sync on. Without this check every client that ever had
    # a 1C connection attempted — successful or not — showed "Подключён" forever.
    active_channels = []
    for ch in channels:
        if ch.channel == "1C":
            onec_tenant = None
            if ch.channel_ref and ch.channel_ref.isdigit():
                onec_tenant = await db.get(Tenant, int(ch.channel_ref))
            if not (onec_tenant and onec_tenant.is_active):
                continue
        active_channels.append(ch.channel)

    return {
        "id":             c.id,
        "name":           c.name,
        "shortName":      c.short_name,
        "inn":            c.inn,
        "initials":       c.initials,
        "color":          c.color,
        "activeChannels": active_channels,
        "channelIds":     {ch.channel: ch.channel_ref for ch in channels},
        "portalLogin":    c.portal_login,
        "abonentNumber":  c.abonent_number,
    }


# ─── Routes ────────────────────────────────────────────────────────────────────

@router.get("/")
async def list_clients(
    tenant_id: int = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(ClientContact).where(ClientContact.tenant_id == tenant_id))
    clients = res.scalars().all()
    return {"clients": [await _client_dict(db, tenant_id, c) for c in clients]}


@router.post("/")
async def create_client(
    data: ClientIn,
    tenant_id: int = Depends(get_current_tenant),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Idempotent by id — frontend already generated id/color locally."""
    existing = await db.get(ClientContact, data.id)
    if existing:
        return {"ok": True, "id": existing.id}

    abonent_number = await next_abonent_number(db, tenant_id)

    client = ClientContact(
        id             = data.id,
        tenant_id      = tenant_id,
        abonent_number = abonent_number,
        name           = data.name,
        short_name     = data.shortName,
        inn            = data.inn,
        initials       = data.initials,
        color          = data.color,
        portal_login          = data.portalLogin,
        portal_password_hash  = hash_password(data.portalPassword) if data.portalPassword else None,
    )
    db.add(client)
    await db.flush()

    for ch, ref in data.channelIds.items():
        db.add(ClientChannel(tenant_id=tenant_id, client_id=client.id, channel=ch, channel_ref=str(ref)))

    await log_activity(db, actor_type="user", actor_id=user.id, actor_name=user.name,
                        firm_id=user.firm_id, action="client.create",
                        description=f"Добавлен клиент «{client.name}»",
                        entity_type="client", entity_id=client.id)
    await db.commit()
    return {"ok": True, "id": client.id}


@router.post("/onec-connect", response_model=OnecConnectOut)
async def connect_onec(
    data: OnecConnectIn,
    tenant_id: int = Depends(get_current_tenant),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Attach a client's own 1C:Fresh OData connection — creating the client first when
    client_id is omitted. Each client now has their own 1C base, so this is the normal
    way most clients get added (see IntegrationsTab's "1С" row for the reconnect path)."""
    if data.client_id:
        client = await db.get(ClientContact, data.client_id)
        if not client or client.tenant_id != tenant_id:
            raise HTTPException(status_code=404, detail="Client not found")
    else:
        name = (data.name or "").strip()
        if not name:
            raise HTTPException(status_code=400, detail="Укажите название клиента")
        abonent_number = await next_abonent_number(db, tenant_id)
        client = ClientContact(
            id             = str(uuid4()),
            tenant_id      = tenant_id,
            abonent_number = abonent_number,
            name           = name,
            short_name     = (data.shortName or name)[:200],
            inn            = data.inn,
            initials       = data.initials or _initials_from_name(name),
            color          = data.color or _DEFAULT_CLIENT_COLOR,
        )
        db.add(client)
        await db.flush()

    # Test the connection before saving (same pattern as PUT /auth/tenant).
    connected     = False
    connect_error = None
    try:
        from app.services.onec_odata import OneCODataClient
        odata = OneCODataClient(
            login    = data.odata_login,
            password = data.odata_password,
            base_url = data.odata_url,
        )
        odata.ping()
        connected = True
    except Exception as exc:
        # Never swallow this silently — "не удалось подключиться" alone gives the
        # user nothing to act on, and this was the only reason a real Cyrillic-
        # password encoding bug went undiagnosed. Log full detail server-side,
        # return a short, specific hint to the client.
        logger.exception("1C connect test failed for url=%s login=%s", data.odata_url, data.odata_login)
        status_code = getattr(getattr(exc, "response", None), "status_code", None)
        # 1C:Enterprise reuses HTTP status codes for its OWN internal error
        # classification (e.g. 402 means "too many bad password attempts, user
        # locked", not HTTP's "payment required") — its response body carries the
        # real, human-readable reason, so prefer that over guessing from the code.
        onec_descr = _extract_1c_error_descr(exc)
        if onec_descr:
            connect_error = f"1С: {onec_descr}"
        elif status_code in (401, 403):
            connect_error = "1С отклонила логин/пароль — проверьте, что технический пользователь создан именно в этой базе"
        elif status_code == 404:
            connect_error = "1С не нашла такой адрес — проверьте URL OData-сервиса (шаг 6 инструкции)"
        elif isinstance(exc, (OneCConnectionError, OneCTimeout)):
            connect_error = "Не удалось связаться с сервером 1С — проверьте адрес и что база доступна"
        else:
            connect_error = f"Ошибка подключения к 1С: {exc}"

    res = await db.execute(select(Tenant).where(Tenant.client_contact_id == client.id))
    onec_tenant = res.scalar_one_or_none()
    if onec_tenant is None:
        onec_tenant = Tenant(
            firm_id            = user.firm_id,
            client_contact_id  = client.id,
            name               = client.name,
            odata_url          = data.odata_url,
            odata_login        = data.odata_login,
            odata_password     = data.odata_password,
            is_active          = connected,
        )
        db.add(onec_tenant)
    else:
        onec_tenant.odata_url      = data.odata_url
        onec_tenant.odata_login    = data.odata_login
        onec_tenant.odata_password = data.odata_password
        onec_tenant.is_active      = connected

    await db.flush()

    # Tag the "1C" channel so the existing activeChannels/channelIds badge logic in
    # ClientsList/IntegrationsTab picks this up with no frontend response-shape change.
    ch_res = await db.execute(
        select(ClientChannel).where(
            ClientChannel.tenant_id == tenant_id,
            ClientChannel.client_id == client.id,
            ClientChannel.channel   == "1C",
        )
    )
    channel = ch_res.scalar_one_or_none()
    if channel:
        channel.channel_ref = str(onec_tenant.id)
    else:
        db.add(ClientChannel(tenant_id=tenant_id, client_id=client.id, channel="1C", channel_ref=str(onec_tenant.id)))

    await log_activity(db, actor_type="user", actor_id=user.id, actor_name=user.name,
                        firm_id=user.firm_id, action="client.connect_onec",
                        description=f"Подключена 1С для клиента «{client.name}» ({'успешно' if connected else 'ошибка соединения'})",
                        entity_type="client", entity_id=client.id)
    await db.commit()
    return OnecConnectOut(ok=True, client_id=client.id, connected=connected, error=connect_error)


@router.patch("/{client_id}/onec/active")
async def set_onec_active(
    client_id: str,
    data: OnecActiveIn,
    tenant_id: int = Depends(get_current_tenant),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Pause/resume periodic sync without touching stored credentials or history —
    sync_all_tenants() already skips tenants where is_active is false."""
    client = await db.get(ClientContact, client_id)
    if not client or client.tenant_id != tenant_id:
        raise HTTPException(status_code=404, detail="Client not found")

    res = await db.execute(select(Tenant).where(Tenant.client_contact_id == client_id))
    onec_tenant = res.scalar_one_or_none()
    if not onec_tenant:
        raise HTTPException(status_code=404, detail="1C не подключена для этого клиента")

    onec_tenant.is_active = data.active
    await log_activity(db, actor_type="user", actor_id=user.id, actor_name=user.name,
                        firm_id=user.firm_id,
                        action="client.onec_pause" if not data.active else "client.onec_resume",
                        description=f"Синхронизация 1С {'приостановлена' if not data.active else 'возобновлена'} "
                                    f"для клиента «{client.name}»",
                        entity_type="client", entity_id=client_id)
    await db.commit()
    return {"ok": True, "active": onec_tenant.is_active}


@router.delete("/{client_id}/onec")
async def disconnect_onec(
    client_id: str,
    tenant_id: int = Depends(get_current_tenant),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Fully remove the 1C connection — clears stored credentials and the "1C"
    channel badge. Deliberately does NOT delete the Tenant row itself (that would
    cascade-delete onec_documents via its FK) — already-synced invoices/sales/
    contracts stay visible as historical records; only new syncing stops."""
    client = await db.get(ClientContact, client_id)
    if not client or client.tenant_id != tenant_id:
        raise HTTPException(status_code=404, detail="Client not found")

    res = await db.execute(select(Tenant).where(Tenant.client_contact_id == client_id))
    onec_tenant = res.scalar_one_or_none()
    if onec_tenant:
        onec_tenant.odata_url      = ""
        onec_tenant.odata_login    = ""
        onec_tenant.odata_password = ""
        onec_tenant.is_active      = False

    ch_res = await db.execute(
        select(ClientChannel).where(
            ClientChannel.tenant_id == tenant_id,
            ClientChannel.client_id == client_id,
            ClientChannel.channel   == "1C",
        )
    )
    channel = ch_res.scalar_one_or_none()
    if channel:
        await db.delete(channel)

    await log_activity(db, actor_type="user", actor_id=user.id, actor_name=user.name,
                        firm_id=user.firm_id, action="client.onec_disconnect",
                        description=f"Отключена интеграция 1С для клиента «{client.name}» (документы сохранены)",
                        entity_type="client", entity_id=client_id)
    await db.commit()
    return {"ok": True}


@router.delete("/{client_id}")
async def delete_client(
    client_id: str,
    tenant_id: int = Depends(get_current_tenant),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    client = await db.get(ClientContact, client_id)
    if not client or client.tenant_id != tenant_id:
        raise HTTPException(status_code=404, detail="Client not found")

    # Never delete a client with real history — chat text would survive but get
    # silently orphaned (unreachable from the UI), and synced 1C documents would
    # cascade-delete outright via the client's own Tenant row. Block instead.
    chat_count = (await db.execute(
        select(func.count()).select_from(ChatMessage).where(ChatMessage.client_id == client_id)
    )).scalar_one()
    portal_count = (await db.execute(
        select(func.count()).select_from(PortalMessage).where(PortalMessage.portal_client_id == client_id)
    )).scalar_one()
    client_tenant_id = (await db.execute(
        select(Tenant.id).where(Tenant.client_contact_id == client_id)
    )).scalar_one_or_none()
    doc_count = 0
    if client_tenant_id is not None:
        doc_count = (await db.execute(
            select(func.count()).select_from(OneCDocument).where(OneCDocument.tenant_id == client_tenant_id)
        )).scalar_one()

    if chat_count or portal_count or doc_count:
        raise HTTPException(
            status_code=409,
            detail=(
                f"Нельзя удалить клиента: есть переписка ({chat_count + portal_count} сообщ.) "
                f"и документы ({doc_count}). Сначала отключите интеграции клиента."
            ),
        )

    name = client.name
    await db.delete(client)  # client_channels cascade; nothing else left to clean up
    await log_activity(db, actor_type="user", actor_id=user.id, actor_name=user.name,
                        firm_id=user.firm_id, action="client.delete",
                        description=f"Удалён клиент «{name}»",
                        entity_type="client", entity_id=client_id)
    await db.commit()
    return {"ok": True}


@router.put("/{client_id}/channels/{channel}")
async def set_channel(
    client_id: str,
    channel:   str,
    data: ChannelIn,
    tenant_id: int = Depends(get_current_tenant),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    client = await db.get(ClientContact, client_id)
    if not client or client.tenant_id != tenant_id:
        raise HTTPException(status_code=404, detail="Client not found")

    res = await db.execute(
        select(ClientChannel).where(
            ClientChannel.tenant_id == tenant_id,
            ClientChannel.client_id == client_id,
            ClientChannel.channel   == channel,
        )
    )
    row = res.scalar_one_or_none()
    if row:
        row.channel_ref = data.channelRef
    else:
        db.add(ClientChannel(tenant_id=tenant_id, client_id=client_id, channel=channel, channel_ref=data.channelRef))
    await log_activity(db, actor_type="user", actor_id=user.id, actor_name=user.name,
                        firm_id=user.firm_id, action="client.set_channel",
                        description=f"Обновлён канал «{channel}» для клиента «{client.name}»",
                        entity_type="client", entity_id=client_id)
    await db.commit()
    return {"ok": True}


@router.put("/{client_id}/portal-credentials")
async def set_portal_credentials(
    client_id: str,
    data: PortalCredentialsIn,
    tenant_id: int = Depends(get_current_tenant),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    client = await db.get(ClientContact, client_id)
    if not client or client.tenant_id != tenant_id:
        raise HTTPException(status_code=404, detail="Client not found")
    client.portal_login         = data.login
    client.portal_password_hash = hash_password(data.password)
    await log_activity(db, actor_type="user", actor_id=user.id, actor_name=user.name,
                        firm_id=user.firm_id, action="client.set_portal_credentials",
                        description=f"Обновлены учётные данные портала для клиента «{client.name}» (логин: {data.login})",
                        entity_type="client", entity_id=client_id)
    await db.commit()
    return {"ok": True}


@router.post("/merge")
async def merge_clients(
    data: MergeIn,
    tenant_id: int = Depends(get_current_tenant),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Move channel bindings and messages from removeId onto keepId, then drop removeId."""
    keep   = await db.get(ClientContact, data.keepId)
    remove = await db.get(ClientContact, data.removeId)
    if not keep or keep.tenant_id != tenant_id or not remove or remove.tenant_id != tenant_id:
        raise HTTPException(status_code=404, detail="Client not found")

    await db.execute(
        update(ChatMessage)
        .where(ChatMessage.tenant_id == tenant_id, ChatMessage.client_id == data.removeId)
        .values(client_id=data.keepId)
    )

    res = await db.execute(
        select(ClientChannel).where(
            ClientChannel.tenant_id == tenant_id,
            ClientChannel.client_id == data.removeId,
        )
    )
    keep_channels = {
        ch.channel for ch in (await db.execute(
            select(ClientChannel).where(
                ClientChannel.tenant_id == tenant_id,
                ClientChannel.client_id == data.keepId,
            )
        )).scalars().all()
    }
    for ch in res.scalars().all():
        if ch.channel in keep_channels:
            await db.delete(ch)
        else:
            ch.client_id = data.keepId

    keep_name, remove_name = keep.name, remove.name
    await db.delete(remove)
    await log_activity(db, actor_type="user", actor_id=user.id, actor_name=user.name,
                        firm_id=user.firm_id, action="client.merge",
                        description=f"Объединены клиенты: «{remove_name}» → «{keep_name}»",
                        entity_type="client", entity_id=data.keepId)
    await db.commit()
    return {"ok": True}
