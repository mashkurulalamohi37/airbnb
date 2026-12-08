from platform_common.config import ServiceSettings


class Settings(ServiceSettings):
    service_name: str = "identity"
    admin_email: str = "admin@xactnest.app"
    admin_password: str = "admin12345"
