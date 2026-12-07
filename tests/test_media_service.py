
from io import BytesIO
from unittest.mock import patch
from datetime import UTC, datetime, timedelta

import pytest
from PIL import Image

from app.core.exceptions import (
    BusinessValidationError,
    NotFoundError,
)
from app.modules.media.models import MediaAsset
from app.modules.media.service import MediaService
from app.modules.media.local_storage import LocalStorage
from app.modules.about.models import AboutPage


@pytest.fixture
def media_service(db, tmp_path):
    """创建使用临时目录的 MediaService"""

    storage = LocalStorage(
        base_dir=tmp_path,
        base_url="/media",
    )

    return MediaService(db, storage)


@pytest.fixture
def create_image():
    """生成指定格式的测试图片"""

    def _create_image(image_format="JPEG"):
        file = BytesIO()

        image = Image.new("RGB", (100, 100), color="red")
        image.save(file, format=image_format)
        file.seek(0)

        return file

    return _create_image


# ==================== 图片上传 ====================

def test_upload_image(media_service, db, create_image, normal_user):
    """测试成功上传普通图片"""

    image_file = create_image()

    media = media_service.upload_image(
        image_file,
        original_filename="test.jpg",
        uploaded_by_user_id=normal_user.id,
    )

    assert media.id is not None
    assert media.original_filename == "test.jpg"
    assert media.content_type == "image/jpeg"
    assert media.size_bytes == len(image_file.getvalue())
    assert media.url.startswith("/media/")

    # 确认数据库记录存在
    media_asset = db.get(MediaAsset, media.id)

    assert media_asset is not None
    assert media_asset.storage_key.endswith(".jpg")
    assert media_asset.uploaded_by_user_id == normal_user.id

    # 确认本地文件存在
    file_path = (
        media_service.storage.base_dir / media_asset.storage_key
    )

    assert file_path.exists()


def test_upload_avatar(media_service, create_image, normal_user):
    """测试成功上传头像"""

    image_file = create_image()

    media = media_service.upload_image(
        image_file,
        original_filename="avatar.jpg",
        uploaded_by_user_id=normal_user.id,
        is_avatar=True,
    )

    assert media.id is not None
    assert media.content_type == "image/jpeg"


def test_upload_png_image(media_service, create_image, normal_user):
    """测试上传 PNG 图片"""

    image_file = create_image("PNG")

    media = media_service.upload_image(
        image_file,
        uploaded_by_user_id=normal_user.id,
    )

    assert media.content_type == "image/png"
    assert media.url.endswith(".png")


def test_upload_webp_image(media_service, create_image, normal_user):
    """测试上传 WEBP 图片"""

    image_file = create_image("WEBP")

    media = media_service.upload_image(
        image_file,
        uploaded_by_user_id=normal_user.id,
    )

    assert media.content_type == "image/webp"
    assert media.url.endswith(".webp")


def test_upload_unsupported_format(
    media_service, create_image, normal_user
):
    """测试上传不支持的图片格式"""

    image_file = create_image("GIF")

    with pytest.raises(
        BusinessValidationError,
        match="不支持的图片格式",
    ):
        media_service.upload_image(
            image_file,
            uploaded_by_user_id=normal_user.id,
        )


def test_upload_invalid_image(media_service, normal_user):
    """测试上传无效图片"""

    image_file = BytesIO("这不是一张图片".encode("utf-8"))

    with pytest.raises(
        BusinessValidationError,
        match="图片文件无效或已损坏",
    ):
        media_service.upload_image(
            image_file,
            uploaded_by_user_id=normal_user.id,
        )


def test_upload_image_exceeds_size_limit(media_service, normal_user):
    """测试普通图片超过 5 MB"""

    image_file = BytesIO(
        b"x" * (MediaService.MAX_IMAGE_SIZE_BYTES + 1)
    )

    with pytest.raises(
        BusinessValidationError,
        match="图片大小超过限制",
    ):
        media_service.upload_image(
            image_file,
            uploaded_by_user_id=normal_user.id,
        )


def test_upload_avatar_exceeds_size_limit(
    media_service, normal_user
):
    """测试头像超过 2 MB"""

    image_file = BytesIO(
        b"x" * (MediaService.MAX_AVATAR_SIZE_BYTES + 1)
    )

    with pytest.raises(
        BusinessValidationError,
        match="图片大小超过限制",
    ):
        media_service.upload_image(
            image_file,
            uploaded_by_user_id=normal_user.id,
            is_avatar=True,
        )


# ==================== 图片查询 ====================

def test_get_image_url(media_service, create_image, normal_user):
    """测试根据资源 ID 获取图片 URL"""

    media = media_service.upload_image(
        create_image(),
        uploaded_by_user_id=normal_user.id,
    )

    url = media_service.get_image_url(media.id)

    assert url == media.url


def test_get_nonexistent_image_url(media_service):
    """测试获取不存在的图片"""

    with pytest.raises(NotFoundError, match="媒体资源不存在"):
        media_service.get_image_url(999)


def test_get_non_image_asset_url(media_service, db):
    """测试获取非图片资源的 URL"""

    media_asset = MediaAsset(
        storage_key="test/file.txt",
        original_filename="file.txt",
        content_type="text/plain",
        size_bytes=10,
    )

    db.add(media_asset)
    db.commit()
    db.refresh(media_asset)

    with pytest.raises(
        BusinessValidationError,
        match="该资源不是支持的图片",
    ):
        media_service.get_image_url(media_asset.id)


