"""
Jinja2 模板环境配置
"""
from pathlib import Path

from fastapi.templating import Jinja2Templates

# 获取 app 目录的绝对路径（获取当前->向上两级）
APP_DIR = Path(__file__).resolve().parent.parent

# 模板目录：app/templates
TEMPLATE_DIR = APP_DIR / "templates"

# 创建统一的 Jinja2 模板环境
templates = Jinja2Templates(directory=str(TEMPLATE_DIR))