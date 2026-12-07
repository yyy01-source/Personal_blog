"""
业务规则：创建文章时默认是草稿，发布文章时设置发布时间
业务权限：只有管理员可以创建、修改、发布和删除文章
数据协调：调用 Repository 完成数据查询和修改
事务管理：协助业务操作，成功时提交，失败时回滚
"""
import re

from sqlalchemy.orm import Session # 提交、回滚需要协调数据库事务
from pypinyin import lazy_pinyin
from datetime import datetime, timezone

from app.core.exceptions import (
NotFoundError,
ConflictError,
BusinessValidationError,
)

from app.modules import tags
from app.modules.articles.repository import ArticleRepository
from app.modules.tags.repository import TagRepository
from app.modules.categories.repository import CategoryRepository

from app.modules.articles.models import Article,ArticleStatus
from app.modules.articles.schemas import ArticleCreate,ArticleUpdate,ArticleListItem,ArticleListResponse
from app.modules.users.models import User, UserRole


class ArticleService:
    """文章业务服务层"""

    def __init__(self,db:Session):
        self.db = db
        self.repository = ArticleRepository(db)
        self.tag_repository = TagRepository(db)
        self.category_repository = CategoryRepository(db)

    def count_all(self) -> int:
        """统计全部文章数量，包含草稿"""
        return self.repository.count_all()

    def count_published(self) -> int:
        """统计已发布文章数量"""
        return self.repository.count_published()

    # 类内部使用的辅助方法，不作为主要业务接口提供给外部调用
    def _generate_unique_slug(
        self,
        title:str,
        custom_slug: str | None = None,
    )->str:
        """根据标题或自定义值生成唯一 slug"""

        source = custom_slug if custom_slug else title

        pinyin_text = "-".join(lazy_pinyin(source))

        # 转为小写，并将非字母、数字字符替换为连字符
        base_slug = re.sub(
            r"[^a-zA-Z0-9]+",
            "-",
            pinyin_text,
        ).strip("-").lower()

        # 避免标题中没有可用字符
        if not base_slug:
            base_slug = "article"

        # 检查唯一性，重复时追加数字
        slug = base_slug
        suffix = 2
        while self.repository.get_by_slug(slug) is not None:
            slug = f"{base_slug}-{suffix}"
            suffix += 1

        return slug


    def _get_tags(self,tag_ids:list[int]):
        """根据标签ID获取标签，并校验标签是否存在"""

        if len(tag_ids) != len(set(tag_ids)):
            raise BusinessValidationError("标签 ID 不能重复")
        tags = self.tag_repository.get_by_ids(tag_ids)
        if len(tags) != len(tag_ids):
            raise NotFoundError("部分标签不存在")
        return tags

    def _get_category(self,category_id:int | None):
        """根据分类ID获取分类，不存在时抛出异常"""

        if category_id is None:
            return None
        category = self.category_repository.get_by_id(category_id)
        if category is None:
            raise NotFoundError("分类不存在")
        return category


    def create_article(
        self,
        article_data: ArticleCreate,
        current_user: User,
    )->Article:
        """创建文章"""
        try:
            # 1.生成唯一slug
            slug = self._generate_unique_slug(
                title=article_data.title,
                custom_slug=article_data.slug,
            )
            # 2.自动生成summary
            summary = article_data.summary
            if not summary:
                summary = article_data.content[:200]

            # 3.创建文章对象
            tags = self._get_tags(article_data.tag_ids)
            category = self._get_category(article_data.category_id)

            article = Article(
                title=article_data.title,
                slug=slug,
                summary=summary,
                content=article_data.content,
                cover_image=article_data.cover_image,
                author_id=current_user.id, # 不能让前端传作者id,安全设计,防止越权
                status=ArticleStatus.DRAFT,
                view_count=0,
                published_at=None,

                tags=tags,
                category=category,
            )
            self.repository.create(article)
            self.db.commit()
            self.db.refresh(article)
            return article
        except Exception:
            self.db.rollback()
            raise

    def update_article(
        self,
        article_id:int,
        article_data: ArticleUpdate,
    )->Article:
        """修改文章"""
        # 1.查询文章
        try:
            article = self.repository.get_by_id(article_id)
            if not article:
                raise NotFoundError("文章不存在")

            # 2.只获取请求中实际提交的字段
            update_data = article_data.model_dump(exclude_unset=True)
            # 提取标签ID，避免将tags_ids传给Repository.update,tags是多对多关联，不能直接丢给repository.update
            tag_ids = update_data.pop("tag_ids",None)

            # 若提交分类
            if "category_id" in update_data:
                category_id = update_data.pop("category_id")   # 把 category_id 从 update_data 中取出
                article.category = self._get_category(category_id)


            # 3.若管理员提交了新slug，则检查唯一性
            if "slug" in update_data and update_data["slug"] != article.slug: # 本次提交包含slug且新slug与原来不一致
                new_slug = update_data["slug"]
                existing_article = self.repository.get_by_slug(new_slug) # 查询数据库有没有别的文章
                if existing_article:
                    raise ConflictError("该 slug 已被使用")

            # 如果本次提交了标签，则更新文章标签
            if tag_ids is not None:
                article.tags = self._get_tags(tag_ids)

            # 4.调用 Repository 更新文章
            self.repository.update(article, update_data)
            # 5.提交事务
            self.db.commit()
            # 6.刷新对象
            self.db.refresh(article)

            return article

        except Exception:
            self.db.rollback()
            raise

    def publish_article(
        self,
        article_id:int,
    )->Article:
        """发布文章"""
        try:
            # 1.查询文章
            article = self.repository.get_by_id(article_id)
            if article is None:
                raise NotFoundError("文章不存在")
            # 2.如果已经发布，不重复修改发布时间
            if article.status == ArticleStatus.PUBLISHED:
                return article
            # 3.修改文章状态
            article.status = ArticleStatus.PUBLISHED
            # 4.记录发布时间（使用UTC标准时间，避免时区混乱，前后端统一）
            article.published_at = datetime.now(timezone.utc)
            # 5.提交事务
            self.db.commit()
            # 6.刷新对象(从数据库同步更新数据到article对象，用于返回给接口)
            self.db.refresh(article)

            return article
        except Exception:
            self.db.rollback()
            raise

    def unpublish_article(self,article_id:int)->Article:
        """取消发布文章"""
        try:
            # 1.查询文章
            article = self.repository.get_by_id(article_id)
            if article is None:
                raise NotFoundError("文章不存在")
            # 2.如果已经是草稿，不需要重复处理
            if article.status == ArticleStatus.DRAFT:
                return article
            # 3.修改文章状态
            article.status = ArticleStatus.DRAFT
            # 4.清空发布时间
            article.published_at = None

            self.db.commit()
            self.db.refresh(article)

            return article
        except Exception:
            self.db.rollback()
            raise

    def delete_article(self,article_id:int)->None:
        """删除文章"""
        try:
            article = self.repository.get_by_id(article_id)
            if article is None:
                raise NotFoundError("文章不存在")
            self.repository.delete(article)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

    def get_article(
        self,
        article_id:int,
        current_user: User | None = None,
    )->Article:
        """根据文章ID获取文章详情"""

        article = self.repository.get_by_id(article_id)
        if not article:
            raise NotFoundError("文章不存在")

        is_admin = (
            current_user is not None and current_user.role == UserRole.ADMIN
        )
        # 非管理员不能查看草稿，统一返回404
        if not is_admin and article.status != ArticleStatus.PUBLISHED:
            raise NotFoundError("文章不存在")
        return article

    def get_article_by_slug(
            self,
            slug: str,
            current_user: User | None = None,
    ) -> Article:
        """根据文章 slug 获取文章详情"""

        article = self.repository.get_by_slug(slug)
        if not article:
            raise NotFoundError("文章不存在")

        is_admin = (
                current_user is not None
                and current_user.role == UserRole.ADMIN
        )

        # 非管理员不能查看草稿，统一返回404
        if not is_admin and article.status != ArticleStatus.PUBLISHED:
            raise NotFoundError("文章不存在")

        return article


    def get_article_by_id(self,article_id:int)->Article:
        """根据文章ID获取文章，不进行发布状态和访问权限过滤"""
        article = self.repository.get_by_id(article_id)
        if not article:
            raise NotFoundError("文章不存在")
        return article

    def get_published_category_counts(self) -> dict[int, int]:
        """获取每个分类下已发布文章的数量"""

        return self.repository.get_published_category_counts()

    def get_published_tag_counts(self) -> dict[int, int]:
        """获取每个标签下已发布文章的数量"""

        return self.repository.get_published_tag_counts()



    def list_articles(
        self,
        current_user: User | None = None,
        page: int = 1,
        page_size: int = 10,
        tag_id: int | None = None,
        category_id: int | None = None,
        keyword: str | None = None,
        status: ArticleStatus | None = None,
    ) -> ArticleListResponse:
        """
        获取文章分页列表

        管理员：
            查看全部文章，支持分类、标签、关键词、状态筛选

        普通用户：
            只能查看已发布文章，支持分类、标签、关键词筛选
            不允许通过状态参数查看草稿
        """

        offset = (page - 1) * page_size

        is_admin = (
            current_user is not None
            and current_user.role == UserRole.ADMIN
        )

        # 去除关键词首尾空格，空字符串视为没有关键词
        keyword = keyword.strip() if keyword else None
        if not keyword:
            keyword = None

        if is_admin:
            articles, total = self.repository.get_all_filtered(
                offset=offset,
                limit=page_size,
                category_id=category_id,
                tag_id=tag_id,
                keyword=keyword,
                status=status,
            )
        else:
            articles, total = self.repository.get_published_filtered(
                offset=offset,
                limit=page_size,
                category_id=category_id,
                tag_id=tag_id,
                keyword=keyword,
            )

        return ArticleListResponse(
            items=articles,
            total=total,
            page=page,
            page_size=page_size,
        )


    def increment_view(self,article_id:int)->None:
        """增加文章浏览量"""
        try:
            article = self.repository.get_by_id(article_id)
            if article is None:
                raise NotFoundError("文章不存在")
            # 草稿不统计浏览量
            if article.status != ArticleStatus.PUBLISHED:
                return
            # 调用Repository增加浏览量
            self.repository.increment_view(article_id)

            self.db.commit()
        except Exception:
            self.db.rollback()
            raise