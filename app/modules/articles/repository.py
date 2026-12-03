"""
数据访问，只负责按照传入条件查询数据，
最终决定调用哪种查询、用户是否有权限，仍然由Service负责
将不同的数据访问操作封装成具有明确语义的方法
"""

from sqlalchemy import select,update as sql_update,func,or_
from sqlalchemy.orm import Session,selectinload

from app.modules.articles.models import Article,ArticleStatus
from app.modules.tags.models import Tag

class ArticleRepository:
    """文章数据访问层"""

    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, article_id: int) -> Article | None:
        """根据文章 ID 查询文章"""
        stmt = (
            select(Article)
            .options(
                selectinload(Article.tags),
                selectinload(Article.category),
            )
            .where(Article.id == article_id)
        )
        return self.db.execute(stmt).scalar()

    def get_by_slug(self, slug: str) -> Article | None:
        """根据文章 slug 查询文章"""
        stmt = (
            select(Article)
            .options(
                selectinload(Article.tags),
                selectinload(Article.category),
            )
            .where(Article.slug == slug)
        )
        return self.db.execute(stmt).scalar()

    def get_published(self)->list[Article]:
        """查询所有已发布文章"""
        stmt = (
            select(Article)
            .options(
                selectinload(Article.tags),
                selectinload(Article.category),
            )
            .where(Article.status == ArticleStatus.PUBLISHED)
            .order_by(Article.published_at.desc())
        )
        return list(self.db.execute(stmt).scalars().all())

    def get_all(self)->list[Article]:
        """查询全部文章，包括草稿"""
        stmt = (
            select(Article)
            .options(
                selectinload(Article.tags),
                selectinload(Article.category),
            )
            .order_by(Article.published_at.desc())
        )
        return list(self.db.execute(stmt).scalars().all())

# ============================================ 数量统计 ============================================
    def get_published_category_counts(self) -> dict[int, int]:
        """统计每个分类下已发布文章的数量"""

        statement = (
            select(
                Article.category_id,
                func.count(Article.id),
            )
            .where(
                Article.status == ArticleStatus.PUBLISHED,
                Article.category_id.is_not(None),
            )
            .group_by(Article.category_id)
        )

        rows = self.db.execute(statement).all()

        return {
            category_id: count
            for category_id, count in rows
        }

    # 标签统计通过Article.tags关系JOIN中间表，不会把草稿计入数量
    def get_published_tag_counts(self) -> dict[int, int]:
        """统计每个标签下已发布文章的数量"""

        statement = (
            select(
                Tag.id,
                func.count(Article.id),
            )
            .select_from(Article)
            .join(Article.tags)
            .where(
                Article.status == ArticleStatus.PUBLISHED,
            )
            .group_by(Tag.id)
        )

        rows = self.db.execute(statement).all()

        return {
            tag_id: count
            for tag_id, count in rows
        }




# ============================================ 文章筛选查询 ============================================

    def get_published_filtered(
            self,
            offset: int,
            limit: int,
            category_id: int | None = None,
            tag_id: int | None = None,
            keyword:str | None = None,
    )->tuple[list[Article], int]:
        """
        根据分类和标签 分页查询【已发布】文章
        分类和标签同时传入时，采用 AND 关系
        只传入一个时，则按照对应条件筛选
        两者都不传入时，查询全部已发布文章
        关键词匹配标题、摘要或正文，采用 OR 关系
        """

        # 列表存放查询条件
        conditions = [
            Article.status == ArticleStatus.PUBLISHED,
        ]
        if category_id is not None:
            conditions.append(Article.category_id == category_id)
        if tag_id is not None:
            conditions.append(Article.tags.any(id=tag_id))

        # 关键词搜索：标题、摘要、正文任意一个匹配即可
        if keyword:
            conditions.append(
                or_(
                    Article.title.contains(keyword),
                    Article.summary.contains(keyword),
                    Article.content.contains(keyword),
                )
            )

        # 统计符合筛选条件的文章总数
        count_statement = (
            select(func.count(Article.id.distinct()))
            .where(*conditions)
        )
        total = self.db.execute(count_statement).scalar_one()

        # 查询当前页文章
        statement = (
            select(Article)
            .where(*conditions)
            .options(
                selectinload(Article.tags),
                selectinload(Article.category),
            )
            .order_by(Article.published_at.desc())
            .offset(offset)
            .limit(limit)
        )
        articles = list(
            self.db.execute(statement).scalars().all()
        )
        return articles, total

    def get_all_filtered(
            self,
            offset: int,
            limit: int,
            category_id: int | None = None,
            tag_id: int | None = None,
            keyword: str | None = None,
            status: ArticleStatus | None = None,
    ) -> tuple[list[Article], int]:
        """
        管理员：分页查询全部文章
        支持分类、标签、关键词、文章状态筛选
        所有筛选条件可以组合使用
        """

        conditions = []

        if category_id is not None:
            conditions.append(Article.category_id == category_id)

        if tag_id is not None:
            conditions.append(Article.tags.any(id=tag_id))

        if keyword:
            conditions.append(
                or_(
                    Article.title.contains(keyword),
                    Article.summary.contains(keyword),
                    Article.content.contains(keyword),
                )
            )

        if status is not None:
            conditions.append(Article.status == status)

        count_statement = (
            select(func.count(Article.id.distinct()))
            .where(*conditions)
        )
        total = self.db.execute(count_statement).scalar_one()

        statement = (
            select(Article)
            .where(*conditions)
            .options(
                selectinload(Article.tags),
                selectinload(Article.category),
            )
            .order_by(
                Article.created_at.desc(),
                Article.id.desc(),
            )
            .offset(offset)
            .limit(limit)
        )

        articles = list(
            self.db.execute(statement).scalars().all()
        )

        return articles, total


    def create( self, article:Article)->Article:
        """新增文章"""
        self.db.add(article)
        self.db.flush()
        return article

    def update(self, article:Article,update_data:dict)->Article:
        """更新文章"""
        for field,value in update_data.items():
            setattr(article, field, value)
            # setatte():python内置函数，用于动态设置对象属性，相当于 article.field=value
        self.db.flush()
        return article

    def delete(self, article:Article)->None:
        """删除文章"""
        self.db.delete(article)
        self.db.flush()

    def increment_view(self,article_id:int)->None:
        """增加文章浏览量"""
        stmt = (
            sql_update(Article)
            .where(Article.id == article_id)
            .values(view_count=Article.view_count + 1)
        )
        # 数据库直接在原有数值上+1，不需要python先读取再计算
        self.db.execute(stmt)

    def count_published(self)->int:
        """统计已发布文章数量"""
        stmt = (
            select(func.count())
            .select_from(Article)
            .where(Article.status == ArticleStatus.PUBLISHED)
        )
        return self.db.execute(stmt).scalar() or 0

    def count_all(self)->int:
        """统计全部文章数量，包括草稿"""
        stmt = (
            select(func.count())
            .select_from(Article)
        )
        return self.db.execute(stmt).scalar() or 0


    # 注：offset是数据库查询需要的草书，page和page_size是分页请求参数，后续由Service计算offset，再将offset和page_size传给Repository