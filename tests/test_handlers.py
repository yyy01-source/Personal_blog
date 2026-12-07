
"""测试全局异常处理器"""

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.core.exceptions import (
    BusinessValidationError,
    NotFoundError,
)
from app.core.handlers import register_exception_handlers


class TestPayload(BaseModel):
    name: str


@pytest.fixture
def handler_client():
    """创建注册了全局异常处理器的独立测试客户端"""

    test_app = FastAPI()
    register_exception_handlers(test_app)

    @test_app.get("/api/v1/business-error")
    async def api_business_error():
        raise NotFoundError("文章不存在")

    @test_app.get("/web/business-error")
    async def web_business_error():
        raise BusinessValidationError("文章标题不符合要求")

    @test_app.get("/api/v1/http-error")
    async def api_http_error():
        raise HTTPException(
            status_code=401,
            detail="请先登录",
            headers={"WWW-Authenticate": "Bearer"},
        )

    @test_app.post("/api/v1/validation-error")
    async def api_validation_error(payload: TestPayload):
        return payload

    @test_app.post("/web/validation-error")
    async def web_validation_error(payload: TestPayload):
        return payload

    @test_app.get("/api/v1/unexpected-error")
    async def api_unexpected_error():
        raise RuntimeError("数据库内部错误")

    with TestClient(
        test_app,
        raise_server_exceptions=False,
    ) as client:
        yield client


def test_api_business_error(handler_client):
    """API 业务异常返回 JSON 和对应状态码"""

    response = handler_client.get("/api/v1/business-error")

    assert response.status_code == 404
    assert response.json() == {"detail": "文章不存在"}


def test_web_business_error(handler_client):
    """Web 业务异常返回 HTML 页面"""

    response = handler_client.get("/web/business-error")

    assert response.status_code == 400
    assert response.headers["content-type"].startswith("text/html")
    assert "文章标题不符合要求" in response.text


def test_http_exception_preserves_headers(handler_client):
    """HTTP 异常保留原始响应头"""

    response = handler_client.get("/api/v1/http-error")

    assert response.status_code == 401
    assert response.json() == {"detail": "请先登录"}
    assert response.headers["www-authenticate"] == "Bearer"


def test_api_validation_error(handler_client):
    """API 参数校验异常返回 422 JSON"""

    response = handler_client.post(
        "/api/v1/validation-error",
        json={},
    )

    assert response.status_code == 422
    assert isinstance(response.json()["detail"], list)


def test_web_validation_error(handler_client):
    """Web 参数校验异常返回 422 HTML"""

    response = handler_client.post(
        "/web/validation-error",
        json={},
    )

    assert response.status_code == 422
    assert response.headers["content-type"].startswith("text/html")
    assert "请求参数不符合要求" in response.text


def test_unexpected_error(handler_client):
    """未知异常返回通用 500 信息，不泄露内部异常"""

    response = handler_client.get("/api/v1/unexpected-error")

    assert response.status_code == 500
    assert response.json() == {
        "detail": "服务器内部错误，请稍后重试。"
    }
    assert "数据库内部错误" not in response.text
