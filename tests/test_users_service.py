
import pytest

from app.core.exceptions import ConflictError, NotFoundError
from app.modules.users.schemas import UserCreate
from app.modules.users.service import UserService


def test_get_user_not_found(db):
    """查询不存在的用户，应抛出 NotFoundError"""

    service = UserService(db)

    with pytest.raises(NotFoundError, match="用户不存在"):
        service.get_user(99999)


def test_register_user_with_duplicate_username(db, normal_user):
    """注册时用户名重复，应抛出 ConflictError"""

    service = UserService(db)

    user_data = UserCreate(
        username=normal_user.username,
        email="new@example.com",
        nickname="新用户",
    )

    with pytest.raises(ConflictError, match="用户名已存在"):
        service.register_user(
            user_data=user_data,
            hashed_password="hashed_password",
        )


def test_register_user_with_duplicate_email(db, normal_user):
    """注册时邮箱重复，应抛出 ConflictError"""

    service = UserService(db)

    user_data = UserCreate(
        username="new_user",
        email=normal_user.email,
        nickname="新用户",
    )

    with pytest.raises(ConflictError, match="邮箱已被注册"):
        service.register_user(
            user_data=user_data,
            hashed_password="hashed_password",
        )


def test_get_user_by_username_not_found(db):
    """查询不存在的用户名，应返回 None"""

    service = UserService(db)

    assert service.get_user_by_username("not_exist_user") is None
