from fastapi import APIRouter,Depends,HTTPException,status,Response
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.modules.comments.schemas import CommentResponse
from app.modules.comments.service import CommentService

from app.modules.auth.dependencies import get_current_user
from app.modules.users.models import User
from app.modules.comments.schemas import CommentCreate

from app.modules.media.dependencies import get_media_service
from app.modules.media.service import MediaService

router = APIRouter(
    tags=["评论管理"],
)

def get_comment_service(
    db: Session = Depends(get_db),
    media_service: MediaService = Depends(get_media_service),
) -> CommentService:
    """创建评论服务对象"""

    return CommentService(
        session=db,
        media_service=media_service,
    )
# ========================================== 公开查询接口 ======================================================

@router.get(
    "/articles/{article_id}/comments",
    response_model=list[CommentResponse],
    summary="获取文章评论列表"
)
def list_comments(
    article_id: int,
    service: CommentService = Depends(get_comment_service),
):
    try:
        return service.list_comments(article_id)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )

# ========================================== 评论操作接口 ======================================================

@router.post(
    "/articles/{article_id}/comments",
    response_model=CommentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="发表评论",
)
def create_comment(
        article_id: int,
        comment_data: CommentCreate,
        current_user: User = Depends(get_current_user), #  获取当前登录用户，不要求管理员
        service: CommentService = Depends(get_comment_service),
):

    try:
        return service.create_comment(
            article_id=article_id,
            content=comment_data.content,
            current_user=current_user,
        )
    except ValueError as e:
        message = str(e)
        if message == "文章不存在":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=message,
            )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=message,
        )

@router.delete(
    "/comments/{comment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="删除评论"
)
def delete_comment(
        comment_id: int,
        current_user: User = Depends(get_current_user),
        service: CommentService = Depends(get_comment_service),
):
    try:
        service.delete_comment(
            comment_id=comment_id,
            current_user=current_user,
        )
        return Response(status_code=status.HTTP_204_NO_CONTENT)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,  # 评论不存在
            detail=str(e),
        )
    except PermissionError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,  # 评论存在，但当前用户无权删除
            detail=str(e),
        )