"""
规定存储类必须实现哪些方法

Protocol:定义接口约定。只要某个类实现了这些方法，就可以作为 Storage 使用，不需要继承它。

"""
from typing import BinaryIO, Protocol


class StorageProtocol(Protocol):
    """文件存储接口"""

    def save(
        self,
        file: BinaryIO,
        storage_key: str,
    ) -> None:
        """保存文件"""
        ...

    def delete(self, storage_key: str) -> None:
        """删除文件"""
        ...

    def get_url(self, storage_key: str) -> str:
        """获取文件访问地址"""
        ...