"""保存验证码答案、验证和管理有效期"""

from io import BytesIO

from PIL import Image

from app.modules.auth.captcha import (
    CAPTCHA_CHARACTERS,
    CAPTCHA_HEIGHT,
    CAPTCHA_LENGTH,
    CAPTCHA_WIDTH,
    generate_captcha_code,
    generate_captcha_image,
)


def test_generate_captcha_code_length():
    """测试验证码长度"""
    code = generate_captcha_code()

    assert len(code) == CAPTCHA_LENGTH
    assert CAPTCHA_LENGTH == 6


def test_generate_captcha_code_characters():
    """测试验证码只包含数字和大写字母"""
    code = generate_captcha_code()

    assert all(char in CAPTCHA_CHARACTERS for char in code)


def test_generate_captcha_image_returns_bytes():
    """测试图片生成函数返回字节数据"""
    image_data = generate_captcha_image("A7K9P2")

    assert isinstance(image_data, bytes)
    assert len(image_data) > 0


def test_generate_captcha_image_format():
    """测试生成的图片是 PNG 格式"""
    image_data = generate_captcha_image("A7K9P2")

    image = Image.open(BytesIO(image_data))

    assert image.format == "PNG"


def test_generate_captcha_image_size():
    """测试图片尺寸"""
    image_data = generate_captcha_image("A7K9P2")

    image = Image.open(BytesIO(image_data))

    assert image.size == (CAPTCHA_WIDTH, CAPTCHA_HEIGHT)
    assert image.size == (180, 60)
