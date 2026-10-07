# Project State (на 2026-10-07)

## Что это за проект

`1cfresh` (внутренние имена `integration-1c`, `buhgsaas`) — мультитенантная SaaS-платформа для бухгалтерских фирм: клиенты фирмы, договоры, выставление счетов и первичных документов (счёт, УПД, счёт-фактура, ТОРГ-12, акты) с печатными формами, расписания автоматической отправки, синхронизация с 1С:Фреш по OData, клиентский портал, чаты (внутренний + Telegram), биллинг фирм через ЮKassa. Владелец: GitHub `SgoncharoffSU`. Бизнес-контекст и реальные пользователи: UNKNOWN.

## Активность

- Последний коммит: 2026-07-12 (`491dfce`, ветка `main`; 35 коммитов с 2026-06-19). remote `origin` = github.com/SgoncharoffSU/1cfresh.
- Рабочее дерево ГРЯЗНОЕ: 29 изменённых + 3 новых файла (правки до 2026-07-18) — не закоммичено; выложено ли на сервер — UNKNOWN.
- После 2026-07-18 изменений нет; проект «спит» ~3 месяца.

## Архитектура сейчас

- `app/` FastAPI, префикс `/api/v1`: auth, superadmin, employees, clients, contracts, invoices, schedules, documents, doc_schedules, print_form, act_forms, tax_forms, portal, chat, billing, branding, telegram (router). CORS `*`.
- Telegram: polling-цикл запускается в процессе API (lifespan в `app/main.py`), намеренно не в Celery (гонка offset). Там же периодические sync-циклы и `Base.metadata.create_all` при старте.
- Celery beat (`app/celery_app.py`): проверка расписаний счетов/документов/договоров каждые 60 с, синхронизация документов 1С каждые 600 с.
- Сервисы: `onec.py`/`onec_odata.py` (1С:Фреш OData), `diadoc.py` (Контур.Диадок), `email_service.py` (SMTP), `sync_service.py`, `auth_service.py` (токены, подпись по `SECRET_KEY`), `branding.py`.
- Frontend (`frontend/`, Next.js): `/(auth)/login|register`; `/cli/[firmId]/...` (кабинет бухгалтера: клиенты, чаты, документы, расписания, настройки; `login`, `onboarding`); `/cli/[firmId]/[abonentNumber]` (портал клиента); `/superadmin/*`; `/info/1c-connect` (инструкция подключения 1С). API-адрес: `NEXT_PUBLIC_API_URL`, по умолчанию в коде захардкожены IP сервера и порт 8018.
- Хранилища: БД (MySQL на проде, ASSUMPTION), Redis, каталоги `PDF_STORAGE_PATH` и `UPLOAD_DIR`.

## Инфраструктура (из кода; живое состояние UNKNOWN)

- Прод: один VPS `159.194.225.55` (в `deploy.sh` упомянут Beget), SSH-пользователь `deploy`, каталог `/var/www/integration-1c` (`app/`, `frontend/`, venv `.venv`).
- PM2: `integration-1c-api` (порт 8018 по `ecosystem.config.js`; health-check в `deploy_update.py` бьёт в 8019 — расхождение), `integration-1c-worker`, `integration-1c-beat`, `buhgsaas-frontend` (3001). nginx: 3000 -> 3001 (`setup_nginx_frontend.py`). Есть домен `buhgsaas-159-194-225-55.sslip.io`.
- Старый/параллельный вариант: Docker Compose (Postgres 16, Redis, api, worker, beat, nginx:80) — `docker-compose.yml`, `deploy.sh`, `update.sh`. Используется ли — UNKNOWN, вероятно заброшен.
- `.devcontainer/` (Python 3.11 + Node 20) — dev в контейнере.

## Что реализовано

Счета, документы и формы (УПД/СФ/ТОРГ-12 с постраничными итогами, акты), пакетная печать, связь Счёт<->Реализация/СФ, расписания (счета, документы, договоры), синхронизация с 1С и пометка удаления, реальный статус подключения 1С, портал клиента (в т.ч. мобильный), чаты с Telegram и «задача из чата», брендинг клиента, мультифирменность, суперадмин (impersonation, аудит), ЮKassa-платежи и webhook.

## Что не завершено (по незакоммиченным правкам)

- Telegram-бот на каждую фирму: правки моделей (`app/models/firm.py`, `telegram_state.py`), крупная переработка `app/routers/telegram.py`, новый скрипт миграции `app/migrate_add_firm_telegram_bot.py` (применён ли на БД — UNKNOWN), новые `frontend/components/settings/`.
- `ecosystem.config.js`: лимиты памяти PM2 и worker concurrency=1 — не закоммичено.
- UI-правки ClientDetail/ConnectOnecModal/чатов/`lib/api.ts` — не закоммичены.

## Что сейчас работает / не работает

- Работает: UNKNOWN (в рамках подготовки контекста код не запускался, прод не проверялся).
- Проблемы — `docs/KNOWN_ISSUES.md`.

## Build / verification

Команды — в `AGENTS.md`. Автотестов почти нет (1 файл; нужен Postgres и пакет `asyncpg`, которого нет в `requirements.txt`).

## Главные источники

- Active task: `docs/CURRENT_TASK.md`; Decisions: `docs/DECISIONS.md`; Issues: `docs/KNOWN_ISSUES.md`; Tasks: `docs/TASKS.md`
- Доступы: `docs/ACCESS_MAP.md`
- Инструкция по подключению 1С (UI): `frontend/app/info/1c-connect/page.tsx`
- Правила прежнего AI-редактора: `.ai-editor/settings.md`

## UNKNOWN

Состояние и версия на проде; применены ли миграции; реальная БД на проде; бэкапы; домен/SSL; настроены ли Диадок и ЮKassa в бою; реальные пользователи; нужен ли Docker-вариант.

## Memory rule

Файл описывает только состояние сейчас. Устаревшее заменять. История — в Git.
