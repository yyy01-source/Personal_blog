import logging
import warnings
from datetime import UTC, datetime
from typing import BinaryIO
from uuid import uuid4

from PIL import Image, UnidentifiedImageError
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.core.exceptions import (
    BusinessValidationError,
    NotFoundError,
    PermissionDeniedError,
)

from app.modules.media.models import MediaAsset
from app.modules.media.repository import MediaRepository
from app.modules.media.schemas import MediaAssetResponse
from app.modules.media.storage import StorageProtocol


logger = logging.getLogger(__name__)



class MediaService:
    """媒体资源业务服务"""

    # 图片大小限制
    MAX_IMAGE_SIZE_BYTES = 5 * 1024 * 1024
    MAX_AVATAR_SIZE_BYTES = 2 * 1024 * 1024

    # 支持的图片格式及 MIME 类型
    SUPPORTED_IMAGE_FORMATS = {
        "JPEG": "image/jpeg",
        "PNG": "image/png",
        "WEBP": "image/webp",
    }

    # MIME 类型对应的文件扩展名
    IMAGE_EXTENSIONS = {
        "image/jpeg": "jpg",
        "image/png": "png",
        "image/webp": "webp",
    }

    def __init__(self, db: Session, storage: StorageProtocol):
        self.db = db
        self.repository = MediaRepository(db)
        self.storage = storage

    @staticmethod   # 静态方法，不用实例化 MediaService就能调用
    def _validate_image(
        file: BinaryIO,
        max_size_bytes: int,
    ) -> tuple[str, int]:
        """验证图片，返回 MIME 类型和文件大小"""

        # 1. 获取文件大小
        try:
            file.seek(0, 2)             #把文件指针移到文件末尾
            size_bytes = file.tell()    #获取当前指针位置 = 文件总字节大小
            file.seek(0)                #指针回到文件开头
        except OSError as exc:
            raise BusinessValidationError("无法读取上传文件") from exc

        if size_bytes <= 0:
            raise BusinessValidationError("上传文件不能为空")

        if size_bytes > max_size_bytes:
            raise BusinessValidationError("图片大小超过限制")

        # 2. 验证图片实际内容
        try:
            with warnings.catch_warnings():
                # 将超大图片警告视为异常
                warnings.simplefilter(
                    "error",
                    Image.DecompressionBombWarning,
                )
                # 防解压炸弹图 把警告直接变成异常，拦截恶意图片

                with Image.open(file) as image: # 打开图片流，不会完整加载像素到内存，只读取文件头
                    image_format = image.format # Pillow 识别真实图片格式，不是靠后缀名！

                    if image_format not in MediaService.SUPPORTED_IMAGE_FORMATS:
                        raise BusinessValidationError("不支持的图片格式")

                    # 检查图片完整性
                    image.verify()

                # verify() 后需要重新打开文件
                file.seek(0)

                with Image.open(file) as image:
                    # 尝试完整解码图片（进一步校验图片是否存在损坏区块）
                    image.load()

        except (
            UnidentifiedImageError, # 不是图片，Pillow 识别不出来
            OSError,                # 文件读写错误
            Image.DecompressionBombError,
            Image.DecompressionBombWarning, # 超大解压炸弹图
        ) as exc:
            raise BusinessValidationError("图片文件无效或已损坏") from exc

        # 无论成功失败，都会把文件指针重置到开头。（要写入磁盘）
        finally:
            file.seek(0)

        # 3. 根据实际图片格式获取 MIME 类型
        content_type = MediaService.SUPPORTED_IMAGE_FORMATS[image_format]

        return content_type, size_bytes


    def upload_image(
        self,
        file: BinaryIO,
        original_filename: str | None = None,
        *,
        uploaded_by_user_id: int,
        is_avatar: bool = False,
    ) -> MediaAssetResponse:
        """上传图片，并记录上传者"""

        # 1. 根据用途选择文件大小限制
        max_size_bytes = (
            self.MAX_AVATAR_SIZE_BYTES
            if is_avatar
            else self.MAX_IMAGE_SIZE_BYTES
        )

        # 2. 验证图片
        content_type, size_bytes = self._validate_image(
            file,
            max_size_bytes,
        )

        # 3. 生成唯一存储路径
        extension = self.IMAGE_EXTENSIONS[content_type]

        storage_key = (
            f"{datetime.now(UTC):%Y/%m}/{uuid4().hex}.{extension}"
        )

        # 4. 保存文件并创建数据库记录
        file_saved = False

        try:
            file.seek(0)

            self.storage.save(file, storage_key)
            file_saved = True

            media_asset = MediaAsset(
                storage_key=storage_key,
                original_filename=(original_filename[:255] if original_filename else None),
                content_type=content_type,
                size_bytes=size_bytes,
                uploaded_by_user_id=uploaded_by_user_id,
            )

            media_asset = self.repository.create(media_asset)

            # 5. 组装响应数据
            media_response = MediaAssetResponse(
                id=media_asset.id,
                original_filename=media_asset.original_filename,
                content_type=media_asset.content_type,
                size_bytes=media_asset.size_bytes,
                url=self.storage.get_url(storage_key),
                created_at=media_asset.created_at,
            )

            # 6. 提交事务
            self.db.commit()

            return media_response

        except Exception:
            self.db.rollback()

            # 数据库操作失败，补偿删除已经保存的文件
            if file_saved:
                try:
                    self.storage.delete(storage_key)
                except Exception:
                    logger.exception(
                        "上传失败后清理文件失败：%s",
                        storage_key,
                    )

            raise

    def list_media(self)-> list[MediaAssetResponse]:
        """获取媒体资源列表，按上传时间排序"""

        media_assets = self.repository.get_all()

        return [
            MediaAssetResponse(
                id=asset.id,
                original_filename=asset.original_filename,
                content_type=asset.content_type,
                size_bytes=asset.size_bytes,
                url=self.storage.get_url(asset.storage_key),
                created_at=asset.created_at,
            )
            for asset in media_assets
        ]

    def get_image_url(self, asset_id: int) -> str:
        """根据资源 ID 获取图片访问地址"""

        # 查询媒体资源
        media_asset = self.repository.get_by_id(asset_id)

        if media_asset is None:
            raise NotFoundError("媒体资源不存在")

        # 确认资源是支持的图片类型
        if media_asset.content_type not in self.SUPPORTED_IMAGE_FORMATS.values():
            raise BusinessValidationError("该资源不是支持的图片")

        # 获取图片访问地址
        return self.storage.get_url(media_asset.storage_key)

    def validate_image_owner(
            self,
            asset_id: int,
            user_id: int,
    ) -> MediaAsset:
        """验证图片是否存在、是否为支持的图片，以及是否属于指定用户"""

        media_asset = self.repository.get_by_id(asset_id)

        if media_asset is None:
            raise NotFoundError("媒体资源不存在")

        if (
                media_asset.content_type
                not in self.SUPPORTED_IMAGE_FORMATS.values()
        ):
            raise BusinessValidationError("该资源不是支持的图片")

        if media_asset.uploaded_by_user_id != user_id:
            raise PermissionDeniedError("只能使用自己上传的图片作为头像")

        return media_asset


    def delete_media(self, asset_id: int) -> None:
        """删除媒体资源及其对应的磁盘文件"""

        media_asset = self.repository.get_by_id(asset_id)
        if media_asset is None:
            raise NotFoundError("媒体资源不存在")

        # 先保存 storage_key，避免删除 ORM 对象后无法获取
        storage_key = media_asset.storage_key

        # 删除前检查是否被其他业务内容引用
        if self.repository.is_referenced(asset_id, storage_key):
            raise BusinessValidationError("该图片正在被其他内容引用，无法删除")

        try:
            # 删除数据库记录，Repository 内部 flush 会立即检查外键约束
            self.repository.delete(media_asset)
            self.db.commit()

        except IntegrityError as exc:
            # 用户头像或 About 页面仍在引用该图片
            self.db.rollback()

            raise BusinessValidationError(
                "该图片正在被其他内容引用，无法删除"
            ) from exc
        except Exception:
            # 其他数据库异常，回滚事务
            self.db.rollback()
            raise

        try:
            self.storage.delete(storage_key)
        except Exception:
            # 数据库已经删除成功，不能再假装整个操作失败
            # 记录日志，后续可以通过清理机制处理遗留文件
            logger.exception(
                "媒体资源记录已删除，但磁盘文件清理失败：%s",
                storage_key,
            )