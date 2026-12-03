from fastapi import Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.modules.about.service import AboutService
from app.modules.media.dependencies import get_media_service
from app.modules.media.service import MediaService

def get_about_service(
        db: Session = Depends(get_db),
        media_service: MediaService = Depends(get_media_service),
)->AboutService:
    """获取 AboutService 实例"""

    return AboutService(
        db,
        media_service=media_service,
    )