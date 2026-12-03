"""负责生成验证码和图片"""


from __future__ import annotations

import io
import secrets
import string

from PIL import Image, ImageDraw, ImageFont


# 验证码字符集合：数字 + 大写字母
CAPTCHA_CHARACTERS = string.digits + string.ascii_uppercase

# 图片尺寸
CAPTCHA_WIDTH = 180
CAPTCHA_HEIGHT = 60

# 验证码长度
CAPTCHA_LENGTH = 6


def generate_captcha_code() -> str:
    """随机生成验证码"""
    return "".join(
        secrets.choice(CAPTCHA_CHARACTERS)
        for _ in range(CAPTCHA_LENGTH)
    )


def generate_captcha_image(code: str) -> bytes:
    """根据验证码生成 PNG 图片"""

    # 创建白色背景图片
    image = Image.new(
        "RGB",
        (CAPTCHA_WIDTH, CAPTCHA_HEIGHT),
        color=(255, 255, 255),
    )

    draw = ImageDraw.Draw(image)

    # 使用 Pillow 默认字体
    font = ImageFont.load_default()

    # 逐个绘制验证码字符
    char_width = CAPTCHA_WIDTH // (len(code) + 1)

    for index, char in enumerate(code):
        x = char_width * index + 8
        y = secrets.randbelow(10) + 10

        color = (
            secrets.randbelow(100),
            secrets.randbelow(100),
            secrets.randbelow(100),
        )

        draw.text(
            (x, y),
            char,
            fill=color,
            font=font,
        )

    # 绘制干扰线
    for _ in range(5):
        start = (
            secrets.randbelow(CAPTCHA_WIDTH),
            secrets.randbelow(CAPTCHA_HEIGHT),
        )
        end = (
            secrets.randbelow(CAPTCHA_WIDTH),
            secrets.randbelow(CAPTCHA_HEIGHT),
        )

        color = (
            secrets.randbelow(180),
            secrets.randbelow(180),
            secrets.randbelow(180),
        )

        draw.line(
            (start, end),
            fill=color,
            width=1,
        )

    # 添加噪点
    for _ in range(100):
        x = secrets.randbelow(CAPTCHA_WIDTH)
        y = secrets.randbelow(CAPTCHA_HEIGHT)

        color = (
            secrets.randbelow(200),
            secrets.randbelow(200),
            secrets.randbelow(200),
        )

        draw.point((x, y), fill=color)

    # 将图片保存到内存，不写入磁盘
    image_buffer = io.BytesIO()
    image.save(image_buffer, format="PNG")

    return image_buffer.getvalue()
