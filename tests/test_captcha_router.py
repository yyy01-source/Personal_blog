import base64
import io

from PIL import Image

import app.modules.auth.router as auth_router


def test_get_captcha_returns_png_image(client):
    """测试获取验证码接口能够正常返回 PNG 图片"""

    response = client.get("/api/v1/auth/captcha")

    assert response.status_code == 200

    data = response.json()

    # 检查返回字段
    assert "captcha_id" in data
    assert "image" in data

    assert data["captcha_id"]
    assert data["image"].startswith("data:image/png;base64,")

    # 解码 Base64 图片
    image_base64 = data["image"].split(",", 1)[1]
    image_bytes = base64.b64decode(image_base64)

    # 验证图片格式和尺寸
    image = Image.open(io.BytesIO(image_bytes))

    assert image.format == "PNG"
    assert image.size == (180, 60)

    # 验证禁止缓存
    assert response.headers["cache-control"] == "no-store"


def test_get_captcha_generates_unique_ids(client):
    """测试每次获取验证码都会生成不同的 ID"""

    response1 = client.get("/api/v1/auth/captcha")
    response2 = client.get("/api/v1/auth/captcha")

    assert response1.status_code == 200
    assert response2.status_code == 200

    captcha_id1 = response1.json()["captcha_id"]
    captcha_id2 = response2.json()["captcha_id"]

    assert captcha_id1 != captcha_id2


def test_get_captcha_saves_code_in_store(client, monkeypatch):
    """测试接口生成的验证码确实保存到了服务端"""

    # 固定验证码，方便验证存储结果
    monkeypatch.setattr(
        auth_router,
        "generate_captcha_code",
        lambda: "ABC123",
    )

    response = client.get("/api/v1/auth/captcha")

    assert response.status_code == 200

    captcha_id = response.json()["captcha_id"]

    # 验证服务端保存了对应答案
    assert auth_router.captcha_store.verify(
        captcha_id,
        "ABC123",
    ) is True
