# Tomato Backend Architecture

This document describes the backend as it is implemented in this repository. It
covers the runtime, code boundaries, persisted domain model, API workflows, and
deployment. It does not describe planned services or infrastructure.

## System at a glance

Tomato is a single FastAPI application. HTTP routes, business logic, and data
access run in the backend process; PostgreSQL is the persistent store. There is
no separate worker, message broker, cache, or payment-provider client in the
current request path.

```mermaid
flowchart LR
    Client[HTTP client]
    App[FastAPI application]
    Router[Routers and dependencies]
    Controller[Controllers]
    Service[Domain services]
    ORM[SQLAlchemy ORM and models]
    DB[(PostgreSQL)]
    Provider[External payment system]

    Client --> App --> Router --> Controller --> Service --> ORM --> DB
    Provider -. "signed webhook request" .-> App
```

The payment-provider box represents an inbound integration point only: the
backend accepts signed webhook events, but this codebase does not initiate
provider checkout or outbound provider calls.

## Runtime and application lifecycle

- [`backend/main.py`](./backend/main.py) creates the FastAPI app, registers the
  routers, installs CORS middleware, and defines the root endpoint.
- On application startup, the lifespan handler calls
  `Base.metadata.create_all(bind=engine)`. The model imports in
  [`backend/models/__init__.py`](./backend/models/__init__.py) register the
  tables with the shared SQLAlchemy metadata.
- Schema creation is not schema migration: there is no migration framework or
  migration history in the backend. Existing schema changes therefore need an
  explicit deployment/migration strategy; `create_all` does not update an
  existing table to match changed model definitions.
- The app is served by Uvicorn. The container command binds to `0.0.0.0:8000`.
  FastAPI's generated API documentation is available at `/docs` and
  `/openapi.json`.
- [`backend/config/db_connect.py`](./backend/config/db_connect.py) reads
  `DATABASE_URL` (falling back to `DB_CONNECTION_STRING`), creates the SQLAlchemy
  engine with connection pre-ping, and provides a request-scoped session through
  `get_db()`. Sessions are closed at the end of the request.
- PostgreSQL is required outside tests. SQLite is allowed when `TESTING=1` and
  is used by the isolated test suite.

## Code organization and request flow

| Layer | Responsibility | Location |
| --- | --- | --- |
| Application | Startup, middleware, router registration, root endpoint | [`backend/main.py`](./backend/main.py) |
| Routers | HTTP/WebSocket paths, request schemas, dependency wiring, role gates | [`backend/routers/`](./backend/routers) |
| Controllers | Translate route inputs into service calls and wrap successful results | [`backend/controllers/`](./backend/controllers) |
| Services | Domain rules, authorization by resource ownership, ORM queries, transactions | [`backend/services/`](./backend/services) |
| Schemas | Pydantic input models and validation constraints | [`backend/schemas/`](./backend/schemas) |
| Models | SQLAlchemy tables, enums, and relationships | [`backend/models/`](./backend/models) |
| Configuration | Database engine/session and current-user/role dependencies | [`backend/config/`](./backend/config) |

For a typical HTTP request, FastAPI validates the body and path/query values
against a Pydantic schema. Dependencies open a database session and, for
protected routes, resolve the user from the `access_token` cookie and apply any
route-level role requirement. The router delegates to a controller; the
controller calls a service; the service reads or changes SQLAlchemy entities
and commits its transaction. Successful controller responses use the
`{status, message, data, success}` envelope. The root and health endpoints use
the same envelope. FastAPI validation failures and raised `HTTPException`s use
FastAPI's error response format instead.

Services enforce resource-level access as well as domain rules. For example,
order and delivery services check whether the authenticated customer,
restaurant, or rider is related to the requested record; route role checks
alone are not the only authorization boundary.

## Persistence model

The SQLAlchemy models are relational and use foreign keys and ORM relationships.
The main entities are:

| Area | Tables | Purpose and relationships |
| --- | --- | --- |
| Identity | `users`, `auth_sessions` | A user has a role and credentials. Sessions store refresh-token rotation state and revocation. |
| Profiles | `customers`, `restaurants`, `riders` | Role-specific profiles reference a user. Signup creates customer and rider profiles; restaurant users create a restaurant profile separately. |
| Customer location | `addresses` | Addresses reference a user and include coordinates and a default flag. Orders reference the selected address. |
| Catalog | `restaurants`, `menu_items` | A restaurant owns menu items. Items have availability and price. |
| Ordering | `orders`, `order_items`, `order_status_history` | An order belongs to a customer and restaurant, references an address, stores a total and line-item price snapshots, and has an append-only status history. |
| Payments | `payments`, `payment_events` | Payments belong to orders. Webhook event IDs are unique to support duplicate-event detection. Transaction IDs are also unique when supplied. |
| Fulfillment | `rider_offers`, `deliveries`, `rider_locations` | Offers connect riders to orders; one delivery can be assigned to an order; location updates are recorded against a rider. |
| Infrastructure records | `idempotency_keys`, `outbox_events` | These tables and models are defined and created with the rest of the metadata, but the current request flows do not write to or process them. There is no outbox publisher or idempotency middleware in this backend. |

