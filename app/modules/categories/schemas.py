"""
系统接收和返回的数据结构
"""

from datetime import datetime

from pydantic import BaseModel,ConfigDict,Field,model_validator

# 存放公共字段
class CategoryBase(BaseModel):
    """创建分类"""

    name: str = Field(
        ..., # 表示当前字段为必填项，无默认值
        min_length=1,
        max_length=50,
        description="分类名称",
    )
    slug: str | None = Field(
        default=None,
        min_length=1,
        max_length=100,
        description="分类标识",
    )
    description: str|None = Field(
        default=None,
        max_length=255,
        description="分类描述",
    )

# create继承基类
class CategoryCreate(CategoryBase):
    pass

# Update独立写（全部可选，PATCH局部更新）
# 全部字段默认None,可选更新,name/slug不能显式传null
class CategoryUpdate(BaseModel):
    """修改分类"""

    name: str|None = Field(
        default=None,
        min_length=1,
        max_length=50,
        description="分类名称",
    )
    slug: str|None = Field(
        default=None,
        min_length=1,
        max_length=100,
        description="分类标识",
    )
    description: str|None = Field(
        default=None,
        max_length=255,
        description="分类描述",
    )
    # 后置校验器
    # model_fields_set前端显式传递的key集合，区分【不传字段】vs 【传null】
    @model_validator(mode="after")
    def validate_fields(self):
        # 1.前端不能传空对象{}，至少要改一个字段
        if not self.model_fields_set:
            raise ValueError("至少需要提供一个修改字段")
        # 2.前端显式传name/slug，不能传null
        if "name" in self.model_fields_set and self.name is None:
            raise ValueError("分类名称不能为空")
        if "slug" in self.model_fields_set and self.slug is None:
            raise ValueError("分类标识不能为空")
        return self

class CategoryResponse(CategoryBase):
    """返回分类信息"""

    id: int
    slug: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
    # 允许Pydantic模型直接接收SQLAlchemy ORM实例对象，自动读取对象属性来构造Pydantic数据（只放在Pesponse响应模型）