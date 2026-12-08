from pydantic_settings import BaseSettings, SettingsConfigDict


class ServiceSettings(BaseSettings):
    """Settings every service shares. Services subclass this to add their own."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    service_name: str = "service"
    environment: str = "development"
    database_url: str = "sqlite+aiosqlite:///:memory:"
    # Event bus: "rabbitmq" in Docker, "memory" for tests and single-process dev.
    event_bus: str = "memory"
    rabbitmq_url: str = "amqp://guest:guest@rabbitmq:5672/"
    events_exchange: str = "platform.events"
    # Auth: identity signs, everyone verifies. HS256 for the MVP (see docs/decisions.md).
    jwt_secret: str = "change-me-in-production-please-32b"
    jwt_issuer: str = "platform-identity"
    jwt_ttl_minutes: int = 60 * 12
    # Shared secret for service-to-service calls on /internal routes.
    internal_token: str = "internal-dev-token"
    cors_origins: str = "http://localhost:3000,http://localhost:9000,http://localhost:8080"
    create_tables_on_startup: bool = True
    outbox_poll_seconds: float = 1.0
