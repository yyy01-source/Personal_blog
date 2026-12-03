
import time

from app.modules.auth.captcha_store import CaptchaStore


def test_save_and_verify_captcha():
    """测试保存并成功验证验证码"""
    store = CaptchaStore()

    store.save("captcha-001", "A7K9P2")

    assert store.verify("captcha-001", "A7K9P2") is True


def test_captcha_can_only_be_used_once():
    """测试验证码只能使用一次"""
    store = CaptchaStore()

    store.save("captcha-001", "A7K9P2")

    assert store.verify("captcha-001", "A7K9P2") is True
    assert store.verify("captcha-001", "A7K9P2") is False


def test_wrong_code_invalidates_captcha():
    """测试输入错误后验证码失效"""
    store = CaptchaStore()

    store.save("captcha-001", "A7K9P2")

    assert store.verify("captcha-001", "WRONG") is False
    assert store.verify("captcha-001", "A7K9P2") is False


def test_expired_captcha_cannot_be_verified():
    """测试过期验证码无法验证"""
    store = CaptchaStore(expire_seconds=1)

    store.save("captcha-001", "A7K9P2")

    time.sleep(1.1)

    assert store.verify("captcha-001", "A7K9P2") is False


def test_delete_expired_captcha():
    """测试清理过期验证码"""
    store = CaptchaStore(expire_seconds=1)

    store.save("captcha-001", "A7K9P2")

    time.sleep(1.1)
    store.delete_expired()

    assert "captcha-001" not in store._records


def test_delete_captcha():
    """测试主动删除验证码"""
    store = CaptchaStore()

    store.save("captcha-001", "A7K9P2")
    store.delete("captcha-001")

    assert "captcha-001" not in store._records


def test_verify_is_case_insensitive():
    """测试验证码大小写不敏感"""
    store = CaptchaStore()

    store.save("captcha-001", "A7K9P2")

    assert store.verify("captcha-001", "a7k9p2") is True
