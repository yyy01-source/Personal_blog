
from app.db.session import SessionLocal
from app.modules.users.models import User
from app.modules.tags.models import Tag
from app.modules.articles.models import Article, ArticleStatus
from app.modules.articles.schemas import ArticleCreate, ArticleUpdate
from app.modules.articles.service import ArticleService


db = SessionLocal()
service = ArticleService(db)

try:
    # 获取管理员
    admin = db.query(User).filter(User.username == "test001").first()
    assert admin is not None
    assert admin.role.value == "admin"

    # 准备测试标签：不存在就创建
    tag1 = db.query(Tag).filter(Tag.name == "Python").first()
    tag2 = db.query(Tag).filter(Tag.name == "FastAPI").first()

    if tag1 is None:
        tag1 = Tag(name="Python")
        db.add(tag1)

    if tag2 is None:
        tag2 = Tag(name="FastAPI")
        db.add(tag2)

    db.commit()
    db.refresh(tag1)
    db.refresh(tag2)

    print("测试标签准备完成：", tag1.name, tag2.name)

    # 1. 测试重复标签 ID
    try:
        service.create_article(
            ArticleCreate(
                title="重复标签测试",
                content="测试正文",
                tag_ids=[tag1.id, tag1.id],
            ),
            current_user=admin,
        )
        raise AssertionError("重复标签 ID 应该报错")
    except ValueError as exc:
        assert str(exc) == "标签 ID 不能重复"
        print("重复标签 ID 校验：通过")

    # 2. 测试不存在的标签 ID
    try:
        service.create_article(
            ArticleCreate(
                title="无效标签测试",
                content="测试正文",
                tag_ids=[-1],
            ),
            current_user=admin,
        )
        raise AssertionError("不存在的标签 ID 应该报错")
    except ValueError as exc:
        assert str(exc) == "部分标签不存在"
        print("不存在的标签 ID 校验：通过")

    # 3. 创建文章，并关联两个标签
    article = service.create_article(
        ArticleCreate(
            title="测试文章：Python 入门",
            content="这是一篇用于测试 ArticleService 的文章正文。",
            tag_ids=[tag1.id, tag2.id],
        ),
        current_user=admin,
    )

    article_id = article.id
    print("创建文章：", article.id, article.slug, article.status)

    assert article.status == ArticleStatus.DRAFT
    assert article.view_count == 0
    assert article.published_at is None
    assert len(article.tags) == 2
    assert {tag.id for tag in article.tags} == {tag1.id, tag2.id}

    print("文章标签关联：", [tag.name for tag in article.tags])

    # 4. 修改文章标题，不传 tag_ids，检查原标签是否保留
    article = service.update_article(
        article_id,
        ArticleUpdate(title="测试文章：Python 进阶"),
    )

    assert article.title == "测试文章：Python 进阶"
    assert len(article.tags) == 2

    print("修改标题后标签保留：通过")

    # 5. 修改标签，只保留 Python 标签
    article = service.update_article(
        article_id,
        ArticleUpdate(tag_ids=[tag1.id]),
    )

    assert len(article.tags) == 1
    assert article.tags[0].id == tag1.id
    assert article.tags[0].name == "Python"

    print("标签替换测试：通过")

    # 6. 清空文章的所有标签
    article = service.update_article(
        article_id,
        ArticleUpdate(tag_ids=[]),
    )

    assert article.tags == []
    print("清空文章标签：通过")

    # 7. 发布文章
    article = service.publish_article(article_id)

    assert article.status == ArticleStatus.PUBLISHED
    assert article.published_at is not None

    print("发布文章：", article.status, article.published_at)

    # 8. 获取文章详情
    article = service.get_article(article_id)
    print("访客查看已发布文章：", article.title)

    # 9. 测试分页
    result = service.list_articles(page=1, page_size=10)
    print("访客文章列表：", result.total, len(result.items))

    # 10. 增加浏览量
    service.increment_view(article_id)
    article = service.repository.get_by_id(article_id)

    assert article.view_count == 1
    print("浏览量：", article.view_count)

    # 11. 取消发布
    article = service.unpublish_article(article_id)

    assert article.status == ArticleStatus.DRAFT
    assert article.published_at is None

    print("取消发布：", article.status, article.published_at)

    # 12. 草稿不能被访客查看
    try:
        service.get_article(article_id)
        raise AssertionError("访客不应该能查看草稿")
    except ValueError as exc:
        assert str(exc) == "文章不存在"
        print("草稿访问限制：通过")

    # 13. 草稿不增加浏览量
    service.increment_view(article_id)
    article = service.repository.get_by_id(article_id)

    assert article.view_count == 1
    print("草稿浏览量限制：通过")

    # 14. 删除文章
    service.delete_article(article_id)

    assert service.repository.get_by_id(article_id) is None
    print("删除文章：通过")

    print("\nArticleService 测试全部通过！")

finally:
    db.close()
