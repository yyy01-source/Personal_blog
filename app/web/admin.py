
"""
后台管理页面路由
处理后台页面请求
"""

from fastapi import APIRouter, Depends, Request, Query, HTTPException, Form, UploadFile, File
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy.sql.functions import current_user

from app.db.session import get_db
from app.modules.auth.dependencies import get_current_admin_user
from app.modules.users.models import User

from app.modules.articles.service import ArticleService
from app.modules.articles.schemas import ArticleUpdate,ArticleCreate

from app.modules.categories.repository import CategoryRepository
from app.modules.categories.service import CategoryService
from app.modules.categories.schemas import CategoryCreate,CategoryUpdate

from app.modules.tags.repository import TagRepository
from app.modules.tags.service import TagService
from app.modules.tags.schemas import TagCreate,TagUpdate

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

    # 统计数据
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

    try:
        service.publish_article(article_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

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

    try:
        service.unpublish_article(article_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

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

    try:
        service.delete_article(article_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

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

    try:
        service.create_article(
            article_data=article_data,
            current_user=current_admin,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return RedirectResponse(
        url="/admin/articles",
        status_code=303,
    )


# ==================== 编辑文章 ====================
@router.get("/articles/{article_id}/edit",response_class=HTMLResponse)
def admin_edit_article_page(
    article_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin_user),
    media_service: MediaService = Depends(get_media_service),
):
    """打开文章编辑页面"""
    service = ArticleService(db)

    try:
        article = service.get_article_by_id(article_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    categories = CategoryRepository(db).get_all()
    tags = TagRepository(db).get_all()

    # 获取媒体库图片，供封面选择器使用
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

    try:
        service.update_article(article_id, article_data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return RedirectResponse(url="/admin/articles", status_code=303)

# ============================================== 分类管理 ================================================
@router.get("/categories",response_class=HTMLResponse)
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
        service.create_category(category_data)
    except ValueError as e:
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
@router.get("/categories/{category_id}/edit",response_class=HTMLResponse)
def admin_edit_category_page(
        request: Request,
        category_id: int,
        db: Session = Depends(get_db),
        current_admin: User = Depends(get_current_admin_user),
):
    service = CategoryService(db)
    category = service.get_category(category_id)

    if category is None:
        raise HTTPException(status_code=404, detail="分类不存在")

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
    service = CategoryService(db)

    try:
        update_data = {
            "name": name,
            "description": description or None,
        }

        # slug 留空时不修改原 slug
        if slug.strip():
            update_data["slug"] = slug.strip()

        category_data = CategoryUpdate(**update_data)
        service.update_category(category_id, category_data)

    except ValueError as e:
        category = service.get_category(category_id)

        if category is None:
            raise HTTPException(status_code=404,detail="分类不存在")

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
    service = CategoryService(db)

    try:
        service.delete_category(category_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return RedirectResponse(url="/admin/categories", status_code=303)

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
        service.create_tag(tag_data)

    except ValueError as e:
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

    try:
        tag = service.get_tag(tag_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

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
        service.update_tag(tag_id, tag_data)

    except ValueError as e:
        try:
            tag = service.get_tag(tag_id)
        except ValueError:
            raise HTTPException(status_code=404, detail="标签不存在")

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

    try:
        service.delete_tag(tag_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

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

    try:
        service.delete_comment(
            comment_id=comment_id,
            current_user=current_admin,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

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
    # 查询当前管理员的通知列表
    notifications = service.list_notifications(current_admin.id)
    # 从当前管理员自己的通知中查找目标通知
    notification = next(
        (item for item in notifications if item.id == notification_id),
        None,
    )

    # 通知不存在或不属于当前管理员，返回404
    if notification is None:
        raise HTTPException(status_code=404, detail="通知不存在")

    # 将通知标记为已读
    service.mark_as_read(notification_id, current_admin.id)

    # 根据文章slug生成前台文章详情页地址
    target_url = f"/articles/{notification.article_slug}"

    # 如果评论还存在，定位到具体评论
    if notification.comment_id is not None:
        target_url += f"#comment-{notification.comment_id}"
    else:
        # 如果评论已删除，定位到评论区域
        target_url += "#comments"

    # 使用303跳转到文章详情页
    return RedirectResponse(url=target_url, status_code=303)

# ============================================== 媒体管理 ================================================

@router.get("/media", response_class=HTMLResponse)
def admin_media(
    request: Request,
    current_admin: User = Depends(get_current_admin_user),
    service:MediaService = Depends(get_media_service),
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
        file:UploadFile = File(...),
        current_admin: User = Depends(get_current_admin_user),
        service:MediaService = Depends(get_media_service),
):
    """管理员上传媒体图片"""
    try:
        service.upload_image(
            file=file.file,
            original_filename=file.filename,
            uploaded_by_user_id=current_admin.id,
        )
    except ValueError:
        return RedirectResponse(
            url="/admin/media?error=upload_failed",
            status_code=303,
        )
    return RedirectResponse(
        url="/admin/media?success=upload",
        status_code=303,
    )
# status_code=303：POST 之后用 GET 跳转，防止浏览器刷新页面重复提交上传

@router.post("/media/{media_id}/delete")
def admin_delete_media(
        media_id: int,
        current_admin: User = Depends(get_current_admin_user),
        service:MediaService = Depends(get_media_service),
):
    """删除媒体资源"""
    try:
        service.delete_media(media_id)
    except ValueError:
        # 资源不存在或图片正在被其他内容引用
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

    try:
        about = service.get_about_page()
    except RuntimeError as e:
        raise HTTPException(status_code=404, detail=str(e))

    # 获取媒体库图片，供头像选择器使用
    media_assets = media_service.list_media()

    return templates.TemplateResponse(
        request=request,
        name="admin/about/edit.html",
        context={
            "current_admin": current_admin,
            "about": about,
            "media_assets":media_assets,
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

    # 先构造更新数据，默认只更新 About 正文
    update_data = {
        "content": content,
    }

    # unchanged：不传 avatar_asset_id，保留原头像
    if avatar_asset_id != "unchanged":

        # clear：明确清除头像
        if avatar_asset_id == "clear":
            update_data["avatar_asset_id"] = None

        # 数字字符串：使用指定的媒体资源
        else:
            try:
                update_data["avatar_asset_id"] = int(avatar_asset_id)
            except ValueError:
                raise HTTPException(
                    status_code=400,
                    detail="无效的头像资源 ID",
                )

    try:
        # 使用 Pydantic Schema 进行数据验证
        about_data = AboutUpdate(**update_data)

        # 调用 Service 完成业务更新
        service.update_about_page(about_data)

    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=str(e),
        )
    except RuntimeError as e:
        raise HTTPException(
            status_code=404,
            detail=str(e),
        )

    # PRG 模式：POST 成功后跳转 GET，避免刷新重复提交
    return RedirectResponse(
        url="/admin/about",
        status_code=303,
    )
