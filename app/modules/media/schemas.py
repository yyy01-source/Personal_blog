from datetime import datetime

from pydantic import BaseModel, ConfigDict


class MediaAssetResponse(BaseModel):
    """媒体资源响应"""

    id: int
    original_filename: str | None
    content_type: str
    size_bytes: int
    url: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)