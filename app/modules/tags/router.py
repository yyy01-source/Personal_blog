from fastapi import Depends, FastAPI, HTTPException, status, Response, APIRouter
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.modules.auth.dependencies import get_current_admin_user
from app.modules.users.models import User
from app.modules.tags.schemas import TagCreate, TagUpdate, TagResponse
from app.modules.tags.service import TagService

router = APIRouter(
    prefix="/tags",
    tags=["标签管理"],
)

# ========================================== 公开查询接口 ======================================================
@router.get(
    "/",
    response_model=list[TagResponse],
    summary="获取标签列表",
)
def list_tags(db: Session = Depends(get_db)):
    service = TagService(db)
    return service.list_tags()

@router.get(
    "/{tag_id}",
    response_model=TagResponse,
    summary="根据ID获取标签",
)
def get_tag(tag_id: int, db: Session = Depends(get_db)):
    service = TagService(db)
    try:
        return service.get_tag(tag_id)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )

# ========================================== 管理接口 ======================================================
@router.post(
    "/",
    status_code=status.HTTP_201_CREATED,
    summary="创建标签",
    response_model=TagResponse,
)
def create_tag(
        tag_data: TagCreate,
        db: Session = Depends(get_db),
        current_user: User = Depends(get_current_admin_user),
):
    service = TagService(db)
    try:
        return service.create_tag(tag_data)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e),
        )

@router.patch(
    "/{tag_id}",
    response_model=TagResponse,
    summary="修改标签",
)
def update_tag(
        tag_id: int,
        tag_data: TagUpdate,
        db: Session = Depends(get_db),
        current_user: User = Depends(get_current_admin_user),
):
    service = TagService(db)
    try:
        return service.update_tag(tag_id, tag_data)
    except ValueError as e:
        message = str(e)
        if message == "标签不存在":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=message,
            )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=message,
        )

@router.delete(
    "/{tag_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="删除标签",
)
def delete_tag(
        tag_id: int,
        db: Session = Depends(get_db),
        current_user: User = Depends(get_current_admin_user),
):
    service = TagService(db)
    try:
        service.delete_tag(tag_id)
        return Response(status_code=status.HTTP_204_NO_CONTENT)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )