import random
import secrets
import time

class CommentCaptchaStore:
    """评论加法验证码存储"""

    def __init__(self,expire_second:int = 300):
        self.expire_seconds = expire_second
        self._captchas : dict[str,tuple[int,float]] = {}

    def create(self)->dict:
        """生成一道加法题并保存答案"""

        a = random.randint(1,99)
        b = random.randint(1,99)

        captcha_id = secrets.token_urlsafe(32) # 生成一串随机字符串作为本题编号
        answer = a + b # 算出正确答案存在服务器字典里
        expires_at = time.time() + self.expire_seconds # 算出此题的过期时刻

        self._captchas[captcha_id] = (answer,expires_at) # 存进字典：`编号 → (答案, 过期时刻)`

        return {
            "captcha_id":captcha_id,
            "question":f"{a} + {b} = ?"
        }

    def verify(self,captcha_id:str,answer:str)->bool:
        """验证答案，验证后立即销毁验证码"""

        captcha = self._captchas.pop(captcha_id,None)

        if captcha is None:
            return False

        corrent_answer,expires_at = captcha

        if time.time() > expires_at:
            return False

        return str(corrent_answer) == answer # 字典里答案是整数，前端传上来的 `answer` 是字符串

# 创建全局验证码存储对象
comment_captcha_store = CommentCaptchaStore(expire_second=300)