# Cafe Website

A bilingual (Dari/Persian and English), responsive cafe website built with Python and Flask.

## Local testing on Windows (SQLite; no Docker required)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` and set a random `SECRET_KEY` (at least 32 characters). Set `DATABASE_URL=sqlite:///cafe.db` and `COOKIE_SECURE=false` for local HTTP testing. Then run:

```powershell
flask --app app init-db
flask --app app seed
flask --app app create-admin
flask --app app run
```

`create-admin` asks for the username and password interactively; the password is not stored in `.env`. Use at least 12 characters. Visit `http://127.0.0.1:5000`; admin login is `/admin/login`.

To change an existing admin password, run `flask --app app set-admin-password` and follow the prompts. Existing local admin accounts are not automatically changed by updating environment variables.

## PostgreSQL for local development

Docker is optional for SQLite testing. If using Docker Compose, it is for local development only. Set a `DATABASE_URL` matching the PostgreSQL credentials actually configured on your machine, for example:

```text
postgresql+psycopg://cafe:YOUR_LOCAL_DB_PASSWORD@localhost:5432/cafe
```

Then run `flask --app app init-db` and `flask --app app seed`.

## Production deployment checklist

- Configure `APP_ENV=production`.
- Inject `SECRET_KEY` (at least 32 random characters) and `DATABASE_URL` via the hosting provider's secret environment settings, not GitHub or a committed file.
- `DATABASE_URL` must use PostgreSQL. Set `COOKIE_SECURE=true` and serve only over HTTPS. The app refuses to start in production if these requirements are not met.
- Run with a production WSGI server such as `gunicorn app:app`; do not enable Flask debug mode.
- Run database setup/migrations as a deployment step, then create the admin with `flask --app app create-admin` using a secure terminal or a protected one-off console. Rotate passwords with `flask --app app set-admin-password`.
- Use a managed PostgreSQL backup plan, restrict database network access, and configure hosting-platform logs/alerts.
- Add reverse-proxy rate limiting for `/admin/login`; the app currently does not implement login throttling or MFA. Arrange a security review before handling real customer data.
- Cafe details and prices in seed data are placeholders.

## Not implemented

- Online payments, SMS notifications, and delivery-provider integrations are not implemented.
- Reservation submissions are requests only. There is no live table inventory/capacity check or automatic confirmation; staff must verify and confirm availability.
