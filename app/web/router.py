"""
Web 页面路由汇总
汇总前台和后台页面路由
"""

from fastapi import APIRouter

from app.web import admin, frontend

web_router = APIRouter()

# 注册前台页面路由
web_router.include_router(frontend.router)

# 注册后台页面路由
web_router.include_router(admin.router)