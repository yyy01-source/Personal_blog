"""
后台管理页面路由

处理后台页面请求
"""

from fastapi import (
    APIRouter,
    Depends,
    Request,
    Query,
    HTTPException,
    Form,
    UploadFile,
    File,
)
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.core.exceptions import (
    BusinessError,
    BusinessValidationError,
    ConflictError,
)
from app.modules.auth.dependencies import get_current_admin_user
from app.modules.users.models import User

from app.modules.articles.service import ArticleService
from app.modules.articles.schemas import ArticleUpdate, ArticleCreate

from app.modules.categories.repository import CategoryRepository
from app.modules.categories.service import CategoryService
from app.modules.categories.schemas import CategoryCreate, CategoryUpdate

from app.modules.tags.repository import TagRepository
from app.modules.tags.service import TagService
from app.modules.tags.schemas import TagCreate, TagUpdate

from app.modules.comments.service import CommentService
from app.modules.notifications.service import NotificationService

from app.modules.media.service import MediaService
from app.modules.media.dependencies import get_media_service

from app.modules.about.dependencies import get_about_service
from app.modules.about.service import AboutService
from app.modules.about.schemas import AboutUpdate


router = APIRouter(
    prefix="/admin",
    tags=["后台管理页面"],
)

templates = Jinja2Templates(directory="app/templates")


# ============================================== 后台仪表盘 ================================================

@router.get("/", response_class=HTMLResponse)
def admin_dashboard(
    request: Request,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin_user),
):
    """后台仪表盘路由"""

    article_service = ArticleService(db)
    comment_service = CommentService(db)
    notification_service = NotificationService(db)

    article_count = article_service.count_all()
    published_article_count = article_service.count_published()
    comment_count = comment_service.count_all()
    unread_notification_count = (
        notification_service.get_unread_count(current_admin.id).unread_count
    )

    return templates.TemplateResponse(
        request=request,
        name="admin/dashboard.html",
        context={
            "current_admin": current_admin,
            "article_count": article_count,
            "published_article_count": published_article_count,
            "comment_count": comment_count,
            "unread_notification_count": unread_notification_count,
        },
    )


# ============================================== 文章管理 ================================================

@router.get("/articles", response_class=HTMLResponse)
def admin_articles(
    request: Request,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin_user),
):
    """文章列表路由"""

    service = ArticleService(db)

    articles = service.list_articles(
        current_user=current_admin,
        page=page,
        page_size=page_size,
    )

    return templates.TemplateResponse(
        request=request,
        name="admin/articles/list.html",
        context={
            "current_admin": current_admin,
            "articles": articles,
        },
    )


@router.post("/articles/{article_id}/publish")
def admin_publish_article(
    article_id: int,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin_user),
):
    """发表文章"""

    service = ArticleService(db)
    service.publish_article(article_id)

    return RedirectResponse(
        url="/admin/articles",
        status_code=303,
    )


@router.post("/articles/{article_id}/unpublish")
def admin_unpublish_article(
    article_id: int,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin_user),
):
    """撤回文章"""

    service = ArticleService(db)
    service.unpublish_article(article_id)

    return RedirectResponse(
        url="/admin/articles",
        status_code=303,
    )


@router.post("/articles/{article_id}/delete")
def delete_article(
    article_id: int,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin_user),
):
    """删除文章"""

    service = ArticleService(db)
    service.delete_article(article_id)

    return RedirectResponse(
        url="/admin/articles",
        status_code=303,
    )


# ==================== 新建文章 ====================

@router.get("/articles/new", response_class=HTMLResponse)
def admin_new_article_page(
    request: Request,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin_user),
    media_service: MediaService = Depends(get_media_service),
):
    """打开新建文章页面"""

    categories = CategoryRepository(db).get_all()
    tags = TagRepository(db).get_all()
    media_assets = media_service.list_media()

    return templates.TemplateResponse(
        request=request,
        name="admin/articles/new.html",
        context={
            "current_admin": current_admin,
            "categories": categories,
            "tags": tags,
            "media_assets": media_assets,
        },
    )


@router.post("/articles/new")
def admin_create_article(
    title: str = Form(...),
    slug: str = Form(""),
    summary: str = Form(""),
    content: str = Form(...),
    cover_image: str = Form(""),
    category_id: int = Form(0),
    tag_ids: list[int] = Form(default=[]),
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin_user),
):
    """提交新建文章表单"""

    service = ArticleService(db)

    article_data = ArticleCreate(
        title=title,
        slug=slug or None,
        summary=summary or None,
        content=content,
        cover_image=cover_image or None,
        category_id=category_id or None,
        tag_ids=tag_ids,
    )

    service.create_article(
        article_data=article_data,
        current_user=current_admin,
    )

    return RedirectResponse(
        url="/admin/articles",
        status_code=303,
    )


