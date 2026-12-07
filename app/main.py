"""
FastAPI 应用入口
初始化应用、中间件、静态资源和路由。
"""

from pathlib import Path

from fastapi import FastAPI
from starlette.middleware.sessions import SessionMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.config import settings

from app.core.handlers import register_exception_handlers

# 必须先加载所有 ORM 模型，再加载 API 和 Web 路由
import app.db.models

from app.api.v1.router import api_router
from app.web.router import web_router

# 创建FastAPI应用
app = FastAPI(
    title=settings.APP_NAME,
    debug=settings.DEBUG,
)

# 注册全局异常处理器
register_exception_handlers(app)

# 配置Session中间件
app.add_middleware(
    SessionMiddleware,
    secret_key=settings.SECRET_KEY,     # 用于对Session数据签名，防止用户随意修改
    session_cookie="blog_session",      # 浏览器中Cookie的名称（浏览器存储的cookie保存的加密后的字符串）
    same_site="lax",                    # 降低跨域站请求伪造风险（安全配置）
    https_only=not settings.DEBUG,      # 正式环境要求通过HTTPS传输Cookie，更安全
)

# 确保存储目录存在
settings.MEDIA_STORAGE_DIR.mkdir(parents=True, exist_ok=True)
# 挂载 Media 静态文件目录
app.mount(
    settings.MEDIA_BASE_URL,
    StaticFiles(directory=settings.MEDIA_STORAGE_DIR),
    name="media",
)

# 挂载博客前端静态资源目录
STATIC_DIR = Path(__file__).resolve().parent / "static"

app.mount(
    "/static",
    StaticFiles(directory=STATIC_DIR),
    name="static",
)


# 挂载API v1路由
app.include_router(api_router,prefix="/api/v1")

# 挂载 Web 页面路由
app.include_router(web_router)

@app.get("/health",tags=["健康检查"])
def health_check()->dict[str, str]:
    return {"status":"ok"}


