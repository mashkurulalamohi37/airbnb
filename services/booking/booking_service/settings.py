from platform_common.config import ServiceSettings


class Settings(ServiceSettings):
    service_name: str = "booking"
    hold_minutes: int = 15
    guest_service_fee_pct: float = 10.0
    tax_pct: float = 5.0
    max_advance_days: int = 540
    expiry_sweep_seconds: float = 30.0
