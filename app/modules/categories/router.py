
from fastapi import APIRouter, Depends, HTTPException, status,Response
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.modules.auth.dependencies import get_current_admin_user
from app.modules.users.models import User
from app.modules.categories.schemas import CategoryCreate, CategoryUpdate, CategoryResponse
from app.modules.categories.service import CategoryService

router = APIRouter(
    prefix="/categories",
    tags=["分类管理"],
)

# ========================================== 公开查询接口 ======================================================
@router.get(
    "/",
    response_model=list[CategoryResponse],
    summary="获取分类列表",
)
def list_categories(db: Session = Depends(get_db),):
    service = CategoryService(db)
    return service.list_categories()

@router.get(
    "/{category_id}",
    response_model=CategoryResponse,
    summary="根据ID获取分类"
)
def get_category(
    category_id: int,
    db: Session = Depends(get_db),
):
    service = CategoryService(db)
    return service.get_category(category_id)

@router.get(
    "/slug/{slug}",
    response_model=CategoryResponse,
    summary="根据slug获取分类",
)
def get_category_by_slug(
        slug: str,
        db: Session = Depends(get_db),
):
    service = CategoryService(db)
    return service.get_category_by_slug(slug)

# ========================================== 管理接口 ======================================================
@router.post(
    "/",
    response_model=CategoryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="创建分类"
)
def create_category(
        category_data: CategoryCreate,
        db: Session = Depends(get_db),
        current_user: User = Depends(get_current_admin_user)
):
    service = CategoryService(db)
    return service.create_category(category_data)


@router.patch(
    "/{category_id}",
    response_model=CategoryResponse,
    summary="修改分类"
)
def update_category(
        category_id: int,
        category_data: CategoryUpdate,
        db: Session = Depends(get_db),
        current_user: User = Depends(get_current_admin_user)
):
    service = CategoryService(db)
    return service.update_category(category_id, category_data)


@router.delete(
    "/{category_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="删除分类"
)
def delete_category(
        category_id: int,
        db: Session = Depends(get_db),
        current_user: User = Depends(get_current_admin_user)
):
    service = CategoryService(db)
    service.delete_category(category_id)