# Cafe Website

A bilingual (Persian/Dari and English), responsive cafe website built with Python and Flask.

## Features

- Responsive luxury brown, cream and gold interface
- Persian/Dari (RTL) and English interface
- Category menu and sample products
- Session-based shopping cart
- Order submission and reservation requests
- PostgreSQL support via SQLAlchemy
- CSRF protection and login-protected admin dashboard
- Docker Compose for local PostgreSQL

## Local setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Start PostgreSQL:

```bash
docker compose up -d
```

Export variables and initialize the database:

```bash
export DATABASE_URL=postgresql://cafe:cafe_password@localhost:5432/cafe
export SECRET_KEY='replace-with-a-random-secret'
export ADMIN_PASSWORD='replace-with-a-strong-password'
flask --app app init-db
flask --app app seed
flask --app app run --debug
```

Open `http://localhost:5000`. The admin page is `/admin/login`.

SQLite is used only when `DATABASE_URL` is omitted, so PostgreSQL can be used in production by setting the environment variable.

## Production notes

- Set a strong `SECRET_KEY` and `ADMIN_PASSWORD`.
- Set `COOKIE_SECURE=true` when serving over HTTPS.
- Use Gunicorn behind a TLS-enabled reverse proxy.
- Payment, SMS and delivery-provider integrations are not implemented.
- Product prices and cafe details are sample data and must be replaced before launch.
