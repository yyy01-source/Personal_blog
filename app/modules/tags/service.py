"""处理标签相关业务逻辑"""

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, ConflictError

from app.modules.tags.models import Tag
from app.modules.tags.repository import TagRepository
from app.modules.tags.schemas import TagCreate, TagUpdate

class TagService:
    def __init__(self,db:Session):
        self.db = db
        self.repository = TagRepository(db)

    # 创建标签
    def create_tag(self,tag_data:TagCreate)->Tag:
        try:
            if self.repository.get_by_name(tag_data.name):
                raise ConflictError("标签名称已经存在")

            tag = Tag(name=tag_data.name,)

            tag = self.repository.create(tag)

            self.db.commit()
            self.db.refresh(tag)

            return tag

        except Exception:
            self.db.rollback()
            raise

    # 根据ID获取标签
    def get_tag(self,tag_id:int)->Tag:
        tag = self.repository.get_by_id(tag_id)
        if not tag:
            raise NotFoundError("标签不存在")
        return tag

    # 获取所有标签
    def list_tags(self)->list[Tag]:
        return self.repository.get_all()

    # 更新标签
    def update_tag(
            self,
            tag_id:int,
            tag_data:TagUpdate
    )->Tag:
        try:
            tag = self.get_tag(tag_id)
            update_data = tag_data.model_dump(exclude_unset=True)
            if "name" in update_data:
                new_name = update_data["name"]
                existing_tag = self.repository.get_by_name(new_name)
                if existing_tag and existing_tag.id != tag_id:
                    raise ConflictError("标签名称已经存在")

            # 更新标签
            self.repository.update(tag,update_data)

            self.db.commit()
            self.db.refresh(tag)

            return tag

        except Exception:
            self.db.rollback()
            raise

    # 删除标签
    def delete_tag(self,tag_id:int)->None:
        try:
            tag = self.repository.get_by_id(tag_id)
            if not tag:
                raise NotFoundError("标签不存在")
            self.repository.delete(tag)

            self.db.commit()
        except Exception:
            self.db.rollback()
            raise