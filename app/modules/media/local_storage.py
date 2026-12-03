
from pathlib import Path, PurePosixPath
from shutil import copyfileobj
from typing import BinaryIO
from urllib.parse import quote


class LocalStorage:
    """本地文件存储"""

    def __init__(
        self,
        base_dir: str | Path,
        base_url: str,
    ):
        # 本地文件存储目录
        self.base_dir = Path(base_dir).resolve()

        # 文件访问 URL 前缀
        self.base_url = base_url.rstrip("/")

        # 确保存储目录存在
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def _get_file_path(self, storage_key: str) -> Path:
        """根据 storage_key 获取本地文件路径"""

        # 防止路径穿越（统一按Posix规则解析，不管是Windows还是Linux）
        key_path = PurePosixPath(storage_key)

        if (
            not storage_key
            or "\\" in storage_key
            or key_path.is_absolute()
            or any(part in {"", ".", ".."} for part in storage_key.split("/"))
        ):
            raise ValueError("无效的 storage_key")

        # 拼接基础目录和storage_key对应的路径
        file_path = (
            self.base_dir / Path(*key_path.parts)
        ).resolve()

        # 校验：最终解析出来的路径必须在 base_dir 内部，防止 ../ 逃出存储根目录
        if not file_path.is_relative_to(self.base_dir):
            raise ValueError("文件路径超出存储目录")

        return file_path

    def save(
            self,
            file: BinaryIO,
            storage_key: str,
    ) -> None:
        """保存文件"""

        file_path = self._get_file_path(storage_key)
        file_path.parent.mkdir(parents=True, exist_ok=True)

        file_created = False

        try:
            with file_path.open("xb") as target:
                file_created = True
                copyfileobj(file, target)

        except Exception:
            if file_created:
                file_path.unlink(missing_ok=True)
            raise

    def delete(self, storage_key: str) -> None:
        """删除文件"""

        file_path = self._get_file_path(storage_key)
        file_path.unlink(missing_ok=True)   # 文件不存在时不会报错，静默跳过

    def get_url(self, storage_key: str) -> str:
        """获取文件访问地址"""

        self._get_file_path(storage_key)

        encoded_key = quote(storage_key, safe="/")

        return f"{self.base_url}/{encoded_key}"
