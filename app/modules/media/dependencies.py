
"""
媒体模块依赖
创建 MediaService 实例
"""

from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import get_db
from app.modules.media.local_storage import LocalStorage
from app.modules.media.service import MediaService


def get_media_service(
    db: Session = Depends(get_db),
) -> MediaService:
    """获取媒体服务实例"""

    storage = LocalStorage(
        base_dir=settings.MEDIA_STORAGE_DIR,
        base_url=settings.MEDIA_BASE_URL,
    )

    return MediaService(
        db=db,
        storage=storage,
    )
