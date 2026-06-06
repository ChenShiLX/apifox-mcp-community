"""
HTTP 客户端封装
==============

基于 httpx 的统一 HTTP 客户端，支持 Bearer 认证、超时、重试、
状态码→异常映射。v3 版本从 v2 演进而来，保持接口兼容。

职责边界：
    - 本模块负责：HTTP 通信、认证、重试、错误转换
    - 本模块不负责：Apifox 特定的参数编码（pathParams/queryParams/headers
      作为 query string 的 JSON 编码），那是 apifox_client.py 的职责
"""

import json
import time
import warnings
from typing import Optional, Any
import httpx
from ..domain import (
    NetworkError, ApiError, AuthError, NotFoundError, ConflictError,
)
from ..domain.constants import (
    APIFOX_API_VERSION,
    RETRY_BACKOFF_FACTOR,
    AUTOMATION_HEADERS,
)


class HttpClient:
    """Apifox API HTTP 客户端。

    封装 httpx，提供：
    - Bearer Token 自动认证
    - 超时控制（默认 30s）
    - 指数退避重试（默认 2 次）
    - HTTP 状态码 → 领域异常映射
    - 连接池复用（httpx.Client 实例跨请求复用）

    使用示例:
        >>> client = HttpClient("https://api.apifox.com", token="xxx", project_id="12345")
        >>> resp = client.request("GET", "/api/v1/environments")
        >>> print(resp["data"])
        >>> client.close()  # 释放连接
    """

    def __init__(
        self,
        base_url: str,
        token: str,
        project_id: str,
        timeout: float = 30.0,
        max_retries: int = 2,
    ):
        self._base_url = base_url.rstrip("/")
        self._token = token
        self._project_id = str(project_id)
        self._timeout = timeout
        self._max_retries = max_retries
        if max_retries < 0:
            warnings.warn(
                f"max_retries({max_retries}) 为负数，已限制为 0",
                stacklevel=2,
            )
            self._max_retries = 0
        # 创建可复用的 httpx.Client 实例（连接池、HTTP/2 多路复用）
        self._client = httpx.Client(timeout=self._timeout)
        # AI 分支/自动化模式
        self._automation_mode: bool = False
        self._branch_id: str = ""

    # ------------------------------------------------------------------
    # AI 分支 / Automation 模式
    # ------------------------------------------------------------------

    def set_automation_mode(self, enabled: bool) -> None:
        """启用/禁用 Automation Caller 模式（注入 CLI User-Agent 头）。"""
        self._automation_mode = enabled

    def set_branch_id(self, branch_id: str) -> None:
        """设置 X-Branch-Id，所有后续请求路由到此分支。"""
        self._branch_id = branch_id

    @property
    def branch_id(self) -> str:
        """当前活跃的分支 ID，空字符串表示未设置。"""
        return self._branch_id

    @property
    def automation_mode(self) -> bool:
        """是否处于 Automation Caller 模式。"""
        return self._automation_mode

    # ------------------------------------------------------------------
    # 内部方法
    # ------------------------------------------------------------------

    def _build_headers(self, api_version: str | None = None, override_branch_id: str | None = None) -> dict[str, str]:
        """构建 HTTP 请求头（认证 + 项目上下文 + API 版本 + 分支 + 自动化模式）。

        Args:
            api_version: X-Apifox-Version 请求头值。None 时使用默认版本。
            override_branch_id: X-Branch-Id 覆盖。
                None  → 使用 self._branch_id（默认）。
                ""    → 不发送 X-Branch-Id（服务端默认 main）。
                "123" → 显式查询分支 123。
        """
        version = api_version or APIFOX_API_VERSION
        headers = {
            "Authorization": f"Bearer {self._token}",
            "Content-Type": "application/json",
            "X-Apifox-Api-Version": version,
            "X-Project-Id": self._project_id,
        }
        if self._automation_mode:
            headers.update(AUTOMATION_HEADERS)
        # 确定最终分支 ID
        effective_branch = self._branch_id
        if override_branch_id is not None:
            effective_branch = override_branch_id
        if effective_branch:
            headers["X-Branch-Id"] = effective_branch
        return headers

    def _build_url(self, endpoint: str) -> str:
        """拼接完整 URL。endpoint 应以 / 开头。"""
        return f"{self._base_url}{endpoint}"

    def _handle_response(self, response: httpx.Response) -> dict[str, Any]:
        """将 httpx.Response 转为统一 dict 或抛出领域异常。

        成功响应（2xx）→ {"success": True, "data": ..., "status_code": ...}
        客户端错误（4xx）→ 抛出对应 ApiError 子类
        服务端错误（5xx）→ 抛出 ApiError
        """
        status = response.status_code

        if 200 <= status < 300:
            try:
                data = response.json() if response.text else {}
            except json.JSONDecodeError:
                data = {"raw": response.text}
            return {"success": True, "data": data, "status_code": status}

        # 提取错误消息
        error_message = ""
        error_code = ""
        try:
            error_data = response.json()
            error_code = error_data.get("errorCode", "")
            error_message = (
                error_data.get("message")
                or error_data.get("errorMessage")
                or error_data.get("error", "")
            )
        except Exception:
            error_message = response.text[:200] if response.text else "未知错误"

        detail = error_message or f"HTTP {status}"

        if status == 401:
            raise AuthError(f"认证失败: {detail}", status_code=status, error_code=error_code)
        if status == 404:
            raise NotFoundError(f"资源不存在: {detail}", status_code=status, error_code=error_code)
        if status == 409:
            raise ConflictError(f"资源冲突: {detail}", status_code=status, error_code=error_code)

        raise ApiError(detail, status_code=status, error_code=error_code)

    # ------------------------------------------------------------------
    # 公共方法
    # ------------------------------------------------------------------

    def request(
        self,
        method: str,
        endpoint: str,
        json_data: Optional[dict[str, Any]] = None,
        params: Optional[dict[str, Any]] = None,
        api_version: Optional[str] = None,
        extra_headers: Optional[dict[str, str]] = None,
        override_branch_id: Optional[str] = None,
    ) -> dict[str, Any]:
        """发送 HTTP 请求。

        Args:
            method: HTTP 方法（GET/POST/PUT/DELETE/PATCH）
            endpoint: API 路径（以 / 开头，如 "/api/v1/environments"）
            json_data: JSON 请求体（仅 POST/PUT/PATCH）
            params: URL 查询参数
            api_version: X-Apifox-Version 请求头值。None 时使用默认版本。
            extra_headers: 额外 HTTP 请求头，会合并到默认 headers 之上。
            override_branch_id: X-Branch-Id 覆盖。None=默认, ""=main, "123"=分支123。

        Returns:
            {"success": True, "data": {...}, "status_code": 200}

        Raises:
            AuthError: 401 认证失败
            NotFoundError: 404 资源不存在
            ConflictError: 409 资源冲突
            ApiError: 其他 4xx/5xx 错误
            NetworkError: 网络连接失败或超时
        """
        url = self._build_url(endpoint)
        headers = self._build_headers(api_version=api_version, override_branch_id=override_branch_id)
        if extra_headers:
            headers.update(extra_headers)
        last_error: Optional[Exception] = None

        for attempt in range(self._max_retries + 1):
            try:
                response = self._client.request(
                    method=method,
                    url=url,
                    json=json_data,
                    params=params,
                    headers=headers,
                )
                return self._handle_response(response)
            except (AuthError, NotFoundError, ConflictError, ApiError):
                raise  # 业务异常不重试
            except httpx.TimeoutException as e:
                last_error = NetworkError(f"请求超时: {e}")
            except httpx.ConnectError as e:
                last_error = NetworkError(f"网络连接失败: {e}")
            except Exception as e:
                last_error = NetworkError(str(e))

            # 指数退避：delay = backoff * (2 ** retry_num)
            if attempt < self._max_retries and last_error is not None:
                time.sleep(RETRY_BACKOFF_FACTOR * (2 ** attempt))

        raise last_error or NetworkError("未知网络错误")

    def close(self) -> None:
        """关闭底层 httpx.Client，释放连接池资源。"""
        self._client.close()

    def __enter__(self) -> "HttpClient":
        return self

    def __exit__(self, *args: object) -> None:
        self.close()
