
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.modules.comments.models import Comment


class CommentRepository:
    """评论数据访问层"""

    def __init__(self, session: Session):
        self.db = session

    def create(self, comment: Comment) -> Comment:
        """创建评论"""
        self.db.add(comment)
        self.db.flush()
        return comment

    def get_by_id(self, comment_id: int) -> Comment | None:
        """根据 ID 查询评论"""
        statement = select(Comment).where(
            Comment.id == comment_id
        )

        return self.db.execute(statement).scalar()

    def get_by_article_id(self, article_id: int) -> list[Comment]:
        """查询文章的全部评论，按创建时间升序"""
        statement = (
            select(Comment)
            .where(Comment.article_id == article_id)
            .options(selectinload(Comment.user))
            .order_by(Comment.created_at.asc())
        )

        return list(self.db.execute(statement).scalars().all())

    def get_all(self) -> list[Comment]:
        """查询所有评论，按创建时间倒序"""
        statement = (
            select(Comment)
            .options(
                selectinload(Comment.user),
                selectinload(Comment.article),
            )
            .order_by(Comment.created_at.desc())
        )

        return list(self.db.execute(statement).scalars().all())

    def count_all(self) -> int:
        """统计全部评论数量"""
        statement = select(func.count()).select_from(Comment)
        return self.db.execute(statement).scalar() or 0


    def delete(self, comment: Comment) -> None:
        """删除评论"""
        self.db.delete(comment)
        self.db.flush()
