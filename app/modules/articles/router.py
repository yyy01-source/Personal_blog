from fastapi import APIRouter, Depends, HTTPException,Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.modules.articles.models import ArticleStatus
from app.modules.articles.service import ArticleService
from app.modules.articles.schemas import ArticleResponse,ArticleListResponse,ArticleCreate,ArticleUpdate
from app.modules.auth.dependencies import get_current_user, get_current_admin_user, get_optional_current_user
from app.modules.users.models import User

router = APIRouter(
    prefix="/articles",
    tags=["文章管理"],
)
# ========================================== 查询接口 ======================================================
@router.get("/", response_model=ArticleListResponse)
def list_articles(
        db: Session = Depends(get_db),
        page: int = Query(default=1, ge=1),
        page_size: int = Query(default=10, ge=1, le=100),
        tag_id: int | None = Query(default=None, ge=1),
        category_id: int | None = Query(default=None, ge=1),
        keyword: str | None = Query(default=None),
        status: ArticleStatus | None = Query(default=None),
        current_user: User | None = Depends(get_optional_current_user),
        # Auth负责识别身份 Router负责接收依赖并传递参数 Service负责业务权限和文章可见性判断
):
    service = ArticleService(db)

    # Router把依赖返回的current_user传给Service
    return service.list_articles(
        current_user=current_user,
        page=page,
        page_size=page_size,
        tag_id=tag_id,
        category_id=category_id,
        keyword=keyword,
        status=status,
    )

@router.get("/{article_id}", response_model=ArticleResponse)
def get_article(
        article_id: int,
        current_user: User | None = Depends(get_optional_current_user),
        db: Session = Depends(get_db),
):
    service = ArticleService(db)
    try:
        return service.get_article(article_id=article_id, current_user=current_user,)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

# ========================================== 文章管理接口 ======================================================
@router.post("/", response_model=ArticleResponse,status_code=201)
def create_article(
        article_data: ArticleCreate,
        current_user: User = Depends(get_current_admin_user),
        db: Session = Depends(get_db),
):
    service = ArticleService(db)
    try:
        return service.create_article(
            article_data=article_data,
            current_user=current_user,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.put("/{article_id}", response_model=ArticleResponse)
def update_article(
        article_id: int,
        article_data: ArticleUpdate,
        current_user: User = Depends(get_current_admin_user),
        db: Session = Depends(get_db),
):
    service = ArticleService(db)
    try:
        return service.update_article(article_id, article_data)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.post("/{article_id}/publish", response_model=ArticleResponse)
def publish_article(
        article_id: int,
        current_user: User = Depends(get_current_admin_user),
        db: Session = Depends(get_db),
):
    service = ArticleService(db)
    try:
        return service.publish_article(article_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.post("/{article_id}/unpublish", response_model=ArticleResponse)
def unpublish_article(
        article_id: int,
        current_user: User = Depends(get_current_admin_user),
        db: Session = Depends(get_db),
):
    service = ArticleService(db)
    try:
        return service.unpublish_article(article_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.delete("/{article_id}", status_code=204)
def delete_article(
        article_id: int,
        current_user: User = Depends(get_current_admin_user),
        db: Session = Depends(get_db),
):
    service = ArticleService(db)
    try:
        service.delete_article(article_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

"""
current_user: User = Depends(get_current_admin_user)
未登录：401
已登录但不是 ADMIN：403
ADMIN：允许访问
(权限统一交给认证依赖处理，ArticleService不需要重复判断管理员身份)
"""