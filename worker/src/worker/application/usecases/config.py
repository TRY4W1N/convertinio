from pydantic import BaseModel, Field


class UsecaseConfig(BaseModel):
    UPLOAD_RESULT_DIR_NAME: str = Field(alias="UPLOAD_RESULT_DIR_NAME", default="result")
    UPLOAD_RESULT_FILE_TTL: int = Field(alias="UPLOAD_RESULT_FILE_TTL", default=172800)
