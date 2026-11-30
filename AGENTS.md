# 1cfresh — AI agent rules

> Общие правила владельца для всех агентов — `C:\projects\AGENTS.md` (git, деплой, серверы: Jarvis мёртв → REG.RU). Прочитай его первым; Claude Code получает его автоматически. Этот файл уточняет их для проекта.

## Старт любой новой сессии

Сначала прочитай по порядку:
1. `AGENTS.md` (этот файл)
2. `docs/CURRENT_TASK.md`
3. `docs/PROJECT_STATE.md`

Дальше открывай только файлы, нужные задаче. `docs/ACCESS_MAP.md` — только если нужны доступы/деплой.
`.ai-editor/settings.md` — старые правила другого AI-редактора (стиль «без воды»); справочно, не обязательны.
Не восстанавливай старые чаты, не сканируй весь репозиторий. Перед правкой — `git status --short`: в рабочем дереве есть незакоммиченные правки, их не трогать.

## Суть проекта

Мультитенантная SaaS-платформа для бухгалтерских фирм (внутренние имена: `integration-1c`, `buhgsaas`): клиенты, договоры, счета/УПД/акты/ТОРГ-12, расписания рассылок, синхронизация с 1С:Фреш (OData), клиентский портал, чаты + Telegram-бот, биллинг (ЮKassa), Диадок, e-mail.
Репозиторий: `https://github.com/SgoncharoffSU/1cfresh` (ветка `main`).

## Стек

- Backend: Python 3.11–3.12, FastAPI, SQLAlchemy 2 (async), Alembic, Celery + Redis, httpx. БД на проде — MySQL (aiomysql, ASSUMPTION); в docker-compose и тестах — PostgreSQL.
- Frontend: Next.js 14.2.3 (App Router), React 18, TypeScript, Tailwind, Radix UI, Zustand, TanStack Table.
- Прод: VPS, PM2 (без Docker), nginx. Подробности — `docs/PROJECT_STATE.md`.

## Команды (взяты из кода, на этой машине НЕ проверялись)

- Backend локально: `pip install -r requirements.txt`; `uvicorn app.main:app --reload --port 8000`
  (нужен `.env` по образцу `.env.example`; без `DATABASE_URL`, `ONEC_*`, `DIADOC_*`, `SMTP_*` приложение не стартует).
- Worker/beat: `celery -A app.celery_app worker --loglevel=info` и `celery -A app.celery_app beat --loglevel=info`.
- Миграции: `alembic upgrade head` (только 2 ревизии; остальное — `app/migrate_add_*.py` и `Base.metadata.create_all` при старте).
- Тесты: `pytest tests/` (один файл `tests/test_invoices.py`, ждёт Postgres на localhost; работоспособность UNKNOWN).
- Frontend: `cd frontend && npm install && npm run dev` (порт 3000); сборка `npm run build`; прод `next start -p 3001`; линт `npm run lint`.
- Docker-вариант (старый, ASSUMPTION): `docker compose up -d --build` (db, redis, api, worker, beat, nginx).
- Проверка памяти проекта: `node scripts/context-check.mjs`.

## Карта каталогов

Живое: `app/` (api, models, routers, schemas, services, tasks, form_of_documents), `frontend/` (app, components, lib, store), `alembic/`, `tests/`, `.env.example`, `ecosystem.config.js`, `frontend/ecosystem.frontend.config.js`, `requirements.txt`.
Инфраструктура (старая/альтернативная): `Dockerfile`, `docker-compose.yml`, `nginx/nginx.conf`, `deploy.sh`, `update.sh`, `setup_server.sh`, `.devcontainer/`.
Мусор/одноразовое в корне (~85 файлов; удалять только по решению владельца): `deploy_*.py` (63 шт., разовые выкладки фич по SSH), `check_*.py`, `debug_*.py`, `fix_*.py`, `run_debug*.py`, `diagnose.py`, `migrate_db.py`, `setup_nginx_frontend.py`, `setup_telegram.py`.
Не живое: `frontend/prisma/` (Prisma не в зависимостях frontend, ASSUMPTION — наследие), `frontend/.next`, `node_modules`; `tsconfig.tsbuildinfo` генерируется, но отслеживается git.

## Деплой (кратко)

DEPLOY.md в проекте НЕТ (TBD). Фактически выкладка делалась скриптами `deploy_*.py` (paramiko: SFTP файлов + `npm run build` + `pm2 restart`) на VPS в `/var/www/integration-1c`. Это НЕ «деплой закоммиченного»; эти скрипты как есть не запускать.
ПРАВИЛО: деплой — только по явной просьбе владельца («deploy», «задеплой») и только закоммиченного кода, по процедуре «Deploy procedure» из `C:\projects\AGENTS.md` и `DEPLOY.md`. Сначала создать DEPLOY.md и согласовать с владельцем.

## Секреты

- Не открывать и не печатать `.env*` (кроме `.env.example`), `.secrets/`, ключи, `*.pem`.
- Значения паролей/токенов не писать в код, команды, логи, документацию. Только имена переменных; места хранения — `docs/ACCESS_MAP.md`.
- Проект ТЕСТОВЫЙ (подтверждено владельцем 2026-10-07): ротация и чистка паролей 1С Fresh не требуются. В отслеживаемых git файлах есть захардкоженные пароли (SSH в `deploy_*.py`/`check_*.py`, БД в `setup_server.sh`) — не копировать и не множить; новые скрипты — через SSH-ключи/alias и переменные окружения.

## Правила Git

Коммитить только файлы своей задачи, явные пути (не `git add .`). Не пушить без просьбы. Не откатывать и не перезаписывать чужие незакоммиченные изменения.

## Память проекта

Rolling-файлы (`PROJECT_STATE`, `CURRENT_TASK`, `KNOWN_ISSUES`, `TASKS`) переписываются, а не растут журналом. Лимиты: AGENTS ≤120, CURRENT_TASK ≤100, PROJECT_STATE ≤220 строк. Перед завершением — `node scripts/context-checkpoint.mjs`.

## Git (обязательно для каждого проекта)
- Проект живёт в git с первого дня; папка без git = несохранённая работа. Если `.git` нет — `git init -b main` и `.gitignore` (`.env*`, `.secrets/`, `node_modules/`, сборки).
- Нужен приватный remote; пока его нет — сообщи владельцу, что проект не защищён от потери компьютера. Создание репозитория на GitHub и пуш — только с его согласия.
- Файлы контекста (`AGENTS.md`, `docs/`, `scripts/context-*.mjs`) коммитятся вместе с кодом; коммитить только файлы своей задачи, пути явно; чужие незакоммиченные правки не трогать.
