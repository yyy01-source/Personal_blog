
import pytest

from app.core.exceptions import NotFoundError, ConflictError
from app.modules.categories.schemas import CategoryCreate, CategoryUpdate
from app.modules.categories.service import CategoryService
from app.modules.articles.models import Article


@pytest.fixture
def category_service(db):
    return CategoryService(db)


# ==================== 创建分类 ====================

def test_create_category(category_service):
    data = CategoryCreate(name="Python")

    category = category_service.create_category(data)

    assert category.id is not None
    assert category.name == "Python"
    assert category.slug == "python"


def test_create_category_with_custom_slug(category_service):
    data = CategoryCreate(name="Python教程", slug="python-guide")

    category = category_service.create_category(data)

    assert category.slug == "python-guide"


def test_create_duplicate_slug_auto_suffix(category_service):
    first = category_service.create_category(
        CategoryCreate(name="Python")
    )

    second = category_service.create_category(
        CategoryCreate(name="FastAPI", slug="python")
    )

    assert first.slug == "python"
    assert second.slug == "python-2"


def test_create_duplicate_name_raises_error(category_service):
    category_service.create_category(
        CategoryCreate(name="Python")
    )

    with pytest.raises(ConflictError, match="分类名称已存在"):
        category_service.create_category(
            CategoryCreate(name="Python")
        )


# ==================== 查询分类 ====================

def test_get_category(category_service):
    created = category_service.create_category(
        CategoryCreate(name="Python")
    )

    category = category_service.get_category(created.id)

    assert category.id == created.id
    assert category.name == "Python"


def test_get_category_by_slug(category_service):
    created = category_service.create_category(
        CategoryCreate(name="Python")
    )

    category = category_service.get_category_by_slug("python")

    assert category.id == created.id


def test_get_nonexistent_category_raises_error(category_service):
    with pytest.raises(NotFoundError, match="分类不存在"):
        category_service.get_category(999)


def test_list_categories(category_service):
    category_service.create_category(CategoryCreate(name="Python"))
    category_service.create_category(CategoryCreate(name="Java"))

    categories = category_service.list_categories()

    assert len(categories) == 2
    assert categories[0].name == "Java"


# ==================== 更新分类 ====================

def test_update_category_name_regenerates_slug(category_service):
    category = category_service.create_category(
        CategoryCreate(name="Python")
    )

    updated = category_service.update_category(
        category.id,
        CategoryUpdate(name="FastAPI")
    )

    assert updated.name == "FastAPI"
    assert updated.slug == "fastapi"


def test_update_description_keeps_slug(category_service):
    category = category_service.create_category(
        CategoryCreate(name="Python")
    )

    updated = category_service.update_category(
        category.id,
        CategoryUpdate(description="Python 教程")
    )

    assert updated.description == "Python 教程"
    assert updated.slug == "python"


def test_update_category_with_custom_slug(category_service):
    category = category_service.create_category(
        CategoryCreate(name="Python")
    )

    updated = category_service.update_category(
        category.id,
        CategoryUpdate(slug="python-learning")
    )

    assert updated.slug == "python-learning"


def test_update_category_clear_description(category_service):
    category = category_service.create_category(
        CategoryCreate(name="Python", description="教程")
    )

    updated = category_service.update_category(
        category.id,
        CategoryUpdate(description=None)
    )

    assert updated.description is None


def test_update_duplicate_name_raises_error(category_service):
    first = category_service.create_category(
        CategoryCreate(name="Python")
    )
    second = category_service.create_category(
        CategoryCreate(name="Java")
    )

    with pytest.raises(ConflictError, match="分类名称已存在"):
        category_service.update_category(
            second.id,
            CategoryUpdate(name=first.name)
        )


def test_update_nonexistent_category_raises_error(category_service):
    with pytest.raises(NotFoundError, match="分类不存在"):
        category_service.update_category(
            999,
            CategoryUpdate(name="Python")
        )


# ==================== 删除分类 ====================

def test_delete_category(category_service, db, admin_user):
    category = category_service.create_category(
        CategoryCreate(name="Python")
    )

    # 创建一篇属于该分类的文章
    article = Article(
        title="Python 入门",
        slug="python-intro",
        content="Python 内容",
        author_id=admin_user.id,
        category_id=category.id,
    )
    db.add(article)
    db.commit()
    db.refresh(article)

    article_id = article.id

    # 删除分类
    category_service.delete_category(category.id)

    # 确认分类已经删除
    with pytest.raises(NotFoundError, match="分类不存在"):
        category_service.get_category(category.id)

    # 确认文章仍然存在，且分类 ID 已清空
    db.expire_all()
    article_after_delete = db.get(Article, article_id)

    assert article_after_delete is not None
    assert article_after_delete.category_id is None


def test_delete_nonexistent_category_raises_error(category_service):
    with pytest.raises(NotFoundError, match="分类不存在"):
        category_service.delete_category(999)
