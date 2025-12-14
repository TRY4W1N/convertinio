from pydantic import BaseModel, Field


class UsecaseConfig(BaseModel):
    upload_dir_name: str = Field(alias="UPLOAD_DIR_NAME", default="work")
    upload_file_ttl: int = Field(alias="UPLOAD_FILE_TTL", default=172800)  # 2 days
