
"""
个人博客唯一管理员初始化脚本。

数据库表结构由 Alembic 管理。
本文件只负责创建唯一管理员。
"""

from sqlalchemy import select

from app.core.config import settings
from app.core.security import hash_password
from app.db.session import SessionLocal
from app.modules.users.models import User, UserRole

# 确保所有 ORM 模型完成注册
import app.db.models  # noqa: F401


def create_initial_admin() -> None:
    """创建个人博客唯一管理员。"""

    username = settings.ADMIN_USERNAME
    email = settings.ADMIN_EMAIL
    nickname = settings.ADMIN_NICKNAME
    password = settings.ADMIN_PASSWORD

    if not all([username, email, nickname, password]):
        raise RuntimeError(
            "管理员配置不完整，请检查 .env 中的管理员配置。"
        )

    password_value = password.get_secret_value()

    if not 3 <= len(username) <= 50:
        raise ValueError("管理员用户名长度必须为 3-50。")

    if not 1 <= len(nickname) <= 50:
        raise ValueError("管理员昵称长度必须为 1-50。")

    if not 8 <= len(password_value) <= 128:
        raise ValueError("管理员密码长度必须为 8-128。")

    with SessionLocal() as db:
        # 已经存在管理员，不再创建第二个
        existing_admin = db.execute(
            select(User).where(User.role == UserRole.ADMIN)
        ).scalars().first()

        if existing_admin is not None:
            print("唯一管理员已经存在，无需重复创建。")
            return

        # 检查用户名和邮箱是否被占用
        existing_user = db.execute(
            select(User).where(
                (User.username == username)
                | (User.email == email)
            )
        ).scalars().first()

        if existing_user is not None:
            raise RuntimeError(
                "配置的用户名或邮箱已经被占用，请修改 .env。"
            )

        admin = User(
            username=username,
            email=email,
            nickname=nickname,
            hashed_password=hash_password(password_value),
            role=UserRole.ADMIN,
        )

        try:
            db.add(admin)
            db.commit()
            db.refresh(admin)

            print("唯一管理员创建成功！")
            print(f"用户名：{admin.username}")
            print(f"用户 ID：{admin.id}")

        except Exception:
            db.rollback()
            raise


if __name__ == "__main__":
    create_initial_admin()
