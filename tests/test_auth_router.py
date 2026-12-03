
import app.modules.auth.router as auth_router


def test_login_with_valid_captcha(client, normal_user, monkeypatch):
    """正确验证码和密码可以登录"""

    monkeypatch.setattr(
        auth_router,
        "generate_captcha_code",
        lambda: "TEST12",
    )

    captcha_response = client.get("/api/v1/auth/captcha")
    captcha_id = captcha_response.json()["captcha_id"]

    response = client.post(
        "/api/v1/auth/login",
        json={
            "username": normal_user.username,
            "password": "Test123456",
            "captcha_id": captcha_id,
            "captcha_code": "TEST12",
        },
    )

    assert response.status_code == 200
    assert response.json()["message"] == "登录成功"
    assert "blog_session" in response.cookies



def test_login_with_wrong_captcha(client, normal_user, monkeypatch):
    """错误验证码不能登录"""

    monkeypatch.setattr(
        auth_router,
        "generate_captcha_code",
        lambda: "TEST12",
    )

    captcha_id = client.get("/api/v1/auth/captcha").json()["captcha_id"]

    response = client.post(
        "/api/v1/auth/login",
        json={
            "username": normal_user.username,
            "password": "Test123456",
            "captcha_id": captcha_id,
            "captcha_code": "WRONG1",
        },
    )

    assert response.status_code == 400
    assert "blog_session" not in response.cookies


def test_login_with_wrong_password(client, normal_user, monkeypatch):
    """验证码正确但密码错误，不能登录"""

    monkeypatch.setattr(
        auth_router,
        "generate_captcha_code",
        lambda: "TEST12",
    )

    captcha_id = client.get("/api/v1/auth/captcha").json()["captcha_id"]

    response = client.post(
        "/api/v1/auth/login",
        json={
            "username": normal_user.username,
            "password": "Wrong123456",
            "captcha_id": captcha_id,
            "captcha_code": "TEST12",
        },
    )

    assert response.status_code == 401
    assert "blog_session" not in response.cookies


def test_login_with_nonexistent_captcha(client, normal_user):
    """不存在的验证码不能登录"""

    response = client.post(
        "/api/v1/auth/login",
        json={
            "username": normal_user.username,
            "password": "Test123456",
            "captcha_id": "nonexistent",
            "captcha_code": "TEST12",
        },
    )

    assert response.status_code == 400
    assert "blog_session" not in response.cookies


def test_login_with_expired_captcha(client, normal_user, monkeypatch):
    """过期验证码不能登录"""

    monkeypatch.setattr(
        auth_router,
        "generate_captcha_code",
        lambda: "TEST12",
    )

    captcha_id = client.get("/api/v1/auth/captcha").json()["captcha_id"]

    # 将验证码过期时间设为 0
    auth_router.captcha_store._records[captcha_id].expires_at = 0

    response = client.post(
        "/api/v1/auth/login",
        json={
            "username": normal_user.username,
            "password": "Test123456",
            "captcha_id": captcha_id,
            "captcha_code": "TEST12",
        },
    )

    assert response.status_code == 400


def test_login_captcha_can_only_be_used_once(client, normal_user, monkeypatch):
    """验证码验证失败后不能再次使用"""

    monkeypatch.setattr(
        auth_router,
        "generate_captcha_code",
        lambda: "TEST12",
    )

    captcha_id = client.get("/api/v1/auth/captcha").json()["captcha_id"]

    payload = {
        "username": normal_user.username,
        "password": "Test123456",
        "captcha_id": captcha_id,
        "captcha_code": "WRONG1",
    }

    first_response = client.post("/api/v1/auth/login", json=payload)
    assert first_response.status_code == 400

    # 改成正确验证码，再次提交同一个 captcha_id
    payload["captcha_code"] = "TEST12"

    second_response = client.post("/api/v1/auth/login", json=payload)
    assert second_response.status_code == 400


def test_login_without_captcha_fields(client, normal_user):
    """缺少验证码字段时请求校验失败"""

    response = client.post(
        "/api/v1/auth/login",
        json={
            "username": normal_user.username,
            "password": "Test123456",
        },
    )

    assert response.status_code == 422