The enums for roles, order states, payment states, offer states, and delivery
states are defined in [`backend/models/enums.py`](./backend/models/enums.py).
Amounts for orders and payment records use fixed-precision numeric columns;
menu item prices are represented as floating-point values in the model.

## Core workflows

### Authentication and authorization

Authentication is implemented in
[`backend/services/auth_service.py`](./backend/services/auth_service.py) and
[`backend/config/dependencies.py`](./backend/config/dependencies.py).

- Signup accepts `CUSTOMER`, `RESTAURANT`, or `RIDER`. A customer or rider
  profile is created with the user; a restaurant profile is created later by
  an authenticated restaurant user. `ADMIN` exists as a model role but is not a
  public signup option; evaluation actor creation requires an existing admin.
- Passwords are salted and hashed with PBKDF2-HMAC-SHA256 (310,000 iterations).
- Access and refresh tokens are custom two-part, URL-safe base64 tokens signed
  with HMAC-SHA256; they are not standard JWTs. Refresh sessions are stored in
  `auth_sessions`. Refresh rotates the refresh-token ID, and logout revokes the
  session.
- Tokens are set as `HttpOnly`, `SameSite=Lax` cookies and are not included in
  authentication response bodies. The refresh cookie is scoped to
  `/api/auth`; the access cookie is scoped to `/`.
- `get_current_user` validates the access token, active user, and persisted
  session. `require_role(...)` then checks the user's current database role.

Configuration used by the authentication flow:

| Variable | Behavior |
| --- | --- |
| `TOKEN_SECRET` | HMAC signing secret. The code defaults to an empty string if unset; deployments must configure a stable, high-entropy secret. |
| `ACCESS_TOKEN_MINUTES` | Access-token lifetime; defaults to `60`. |
| `REFRESH_TOKEN_DAYS` | Refresh-token lifetime; defaults to `15`. |
| `COOKIE_SECURE` | Enables the cookie `Secure` attribute for `1`, `true`, or `yes`; defaults to disabled. Enable it when serving over HTTPS. |

### Order, payment, and delivery lifecycle

1. A customer submits an order with a restaurant, their address, and menu item
   quantities. The order service verifies the restaurant is open, the address
   belongs to that customer, and all requested items are available at that
   restaurant. It calculates the total from the current menu prices and stores
   each line's unit price on the order item.
2. In one database transaction, the service creates the `PLACED` order, its
   items, the initial status-history row, a `PENDING` payment, and a pending
   offer for each rider currently marked available. Offers receive a
   30-minute expiry timestamp. There is no background dispatch or expiry
   worker; offer listing and acceptance check the timestamp.
3. The restaurant can move an order from `PLACED` to `ACCEPTED`, then from
   `ACCEPTED` to `READY`. Customers can cancel an order while it is `PLACED`
   or `ACCEPTED`; pending offers are marked cancelled. Each order transition
   writes a status-history row.
4. An eligible rider can accept an unexpired offer if available and if the
   order has no delivery yet. Acceptance creates the delivery, marks that
   rider unavailable, and cancels other pending offers for the same order.
   The unique `deliveries.order_id` constraint protects the one-delivery-per-
   order invariant at the database level.
5. The assigned rider can pick up a delivery once the order is `READY`. Pickup
   updates both delivery and order states. Completing the delivery marks both
   delivered and makes the rider available again.
6. The payment webhook updates payment status and optional transaction
   metadata. Payment status updates do not themselves advance the order state
   in the current service.

The implemented order transitions are:

```mermaid
stateDiagram-v2
    [*] --> PLACED
    PLACED --> ACCEPTED: restaurant
    ACCEPTED --> READY: restaurant
    PLACED --> CANCELLED: customer
    ACCEPTED --> CANCELLED: customer
    READY --> PICKED_UP: assigned rider pickup
    PICKED_UP --> DELIVERED: assigned rider completes
```

### Payment webhook verification

`POST /api/payments/webhook` requires the `X-Webhook-Signature` header. The
signature is the lowercase hexadecimal HMAC-SHA256 of the request payload
serialized as sorted, compact JSON, using `PAYMENT_WEBHOOK_SECRET`. A missing
secret produces a service-unavailable response; an invalid signature is
rejected before the payment service runs. `payment_events.event_id` provides
duplicate detection, and the unique payment transaction ID prevents reuse of a
transaction ID.

### Order tracking

