const APP_DIR = '/var/www/integration-1c';
const VENV = `${APP_DIR}/.venv/bin`;

module.exports = {
  apps: [
    {
      name: 'integration-1c-api',
      script: `${VENV}/uvicorn`,
      args: 'app.main:app --host 0.0.0.0 --port 8018 --workers 2',
      cwd: APP_DIR,
      interpreter: 'none',
      autorestart: true,
      watch: false,
      max_memory_restart: '350M',
      env: { PYTHONPATH: APP_DIR },
    },
    {
      // concurrency=1: the 4 scheduled checks (app/celery_app.py beat_schedule) are
      // cheap sequential DB scans, not worth a second forked worker process (~100MB+
      // just for prefork overhead on a shared VPS with other tenants' apps).
      name: 'integration-1c-worker',
      script: `${VENV}/celery`,
      args: '-A app.celery_app worker --loglevel=info --concurrency=1',
      cwd: APP_DIR,
      interpreter: 'none',
      autorestart: true,
      watch: false,
      max_memory_restart: '200M',
      env: { PYTHONPATH: APP_DIR },
    },
    {
      name: 'integration-1c-beat',
      script: `${VENV}/celery`,
      args: '-A app.celery_app beat --loglevel=info',
      cwd: APP_DIR,
      interpreter: 'none',
      autorestart: true,
      watch: false,
      max_memory_restart: '100M',
      env: { PYTHONPATH: APP_DIR },
    },
  ],
};
