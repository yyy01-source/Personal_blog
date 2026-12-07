"""
系统接收和返回的数据结构
"""
from pydantic import BaseModel, Field, model_validator, ConfigDict,field_validator
from datetime import datetime
import string

from app.modules.articles.models import ArticleStatus
from app.modules.categories.schemas import CategoryResponse
from app.modules.tags.schemas import TagResponse


def normalize_article_title(value):
    """统一校验和处理文章标题"""

    if value is None:
        return value

    if not isinstance(value, str):
        return value

    # 先检查换行符，避免首尾换行被 strip() 清除
    if "\n" in value or "\r" in value:
        raise ValueError("文章标题不能包含换行符")

    # 去除首尾空格
    value = value.strip()

    if not value:
        raise ValueError("文章标题不能为空或仅包含空格")

    # 允许字母、数字、中文、普通空格、ASCII 标点和常见中文标点
    allowed_punctuation = string.punctuation + "，。！？；：、（）【】《》“”‘’—…·"

    for char in value:
        if not (char.isalnum() or char == " " or char in allowed_punctuation):
            raise ValueError(f"文章标题包含不允许的字符：{char}")

    return value

class ArticleCreate(BaseModel):
    """创建文章请求"""

    title: str = Field(
        min_length=1,
        max_length=200,
    )
    slug: str | None = Field(
        default=None,
        max_length=255,
    )
    summary: str | None = Field(
        default=None,
        max_length=500,
    )
    content: str = Field(
        min_length=1,
    )
    cover_image: str | None = Field(
        default=None,
        max_length=255,
    )
    # 创建文章时接收标签ID
    tag_ids:list[int] = Field(
        default_factory=list,
    )
    # 创建文章时传入分类ID：文章关联指定分类
    category_id:int | None = None

    @field_validator("title", mode="before")
    @classmethod
    def validate_title(cls, value):
        return normalize_article_title(value)

class ArticleUpdate(BaseModel):
    """修改文章请求"""

    title: str | None = Field(
        default=None,
        min_length=1,
        max_length=200,
    )
    slug: str | None = Field(
        default=None,
        min_length=1,
        max_length=255,
    )
    summary: str | None = Field(
        default=None,
        max_length=500,
    )
    content: str | None = Field(
        default=None,
        max_length=50000,
    )
    cover_image: str | None = Field(
        default=None,
        max_length=255,
    )
    # 修改文章时接收标签ID
    tag_ids:list[int] | None = Field(default=None)

    category_id: int | None = None

    @field_validator("title", mode="before")# 告诉Pydantic需要验证的字段
    @classmethod # 声明这是一个类方法
    def validate_title(cls, value):
        return normalize_article_title(value)  #把 Pydantic 传进来的标题交给我们之前编写的公共函数处理

    @model_validator(mode="after")  # 后置校验器，等所有字典基础校验完成之后再执行这个函数
    def validate_non_nullable_fields(self):
        """不允许将数据库中非空字段显示修改为None"""
        for field_name in ("title", "slug", "content"):
            if(
                # self.model_fields_set:前端实际传过来的字段集合
                field_name in self.model_fields_set and getattr(self, field_name) is None
            ):
                raise ValueError(f"{field_name} 不能为空")

        return self

    @field_validator("tag_ids") # 告诉Pydantic需要验证的字段
    @classmethod # 声明这是一个类方法
    def validate_tag_ids(cls, value):
        if value is None:
            raise ValueError("tag_ids 不能为 null")
        return value

class ArticleResponse(BaseModel):
    """文章详情响应"""

    model_config = ConfigDict(from_attributes=True)
    # 支持把SQLAlchemy ORM模型对象丢给这个Schema，自动读取属性

    id:int
    title: str
    slug: str
    summary: str | None
    content: str
    cover_image: str | None
    view_count: int
    status: ArticleStatus
    author_id: int
    published_at: datetime | None
    created_at: datetime | None
    updated_at: datetime | None

    tags: list[TagResponse] = Field(default_factory=list)

    category_id: int | None
    category: CategoryResponse | None

class ArticleListItem(BaseModel):
    """文章列表中的单篇文章"""

    model_config = ConfigDict(from_attributes=True)

    id:int
    title: str
    slug: str
    summary: str | None
    cover_image: str | None
    view_count: int
    status: ArticleStatus
    author_id: int
    published_at: datetime | None
    created_at: datetime

    tags:list[TagResponse] = Field(default_factory=list)

    category_id: int | None
    category: CategoryResponse | None

class ArticleListResponse(BaseModel):
    """文章列表分页响应"""

    items: list[ArticleListItem]    # 当前页的文章列表
    total: int                      # 符合查询条件的文章总数
    page: int                       # 当前页码
    page_size: int                  # 每页文章数

