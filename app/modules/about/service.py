from datetime import UTC,datetime
from typing import Protocol

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.modules.about.models import AboutPage
from app.modules.about.repository import AboutRepository
from app.modules.about.schemas import AboutUpdate, AboutResponse

class MediaServiceProtocol(Protocol):
    """About 模块依赖的 MediaService 接口约定"""

    def get_image_url(self,asset_id:int)->str:
        """
        截取图片URL

        资源不存在时，抛出 NotFoundError；
        不是有效图片时，抛出 BusinessValidationError。
        """
        ...

class AboutService:
    """About 页面业务逻辑"""

    def __init__(
            self,
            db:Session,
            media_service:MediaServiceProtocol,
    ):
        self.db = db
        self.repository = AboutRepository(db)
        self.media_service = media_service

    def get_about_page(self)->AboutResponse:
        """获取 About 页面"""

        about = self.repository.get_about_page()
        if about is None:
            raise NotFoundError("About 页面尚未初始化")

        avatar_url = None
        if about.avatar_asset_id is not None:
            avatar_url = self.media_service.get_image_url(about.avatar_asset_id)

        return AboutResponse(
            content=about.content,
            avatar_url=avatar_url,
            updated_at=about.updated_at,
        )



    def update_about_page(self,about_data:AboutUpdate)->AboutResponse:
        """更新 About 页面"""

        about = self.repository.get_about_page()
        if about is None:
            raise NotFoundError("About 页面尚未初始化")

        try:
            # 更新 About 内容
            about.content = about_data.content

            # 只有请求中包含头像字段时才修改头像
            if "avatar_asset_id" in about_data.model_fields_set:
                about.avatar_asset_id = about_data.avatar_asset_id

            # 如果要设置新头像，获取头像URL，调用media_service(内部会校验)
            avatar_url = None
            if about.avatar_asset_id is not None:
                avatar_url = self.media_service.get_image_url(about.avatar_asset_id)

            # 更新时间
            about.updated_at = datetime.now(UTC)

            # 保存数据库修改
            self.repository.save(about)

            # 组装响应数据
            about_response = AboutResponse(
                content=about.content,
                avatar_url=avatar_url,
                updated_at=about.updated_at,
            )

            # 提交事务
            self.db.commit()

            return about_response

        except Exception:
            self.db.rollback()
            raise