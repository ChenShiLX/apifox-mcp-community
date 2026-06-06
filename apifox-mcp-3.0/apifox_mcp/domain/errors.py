"""
自定义异常类
===========

分层异常体系，方便上层精确捕获和处理各类错误。
直接复用 v2 的稳定实现，增加 v3 特有异常子类。
"""


class ConfigError(Exception):
    """配置错误：缺少环境变量或配置无效。"""

    pass


class ValidationError(Exception):
    """参数校验错误：输入数据不符合规范。"""

    pass


class ApiError(Exception):
    """Apifox API 调用错误：HTTP 非 2xx 响应。

    Attributes:
        status_code: HTTP 状态码，0 表示网络层错误（无响应）。
        error_code: Apifox 业务错误码（如 "403075", "403076"），空字符串表示无。
    """

    def __init__(self, message: str, status_code: int = 0, error_code: str = ""):
        super().__init__(message)
        self.status_code = status_code
        self.error_code = error_code


class AuthError(ApiError):
    """认证错误：Token 无效或过期（401）。"""

    pass


class NotFoundError(ApiError):
    """资源不存在：接口/Schema/目录未找到（404）。"""

    pass


class ConflictError(ApiError):
    """资源冲突：同路径+方法的接口已存在（409）。"""

    pass


class NetworkError(Exception):
    """网络错误：连接超时或网络不可达。"""

    pass


class DynamicToolError(Exception):
    """动态工具注册/移除错误。

    用于 tool_registry 在 activate/deactivate 失败时抛出。
    """

    pass


class OrchestrationError(Exception):
    """编排操作部分失败。

    Attributes:
        completed: 已成功的步骤列表
        failed: 失败步骤 {step_name: error_message}
    """

    def __init__(self, message: str, completed: list[str] | None = None, failed: dict[str, str] | None = None):
        super().__init__(message)
        self.completed = completed or []
        self.failed = failed or {}
