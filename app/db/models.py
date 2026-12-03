
"""
统一注册所有 ORM 模型。

确保 SQLAlchemy 在初始化 Mapper 时，
所有模型类都已经加载到 Declarative Base 的注册表中。
"""

import app.modules.about.models
import app.modules.articles.models
import app.modules.categories.models
import app.modules.comments.models
import app.modules.media.models
import app.modules.tags.models
import app.modules.users.models
from app.modules.notifications.models import Notification