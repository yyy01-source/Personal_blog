
"""
Markdown 渲染与 HTML 安全过滤
"""

import bleach
import markdown


# 允许 Markdown 正文使用的 HTML 标签
ALLOWED_TAGS = {
    "p", "br", "hr",
    "h1", "h2", "h3", "h4", "h5", "h6",
    "ul", "ol", "li",
    "blockquote",
    "strong", "em", "del",
    "pre", "code",
    "a",
    "img",
    "table", "thead", "tbody", "tr", "th", "td",
}

# 允许标签携带的属性
ALLOWED_ATTRIBUTES = {
    "a": ["href", "title"],
    "img": ["src", "alt", "title"],
}

# 允许的 URL 协议
ALLOWED_PROTOCOLS = {"http", "https", "mailto"}


def render_markdown(content: str) -> str:
    """将 Markdown 转换为经过安全过滤的 HTML"""

    # 1. Markdown 转 HTML
    html = markdown.markdown(
        content,
        extensions=[
            "extra",
            "fenced_code",
        ],
    )

    # 2. 清理危险 HTML 和属性
    safe_html = bleach.clean(
        html,
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRIBUTES,
        protocols=ALLOWED_PROTOCOLS,
        strip=True,
    )

    return safe_html
