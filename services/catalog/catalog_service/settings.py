from platform_common.config import ServiceSettings


class Settings(ServiceSettings):
    service_name: str = "catalog"
    booking_url: str = "http://booking:8000"
    default_max_listings: int = 3
