
import pytest
from pydantic import ValidationError

from app.modules.articles.schemas import ArticleCreate, ArticleUpdate


# ============================
# ArticleCreate 标题校验
# ============================

@pytest.mark.parametrize(
    "title",
    [
        "Python 入门教程",
        "C++ 入门",
        "C# 基础语法",
        "Python @property 装饰器",
        "Redis 分布式锁：原理与实现",
        "HTTP/2 与 HTTP/3 的区别",
        "【源码分析】FastAPI 请求处理流程",
    ],
)
def test_create_article_accepts_valid_title(title):
    """创建文章时允许合法标题"""

    article = ArticleCreate(
        title=title,
        content="测试正文",
    )

    assert article.title == title


def test_create_article_strips_title_whitespace():
    """创建文章时自动去除标题首尾空格"""

    article = ArticleCreate(
        title="  Python 入门  ",
        content="测试正文",
    )

    assert article.title == "Python 入门"


@pytest.mark.parametrize(
    "title",
    [
        "",
        "   ",
        "Python\n入门",
        "Python\r入门",
        "Python 😀",
    ],
)
def test_create_article_rejects_invalid_title(title):
    """创建文章时拒绝不合法标题"""

    with pytest.raises(ValidationError):
        ArticleCreate(
            title=title,
            content="测试正文",
        )


def test_create_article_rejects_title_over_200_characters():
    """创建文章时标题不能超过 200 个字符"""

    with pytest.raises(ValidationError):
        ArticleCreate(
            title="A" * 201,
            content="测试正文",
        )


# ============================
# ArticleUpdate 标题校验
# ============================

def test_update_article_strips_title_whitespace():
    """修改文章时自动去除标题首尾空格"""

    article = ArticleUpdate(
        title="  Python 入门  ",
    )

    assert article.title == "Python 入门"


@pytest.mark.parametrize(
    "title",
    [
        "",
        "   ",
        "Python\n入门",
        "Python\r入门",
        "Python 😀",
    ],
)
def test_update_article_rejects_invalid_title(title):
    """修改文章时拒绝不合法标题"""

    with pytest.raises(ValidationError):
        ArticleUpdate(title=title)


def test_update_article_rejects_title_over_200_characters():
    """修改文章时标题不能超过 200 个字符"""

    with pytest.raises(ValidationError):
        ArticleUpdate(title="A" * 201)


def test_update_article_allows_omitting_title():
    """修改文章时允许不传标题"""

    article = ArticleUpdate(content="修改后的正文")

    assert article.title is None


def test_update_article_rejects_null_title():
    """修改文章时不允许主动将标题设置为 null"""

    with pytest.raises(ValidationError):
        ArticleUpdate(title=None)
