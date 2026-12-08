"""Message templates. Plain str.format so translators can edit them without touching code."""


def money(minor: int, currency: str) -> str:
    return f"{currency} {minor / 100:,.2f}"


TEMPLATES = {
    "welcome": ("Welcome to XactNest, {full_name}",
                "Hi {full_name},\n\nYour account is ready. Find a place to stay at {marketplace_url}.\n\nThe XactNest team"),
    "tenant_welcome": ("Your workspace {name} is ready",
                       "Your business workspace \"{name}\" is set up on the {plan_code} plan.\n"
                       "Add your first listing at {workspace_url}.\n"),
    "booking_confirmed": ("You're booked: {listing_title} ({code})",
                          "Hi {guest_name},\n\nYour stay at {listing_title} is confirmed.\n"
                          "Check-in: {check_in}\nCheck-out: {check_out}\nGuests: {guests}\nTotal paid: {total_fmt}\n\n"
                          "Booking reference: {code}\nManage your trip: {marketplace_url}/trips\n"),
    "booking_cancelled": ("Booking {code} cancelled",
                          "Your booking {code} at {listing_title} ({check_in} to {check_out}) was cancelled.\n"
                          "Refund: {refund_fmt}. Refunds usually reach your card in 5-10 business days.\n"),
    "payment_refunded": ("Refund issued for {booking_code}",
                         "We refunded {refund_fmt} for booking {booking_code}.\n"),
}


def render(template_name: str, /, **ctx) -> tuple[str, str]:
    subject, body = TEMPLATES[template_name]
    return subject.format(**ctx), body.format(**ctx)
