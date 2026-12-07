
import pytest

from app.core.exceptions import NotFoundError, ConflictError
from app.modules.tags.models import Tag
from app.modules.tags.schemas import TagCreate, TagUpdate
from app.modules.tags.service import TagService


# ======================================= 创建标签 ============================================

def test_create_tag(db):
    service = TagService(db)

    tag_data = TagCreate(name="Python")
    tag = service.create_tag(tag_data)

    assert tag.id is not None
    assert tag.name == "Python"


def test_create_duplicate_tag(db):
    service = TagService(db)

    service.create_tag(TagCreate(name="Python"))

    with pytest.raises(ConflictError, match="标签名称已经存在"):
        service.create_tag(TagCreate(name="Python"))


# ======================================= 查询标签 ============================================

def test_get_tag(db):
    service = TagService(db)

    tag = service.create_tag(TagCreate(name="Python"))

    result = service.get_tag(tag.id)

    assert result.id == tag.id
    assert result.name == "Python"


def test_get_nonexistent_tag(db):
    service = TagService(db)

    with pytest.raises(NotFoundError, match="标签不存在"):
        service.get_tag(999)


def test_list_tags(db):
    service = TagService(db)

    service.create_tag(TagCreate(name="Python"))
    service.create_tag(TagCreate(name="FastAPI"))

    tags = service.list_tags()

    assert len(tags) == 2
    assert {tag.name for tag in tags} == {"Python", "FastAPI"}


# ======================================= 更新标签 ============================================

def test_update_tag(db):
    service = TagService(db)

    tag = service.create_tag(TagCreate(name="Python"))

    updated_tag = service.update_tag(
        tag.id,
        TagUpdate(name="Django"),
    )

    assert updated_tag.name == "Django"


def test_update_tag_with_duplicate_name(db):
    service = TagService(db)

    service.create_tag(TagCreate(name="Python"))
    tag = service.create_tag(TagCreate(name="FastAPI"))

    with pytest.raises(ConflictError, match="标签名称已经存在"):
        service.update_tag(
            tag.id,
            TagUpdate(name="Python"),
        )


def test_update_tag_with_same_name(db):
    service = TagService(db)

    tag = service.create_tag(TagCreate(name="Python"))

    updated_tag = service.update_tag(
        tag.id,
        TagUpdate(name="Python"),
    )

    assert updated_tag.name == "Python"


def test_update_nonexistent_tag(db):
    service = TagService(db)

    with pytest.raises(NotFoundError, match="标签不存在"):
        service.update_tag(
            999,
            TagUpdate(name="Python"),
        )


# ======================================= 删除标签 ============================================

def test_delete_tag(db):
    service = TagService(db)

    tag = service.create_tag(TagCreate(name="Python"))

    service.delete_tag(tag.id)

    assert service.repository.get_by_id(tag.id) is None


def test_delete_nonexistent_tag(db):
    service = TagService(db)

    with pytest.raises(NotFoundError, match="标签不存在"):
        service.delete_tag(999)
