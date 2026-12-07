import re

from pypinyin import lazy_pinyin
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError,ConflictError
from app.modules.categories.models import Category
from app.modules.categories.repository import CategoryRepository
from app.modules.categories.schemas import CategoryCreate, CategoryUpdate


# ======================================= 创建分类 ============================================
class CategoryService:
    def __init__(self,db:Session):
        self.db = db
        self.repository = CategoryRepository(db)

    def _generate_unique_slug(
            self,
            name:str,
            custom_slug:str | None = None,
            current_slug:str | None= None,
    )->str:
        source = custom_slug if custom_slug else name
        pinyin_text = "-".join(lazy_pinyin(source))
        base_slug = re.sub(
            r"[^a-zA-Z0-9]+", # 匹配非字母非数字的所有字符
            "-",
            pinyin_text,
        ).strip("-").lower() # 删掉首尾多余横杠，全部转小写

        if not base_slug:
            base_slug = "category"

        # 生成的 slug 与当前分类相同，直接保留
        if current_slug and base_slug == current_slug:
            return current_slug

        slug = base_slug
        counter = 2

        while self.repository.get_by_slug(slug):
            slug = f"{base_slug}-{counter}"
            counter += 1

        return slug

    def create_category(
            self,
            category_data:CategoryCreate,
    )->Category:
        try:
            if self.repository.get_by_name(category_data.name):
                raise ConflictError("分类名称已存在")

            slug = self._generate_unique_slug(
                name=category_data.name,
                custom_slug=category_data.slug,
            )

            category = Category(
                name=category_data.name,
                slug=slug,
                description=category_data.description,
            )

            category = self.repository.create(category)

            self.db.commit()
            self.db.refresh(category)

            return category

        except Exception:
            self.db.rollback()
            raise

    # ======================================= 分类查询 ============================================

    # 根据ID获取分类
    def get_category(self,category_id:int)->Category:
        category = self.repository.get_by_id(category_id)
        if not category:
            raise NotFoundError("分类不存在")
        return category

    # 根据slug获取分类
    def get_category_by_slug(self,slug:str)->Category:
        category = self.repository.get_by_slug(slug)
        if not category:
            raise NotFoundError("分类不存在")
        return category

    # 获取所有分类
    def list_categories(self)->list[Category]:
        return self.repository.get_all()

    # ======================================= 更新分类 ============================================
    def update_category(self,category_id:int,category_data:CategoryUpdate)->Category:
        try:
            category = self.get_category(category_id)
            update_data = category_data.model_dump(exclude_unset=True)

            if "name" in update_data:
                new_name = update_data["name"]
                existing_category = self.repository.get_by_name(new_name)

                if existing_category and existing_category.id != category.id:
                    raise ConflictError("分类名称已存在")

                if new_name != category.name and "slug" not in update_data: # 如果名称变化且未传入slug
                    update_data["slug"] = self._generate_unique_slug(
                        name=new_name,
                        current_slug=category.slug,
                    )

            # 处理用户主动提交的slug
            if "slug" in update_data and update_data["slug"] != category.slug:
                update_data["slug"] = self._generate_unique_slug(
                    name=update_data.get("name",category.name),
                    # 前端本次提交的字段字典.get(要找的 key[], 找不到时的默认值)
                    custom_slug=update_data["slug"],
                    current_slug=category.slug,
                )

            self.repository.update(category,update_data,)

            self.db.commit()
            self.db.refresh(category)

            return category

        except Exception:
            self.db.rollback()
            raise
# ========================== 删除分类（文章保留，category_id设为NULL）===========================
    def delete_category(self,category_id:int)->None:
        try:
            category = self.repository.get_by_id(category_id)
            if not category:
                raise NotFoundError("分类不存在")

            self.repository.delete(category)

            self.db.commit()
        except Exception:
            self.db.rollback()
            raise