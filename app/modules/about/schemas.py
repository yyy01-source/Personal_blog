from datetime import datetime

from pydantic import BaseModel,ConfigDict,Field,field_validator

class AboutUpdate(BaseModel):
    """更新 About 页面请求模型(管理员提交修改时入参)"""

    content: str = Field(
        ...,
        description="About 页面 Markdown 正文",
        min_length=1,
        max_length=5000,
    )
    avatar_asset_id:int | None = Field(
        default=None,
        ge=1,
        description="头像资源ID，不传表示不修改，传null表示清除头像"
    )

    @field_validator('content') # 字段校验器
    @classmethod
    def validate_content(cls,value:str)->str:
        if not value.strip():
            raise ValueError("About 内容不能为空")
        return value

class AboutResponse(BaseModel):
    """About 页面响应模型"""
    content:str
    avatar_url:str | None
    updated_at:datetime
    model_config = ConfigDict(from_attributes=True)