# ==================== 异常处理 ====================

def test_upload_image_database_commit_failed(
    media_service,
    db,
    create_image,
    normal_user,
):
    """测试数据库提交失败后清理已保存的文件"""

    image_file = create_image()

    # 模拟数据库 commit 失败
    with patch.object(
        db,
        db.commit.__name__,
        side_effect=RuntimeError("数据库提交失败"),
    ):
        with pytest.raises(RuntimeError, match="数据库提交失败"):
            media_service.upload_image(
                image_file,
                uploaded_by_user_id=normal_user.id,
            )

    # 确认数据库记录已回滚
    assert db.query(MediaAsset).count() == 0

    # 确认本地文件已清理
    saved_files = [
        path
        for path in media_service.storage.base_dir.rglob("*")
        if path.is_file()
    ]

    assert saved_files == []


# ==================== 媒体资源列表 ====================

def test_list_media_empty(media_service):
    """测试获取空媒体列表"""

    result = media_service.list_media()

    assert result == []


def test_list_media(media_service, create_image, normal_user):
    """测试获取媒体资源列表"""

    media1 = media_service.upload_image(
        create_image(),
        original_filename="first.jpg",
        uploaded_by_user_id=normal_user.id,
    )

    media2 = media_service.upload_image(
        create_image("PNG"),
        original_filename="second.png",
        uploaded_by_user_id=normal_user.id,
    )

    result = media_service.list_media()

    assert len(result) == 2
    assert result[0].id == media2.id
    assert result[1].id == media1.id


# ==================== 媒体资源删除 ====================

def test_delete_media(media_service, db, create_image, normal_user):
    """测试删除没有被引用的媒体资源"""

    media = media_service.upload_image(
        create_image(),
        original_filename="delete.jpg",
        uploaded_by_user_id=normal_user.id,
    )

    media_asset = db.get(MediaAsset, media.id)
    file_path = media_service.storage.base_dir / media_asset.storage_key

    assert file_path.exists()

    media_service.delete_media(media.id)

    # 数据库记录已经删除
    assert db.get(MediaAsset, media.id) is None

    # 磁盘文件已经删除
    assert not file_path.exists()


def test_delete_nonexistent_media(media_service):
    """测试删除不存在的媒体资源"""

    with pytest.raises(NotFoundError, match="媒体资源不存在"):
        media_service.delete_media(999)


def test_delete_media_referenced_by_user_avatar(
    media_service,
    db,
    create_image,
    normal_user,
):
    """测试用户头像引用的图片不能删除"""

    media = media_service.upload_image(
        create_image(),
        uploaded_by_user_id=normal_user.id,
    )

    normal_user.avatar_asset_id = media.id
    db.commit()

    with pytest.raises(
        BusinessValidationError,
        match="该图片正在被其他内容引用",
    ):
        media_service.delete_media(media.id)

    assert db.get(MediaAsset, media.id) is not None


def test_delete_media_referenced_by_about_avatar(
    media_service,
    db,
    create_image,
    normal_user,
):
    """测试 About 页面头像引用的图片不能删除"""

    media = media_service.upload_image(
        create_image(),
        uploaded_by_user_id=normal_user.id,
    )

    about_page = AboutPage(
        id=1,
        content="关于我",
        avatar_asset_id=media.id,
    )

    db.add(about_page)
    db.commit()

    with pytest.raises(
        BusinessValidationError,
        match="该图片正在被其他内容引用",
    ):
        media_service.delete_media(media.id)

    assert db.get(MediaAsset, media.id) is not None


def test_delete_media_referenced_by_article_content(
    media_service,
    db,
    create_image,
    normal_user,
    create_article,
):
    """测试文章正文引用的图片不能删除"""

    media = media_service.upload_image(
        create_image(),
        uploaded_by_user_id=normal_user.id,
    )

    # upload_image 返回的是响应 Schema，需要从数据库获取 ORM 对象
    media_asset = db.get(MediaAsset, media.id)
    assert media_asset is not None

    article = create_article()
    article.content = f"文章正文 ![图片](/media/{media_asset.storage_key})"
    db.commit()

    with pytest.raises(
        BusinessValidationError,
        match="该图片正在被其他内容引用",
    ):
        media_service.delete_media(media.id)

    # 删除失败后，数据库记录和磁盘文件都应该保留
    assert db.get(MediaAsset, media.id) is not None


def test_delete_media_referenced_by_article_cover(
    media_service,
    db,
    create_image,
    normal_user,
    create_article,
):
    """测试文章封面引用的图片不能删除"""

    media = media_service.upload_image(
        create_image(),
        uploaded_by_user_id=normal_user.id,
    )

    # upload_image 返回的是响应 Schema，需要从数据库获取 ORM 对象
    media_asset = db.get(MediaAsset, media.id)
    assert media_asset is not None

    article = create_article()
    article.cover_image = f"/media/{media_asset.storage_key}"
    db.commit()

    with pytest.raises(
        BusinessValidationError,
        match="该图片正在被其他内容引用",
    ):
        media_service.delete_media(media.id)

    # 删除失败后，数据库记录和磁盘文件都应该保留
    assert db.get(MediaAsset, media.id) is not None
