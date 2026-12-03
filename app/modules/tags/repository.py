"""封装数据库查询和数据操作"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.tags.models import Tag

class TagRepository:
    def __init__(self,session: Session):
        self.db = session

    def get_by_id(self,tag_id:int)->Tag | None:
        return self.db.get(Tag,tag_id)

    def get_by_ids(self,tag_ids:list[int])->list[Tag]:
        """根据多个标签ID批量查询标签"""
        if not tag_ids:
            return []
        statement = select(Tag).where(Tag.id.in_(tag_ids))
        return list(self.db.execute(statement).scalars().all())

    def get_by_name(self,tag_name:str)->Tag | None:
        statement = select(Tag).where(Tag.name == tag_name)
        return self.db.execute(statement).scalar()

    def get_all(self)->list[Tag]:
        statement = select(Tag).order_by(Tag.id.desc())
        return list(self.db.execute(statement).scalars().all())

    def create(self,tag:Tag)->Tag:
        self.db.add(tag)
        self.db.flush()
        return tag

    def update(self,tag:Tag,update_data:dict)->Tag:
        for key, value in update_data.items():
            setattr(tag,key,value)

        self.db.flush()
        return tag

    def delete(self,tag:Tag)->None:
        self.db.delete(tag)
        self.db.flush()
