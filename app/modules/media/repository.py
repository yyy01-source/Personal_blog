
from sqlalchemy import exists, or_, select
from sqlalchemy.orm import Session

from app.modules.media.models import MediaAsset
from app.modules.users.models import User
from app.modules.about.models import AboutPage
from app.modules.articles.models import Article


class MediaRepository:
    """媒体资源数据库操作"""

    def __init__(self, db: Session):
        self.db = db

    def create(self, media_asset: MediaAsset) -> MediaAsset:
        """创建媒体资源记录"""

        self.db.add(media_asset)
        self.db.flush()

        return media_asset

    def get_by_id(self, asset_id: int) -> MediaAsset | None:
        """根据 ID 获取媒体资源"""

        return self.db.get(MediaAsset, asset_id)

    def get_all(self) -> list[MediaAsset]:
        """查询全部媒体资源，按上传时间倒序排列"""

        statement = (
            select(MediaAsset)
            .order_by(MediaAsset.created_at.desc())
        )

        return list(self.db.scalars(statement).all())

    # 分别使用exists()检查,最后通过 or_() 合并三个检查结果。任何一个为真，整个结果就为真.
    def is_referenced(self, asset_id: int, storage_key: str) -> bool:
        """检查媒体资源是否被用户头像、About 页面或文章引用"""

        # 用户头像引用
        user_ref = exists(
            select(User.id).where(User.avatar_asset_id == asset_id)
        )

        # About 页面头像引用
        about_ref = exists(
            select(AboutPage.id).where(AboutPage.avatar_asset_id == asset_id)
        )

        # 文章正文或封面引用
        article_ref = exists(
            select(Article.id).where(
                or_(
                    Article.content.contains(storage_key),
                    Article.cover_image.contains(storage_key),
                )
            )
        )

        statement = select(
            or_(user_ref, about_ref, article_ref)
        )

        return bool(self.db.scalar(statement))

    def delete(self, media_asset: MediaAsset) -> None:
        """删除媒体资源记录"""

        self.db.delete(media_asset)
        self.db.flush()
