"""
总路由聚合文件
把各个模板的子路由全部汇总到同一个总路由对象上，最后在main.py引入这个api_router
"""

from fastapi import APIRouter
# 导入用户模块的路由实例，起别名users_router
from app.modules.users.router import router as users_router

from app.modules.auth.router import router as auth_router

from app.modules.articles.router import router as article_router

from app.modules.categories.router import router as categories_router

from app.modules.tags.router import router as tags_router

from app.modules.comments.router import router as comments_router

from app.modules.media.router import router as media_router

from app.modules.about.router import router as about_router

from app.modules.notifications.router import router as notifications_router

# 创建一个【顶层总路由】：用来统一收纳所有业务模块的路由
api_router = APIRouter()

# 注册用户模块路由  ——把用户模块的子路由挂载到总路由上
api_router.include_router(users_router)

# 注册认证模块路由
api_router.include_router(auth_router)

# 注册文章模块路由
api_router.include_router(article_router)

# 注册文章分类模块路由
api_router.include_router(categories_router)

# 注册文章标签模块路由
api_router.include_router(tags_router)

# 注册文章评论模块路由
api_router.include_router(comments_router)

# 注册媒体资源模块路由
api_router.include_router(media_router)

# 注册关于页面模块路由
api_router.include_router(about_router)

# 注册通知模块路由
api_router.include_router(notifications_router)