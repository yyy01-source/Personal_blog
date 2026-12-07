"""
当前用户、登录状态、权限依赖
这是 FastAPI 的权限依赖函数，用Depends注入到接口里，用来保护接口：校验是否登录、校验是否管理员
分层：接口 → `Depends(get_current_user)` → 读取 session 拿到 user_id → UserService 查数据库 → 返回当前登录用户。
"""

"""
认证依赖：
1. 获取当前登录用户
2. 检查当前用户是否为管理员
"""
from fastapi import Depends, HTTPException,Request,status
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.db.session import get_db
from app.modules.users.models import User,UserRole
from app.modules.users.service import UserService

def get_current_user(
        request: Request,
        db: Session = Depends(get_db),
)->User:
    """获取当前登录用户"""

    # 从Session中获取用户ID
    user_id = request.session.get('user_id')

    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="请先登录",
        )
    # 通过UserService查询用户
    user_service = UserService(db)
    try:
        user = user_service.get_user(user_id)
    except NotFoundError:
        # 用户不存在，清除失效的登录状态
        request.session.clear()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="登陆状态已失效，请重新登录",
        )
    return user

def get_current_admin_user(
        current_user:User = Depends(get_current_user),
)->User:
    """获取当前管理员"""
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="没有管理员权限",
        )
    return current_user

def get_optional_current_user(
        request: Request,
        db: Session = Depends(get_db),
)->User|None:
    """获取当前用户（允许未登录访问）"""
    user_id = request.session.get('user_id')
    # 未登录，直接返回None
    if user_id is None:
        return None

    user_service = UserService(db)
    try:
        current_user = user_service.get_user(user_id)
    except NotFoundError:
        # 用户不存在，清除失效的登录状态
        request.session.clear()
        return None

    return current_user