# ==================== 编辑文章 ====================

@router.get("/articles/{article_id}/edit", response_class=HTMLResponse)
def admin_edit_article_page(
    article_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin_user),
    media_service: MediaService = Depends(get_media_service),
):
    """打开文章编辑页面"""

    service = ArticleService(db)
    article = service.get_article_by_id(article_id)

    categories = CategoryRepository(db).get_all()
    tags = TagRepository(db).get_all()
    media_assets = media_service.list_media()

    return templates.TemplateResponse(
        request=request,
        name="admin/articles/edit.html",
        context={
            "current_admin": current_admin,
            "article": article,
            "categories": categories,
            "tags": tags,
            "media_assets": media_assets,
        },
    )


@router.post("/articles/{article_id}/edit")
def admin_update_article(
    article_id: int,
    title: str = Form(...),
    slug: str = Form(...),
    summary: str = Form(""),
    content: str = Form(...),
    cover_image: str = Form(""),
    category_id: int = Form(0),
    tag_ids: list[int] = Form([]),
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin_user),
):
    """提交文章编辑表单"""

    service = ArticleService(db)

    article_data = ArticleUpdate(
        title=title,
        slug=slug,
        summary=summary or None,
        content=content,
        cover_image=cover_image or None,
        category_id=category_id or None,
        tag_ids=tag_ids,
    )

    service.update_article(article_id, article_data)

    return RedirectResponse(
        url="/admin/articles",
        status_code=303,
    )


# ============================================== 分类管理 ================================================

@router.get("/categories", response_class=HTMLResponse)
def admin_categories(
    request: Request,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin_user),
):
    """分类管理页面"""

    service = CategoryService(db)
    categories = service.list_categories()

    return templates.TemplateResponse(
        request=request,
        name="admin/categories/list.html",
        context={
            "current_admin": current_admin,
            "categories": categories,
        },
    )


@router.post("/categories/create")
def admin_create_category(
    request: Request,
    name: str = Form(...),
    slug: str = Form(""),
    description: str = Form(""),
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin_user),
):
    """创建分类"""

    service = CategoryService(db)

    try:
        category_data = CategoryCreate(
            name=name,
            slug=slug or None,
            description=description or None,
        )
    except ValidationError as e:
        categories = service.list_categories()

        return templates.TemplateResponse(
            request=request,
            name="admin/categories/list.html",
            context={
                "current_admin": current_admin,
                "categories": categories,
                "error": str(e),
            },
            status_code=400,
        )

    try:
        service.create_category(category_data)
    except (BusinessValidationError, ConflictError) as e:
        categories = service.list_categories()

        return templates.TemplateResponse(
            request=request,
            name="admin/categories/list.html",
            context={
                "current_admin": current_admin,
                "categories": categories,
                "error": str(e),
            },
            status_code=400,
        )

    return RedirectResponse(
        url="/admin/categories",
        status_code=303,
    )


# ==================== 分类编辑 ====================

@router.get("/categories/{category_id}/edit", response_class=HTMLResponse)
def admin_edit_category_page(
    request: Request,
    category_id: int,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin_user),
):
    """打开分类编辑页面"""

    service = CategoryService(db)
    category = service.get_category(category_id)

    return templates.TemplateResponse(
        request=request,
        name="admin/categories/edit.html",
        context={
            "current_admin": current_admin,
            "category": category,
        },
    )


@router.post("/categories/{category_id}/edit")
def admin_edit_category(
    request: Request,
    category_id: int,
    name: str = Form(...),
    slug: str = Form(""),
    description: str = Form(""),
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin_user),
):
    """提交分类编辑表单"""

    service = CategoryService(db)

    update_data = {
        "name": name,
        "description": description or None,
    }

    if slug.strip():
        update_data["slug"] = slug.strip()

    try:
        category_data = CategoryUpdate(**update_data)
    except ValidationError as e:
        category = service.get_category(category_id)

        return templates.TemplateResponse(
            request=request,
            name="admin/categories/edit.html",
            context={
                "current_admin": current_admin,
                "category": category,
                "error": str(e),
            },
            status_code=400,
        )

    try:
        service.update_category(category_id, category_data)
    except (BusinessValidationError, ConflictError) as e:
        category = service.get_category(category_id)

        return templates.TemplateResponse(
            request=request,
            name="admin/categories/edit.html",
            context={
                "current_admin": current_admin,
                "category": category,
                "error": str(e),
            },
            status_code=400,
        )

    return RedirectResponse(
        url="/admin/categories",
        status_code=303,
    )


