"""系统接受和返回的数据结构"""

from datetime import datetime

from pydantic import BaseModel,ConfigDict,Field,model_validator

# 公共字段
class TagBase(BaseModel):
    """标签公共字段"""

    name:str = Field(
        ...,
        min_length=1,
        max_length=50,
        description="标签名称",
    )

# 创建标签
class TagCreate(TagBase):
    pass

# 更新标签（PATCH 局部更新）
class TagUpdate(BaseModel):
    """修改标签"""

    name:str | None = Field(
        default=None,
        min_length=1,
        max_length=50,
        description="标签名称",
    )

    @model_validator(mode="after")
    def validate_fields(self):
        # 至少提供一个修改字段
        if not self.model_fields_set:
            raise ValueError("至少需要提供一个修改字段")

        # 显示传递 name 时不能为null（数据库：null python：none）
        if "name" in self.model_fields_set and self.name is None:
            raise ValueError("标签名称不能为空")

        return self

class TagResponse(TagBase):
    """返回标签信息"""
    id:int
    created_at:datetime
    updated_at:datetime
    model_config = ConfigDict(from_attributes=True)