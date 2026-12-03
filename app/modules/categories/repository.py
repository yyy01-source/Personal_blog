"""
封装数据库查询和数据操作
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.categories.models import Category


class CategoryRepository:

    def __init__(self, session: Session):
        self.db = session

    # 根据ID查询分类
    def get_by_id(self, category_id: int) -> Category|None:
        return self.db.get(Category,category_id)

    # 根据名称查询分类
    def get_by_name(self, name: str) -> Category|None:
        statement = select(Category).where(Category.name == name)
        return self.db.execute(statement).scalar()

    # 根据slug查询分类
    def get_by_slug(self, slug: str) -> Category|None:
        statement = select(Category).where(Category.slug == slug)
        return self.db.execute(statement).scalar()

    # 查询所有分类
    def get_all(self) -> list[Category]:
        statement = select(Category).order_by(Category.id.desc())
        return list(self.db.execute(statement).scalars().all())

    # 创建分类
    def create(self, category: Category)->Category:
        self.db.add(category)
        self.db.flush()
        return category

    # 更新分类
    def update(self, category: Category,update_data:dict)->Category:
        for key, value in update_data.items():
            setattr(category, key, value)
        self.db.flush()
        return category

    # 删除分类
    def delete(self, category:Category)->None:
        self.db.delete(category)
        self.db.flush()
