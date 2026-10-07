"""
Migration: per-firm Telegram bot token + per-firm poll offset.

Fixes a cross-tenant data leak — Telegram was previously one shared bot token
(.env, whole deployment) with every message hardcoded to tenant_id=1, so every
firm's Telegram inbox was actually everyone's inbox. Each firm must now create
its own bot via @BotFather and set the token via PUT /api/v1/telegram/settings;
nothing is auto-migrated from the old shared token, so Telegram stays disabled
for every firm (including the original seed firm) until they set their own.

Run once:
    cd /var/www/integration-1c && .venv/bin/python -m app.migrate_add_firm_telegram_bot
"""
from sqlalchemy import create_engine, text, inspect

from app.config import settings

_url = settings.DATABASE_URL
if _url.startswith("mysql+aiomysql://"):
    _url = _url.replace("mysql+aiomysql://", "mysql+pymysql://")
elif _url.startswith("mysql://"):
    _url = _url.replace("mysql://", "mysql+pymysql://", 1)

engine = create_engine(_url, pool_pre_ping=True)

COL_FIRM_TOKEN   = "ALTER TABLE firms ADD COLUMN telegram_bot_token VARCHAR(200) NULL"
COL_TPS_FIRM     = "ALTER TABLE telegram_poll_state ADD COLUMN firm_id INT NULL"
UNIQUE_TPS_FIRM  = "ALTER TABLE telegram_poll_state ADD UNIQUE KEY uq_tps_firm (firm_id)"
RELAX_TENANT_ID  = "ALTER TABLE telegram_poll_state MODIFY COLUMN tenant_id INT NULL"


def run() -> None:
    insp = inspect(engine)
    with engine.begin() as conn:
        firm_cols = {c["name"] for c in insp.get_columns("firms")}
        if "telegram_bot_token" not in firm_cols:
            conn.execute(text(COL_FIRM_TOKEN))
            print("Added column: firms.telegram_bot_token")
        else:
            print("Column already exists: firms.telegram_bot_token")

        tps_cols = {c["name"] for c in insp.get_columns("telegram_poll_state")}
        if "firm_id" not in tps_cols:
            conn.execute(text(COL_TPS_FIRM))
            print("Added column: telegram_poll_state.firm_id")
        else:
            print("Column already exists: telegram_poll_state.firm_id")

        existing_keys = {k["name"] for k in insp.get_indexes("telegram_poll_state")}
        if "uq_tps_firm" not in existing_keys:
            conn.execute(text(UNIQUE_TPS_FIRM))
            print("Added unique key: uq_tps_firm")
        else:
            print("Unique key already exists: uq_tps_firm")

        tenant_id_col = next((c for c in insp.get_columns("telegram_poll_state") if c["name"] == "tenant_id"), None)
        if tenant_id_col is not None and not tenant_id_col["nullable"]:
            conn.execute(text(RELAX_TENANT_ID))
            print("Relaxed telegram_poll_state.tenant_id to NULL-able (legacy column, unused by new code)")
        else:
            print("telegram_poll_state.tenant_id already nullable or missing")

    print("Migration complete.")
    print("NOTE: every firm — including the original seed firm — has Telegram disabled until")
    print("it sets its own bot token. The old shared bot's message history stays under the")
    print("legacy tenant_id=1 rows in chat_messages; review/purge that manually if needed.")


if __name__ == "__main__":
    run()
