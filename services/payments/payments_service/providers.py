"""Payment provider adapters. Booking logic never talks to a provider directly.

Add a real gateway (Stripe, SSLCommerz, bKash, ...) by implementing PaymentProvider and
registering it in PROVIDERS. Nothing else changes.
"""
import uuid
from dataclasses import dataclass


@dataclass
class ChargeResult:
    success: bool
    provider_ref: str | None
    failure_reason: str | None = None


class PaymentProvider:
    name = "base"

    async def charge(self, *, amount: int, currency: str, card: dict, idempotency_key: str) -> ChargeResult:
        raise NotImplementedError

    async def refund(self, *, provider_ref: str, amount: int, idempotency_key: str) -> str:
        raise NotImplementedError


class MockProvider(PaymentProvider):
    """Test cards: 4242 4242 4242 4242 succeeds, 4000 0000 0000 0002 is declined,
    4000 0000 0000 9995 fails for insufficient funds. Any other valid-looking number succeeds."""

    name = "mock"
    DECLINES = {"4000000000000002": "Card declined", "4000000000009995": "Insufficient funds"}

    def __init__(self):
        self._charges: dict[str, ChargeResult] = {}

    async def charge(self, *, amount, currency, card, idempotency_key):
        if idempotency_key in self._charges:
            return self._charges[idempotency_key]
        number = card["number"].replace(" ", "")
        if number in self.DECLINES:
            result = ChargeResult(False, None, self.DECLINES[number])
        else:
            result = ChargeResult(True, "mock_ch_" + uuid.uuid4().hex[:16])
        self._charges[idempotency_key] = result
        return result

    async def refund(self, *, provider_ref, amount, idempotency_key):
        return "mock_re_" + uuid.uuid4().hex[:16]


PROVIDERS = {"mock": MockProvider}


def make_provider(name: str) -> PaymentProvider:
    try:
        return PROVIDERS[name]()
    except KeyError as exc:
        raise RuntimeError(f"Unknown payment provider {name!r}") from exc
