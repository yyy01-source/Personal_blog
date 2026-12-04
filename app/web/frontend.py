
"""
前台页面路由

负责获取前台页面所需的数据，并交给 Jinja2 模板渲染。
"""

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.modules.articles.models import ArticleStatus
from app.modules.articles.service import ArticleService
from app.modules.categories.service import CategoryService
from app.modules.tags.service import TagService
from app.modules.comments.service import CommentService
from app.modules.auth.dependencies import get_optional_current_user
from app.modules.users.models import User, UserRole
from app.modules.about.dependencies import get_about_service
from app.modules.about.service import AboutService
from app.modules.media.service import MediaService
from app.modules.media.dependencies import get_media_service
from app.web.templates import templates
from app.web.markdown import render_markdown


router = APIRouter()


def get_current_user_avatar_url(
    current_user: User | None,
    media_service: MediaService,
) -> str | None:
    """获取当前登录用户的头像 URL。"""

    if current_user is None or current_user.avatar_asset_id is None:
        return None

    try:
        return media_service.get_image_url(
            current_user.avatar_asset_id
        )
    except ValueError:
        # 头像资源不存在或不是支持的图片时，使用默认头像
        return None


def get_current_user_template_context(
    current_user: User | None,
    media_service: MediaService | None = None,
) -> dict:
    """统一构建前台页面中的当前用户模板上下文。"""

    return {
        "current_user": current_user,

        # 当前用户是否为管理员
        "is_admin": (
            current_user is not None
            and current_user.role == UserRole.ADMIN
        ),

        "current_user_avatar_url": (
            get_current_user_avatar_url(current_user, media_service)
            if media_service is not None
            else None
        ),
    }


@router.get("/", name="home")
def home(
    request: Request,
    db: Session = Depends(get_db),
    about_service: AboutService = Depends(get_about_service),
    current_user: User | None = Depends(get_optional_current_user),
    media_service: MediaService = Depends(get_media_service),
):
    """博客首页"""

    # 获取公开文章：无论当前访问者是否为管理员，都只显示已发布文章
    article_service = ArticleService(db)

    article_data = article_service.list_articles(
        current_user=None,
        page=1,
        page_size=7,
    )

    articles = article_data.items

    featured_article = articles[0] if articles else None
    latest_articles = articles[1:] if len(articles) > 1 else []

    tag_service = TagService(db)
    tags = tag_service.list_tags()

    about = None
    try:
        about = about_service.get_about_page()
    except (RuntimeError, ValueError):
        pass

    return templates.TemplateResponse(
        request=request,
        name="frontend/index.html",
        context={
            "request": request,
            "featured_article": featured_article,
            "latest_articles": latest_articles,
            "tags": tags,
            "about": about,
            **get_current_user_template_context(
                current_user,
                media_service,
            ),
        },
    )


@router.get("/categories", name="category_list")
def category_list(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_current_user),
    media_service: MediaService = Depends(get_media_service),
):
    """分类列表页面。"""
    category_service = CategoryService(db)
    article_service = ArticleService(db)

    categories = category_service.list_categories()
    category_counts = article_service.get_published_category_counts()

    return templates.TemplateResponse(
        request=request,
        name="frontend/categories.html",
        context={
            "request": request,
            "categories": categories,
            "category_counts": category_counts,
            **get_current_user_template_context(current_user, media_service),
        },
    )


@router.get("/tags", name="tag_list")
def tag_list(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_current_user),
    media_service: MediaService = Depends(get_media_service),
):
    """标签列表页面。"""
    tag_service = TagService(db)
    article_service = ArticleService(db)

    tags = tag_service.list_tags()
    tag_counts = article_service.get_published_tag_counts()

    return templates.TemplateResponse(
        request=request,
        name="frontend/tags.html",
        context={
            "request": request,
            "tags": tags,
            "tag_counts": tag_counts,
            **get_current_user_template_context(current_user, media_service),
        },
    )



