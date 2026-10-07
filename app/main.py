import asyncio
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.invoices import router as invoices_router
from app.api.schedules import router as schedules_router
from app.api.documents import router as documents_router
from app.api.doc_schedules import router as doc_schedules_router
from app.api.print_form import router as print_form_router
from app.api.auth import router as auth_router
from app.api.portal import router as portal_router
from app.api.clients import router as clients_router
from app.api.chat import router as chat_router
from app.api.contracts import router as contracts_router
from app.api.billing import router as billing_router
from app.api.superadmin import router as superadmin_router
from app.api.employees import router as employees_router
from app.api.act_forms import router as act_forms_router
from app.api.tax_forms import router as tax_forms_router
from app.api.branding import router as branding_router
from app.routers.telegram import router as telegram_router
from app.config import settings
from app.db.database import Base, engine
import app.models.firm               # noqa: F401
import app.models.contract_schedule  # noqa: F401
import app.models.tenant             # noqa: F401
import app.models.schedule           # noqa: F401
import app.models.portal_credential  # noqa: F401
import app.models.portal_message     # noqa: F401
import app.models.client_contact     # noqa: F401
import app.models.client_channel     # noqa: F401
import app.models.chat_message       # noqa: F401
import app.models.telegram_state     # noqa: F401
import app.models.superadmin         # noqa: F401
import app.models.impersonation_log  # noqa: F401
import app.models.abonent_counter    # noqa: F401
import app.models.activity_log       # noqa: F401
import app.models.act_field_value    # noqa: F401
import app.models.client_branding    # noqa: F401

logger = logging.getLogger(__name__)


async def _telegram_polling_loop() -> None:
    """Poll Telegram every 5 s inside the API process so _messages is shared with handlers."""
    from app.routers.telegram import poll_once
    while True:
        try:
            count = await poll_once()
            if count:
                logger.info("Telegram: received %d new message(s)", count)
        except Exception as exc:
            logger.warning("Telegram polling error: %s", exc)
        await asyncio.sleep(5)


async def _periodic_sync_task_loop(name: str, fn, interval_s: float, first_delay_s: float = 10.0) -> None:
    """Run a synchronous, blocking Celery-style task on a schedule inside the API
    process (replaces the old dedicated Celery worker+beat pair — see
    ecosystem.config.js history). `fn` uses sync SQLAlchemy + sync HTTP calls to 1C/
    Telegram/SMTP, so it MUST run via asyncio.to_thread — awaiting it directly would
    block the event loop and freeze every other request for the duration of the run.
    """
    await asyncio.sleep(first_delay_s)
    while True:
        try:
            await asyncio.to_thread(fn)
        except Exception:
            logger.exception("%s failed", name)
        await asyncio.sleep(interval_s)


@asynccontextmanager
async def lifespan(app: FastAPI):
    from app.tasks.invoice_tasks import check_and_run_schedules
    from app.tasks.sync_tasks import sync_all_tenants
    from app.tasks.schedule_tasks import check_document_schedules
    from app.tasks.contract_tasks import check_contract_schedules

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    tasks = [
        asyncio.create_task(_telegram_polling_loop()),
        asyncio.create_task(_periodic_sync_task_loop("check_and_run_schedules", check_and_run_schedules, 60)),
        asyncio.create_task(_periodic_sync_task_loop("sync_all_tenants", sync_all_tenants, 600)),
        asyncio.create_task(_periodic_sync_task_loop("check_document_schedules", check_document_schedules, 60)),
        asyncio.create_task(_periodic_sync_task_loop("check_contract_schedules", check_contract_schedules, 60)),
    ]
    try:
        yield
    finally:
        for task in tasks:
            task.cancel()


app = FastAPI(
    title="Invoice Automation API",
    description="1С:Фреш + Контур.Диадок — автоматизация выставления счетов",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

Path(settings.UPLOAD_DIR).mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")

app.include_router(auth_router,          prefix="/api/v1")
app.include_router(invoices_router,      prefix="/api/v1")
app.include_router(schedules_router,     prefix="/api/v1")
app.include_router(documents_router,     prefix="/api/v1")
app.include_router(doc_schedules_router, prefix="/api/v1")
app.include_router(print_form_router,    prefix="/api/v1")
app.include_router(telegram_router,      prefix="/api/v1")
app.include_router(portal_router,        prefix="/api/v1")
app.include_router(clients_router,       prefix="/api/v1")
app.include_router(chat_router,          prefix="/api/v1")
app.include_router(contracts_router,     prefix="/api/v1")
app.include_router(billing_router,       prefix="/api/v1")
app.include_router(superadmin_router,    prefix="/api/v1")
app.include_router(employees_router,     prefix="/api/v1")
app.include_router(act_forms_router,     prefix="/api/v1")
app.include_router(tax_forms_router,     prefix="/api/v1")
app.include_router(branding_router,      prefix="/api/v1")


@app.get("/health")
async def health():
    return {"status": "ok"}
