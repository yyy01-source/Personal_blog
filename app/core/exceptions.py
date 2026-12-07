"""创建统一业务异常"""


class BusinessError(Exception):
    """业务异常基类"""

    def __init__(self, message: str):
        self.message = message
        super().__init__(message)


class NotFoundError(BusinessError):
    """请求的资源不存在"""

    status_code = 404


class ConflictError(BusinessError):
    """资源发生冲突，例如名称或标识重复"""

    status_code = 409


class BusinessValidationError(BusinessError):
    """业务规则校验失败"""

    status_code = 400

class PermissionDeniedError(BusinessError):
    """当前用户没有执行该操作的权限"""

    status_code = 403