`GET /api/orders/{order_id}/track` returns an authorized order's current status
and the latest recorded location for its assigned rider, if available.
`/api/orders/{order_id}/track` is also a WebSocket endpoint: it authenticates
using the same access cookie, checks order access through the order service,
then queries and sends a tracking snapshot every second. This is database
polling per connected socket, not push delivery through a broker.

Rider location updates are appended to `rider_locations`; the tracking query
selects the latest row for the assigned rider. The rider's `last_seen_at` is
updated when a location is received.

## HTTP API surface

Unless otherwise noted, successful HTTP responses use the standard response
envelope. All `/api` paths below are registered by the routers in
[`backend/routers/`](./backend/routers).

| Base path | Operations | Access |
| --- | --- | --- |
| `/` | `GET` welcome response | Public |
| `/server/health` | `GET` health response | Public |
| `/api/auth` | `POST /signup`, `POST /signin`, `POST /refresh`, `POST /logout`, `GET /me` | Signup/signin public; refresh uses refresh cookie; logout and `/me` require access cookie |
| `/api/customers` | `GET /me`, `PATCH /me`, `GET /me/orders`, `POST /me/addresses`, `GET /me/addresses` | Customer |
| `/api/restaurants` | `POST /`, `GET /`, `GET /{restaurant_id}`, `PATCH /me`, `PATCH /me/status`, `GET /me/orders`, `POST /me/menu`, `GET /me/menu`, `GET /me/menu/{item_id}`, `PATCH /me/menu/{item_id}`, `DELETE /me/menu/{item_id}`, `GET /{restaurant_id}/menu` | Restaurant profile/menu mutations and owner views require restaurant role; public catalog reads are unauthenticated |
| `/api/orders` | `POST /`, `GET /{order_id}`, `POST /{order_id}/status`, `POST /{order_id}/cancel`, `GET /{order_id}/track`, `GET /{order_id}/status-history`, `WS /{order_id}/track` | Create/cancel require customer; all other operations require authentication and enforce resource/role rules in services |
| `/api/riders` | `GET /me`, `PATCH /me`, `PATCH /me/availability`, `POST /{rider_id}/location`, `GET /{rider_id}/offers`, `POST /{rider_id}/offers/{offer_id}/accept`, `POST /{rider_id}/offers/{offer_id}/reject`, `GET /me/deliveries`, `GET /me/deliveries/active` | Rider |
| `/api/deliveries` | `GET /active`, `GET /{delivery_id}`, `POST /{delivery_id}/pickup`, `POST /{delivery_id}/complete` | Reads require authentication and are scoped by resource ownership; pickup/completion require rider |
| `/api` (payments) | `POST /payments/webhook`, `GET /orders/{order_id}/payment`, `GET /payments/{payment_id}` | Webhook requires valid signature; payment reads require authentication and order access |
| `/api/support` | `POST /ask` | Public; local keyword-based FAQ response, no external AI call |
| `/api/eval` | `POST /actors` | Admin |

The order status endpoint is authenticated at the router and restricts updates
to restaurant users in the service. It only permits the `PLACED → ACCEPTED`
and `ACCEPTED → READY` transitions. Rider, customer, and restaurant access to
individual orders is checked against the associated records; admins are
permitted by the shared order-authorization service.

## Configuration, deployment, and testing

- A local `.env` file is loaded by the database configuration; process
  environment variables can also provide settings. Do not commit secrets. The
  required database setting is `DATABASE_URL` (or the supported
  `DB_CONNECTION_STRING` alias).
- The payment integration requires `PAYMENT_WEBHOOK_SECRET` to be configured
  before webhook requests can be processed.
- [`backend/Dockerfile`](./backend/Dockerfile) builds a Python 3.15 slim image,
  installs `backend/requirements.txt`, and starts Uvicorn on port 8000.
  [`backend/docker-compose.yaml`](./backend/docker-compose.yaml) defines the
  backend and PostgreSQL services with a persistent database volume.
- [`.github/workflows/deploy.yaml`](./.github/workflows/deploy.yaml) deploys on
  pushes to `main` by connecting to the configured EC2 host over SSH, pulling
  the branch, and rebuilding/restarting the Compose services.
- Tests use `TESTING=1` and an in-memory SQLite database. Run the integration
  suite from `backend/` with `.venv/bin/python -m pytest`.

## Current implementation boundaries

- CORS currently allows all origins, methods, and headers while enabling
  credentials. Production deployments should configure an explicit trusted
  origin policy appropriate to the frontend.
- `idempotency_keys` and `outbox_events` are modeled but are not wired into
  order creation or event publication.
- Rider offers are generated from the set of riders marked available; the
  current code does not implement proximity ranking, capacity-based dispatch,
  or a scheduled offer-expiration process.
- Tracking is periodic database polling, and support answers are local
  keyword-based responses. Neither path depends on a separate service.