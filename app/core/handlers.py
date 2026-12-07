"""
把不同类型的异常转换成HTTP响应

项目同时有API和Web页面：

API（/api/v1/）：返回 JSON 错误响应。
Web 页面：返回 HTML 错误页面，避免浏览器直接显示 JSON。
业务异常：根据自定义异常类中的 status_code 返回对应状态码。
参数校验异常：统一处理 Pydantic/FastAPI 请求参数校验错误。
未知异常：记录服务端日志，对客户端只返回通用错误信息。
"""


import html
import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.encoders import jsonable_encoder
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.responses import HTMLResponse, JSONResponse

from app.core.exceptions import BusinessError


logger = logging.getLogger(__name__)


def is_api_request(request: Request) -> bool:
    """判断当前请求是否属于 API"""
    return request.url.path.startswith("/api/v1/")


def create_error_response(
    status_code: int,
    message: str,
    request: Request,
    headers: dict | None = None,
) :
    """根据请求类型创建统一的错误响应"""

    if is_api_request(request):
        return JSONResponse(
            status_code=status_code,
            content={"detail": message},
            headers=headers,
        )

    safe_message = html.escape(message)

    return HTMLResponse(
        status_code=status_code,
        content=f"""
        <!DOCTYPE html>
        <html lang="zh-CN">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>{status_code} - 请求处理失败</title>
            <style>
                body {{
                    font-family: sans-serif;
                    text-align: center;
                    padding: 80px 20px;
                    color: #333;
                }}
                h1 {{
                    font-size: 48px;
                    margin-bottom: 16px;
                }}
                p {{
                    color: #666;
                }}
                a {{
                    color: #2563eb;
                    text-decoration: none;
                }}
            </style>
        </head>
        <body>
            <h1>{status_code}</h1>
            <p>{safe_message}</p>
            <a href="/">返回首页</a>
        </body>
        </html>
        """,
        headers=headers,
    )


async def business_exception_handler(
    request: Request,
    exc: BusinessError,
):
    """处理自定义业务异常"""

    return create_error_response(
        status_code=exc.status_code,
        message=exc.message,
        request=request,
    )


async def http_exception_handler(
    request: Request,
    exc: StarletteHTTPException,
):
    """处理 HTTP 异常"""

    return create_error_response(
        status_code=exc.status_code,
        message=str(exc.detail),
        request=request,
        headers=exc.headers,
    )


async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
):
    """处理请求参数校验异常"""

    if is_api_request(request):
        return JSONResponse(
            status_code=422,
            content={
                "detail": jsonable_encoder(exc.errors()),
            },
        )

    return create_error_response(
        status_code=422,
        message="请求参数不符合要求，请检查提交内容。",
        request=request,
    )


async def unexpected_exception_handler(
    request: Request,
    exc: Exception,
):
    """处理未预期的系统异常"""

    logger.exception(
        "请求处理时发生未预期的异常：%s %s",
        request.method,
        request.url.path,
    )

    return create_error_response(
        status_code=500,
        message="服务器内部错误，请稍后重试。",
        request=request,
    )


def register_exception_handlers(app: FastAPI) -> None:
    """注册全局异常处理器"""

    # 告诉FastAPI：以后请求处理中，只要出现BusinessError或它的子类，就交给business_exception_handler处理
    app.add_exception_handler(
        BusinessError,
        business_exception_handler,
    )

    app.add_exception_handler(
        StarletteHTTPException,
        http_exception_handler,
    )

    app.add_exception_handler(
        RequestValidationError,
        validation_exception_handler,
    )

    app.add_exception_handler(
        Exception,
        unexpected_exception_handler,
    )