# ==================== 分类删除 ====================

@router.post("/categories/{category_id}/delete")
def admin_delete_category(
    category_id: int,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin_user),
):
    """删除分类"""

    service = CategoryService(db)
    service.delete_category(category_id)

    return RedirectResponse(
        url="/admin/categories",
        status_code=303,
    )


# ============================================== 标签管理 ================================================

@router.get("/tags", response_class=HTMLResponse)
def admin_tags(
    request: Request,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin_user),
):
    """标签管理页面"""

    service = TagService(db)
    tags = service.list_tags()

    return templates.TemplateResponse(
        request=request,
        name="admin/tags/list.html",
        context={
            "current_admin": current_admin,
            "tags": tags,
        },
    )


@router.post("/tags/create")
def admin_create_tag(
    request: Request,
    name: str = Form(...),
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin_user),
):
    """创建标签"""

    service = TagService(db)

    try:
        tag_data = TagCreate(name=name)
    except ValidationError as e:
        tags = service.list_tags()

        return templates.TemplateResponse(
            request=request,
            name="admin/tags/list.html",
            context={
                "current_admin": current_admin,
                "tags": tags,
                "error": str(e),
            },
            status_code=400,
        )

    try:
        service.create_tag(tag_data)
    except (BusinessValidationError, ConflictError) as e:
        tags = service.list_tags()

        return templates.TemplateResponse(
            request=request,
            name="admin/tags/list.html",
            context={
                "current_admin": current_admin,
                "tags": tags,
                "error": str(e),
            },
            status_code=400,
        )

    return RedirectResponse(
        url="/admin/tags",
        status_code=303,
    )


# ==================== 标签编辑 ====================

@router.get("/tags/{tag_id}/edit", response_class=HTMLResponse)
def admin_edit_tag_page(
    request: Request,
    tag_id: int,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin_user),
):
    """打开标签编辑页面"""

    service = TagService(db)
    tag = service.get_tag(tag_id)

    return templates.TemplateResponse(
        request=request,
        name="admin/tags/edit.html",
        context={
            "current_admin": current_admin,
            "tag": tag,
        },
    )


@router.post("/tags/{tag_id}/edit")
def admin_update_tag(
    request: Request,
    tag_id: int,
    name: str = Form(...),
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin_user),
):
    """提交标签编辑表单"""

    service = TagService(db)

    try:
        tag_data = TagUpdate(name=name)
    except ValidationError as e:
        tag = service.get_tag(tag_id)

        return templates.TemplateResponse(
            request=request,
            name="admin/tags/edit.html",
            context={
                "current_admin": current_admin,
                "tag": tag,
                "form_data": {"name": name},
                "error": str(e),
            },
            status_code=400,
        )

    try:
        service.update_tag(tag_id, tag_data)
    except (BusinessValidationError, ConflictError) as e:
        tag = service.get_tag(tag_id)

        return templates.TemplateResponse(
            request=request,
            name="admin/tags/edit.html",
            context={
                "current_admin": current_admin,
                "tag": tag,
                "form_data": {"name": name},
                "error": str(e),
            },
            status_code=400,
        )

    return RedirectResponse(
        url="/admin/tags",
        status_code=303,
    )


# ==================== 标签删除 ====================

@router.post("/tags/{tag_id}/delete")
def admin_delete_tag(
    tag_id: int,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin_user),
):
    """删除标签"""

    service = TagService(db)
    service.delete_tag(tag_id)

    return RedirectResponse(
        url="/admin/tags",
        status_code=303,
    )


# ============================================== 评论管理 ================================================

@router.get("/comments", response_class=HTMLResponse)
def admin_comments(
    request: Request,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin_user),
):
    """后台评论列表"""

    service = CommentService(db)
    comments = service.list_all_comments()

    return templates.TemplateResponse(
        request=request,
        name="admin/comments/list.html",
        context={
            "current_admin": current_admin,
            "comments": comments,
        },
    )


@router.post("/comments/{comment_id}/delete")
def admin_delete_comment(
    comment_id: int,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin_user),
):
    """管理员删除评论"""

    service = CommentService(db)

    service.delete_comment(
        comment_id=comment_id,
        current_user=current_admin,
    )

    return RedirectResponse(
        url="/admin/comments",
        status_code=303,
    )


