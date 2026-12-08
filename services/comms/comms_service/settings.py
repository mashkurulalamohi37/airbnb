from platform_common.config import ServiceSettings


class Settings(ServiceSettings):
    service_name: str = "comms"
    email_backend: str = "console"  # console | smtp
    smtp_host: str = "mailpit"
    smtp_port: int = 1025
    email_from: str = "XactNest <no-reply@xactnest.app>"
    email_flush_seconds: float = 5.0
    marketplace_url: str = "http://localhost:3000"
    workspace_url: str = "http://localhost:9000"
