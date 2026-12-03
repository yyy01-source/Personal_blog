"""
配置文件
用 `pydantic-settings`（Pydantic v2）统一管理项目所有配置项，
把项目里的常量、密钥、数据库地址全部放这里，不要散写在业务代码里。
"""
from pydantic_settings import BaseSettings,SettingsConfigDict

from pydantic import SecretStr

from pathlib import Path

# 定义配置类（先去 `.env` 文件读变量；如果 `.env` 没有定义，就用这里写的**默认值**。）
class Settings(BaseSettings):
    # 项目名称
    APP_NAME:str = "Personal Blog"
    # 调试模式开关
    DEBUG:bool = False
    # 数据库连接地址
    DATABASE_URL:str = "sqlite:///./blog.db"
    # Session 签名密钥
    SECRET_KEY:str

    # 唯一管理员初始化配置
    ADMIN_USERNAME: str | None = None
    ADMIN_EMAIL: str | None = None
    ADMIN_NICKNAME: str | None = None
    ADMIN_PASSWORD: SecretStr | None = None

    # Media文件存储目录：决定图片实际存放在哪里（硬盘）
    MEDIA_STORAGE_DIR: Path = Path("./uploads/media")
    # Media 图片访问URL前缀：决定前端通过什么路径访问图片
    MEDIA_BASE_URL:str = "/uploads/media"

    # 配置读取规则
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )
# 创建配置对象（实例化，别的文件导入使用）
settings = Settings()

