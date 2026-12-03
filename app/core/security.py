"""
密码哈希与认证安全工具
"""
# pwdlib是密码加密和校验工具，专门处理登录注册的密码安全，永远不存明文密码到数据库
from pwdlib import PasswordHash

# 创建推荐的密码哈希实例（全局），哈希的时候自动加盐（混入随机字符串）
password_hash = PasswordHash.recommended()

def hash_password(password:str) -> str:
    """将明文密码转换为哈希值"""
    return password_hash.hash(password)

def verify_password(plain_password:str, hashed_password:str) -> bool:
    """验证明文密码与哈希值是否匹配"""
    return password_hash.verify(
        plain_password, # 用户登录时提交的明文密码
        hashed_password # 数据库里存好的哈希字符串
    )
# 二者对比返回布尔值：密码匹配/密码错误（不能把哈希解密还原成明文）