#!/usr/bin/env bash
# Run every backend test suite. Set TEST_POSTGRES_URL to run against PostgreSQL instead of SQLite:
#   TEST_POSTGRES_URL=postgresql+asyncpg://platform:platform@localhost:5432 scripts/test.sh
# (needs databases identity_test, catalog_test, booking_test, payments_test, comms_test)
set -euo pipefail
cd "$(dirname "$0")/.."
status=0
for svc in identity catalog booking payments comms; do
  echo "== $svc"
  (cd "services/$svc" && python -m pytest -q -c ../../pytest.ini --rootdir . tests) || status=1
done
echo "== cross-service journey"
PYTHONPATH=services/identity:services/catalog:services/booking:services/payments:services/comms python -m pytest -q tests || status=1
exit $status