@router.get("/articles", name="article_list")
def article_list(
    request: Request,
    page: int = Query(default=1, ge=1),
    category_id: int | None = Query(default=None, ge=1),
    tag_id: int | None = Query(default=None, ge=1),
    q: str | None = None,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_current_user),
    media_service: MediaService = Depends(get_media_service),
):
    """文章列表页"""

    article_service = ArticleService(db)
    category_service = CategoryService(db)
    tag_service = TagService(db)


    article_data = article_service.list_articles(
        current_user=current_user,
        page=page,
        page_size=10,
        category_id=category_id,
        tag_id=tag_id,
        keyword=q,
    )

    categories = category_service.list_categories()
    tags = tag_service.list_tags()

    category_counts = article_service.get_published_category_counts()
    tag_counts = article_service.get_published_tag_counts()

    return templates.TemplateResponse(
        request=request,
        name="frontend/article_list.html",
        context={
            "request": request,
            "article_data": article_data,
            "articles": article_data.items,
            "categories": categories,
            "tags": tags,
            "category_counts": category_counts,
            "tag_counts": tag_counts,
            "current_page": page,
            "current_category_id": category_id,
            "current_tag_id": tag_id,
            "keyword": q or "",
            **get_current_user_template_context(
                current_user,
                media_service,
            ),
        },
    )


@router.get("/articles/{slug}", name="article_detail")
def article_detail(
    slug: str,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_current_user),
    media_service: MediaService = Depends(get_media_service),
):
    """文章详情页"""

    article_service = ArticleService(db)
    comment_service = CommentService(
        session=db,
        media_service=media_service,
    )

    # 根据 slug 获取文章，Service 会检查文章是否允许当前用户查看
    try:
        article = article_service.get_article_by_slug(
            slug=slug,
            current_user=current_user,
        )
        # 访问详情页，增加文章浏览量
        article_service.increment_view(article.id)
    except ValueError as exc:
        raise HTTPException(
            status_code=404,
            detail="文章不存在",
        ) from exc

    # 将 Markdown 正文转换为经过安全过滤的 HTML
    article_html = render_markdown(article.content)

    # 获取文章评论
    if article.status == ArticleStatus.PUBLISHED:
        comments = comment_service.list_comments(article.id, current_user=current_user)
    else:
        comments = []

    return templates.TemplateResponse(
        request=request,
        name="frontend/article_detail.html",
        context={
            "request": request,
            "article": article,
            "article_html": article_html,
            "comments": comments,
            "is_admin": (
                current_user is not None
                and current_user.role == UserRole.ADMIN
            ),
            **get_current_user_template_context(
                current_user,
                media_service,
            ),
        },
    )


@router.get("/about", name="about")
def about_page(
    request: Request,
    about_service: AboutService = Depends(get_about_service),
    current_user: User | None = Depends(get_optional_current_user),
    media_service: MediaService = Depends(get_media_service),
):
    """About 页面"""

    try:
        about = about_service.get_about_page()
    except RuntimeError as exc:
        raise HTTPException(
            status_code=503,
            detail="About 页面尚未初始化",
        ) from exc

    # 将 Markdown 正文转换为经过安全过滤的 HTML
    about_html = render_markdown(about.content)

    return templates.TemplateResponse(
        request=request,
        name="frontend/about.html",
        context={
            "request": request,
            "about": about,
            "about_html": about_html,
            **get_current_user_template_context(
                current_user,
                media_service,
            ),
        },
    )


@router.get("/login", name="login")
def login_page(
    request: Request,
    current_user: User | None = Depends(get_optional_current_user),
):
    """登录页面"""

    # 已登录用户不需要再次登录
    if current_user is not None:
        return RedirectResponse(url="/", status_code=303)

    return templates.TemplateResponse(
        request=request,
        name="frontend/login.html",
        context={
            "request": request,
            **get_current_user_template_context(current_user),
        },
    )


@router.get("/register", name="register")
def register_page(
    request: Request,
    current_user: User | None = Depends(get_optional_current_user),
):
    """注册页面"""

    # 已登录用户不需要再次注册
    if current_user is not None:
        return RedirectResponse(url="/", status_code=303)

    return templates.TemplateResponse(
        request=request,
        name="frontend/register.html",
        context={
            "request": request,
            **get_current_user_template_context(current_user),
        },
    )
