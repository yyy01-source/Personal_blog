from fastapi import APIRouter

router = APIRouter(
    prefix="/articles",
    tags=["文章管理"],
)