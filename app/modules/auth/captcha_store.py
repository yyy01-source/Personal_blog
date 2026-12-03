"""负责保存验证码答案和验证"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass


@dataclass
class CaptchaRecord:
    """验证码记录"""

    code: str
    expires_at: float


class CaptchaStore:
    """基于内存的验证码存储"""

    def __init__(self, expire_seconds: int = 300) -> None:
        self.expire_seconds = expire_seconds
        self._records: dict[str, CaptchaRecord] = {}
        self._lock = threading.Lock()

    def save(self, captcha_id: str, code: str) -> None:
        """保存验证码"""
        with self._lock:
            self._records[captcha_id] = CaptchaRecord(
                code=code.upper(),
                expires_at=time.monotonic() + self.expire_seconds,
            )

    def verify(self, captcha_id: str, code: str) -> bool:
        """验证验证码，验证后立即销毁"""
        with self._lock:
            record = self._records.pop(captcha_id, None)
            """取出验证码的同时删除记录,无论验证码正确、错误还是过期，都无法再次使用"""

            if record is None:
                return False

            if time.monotonic() >= record.expires_at:
                return False

            return record.code == code.strip().upper()

    def delete(self, captcha_id: str) -> None:
        """删除指定验证码"""
        with self._lock:
            self._records.pop(captcha_id, None)

    def delete_expired(self) -> None:
        """清理所有过期验证码"""
        current_time = time.monotonic()

        with self._lock:
            """保证同一时刻只有一个线程能够操作验证码数据"""
            expired_ids = [
                captcha_id
                for captcha_id, record in self._records.items()
                if current_time >= record.expires_at
            ]

            for captcha_id in expired_ids:
                del self._records[captcha_id]
