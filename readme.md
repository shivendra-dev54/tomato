# Tomato
Tomato is a FastAPI backend for a food delivery app.

## Backend structure

HTTP routers in `backend/routers` define paths, validation, and role dependencies. They
delegate to `backend/controllers/api_controller.py`, which adapts service results to
the standard API response envelope. Business rules and database access live in
`backend/services`; SQLAlchemy tables are in `backend/models`. The order tracking
WebSocket uses the same authorization and tracking service as the HTTP endpoint.

The API includes authentication, customer/address, restaurant/menu, order, rider,
delivery, payment, support, and evaluation workflows. Customer addresses can be
created and listed at `/api/customers/me/addresses` so a customer can place an order
without direct database setup.

## Run locally

From `backend/`, install dependencies and run the API with the project environment:

```sh
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/uvicorn main:app --reload
```

The application requires PostgreSQL and loads `DATABASE_URL` from `backend/.env`
(or the process environment). SQLite is allowed only for the isolated test suite.
Authentication uses `HttpOnly` access and refresh cookies; tokens are not included in
auth response bodies. Set `COOKIE_SECURE=true` when serving over HTTPS. Configure
`TOKEN_SECRET` with a stable, high-entropy value and `PAYMENT_WEBHOOK_SECRET` before
using payment webhooks. The webhook's
`X-Webhook-Signature` header is the lowercase HMAC-SHA256 hex digest of the sorted,
compact JSON request body.

Signup supports `CUSTOMER`, `RESTAURANT`, and `RIDER` roles. Evaluation actor creation
requires an existing `ADMIN` user. `/docs` and `/openapi.json` expose the generated API
documentation. `/api/support/ask` currently provides local FAQ-style responses and
does not send customer messages to an external AI provider.

## Tests

Run the API integration suite using the backend virtual environment:

```sh
.venv/bin/python -m pytest
```

## local postgres conf with docker

```yaml
services:
  postgres:
    image: docker.io/library/postgres:16
    container_name: postgres
    restart: unless-stopped
    environment:
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
      POSTGRES_DB: app
    ports:
      - "5432:5432"
    volumes:
      - ./data/postgres:/var/lib/postgresql/data:Z
```