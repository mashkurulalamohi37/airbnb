# Architecture and decisions

## Service map

| Service | Owns (its own database) | Publishes | Consumes |
|---|---|---|---|
| identity | users, tenants, memberships, plans, audit log | `user.registered`, `tenant.created`, `tenant.updated` | |
| catalog | listings, tenant profiles (projection), wishlist | `listing.published/updated/paused/archived` | `tenant.*`, `review.aggregate_updated` |
| booking | bookable listings (projection + pricing rules), seasonal rates, blocks, inventory nights, bookings, booking audit | `booking.held/confirmed/cancelled/expired/checked_in/completed/no_show/confirmation_failed` | `listing.*`, `payment.succeeded` |
| payments | payment intents, append-only ledger, payouts, tenant commission | `payment.succeeded/failed/refunded`, `payout.requested/paid` | `booking.cancelled`, `booking.confirmation_failed` |
| comms | notifications, email outbox, conversations, messages | | `user.registered`, `tenant.created`, `booking.confirmed/cancelled`, `payment.failed/refunded`, `payout.paid` |

Synchronous calls are rare and internal only: catalog asks booking which listings are free for a date range,
payments asks booking for the amount to charge. `/internal/*` routes need a shared token and the gateway
returns 404 for them.

## Decisions taken (and the defaults picked where the spec left a choice)

| Topic | Decision | Why / next step |
|---|---|---|
| Service granularity | 5 coarse services for the MVP. Pricing, inventory and booking stay together. | Splitting them would turn every reservation into a distributed transaction. |
| Event bus | RabbitMQ topic exchange `platform.events`, one durable queue per consumer, failed messages dead-lettered to `dead_letters`. | Spec names RabbitMQ. Outbox + inbox give at-least-once delivery with idempotent handling. |
| Ordering | Each consumer queue is processed one message at a time. | Keeps `tenant.created` before `tenant.updated`. Raise prefetch per queue when throughput needs it. |
| Double booking | Unique `(listing_id, night)` rows; holds expire after 15 minutes (sweeper every 30 s, plus on-demand cleanup before each hold). | Works the same on SQLite and PostgreSQL; covered by a concurrent test on PostgreSQL. |
| Auth | Identity signs HS256 JWTs; every service verifies locally. A token can be scoped to one tenant and carries the role. | Move to RS256 with a JWKS endpoint so services hold only the public key. |
| Tenant isolation | `tenant_id` on every tenant-owned row and enforced in every host query; tests check cross-tenant access returns 404. | Add PostgreSQL Row-Level Security as defence in depth. |
| Gateway | nginx with per-IP rate limits, request ids, internal route blocking. | Swap for a managed gateway or Traefik when deploying. |
| Payments | Provider adapter with a mock provider; ledger amounts in minor units; idempotent ledger references. | Add a real gateway adapter (e.g. Stripe, SSLCommerz, bKash) in `providers.py`. |
| Email | Queued in the comms database, sent by a background task with retries; Mailpit locally. | Point `SMTP_HOST` at a real provider. |
| Schema | Tables are created at start-up (`create_tables_on_startup`). | Add Alembic migrations per service before the first production deploy. |
| Search | SQL filters (text, city, guests, price, type, amenities, map bounding box, availability). | PostGIS radius search, then OpenSearch when relevance and facets need it. |
| Frontends | Next.js for the guest marketplace and branded sites; Quasar (on Vite) for the host workspace and admin. | Quasar's Capacitor mode can wrap the workspace as the host mobile app. |

Not added yet, on purpose: Redis (no caching need yet; holds live in PostgreSQL), object storage for
photos (hosts paste image URLs for now), Celery (background loops inside each service are enough at this size).

## Roadmap

- **Phase 1 hardening:** Alembic migrations, RS256 + JWKS, PostgreSQL RLS, refresh tokens and email verification, OpenTelemetry traces and Prometheus metrics, Sentry.
- **Phase 2 features:** trust & reviews service (verified-stay reviews, host replies, moderation, KYC), photo uploads to S3/R2 with signed URLs, booking date changes, request-to-book, iCal import/export.
- **Phase 3 SaaS depth:** subscription billing service (charging plans, invoices, dunning), reporting service (occupancy, ADR, CSV export), custom-domain routing with automatic TLS, staff tasks (housekeeping).
- **Phase 4 scale:** OpenSearch, Redis caching and rate limits, Kubernetes or a managed container platform, read replicas.