# ============================================== 通知管理 ================================================

@router.get("/notifications", response_class=HTMLResponse)
def admin_notifications(
    request: Request,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin_user),
):
    """通知列表路由"""

    service = NotificationService(db)
    notifications = service.list_notifications(current_admin.id)
    unread_count = service.get_unread_count(current_admin.id).unread_count

    return templates.TemplateResponse(
        request=request,
        name="admin/notifications/list.html",
        context={
            "current_admin": current_admin,
            "notifications": notifications,
            "unread_count": unread_count,
        },
    )


@router.get("/notifications/{notification_id}/open")
def admin_open_notification(
    notification_id: int,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin_user),
):
    """打开通知路由"""

    service = NotificationService(db)
    notifications = service.list_notifications(current_admin.id)

    notification = next(
        (item for item in notifications if item.id == notification_id),
        None,
    )

    if notification is None:
        raise HTTPException(
            status_code=404,
            detail="通知不存在",
        )

    service.mark_as_read(notification_id, current_admin.id)

    target_url = f"/articles/{notification.article_slug}"

    if notification.comment_id is not None:
        target_url += f"#comment-{notification.comment_id}"
    else:
        target_url += "#comments"

    return RedirectResponse(
        url=target_url,
        status_code=303,
    )


# ============================================== 媒体管理 ================================================

@router.get("/media", response_class=HTMLResponse)
def admin_media(
    request: Request,
    current_admin: User = Depends(get_current_admin_user),
    service: MediaService = Depends(get_media_service),
):
    """媒体库管理页面"""

    media_assets = service.list_media()

    return templates.TemplateResponse(
        request=request,
        name="admin/media/list.html",
        context={
            "current_admin": current_admin,
            "media_assets": media_assets,
        },
    )


@router.post("/media/upload")
def admin_upload_media(
    file: UploadFile = File(...),
    current_admin: User = Depends(get_current_admin_user),
    service: MediaService = Depends(get_media_service),
):
    """管理员上传媒体图片"""

    try:
        service.upload_image(
            file=file.file,
            original_filename=file.filename,
            uploaded_by_user_id=current_admin.id,
        )
    except BusinessError:
        return RedirectResponse(
            url="/admin/media?error=upload_failed",
            status_code=303,
        )

    return RedirectResponse(
        url="/admin/media?success=upload",
        status_code=303,
    )


@router.post("/media/{media_id}/delete")
def admin_delete_media(
    media_id: int,
    current_admin: User = Depends(get_current_admin_user),
    service: MediaService = Depends(get_media_service),
):
    """删除媒体资源"""

    try:
        service.delete_media(media_id)
    except BusinessError:
        return RedirectResponse(
            url="/admin/media?error=delete_failed",
            status_code=303,
        )

    return RedirectResponse(
        url="/admin/media?success=delete",
        status_code=303,
    )


# ============================================== About 管理 ================================================

@router.get("/about", response_class=HTMLResponse)
def admin_about(
    request: Request,
    current_admin: User = Depends(get_current_admin_user),
    service: AboutService = Depends(get_about_service),
    media_service: MediaService = Depends(get_media_service),
):
    """About 页面管理路由"""

    about = service.get_about_page()
    media_assets = media_service.list_media()

    return templates.TemplateResponse(
        request=request,
        name="admin/about/edit.html",
        context={
            "current_admin": current_admin,
            "about": about,
            "media_assets": media_assets,
        },
    )


@router.post("/about")
def admin_update_about(
    content: str = Form(...),
    avatar_asset_id: str = Form("unchanged"),
    current_admin: User = Depends(get_current_admin_user),
    service: AboutService = Depends(get_about_service),
):
    """提交 About 页面编辑表单"""

    update_data = {
        "content": content,
    }

    if avatar_asset_id != "unchanged":

        if avatar_asset_id == "clear":
            update_data["avatar_asset_id"] = None

        else:
            try:
                update_data["avatar_asset_id"] = int(avatar_asset_id)
            except ValueError:
                raise HTTPException(
                    status_code=400,
                    detail="无效的头像资源 ID",
                )

    try:
        about_data = AboutUpdate(**update_data)
    except ValidationError as e:
        raise HTTPException(
            status_code=400,
            detail=str(e),
        )

    service.update_about_page(about_data)

    return RedirectResponse(
        url="/admin/about",
        status_code=303,
    )