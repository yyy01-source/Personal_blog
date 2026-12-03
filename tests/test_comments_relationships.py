
import pytest
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError

from app.modules.articles.models import Article
from app.modules.comments.models import Comment
from app.modules.users.models import User


def test_delete_article_cascades_comments(
    db,
    normal_user,
    admin_user,
    create_article,
):
    """删除文章时，数据库应自动删除该文章的评论"""

    # 使用管理员作为文章作者，普通用户作为评论作者
    article = create_article(author=admin_user)

    comment = Comment(
        content="这是一条测试评论",
        article_id=article.id,
        user_id=normal_user.id,
    )
    db.add(comment)
    db.commit()

    article_id = article.id

    # 直接执行 SQL 删除文章，验证数据库外键 CASCADE
    db.execute(
        delete(Article).where(Article.id == article_id)
    )
    db.commit()

    comment_count = db.scalar(
        select(func.count())
        .select_from(Comment)
        .where(Comment.article_id == article_id)
    )

    assert comment_count == 0


def test_delete_user_restricted_when_comments_exist(
    db,
    normal_user,
    admin_user,
    create_article,
):
    """用户存在评论时，数据库应阻止删除该用户"""

    # 管理员创建文章，普通用户发表评论
    article = create_article(author=admin_user)

    comment = Comment(
        content="这是一条测试评论",
        article_id=article.id,
        user_id=normal_user.id,
    )
    db.add(comment)
    db.commit()

    user_id = normal_user.id

    # 直接执行 SQL 删除用户，验证数据库外键 RESTRICT
    with pytest.raises(IntegrityError):
        db.execute(
            delete(User).where(User.id == user_id)
        )
        db.commit()

    db.rollback()

    # 删除失败后，用户和评论都应该保留
    assert db.get(User, user_id) is not None

    comment_count = db.scalar(
        select(func.count())
        .select_from(Comment)
        .where(Comment.user_id == user_id)
    )

    assert comment_count == 1
