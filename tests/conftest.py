
"""
统一测试配置、数据库和客户端
"""

import pytest

from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from sqlalchemy import create_engine, event

from app.main import app
import app.modules.auth.router as auth_router
from app.db.base import Base
from app.db.session import get_db
from app.core.security import hash_password

from app.modules.users.models import User, UserRole
from app.modules.articles.models import Article, ArticleStatus
from app.modules.categories.models import Category


# 使用独立的内存 SQLite 数据库
TEST_DATABASE_URL = "sqlite://"

engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)


@event.listens_for(engine, "connect")
def enable_sqlite_foreign_keys(dbapi_connection, connection_record):
    """开启 SQLite 外键约束"""

    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


@pytest.fixture
def db():
    """为每个测试创建独立的内存数据库"""

    # 创建当前测试需要的所有表
    Base.metadata.create_all(bind=engine)

    session = TestingSessionLocal()

    try:
        yield session
    finally:
        # 先关闭 Session，归还数据库连接
        session.close()

        # 销毁 StaticPool 中的内存数据库连接。
        # 下一个测试重新创建连接时，会得到全新的内存数据库。
        engine.dispose()


@pytest.fixture
def client(db):
    """创建使用测试数据库的 HTTP 客户端"""

    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


@pytest.fixture
def create_user(db):
    """创建测试用户"""

    def _create_user(username, role=UserRole.USER):
        user = User(
            username=username,
            email=f"{username}@example.com",
            hashed_password=hash_password("Test123456"),
            nickname=username,
            role=role,
        )

        db.add(user)
        db.commit()
        db.refresh(user)

        return user

    return _create_user


@pytest.fixture
def normal_user(create_user):
    return create_user("test_user", UserRole.USER)


@pytest.fixture
def admin_user(create_user):
    return create_user("test_admin", UserRole.ADMIN)


@pytest.fixture
def login_user(client, monkeypatch):
    """通过真实登录接口建立 Session"""

    # 固定验证码，方便自动化测试
    monkeypatch.setattr(
        auth_router,
        "generate_captcha_code",
        lambda: "TEST12",
    )

    def _login(username):
        # 第一步：获取验证码
        captcha_response = client.get("/api/v1/auth/captcha")

        assert captcha_response.status_code == 200

        captcha_id = captcha_response.json()["captcha_id"]

        # 第二步：提交用户名、密码和验证码
        response = client.post(
            "/api/v1/auth/login",
            json={
                "username": username,
                "password": "Test123456",
                "captcha_id": captcha_id,
                "captcha_code": "TEST12",
            },
        )

        assert response.status_code == 200
        return response

    return _login


@pytest.fixture
def create_article(db, normal_user):
    """创建测试文章"""

    def _create_article(
        title="测试文章",
        status=ArticleStatus.PUBLISHED,
        author=None,
    ):
        article = Article(
            title=title,
            slug=f"test-article-{normal_user.id}-{title}",
            content="这是测试文章的正文内容",
            author_id=(author or normal_user).id,
            status=status,
        )

        db.add(article)
        db.commit()
        db.refresh(article)

        return article

    return _create_article
