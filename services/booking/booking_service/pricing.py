"""Pure pricing and policy rules. No I/O, so it is easy to test and reuse."""
from dataclasses import dataclass, field
from datetime import date, timedelta


@dataclass
class Quote:
    nights: int
    nightly: list[dict]
    subtotal: int
    discount: int
    cleaning_fee: int
    service_fee: int
    taxes: int
    total: int
    currency: str
    notes: list[str] = field(default_factory=list)


def nights_between(check_in: date, check_out: date) -> list[date]:
    return [check_in + timedelta(days=i) for i in range((check_out - check_in).days)]


def nightly_price(listing, night: date, seasonal) -> int:
    for s in seasonal:
        if s.start_date <= night < s.end_date:
            return s.nightly_price
    if listing.weekend_price and night.weekday() in (4, 5):  # Friday and Saturday nights
        return listing.weekend_price
    return listing.base_price


def build_quote(listing, check_in: date, check_out: date, seasonal, service_fee_pct: float, tax_pct: float) -> Quote:
    nights = nights_between(check_in, check_out)
    nightly = [{"date": n.isoformat(), "price": nightly_price(listing, n, seasonal)} for n in nights]
    subtotal = sum(n["price"] for n in nightly)
    notes, pct = [], 0
    if len(nights) >= 28 and listing.monthly_discount_pct:
        pct = listing.monthly_discount_pct
        notes.append(f"Monthly stay discount {pct}%")
    elif len(nights) >= 7 and listing.weekly_discount_pct:
        pct = listing.weekly_discount_pct
        notes.append(f"Weekly stay discount {pct}%")
    discount = round(subtotal * pct / 100)
    cleaning = listing.cleaning_fee or 0
    service_fee = round((subtotal - discount + cleaning) * service_fee_pct / 100)
    taxes = round((subtotal - discount + cleaning) * tax_pct / 100)
    total = subtotal - discount + cleaning + service_fee + taxes
    return Quote(len(nights), nightly, subtotal, discount, cleaning, service_fee, taxes, total, listing.currency, notes)


# Days before check-in -> share of the stay refunded, most generous tier first.
POLICIES: dict[str, list[tuple[int, float]]] = {
    "flexible": [(1, 1.0), (0, 0.5)],
    "moderate": [(5, 1.0), (0, 0.5)],
    "strict": [(14, 1.0), (7, 0.5), (0, 0.0)],
}


def refund_for_cancellation(booking, today: date, by: str) -> tuple[int, str]:
    """Returns (refund amount in minor units, explanation)."""
    if booking.status == "held":
        return 0, "No payment was taken"
    if by == "host":
        return booking.total, "Full refund because the host cancelled"
    days = (booking.check_in - today).days
    share = 0.0
    for min_days, s in POLICIES.get(booking.cancellation_policy, POLICIES["moderate"]):
        if days >= min_days:
            share = s
            break
    if share == 1.0:
        return booking.total, f"Full refund ({booking.cancellation_policy} policy, {days} days before check-in)"
    refundable = booking.total - booking.service_fee
    return round(refundable * share), f"{int(share * 100)}% of the stay refunded, service fee kept ({booking.cancellation_policy} policy)"
