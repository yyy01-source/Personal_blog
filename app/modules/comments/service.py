from typing import Protocol
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, BusinessValidationError, PermissionDeniedError
from app.modules.comments.models import Comment
from app.modules.comments.repository import CommentRepository
from app.modules.comments.schemas import CommentAuthorResponse,CommentResponse
from app.modules.articles.service import ArticleService
from app.modules.articles.models import ArticleStatus
from app.modules.users.models import User,UserRole
from app.modules.notifications.service import NotificationService


class MediaServiceProtocol(Protocol):
    """评论模块需要的媒体服务接口"""

    def get_image_url(self, asset_id: int) -> str:
        ...

class CommentService:
    """评论业务服务层"""

    def __init__(
            self,
            session:Session,
            media_service:MediaServiceProtocol | None = None,
    ):
        self.db = session
        self.repository = CommentRepository(session)
        self.article_service = ArticleService(session)
        self.media_service = media_service
        self.notification_service = NotificationService(session)

    def _build_comment_response(self, comment: Comment) -> CommentResponse:
        """将评论 ORM 对象转换为评论响应模型"""

        avatar_url = None

        if comment.user.avatar_asset_id is not None:
            if self.media_service is None:
                raise RuntimeError("尚未注入 MediaService")

            avatar_url = self.media_service.get_image_url(
                comment.user.avatar_asset_id
            )

        return CommentResponse(
            id=comment.id,
            content=comment.content,
            created_at=comment.created_at,
            article_id=comment.article_id,
            user=CommentAuthorResponse(
                id=comment.user.id,
                nickname=comment.user.nickname,
                avatar_url=avatar_url,
            ),
        )

    def create_comment(
            self,
            article_id:int,
            content:str,
            current_user:User,
    )->CommentResponse:
        """创建评论"""

        # 1.查询文章
        article = self.article_service.get_article_by_id(article_id)
        # 2.【已发布】才可评论
        if article.status != ArticleStatus.PUBLISHED:
            raise BusinessValidationError("文章未发布，不能发表评论")
        # 3.组装ORM评论对象
        comment = Comment(
            content=content,
            article_id=article_id,
            user_id=current_user.id,    # 从依赖里拿到的登录用户id，不是前端传参
            user=current_user,
        )
        try:
            # 创建评论
            self.repository.create(comment)
            # 为管理员创建通知
            self.notification_service.create_comment_notification(
                comment=comment,
                actor_user_id=comment.user_id,
            )

            self.db.commit()
            self.db.refresh(comment)

            return self._build_comment_response(comment)

        except Exception:
            self.db.rollback()
            raise

    def list_comments(
            self,
            article_id:int,
            current_user:User | None = None,
    )->list[CommentResponse]:
        """获取文章评论列表"""

        # 1.检查文章是否存在
        self.article_service.get_article(article_id)
        # 2.调用repository查询该文章下所有评论，返回ORM列表
        comments = self.repository.get_by_article_id(article_id)

        return [
            self._build_comment_response(comment)
            for comment in comments
        ]

    def list_all_comments(self) -> list[Comment]:
        """获取全部评论，供后台管理使用"""
        return self.repository.get_all()

    def count_all(self) -> int:
        """统计全部评论数量"""
        return self.repository.count_all()

    def delete_comment(
            self,
            comment_id:int,
            current_user:User,
    )->None:
        """删除评论"""

        # 1.根据评论id查评论
        comment = self.repository.get_by_id(comment_id)
        if not comment:
            raise NotFoundError("评论不存在")
        # 2.权限判断
        is_admin = current_user.role == UserRole.ADMIN
        is_author = comment.user_id == current_user.id # 评论的作者

        if not is_admin and not is_author:
            raise PermissionDeniedError("没有权限删除该评论")

        try:
            self.repository.delete(comment)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise