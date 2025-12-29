from pydantic import BaseModel, Field


class UsecaseConfig(BaseModel):
    UPLOAD_DIR_NAME: str = Field(alias="UPLOAD_DIR_NAME", default="work")
    UPLOAD_FILE_TTL: int = Field(alias="UPLOAD_FILE_TTL", default=172800)  # 2 days
    WEB_SESSION_TTL_SECONDS: int = Field(alias="WEB_SESSION_TTL_SECONDS", default=172800)
