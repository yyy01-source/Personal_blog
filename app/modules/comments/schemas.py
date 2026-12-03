from datetime import datetime
from typing import Annotated

from pydantic import BaseModel,ConfigDict,Field,field_validator



class CommentCreate(BaseModel):
    """创建评论时的请求数据"""

    content:Annotated[
        str,
        Field(min_length=1,max_length=1000),
    ]

    # 标识本次加法题
    captcha_id: Annotated[
        str,
        Field(min_length=1, max_length=64),
    ]

    # 用户输入的计算结果
    captcha_answer: Annotated[
        str,
        Field(pattern=r"^\d{1,3}$"), # 答案只能由1~3位数字组成
    ]
    # 自定义校验器,在Pydantic做类型转换之前执行
    @field_validator("content",mode="before")
    @classmethod
    def validate_content(cls,value:str)->str:
        if isinstance(value,str):
            value = value.strip()
        return value

class CommentAuthorResponse(BaseModel):
    """评论作者的简要信息"""

    id:int
    nickname:str
    avatar_url: str | None = None

    model_config = ConfigDict(from_attributes=True)
    # 支持直接把SQL AlchemyORM对象丢给Pydantic自动序列化,从ORM模型属性读取值

class CommentResponse(BaseModel):
    """评论响应数据"""

    id:int
    content:str
    created_at:datetime
    article_id:int
    user:CommentAuthorResponse

    model_config = ConfigDict(from_attributes=True)