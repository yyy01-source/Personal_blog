
import pytest

from app.core.exceptions import (
    BusinessValidationError,
    NotFoundError,
)
from app.modules.about.models import AboutPage
from app.modules.about.schemas import AboutUpdate
from app.modules.about.service import AboutService
from app.modules.media.models import MediaAsset


class FakeMediaService:
    """模拟 MediaService"""

    def get_image_url(self, asset_id: int) -> str:
        return f"/media/{asset_id}"


class FailedMediaService:
    """模拟头像资源校验失败"""

    def get_image_url(self, asset_id: int) -> str:
        raise BusinessValidationError("图片资源不存在")


@pytest.fixture
def about_service(db):
    return AboutService(
        db=db,
        media_service=FakeMediaService(),
    )


@pytest.fixture
def about_page(db):
    """创建一条 About 页面记录"""

    about = AboutPage(
        id=1,
        content="# 关于我\n原始内容",
        avatar_asset_id=None,
    )

    db.add(about)
    db.commit()
    db.refresh(about)

    return about


@pytest.fixture
def create_media_asset(db):
    """创建真实的测试图片资源"""

    def _create_media_asset(asset_id=12):
        asset = MediaAsset(
            id=asset_id,
            storage_key=f"test/{asset_id}.jpg",
            original_filename="test.jpg",
            content_type="image/jpeg",
            size_bytes=1024,
            uploaded_by_user_id=None,
        )

        db.add(asset)
        db.commit()
        db.refresh(asset)

        return asset

    return _create_media_asset


def test_get_about_page(db, about_service, about_page):
    """测试正常获取 About 页面"""

    result = about_service.get_about_page()

    assert result.content == "# 关于我\n原始内容"
    assert result.avatar_url is None
    assert result.updated_at is not None


def test_get_about_page_with_avatar(
    db,
    about_service,
    create_media_asset,
):
    """测试获取带头像的 About 页面"""

    create_media_asset(12)

    about = AboutPage(
        id=1,
        content="# 关于我",
        avatar_asset_id=12,
    )

    db.add(about)
    db.commit()

    result = about_service.get_about_page()

    assert result.content == "# 关于我"
    assert result.avatar_url == "/media/12"


def test_get_about_page_not_initialized(db, about_service):
    """测试 About 页面尚未初始化"""

    with pytest.raises(
        NotFoundError,
        match="About 页面尚未初始化",
    ):
        about_service.get_about_page()


def test_update_about_page(db, about_service, about_page):
    """测试正常更新 About 正文"""

    about_data = AboutUpdate(
        content="# 更新后的标题\n新的内容",
    )

    result = about_service.update_about_page(about_data)

    assert result.content == "# 更新后的标题\n新的内容"
    assert result.avatar_url is None

    db.refresh(about_page)

    assert about_page.content == "# 更新后的标题\n新的内容"


def test_update_about_page_keep_avatar(
    db,
    about_service,
    create_media_asset,
):
    """测试不传头像字段时保留原头像"""

    create_media_asset(12)

    about = AboutPage(
        id=1,
        content="原始内容",
        avatar_asset_id=12,
    )

    db.add(about)
    db.commit()

    about_data = AboutUpdate(
        content="更新后的内容",
    )

    result = about_service.update_about_page(about_data)

    assert result.content == "更新后的内容"
    assert result.avatar_url == "/media/12"

    db.refresh(about)

    assert about.avatar_asset_id == 12


def test_update_about_page_change_avatar(
    db,
    about_service,
    about_page,
    create_media_asset,
):
    """测试更换头像"""

    create_media_asset(12)

    about_data = AboutUpdate(
        content="更新后的内容",
        avatar_asset_id=12,
    )

    result = about_service.update_about_page(about_data)

    assert result.avatar_url == "/media/12"

    db.refresh(about_page)

    assert about_page.avatar_asset_id == 12


def test_update_about_page_clear_avatar(
    db,
    about_service,
    create_media_asset,
):
    """测试清空头像"""

    create_media_asset(12)

    about = AboutPage(
        id=1,
        content="原始内容",
        avatar_asset_id=12,
    )

    db.add(about)
    db.commit()

    about_data = AboutUpdate(
        content="更新后的内容",
        avatar_asset_id=None,
    )

    result = about_service.update_about_page(about_data)

    assert result.avatar_url is None

    db.refresh(about)

    assert about.avatar_asset_id is None


def test_update_about_page_not_initialized(db, about_service):
    """测试 About 页面尚未初始化时更新"""

    about_data = AboutUpdate(
        content="更新后的内容",
    )

    with pytest.raises(
        NotFoundError,
        match="About 页面尚未初始化",
    ):
        about_service.update_about_page(about_data)


def test_update_about_page_rollback(
    db,
    about_page,
    create_media_asset,
):
    """测试头像资源校验失败时回滚事务"""

    create_media_asset(12)

    service = AboutService(
        db=db,
        media_service=FailedMediaService(),
    )

    about_data = AboutUpdate(
        content="不应该保存的内容",
        avatar_asset_id=12,
    )

    with pytest.raises(
        BusinessValidationError,
        match="图片资源不存在",
    ):
        service.update_about_page(about_data)

    db.refresh(about_page)

    assert about_page.content == "# 关于我\n原始内容"
    assert about_page.avatar_asset_id is None
