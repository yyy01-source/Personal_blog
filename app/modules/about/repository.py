from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.about.models import AboutPage

class AboutRepository:
    """About 页面数据访问层"""

    def __init__(self,db:Session):
        self.db = db

    def get_about_page(self) -> AboutPage | None:
        """获取唯一的 About 页面"""

        statement = select(AboutPage).where(AboutPage.id == 1)

        return self.db.execute(statement).scalar_one_or_none()

    def save(self,about:AboutPage)->AboutPage:
        """保存 About 页面修改"""

        self.db.flush()

        return about