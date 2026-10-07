# Access Map — 1cfresh

ТОЛЬКО имена и места хранения. Значений здесь нет и быть не должно.

| Доступ | Зачем | Где хранится значение |
|---|---|---|
| SSH на VPS `159.194.225.55`, пользователь `deploy` | выкладка, pm2, логи | сейчас пароль захардкожен в `deploy_*.py` (РИСК); целевое: SSH-ключ + alias в `~/.ssh/config` (alias UNKNOWN/TBD) |
| sudo на VPS | правка nginx (`setup_nginx_frontend.py`) | UNKNOWN |
| `DATABASE_URL` | БД приложения (MySQL на проде) | `.env` на сервере (`/var/www/integration-1c/.env`); локально `.env`; пароль БД также виден в `setup_server.sh` (РИСК) |
| `DB_USER`, `DB_PASSWORD`, `DB_NAME` | БД в Docker-варианте | `.env` (старый вариант) |
| `REDIS_URL` | брокер Celery | `.env` (на проде локальный Redis) |
| `ONEC_BASE_URL`, `ONEC_USERNAME`, `ONEC_PASSWORD`, `ONEC_ORG_GUID` | доступ к 1С:Фреш OData | `.env`; реквизиты клиентов хранятся в БД приложения (шифрование UNKNOWN) |
| `DIADOC_API_CLIENT_ID`, `DIADOC_LOGIN`, `DIADOC_PASSWORD`, `DIADOC_FROM_BOX_ID` | Контур.Диадок | `.env` |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM` | отправка почты | `.env` |
| `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` | общий Telegram-бот | `.env`; токены ботов фирм — в БД (в разработке, UNKNOWN) |
| `YOOKASSA_SHOP_ID`, `YOOKASSA_SECRET_KEY` | платежи ЮKassa | `.env` на сервере (в `.env.example` нет) |
| `SECRET_KEY` | подпись токенов | `.env` на сервере; в коде есть дефолт (РИСК) |
| `API_EXTERNAL_URL`, `APP_URL`, `NEXT_PUBLIC_API_URL` | публичные URL (не секреты) | `.env` / env сборки frontend |
| `PDF_STORAGE_PATH`, `UPLOAD_DIR` | пути файлов | `.env` |
| GitHub `SgoncharoffSU/1cfresh` | репозиторий | учётка владельца / credential manager (UNKNOWN) |
| Менеджер паролей владельца | общее хранилище | UNKNOWN |
| Домен/DNS, SSL | публичный адрес (сейчас sslip.io) | UNKNOWN |
| Бэкапы БД | восстановление | UNKNOWN |
