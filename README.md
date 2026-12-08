# XactNest — Accommodation Marketplace & White-Label Booking SaaS

**XactNest** is a full-stack, multi-tenant accommodation marketplace and white-label booking SaaS platform. Guests can discover and reserve curated stays, while hotels, villas, resorts, and agencies manage listings, pricing rules, calendars, reservations, teams, and their own branded booking sites from a single workspace.

> Powered by [XactPulse](https://www.xactpulse.com/review/index.html). Architecture reference: [`docs/architecture.md`](docs/architecture.md).

---

## Highlights & Features

- **Guest Marketplace (`apps/marketplace` · Next.js 16 + React 19 + Tailwind CSS 4)**
  - Deep Lagoon editorial hero with expandable `Where` / `When` / `Who` search bar, smart viewport-fit popovers, and sticky-header search handoff
  - Duotone stay-category icons (`All stays`, `Villas`, `Resorts`, `Homes`, `Apartments`, `Cabins`, `Cottages`, `Heritage`, `Hotels`, `Unique`) and horizontally scrollable stay rows
  - Interactive listing cards with sliding photo carousels, progressive dots, spring save/wishlist actions, and shimmer loading skeletons
  - Listing detail pages with photo mosaic lightbox, dynamic night quotes, transparent fee breakdown, availability calendar, reviews, map, and host profiles
- **White-Label Branded Booking Sites (`/s/[slug]`)**
  - Every host company/tenant gets its own branded storefront (`http://localhost:3000/s/sunrise-resorts`) with custom primary/accent colors, logo, tagline, and isolated inventory
- **Host Workspace & Admin Console (`apps/workspace` · Vue 3 + Quasar 2 + Pinia)**
  - Multi-tenant workspace for creating/publishing listings, managing availability blocks & seasonal pricing, handling reservations & guest messages, and tracking payouts
  - Platform admin console for managing tenants, plans, and platform oversight
- **Event-Driven Microservices (`services/*` · FastAPI + PostgreSQL 16 + RabbitMQ)**
  - **Double-booking prevention:** Night-level primary keys `(listing_id, night)` in `inventory_nights` enforce atomic 15-minute reservation holds (conflicting requests return HTTP `409`)
  - **Reliable outbox + inbox:** Every domain event is stored in an outbox table within the same DB transaction, relayed to RabbitMQ (`platform.events`), and processed idempotently by downstream services
  - **Automated ledger & policy refunds:** Flexible, moderate, and strict cancellation policies compute refunds automatically and reverse payment ledger entries

---

## Architecture & Stack

| Component | Tech | Directory | Local URL |
|---|---|---|---|
| Guest Marketplace & Branded Sites | Next.js 16, React 19, Tailwind 4 | `apps/marketplace` | http://localhost:3000 |
| Host Workspace & Admin Console | Vue 3, Quasar 2, Pinia | `apps/workspace` | http://localhost:9000 |
| API Gateway | nginx (rate limits, request IDs) | `infra/gateway` | http://localhost:8080/api/... |
| `identity` Service | FastAPI (accounts, tenants, JWT, RBAC, audit) | `services/identity` | http://localhost:8080/api/identity/docs |
| `catalog` Service | FastAPI (listings, search, wishlist, reviews) | `services/catalog` | http://localhost:8080/api/catalog/docs |
| `booking` Service | FastAPI (quotes, holds, inventory, cancellations) | `services/booking` | http://localhost:8080/api/booking/docs |
| `payments` Service | FastAPI (provider adapter, ledger, refunds, payouts) | `services/payments` | http://localhost:8080/api/payments/docs |
| `comms` Service | FastAPI (notifications, email queue, messaging) | `services/comms` | http://localhost:8080/api/comms/docs |
| PostgreSQL 16 (+PostGIS) | One isolated database per service | `infra/postgres` | `localhost:5432` |
| RabbitMQ | Outbox/inbox event bus | — | http://localhost:15672 (`guest` / `guest`) |
| Mailpit | Local SMTP email catcher | — | http://localhost:8025 |

Shared authentication, database helpers, outbox/inbox workers, and FastAPI app factory utilities live in `libs/platform_common`.

---

## Quick Start (Docker Compose)

**Prerequisites:** Docker Desktop or Docker Engine with Compose v2.

```bash
# 1. Copy environment variables (PowerShell: copy .env.example .env)
cp .env.example .env

# 2. Build and start the entire stack
docker compose up -d --build

# 3. Seed demo data (5 host companies, 18 stays, guests, bookings, reviews, messages, payouts)
docker compose --profile tools run --rm seed

# 4. (Optional) Run the live end-to-end smoke test
docker compose --profile tools run --rm smoke
```

### Local URLs & Demo Accounts

- **Marketplace:** http://localhost:3000 — Guest: `guest@xactnest.app` / `guest12345`
- **Branded Tenant Site:** http://localhost:3000/s/sunrise-resorts
- **Host Workspace:** http://localhost:9000 — Host: `demo-host@xactnest.app` / `demo12345`
- **Admin Console:** http://localhost:9000/admin — Admin: `admin@xactnest.app` / `admin12345`
- **API Docs (Swagger):** http://localhost:8080/api/booking/docs (also `identity`, `catalog`, `payments`, `comms`)
- **Mailpit UI:** http://localhost:8025

> **Mock Payment Cards (Sandbox):** `4242 4242 4242 4242` succeeds · `4000 0000 0000 0002` is declined.

To stop the stack:
```bash
docker compose down        # add -v to also reset database volumes
```

---

## How a Booking Flows

1. **Publish:** Host creates and publishes a listing in `catalog`, emitting `listing.published`.
2. **Project:** `booking` syncs pricing, capacity, and policy projections, combined with host seasonal rates and blocks.
3. **Quote & Hold:** Guest requests a quote and reserves; `booking` inserts one row per night into `inventory_nights` keyed by `(listing_id, night)` so two guests can never book the same night (`409 Conflict`). Holds expire after 15 minutes.
4. **Charge & Ledger:** `payments` reads the authoritative booking total server-to-server, processes the card via the provider adapter, splits tax/service fee/commission/host payout in an append-only ledger, and emits `payment.succeeded`.
5. **Confirm & Notify:** `booking` confirms the reservation upon receiving `payment.succeeded` (auto-refunding if the hold already expired), and `comms` sends confirmation emails, notifications, and opens a guest-host conversation.
6. **Cancel & Refund:** On cancellation, `booking` computes the policy refund (`flexible`, `moderate`, `strict`, or full refund on host cancel), releases the nights, and triggers `payments` to refund and reverse the ledger.

---

## Local Development & Tests

### Backend Tests & Linting

```bash
python -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements/dev.txt -e libs/platform_common

# Run all service & cross-service tests on SQLite
scripts/test.sh

# Lint Python code
ruff check . --exclude apps
```

To run the full PostgreSQL suite (including the concurrent double-booking test), create `identity_test`, `catalog_test`, `booking_test`, `payments_test`, and `comms_test`, then set `TEST_POSTGRES_URL`:

```bash
TEST_POSTGRES_URL=postgresql+asyncpg://platform:platform@localhost:5432 scripts/test.sh
```

### Frontend Dev Servers (with Docker backend running on `:8080`)

```bash
cd apps/marketplace && npm install && npm run dev   # http://localhost:3000
cd apps/workspace   && npm install && npm run dev   # http://localhost:9000
```

CI checks (backend SQLite + PostgreSQL tests, Ruff lint, Next.js & Vite production builds, and Docker Compose smoke test) are defined in [`.github/workflows/ci.yml`](.github/workflows/ci.yml).

---

## Project Structure

```text
├── apps/
│   ├── marketplace/          # Next.js 16 guest marketplace & /s/[slug] branded sites
│   └── workspace/            # Vue 3 + Quasar 2 host workspace & admin console
├── services/
│   ├── identity/             # Auth, JWT, multi-tenant workspaces & plans
│   ├── catalog/              # Listings, search, reviews & wishlists
│   ├── booking/              # Availability, quotes, holds & reservations
│   ├── payments/             # Payment intents, ledger, refunds & payouts
│   └── comms/                # Notifications, SMTP email outbox & messaging
├── libs/platform_common/     # Shared FastAPI, auth, DB & outbox/inbox primitives
├── infra/
│   ├── gateway/              # nginx reverse proxy & internal route isolation
│   └── postgres/             # Multi-database initialization scripts
├── scripts/                  # seed.py, smoke.py, demo_data.py, test.sh
├── tests/                    # Cross-service end-to-end journey tests
└── docs/architecture.md      # Architectural decisions & roadmap
```
