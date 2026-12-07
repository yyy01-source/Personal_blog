
import pytest

from app.core.exceptions import (
    NotFoundError,
    BusinessValidationError,
    PermissionDeniedError,
)
from app.modules.comments.schemas import CommentResponse
from app.modules.comments.service import CommentService
from app.modules.articles.models import ArticleStatus


# ==================== 创建评论 ====================

def test_create_comment(db, create_article, normal_user, admin_user):
    """普通用户成功发表评论"""
    article = create_article()
    service = CommentService(db)

    comment = service.create_comment(
        article_id=article.id,
        content="这是一条测试评论",
        current_user=normal_user,
    )

    assert isinstance(comment, CommentResponse)
    assert comment.id is not None
    assert comment.content == "这是一条测试评论"
    assert comment.article_id == article.id
    assert comment.user.id == normal_user.id
    assert comment.user.nickname == normal_user.nickname


def test_create_comment_article_not_found(db, normal_user):
    """文章不存在时不能发表评论"""
    service = CommentService(db)

    with pytest.raises(NotFoundError):
        service.create_comment(
            article_id=999,
            content="测试评论",
            current_user=normal_user,
        )


def test_create_comment_article_not_published(
    db, create_article, normal_user
):
    """不能对草稿文章发表评论"""
    article = create_article(
        title="草稿文章",
        status=ArticleStatus.DRAFT,
    )
    service = CommentService(db)

    with pytest.raises(BusinessValidationError):
        service.create_comment(
            article_id=article.id,
            content="测试评论",
            current_user=normal_user,
        )


# ==================== 查询评论 ====================

def test_list_comments(db, create_article, normal_user, admin_user):
    """成功获取文章评论列表"""
    article = create_article()
    service = CommentService(db)

    service.create_comment(
        article_id=article.id,
        content="第一条评论",
        current_user=normal_user,
    )
    service.create_comment(
        article_id=article.id,
        content="第二条评论",
        current_user=normal_user,
    )

    comments = service.list_comments(article.id)

    assert len(comments) == 2
    assert comments[0].content == "第一条评论"
    assert comments[1].content == "第二条评论"


def test_list_comments_empty(db, create_article):
    """文章没有评论时返回空列表"""
    article = create_article()
    service = CommentService(db)

    comments = service.list_comments(article.id)

    assert comments == []


def test_list_comments_article_not_found(db):
    """查询不存在文章的评论时抛出异常"""
    service = CommentService(db)

    with pytest.raises(NotFoundError):
        service.list_comments(999)


def test_list_comments_draft_article(db, create_article):
    """草稿文章的评论列表不能被公开查询"""
    article = create_article(
        title="草稿文章",
        status=ArticleStatus.DRAFT,
    )
    service = CommentService(db)

    with pytest.raises(NotFoundError, match="文章不存在"):
        service.list_comments(article.id)


# ==================== 删除评论 ====================

def test_delete_comment_by_author(
    db, create_article, normal_user, admin_user
):
    """普通用户成功删除自己的评论"""
    article = create_article()
    service = CommentService(db)

    comment = service.create_comment(
        article_id=article.id,
        content="待删除的评论",
        current_user=normal_user,
    )

    service.delete_comment(
        comment_id=comment.id,
        current_user=normal_user,
    )

    assert service.repository.get_by_id(comment.id) is None


def test_delete_comment_by_admin(
    db, create_article, normal_user, admin_user
):
    """管理员可以删除其他用户的评论"""
    article = create_article()
    service = CommentService(db)

    comment = service.create_comment(
        article_id=article.id,
        content="管理员要删除的评论",
        current_user=normal_user,
    )

    service.delete_comment(
        comment_id=comment.id,
        current_user=admin_user,
    )

    assert service.repository.get_by_id(comment.id) is None


def test_delete_comment_without_permission(
    db, create_article, normal_user, create_user, admin_user
):
    """普通用户不能删除其他用户的评论"""
    article = create_article()
    other_user = create_user("other_user")
    service = CommentService(db)

    comment = service.create_comment(
        article_id=article.id,
        content="其他用户的评论",
        current_user=normal_user,
    )

    with pytest.raises(PermissionDeniedError):
        service.delete_comment(
            comment_id=comment.id,
            current_user=other_user,
        )

    # 验证评论没有被删除
    assert service.repository.get_by_id(comment.id) is not None


def test_delete_comment_not_found(db, normal_user):
    """删除不存在的评论时抛出异常"""
    service = CommentService(db)

    with pytest.raises(NotFoundError):
        service.delete_comment(
            comment_id=999,
            current_user=normal_user,
        )
