from platform_common.config import ServiceSettings


class Settings(ServiceSettings):
    service_name: str = "payments"
    booking_url: str = "http://booking:8000"
    payment_provider: str = "mock"
    default_commission_pct: float = 12.0
    webhook_secret: str = "mock-webhook-secret"
