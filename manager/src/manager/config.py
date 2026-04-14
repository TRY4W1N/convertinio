from pydantic import Field
from pydantic_settings import BaseSettings


class ApplicationConfig(BaseSettings):
    SERVICE_NAME: str = Field(alias="SERVICE_NAME", default="manager")
    SERVICE_VERSION: str = Field(alias="SERVICE_VERSION", default="0.0.0")
    SERVICE_API_PREFIX: str = Field(alias="SERVICE_API_PREFIX", default="/api")
    SERVICE_HOST: str = Field(alias="SERVICE_HOST", default="0.0.0.0")
    SERVICE_PORT: int = Field(alias="SERVICE_PORT", default=8000)
    API_TOKEN: str = Field(alias="API_TOKEN")
    WEB_SESSION_COOKIE: str = Field(
        alias="WEB_SESSION_COOKIE", default="convertinio_session_token"
    )
    TASK_SEND_PROCESSING_INTERVAL_SECONDS: int = Field(
        alias="SCHEDULER_TASK_SEND_PROCESSING_INTERVAL_SECONDS", default=60
    )
    FILE_ANALYSIS_SEND_PROCESSING_INTERVAL_SECONDS: int = Field(
        alias="SCHEDULER_FILE_ANALYSIS_SEND_PROCESSING_INTERVAL_SECONDS", default=60
    )
    TASK_SEND_RESULT_INTERVAL_SECONDS: int = Field(
        alias="SCHEDULER_TASK_SEND_RESULT_INTERVAL_SECONDS", default=60
    )
