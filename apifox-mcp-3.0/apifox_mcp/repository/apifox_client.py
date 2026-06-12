"""
Apifox API 客户端
================

Apifox 官方 REST API 的统一调用入口。使用标准 REST 参数传递
（路径参数通过 URL 替换，查询参数直接传递，X-Project-Id 通过 HTTP Header），
并将 HttpClient 的原始响应包装为 Result[T]。

职责边界：
    - 本模块负责：参数编码、locale 注入、Result 包装
    - 本模块不负责：HTTP 通信细节（委托给 HttpClient）
    - 本模块不负责：端点元数据定义（委托给 endpoint_registry）

使用示例:
    >>> client = ApifoxClient(http_client, project_id="xxx")
    >>> result = client.call_endpoint("list_api_folders", locale="zh-CN")
    >>> if result.success:
    ...     for folder in result.data:
    ...         print(folder["name"])
"""

import logging
import re
from typing import Any
from .http_client import HttpClient
from ..domain import Result, ApiError, NetworkError, NotFoundError
from ..domain.constants import DEFAULT_LOCALE

logger = logging.getLogger("ApifoxMCP.ApifoxClient")


class ApifoxClient:
    """Apifox REST API 客户端。

    参数传递约定：
    1. 路径参数通过 URL template 替换（如 {project_id} → 实际值）
    2. 查询参数直接附加到 query string（如 ?locale=zh-CN&page=1）
    3. X-Project-Id 作为 HTTP Header 发送（由 HttpClient 处理）

    真实 HTTP 请求示例:
        GET /api/v1/projects/8359000/api-test-reports
          ?locale=zh-CN&page=1&prePage=20
        Header: X-Project-Id: 8359000
    """

    def __init__(self, http_client: HttpClient, project_id: str):
        self._http = http_client
        self._project_id = str(project_id)
        self._branch_service: Any = None  # 延迟绑定，避免循环导入

    @property
    def project_id(self) -> int:
        """预配置项目 ID（整数）。"""
        return int(self._project_id)

    @property
    def is_ai_branch_mode(self) -> bool:
        """是否处于 AI 分支模式（BranchService 已注入）。"""
        return self._branch_service is not None

    @property
    def source_branch_id(self) -> str:
        """AI 分支的 fork 来源分支 ID（字符串）。

        "" = 查询 main，供 BaseService._list() 双路查询使用。
        """
        if self._branch_service is not None:
            src = self._branch_service.source_branch_id
            if src:
                return str(src)
        return ""

    def set_branch_service(self, branch_service: Any) -> None:
        """注入 BranchService，启用 403076 自动 pick-to 重试。

        Args:
            branch_service: BranchService 实例。传入 None 禁用自动重试。
        """
        self._branch_service = branch_service

    # ------------------------------------------------------------------
    # 参数编码
    # ------------------------------------------------------------------

    def _encode_query_params(
        self,
        path_params: dict[str, Any] | None = None,
        query_params: dict[str, Any] | None = None,
    ) -> dict[str, str]:
        """构建标准 REST 查询参数字典。

        将参数编码为直接 query string 参数（不再使用 Apifox JSON 包裹格式）。
        path_params 仅用于 URL template 替换（由 _build_url 处理），
        不再作为查询参数发送。

        Args:
            path_params: 路径参数（仅用于 URL 替换，不发送）
            query_params: 查询参数（如 {"page": 1, "prePage": 20}）

        Returns:
            直接查询参数字典，如 {"locale": "zh-CN", "page": "1"}
        """
        result: dict[str, str] = {"locale": DEFAULT_LOCALE}
        if query_params:
            for k, v in query_params.items():
                result[k] = str(v) if not isinstance(v, str) else v
        return result

    # 用于 URL 模板中 {param} 占位符的正则
    _PATH_PARAM_RE = re.compile(r"\{(\w+)\}")

    def _build_url(self, path_template: str, params: dict[str, Any]) -> str:
        """将路径模板中的 {param} 占位符替换为实际值。

        使用正则替换，避免简单 str.replace 可能导致的
        重叠参数名问题（如 {projectId} 和 {projectId2}）。

        Args:
            path_template: 如 "/api/v1/api-details/{http_api_id}"
            params: 包含路径参数值的字典

        Returns:
            替换后的路径: "/api/v1/api-details/123"
        """
        def _replacer(match: re.Match) -> str:
            key = match.group(1)
            return str(params[key]) if key in params else match.group(0)
        return self._PATH_PARAM_RE.sub(_replacer, path_template)

    # ------------------------------------------------------------------
    # 内部方法
    # ------------------------------------------------------------------

    @staticmethod
    def _unwrap_response(resp: dict[str, Any]) -> Any:
        """解包 HttpClient 的双层包裹响应，返回纯业务数据。

        HttpClient._handle_response() 将原始 API 响应包裹一层
        {"success": True, "data": <raw_api_body>, "status_code": 200}，
        而原始 API 响应本身也是 {"success": true, "data": <payload>}。
        此方法剥离两层包裹。
        """
        raw = resp.get("data")
        if isinstance(raw, dict):
            keys = set(raw.keys())
            # Case 1: {"data": {...}} — 单层 data 包裹
            if keys == {"data"}:
                return raw["data"]
            # Case 2: {"success": true, "data": ...} — Apifox 标准成功响应
            if raw.get("success") is True and "data" in raw:
                return raw["data"]
        return raw

    def _do_request(
        self,
        ep: Any,
        url: str,
        body: dict[str, Any] | None,
        encoded_params: dict[str, str],
        override_branch_id: str | None = None,
    ) -> dict[str, Any]:
        """执行单次 HTTP 请求（封装 api_version 传递）。"""
        return self._http.request(
            method=ep.method,
            endpoint=url,
            json_data=body,
            params=encoded_params,
            api_version=ep.api_version,
            override_branch_id=override_branch_id,
        )

    # ------------------------------------------------------------------
    # 公共方法
    # ------------------------------------------------------------------

    def call_endpoint(
        self,
        endpoint_key: str,
        path_params: dict[str, Any] | None = None,
        query_params: dict[str, Any] | None = None,
        body: dict[str, Any] | None = None,
        override_branch_id: str | None = None,
    ) -> Result[dict[str, Any]]:
        """通用端点调用（底层方法）。

        根据 endpoint_key 查找端点定义，组装 HTTP 请求，发送并返回 Result。

        高层 Service 应优先使用按域命名的便捷方法（如 list_environments()），
        只在便捷方法不满足需求时直接调用 call_endpoint()。

        Args:
            endpoint_key: 端点注册表中的键名（如 "list_api_folders"）
            path_params: 路径参数，用于替换 URL 模板中的 {param} 占位符
            query_params: 附加查询参数（locale 自动注入，无需传入）
            body: JSON 请求体（用于 POST/PUT/PATCH）
            override_branch_id: X-Branch-Id 覆盖。None=默认, ""=main, "123"=分支123。

        Returns:
            Result.ok(data) 或 Result.fail(error, status_code)
        """
        from .endpoint_registry import ENDPOINTS

        ep = ENDPOINTS.get(endpoint_key)
        if not ep:
            return Result.fail(f"未知端点: {endpoint_key}")

        path = path_params or {}
        url = self._build_url(ep.path, path)
        encoded_params = self._encode_query_params(
            path_params=path if path else None,
            query_params=query_params,
        )

        try:
            resp = self._do_request(ep, url, body, encoded_params, override_branch_id=override_branch_id)
            return Result.ok(self._unwrap_response(resp))
        except ApiError as e:
            # 资源不在 AI 分支中时，自动 pick-to 后重试。
            # 兼容两种错误码：
            #   - 403076: Apifox 显式返回的分支冲突错误（部分 API 版本）
            #   - 404:    资源在 source 分支存在但 AI 分支中不存在（当前版本实际行为）
            _should_pick_to = (
                (e.error_code == "403076" or
                 (isinstance(e, NotFoundError) and e.status_code == 404))
                and self._branch_service is not None
            )
            if _should_pick_to:
                # 延迟导入避免循环依赖:
                #   apifox_client → services.branch_service → repository.http_client
                #   → repository.__init__ → apifox_client
                from ..services.branch_service import BranchService

                # ---- 第 1 层：pick-to 资源本身（update/delete 场景） ----
                pick_to_field = BranchService.get_pick_to_field(endpoint_key)
                resource_id = BranchService.extract_resource_id(path_params)
                if pick_to_field and resource_id:
                    logger.info(
                        "pick-to 自动触发: endpoint=%s field=%s id=%d (error=%s)",
                        endpoint_key, pick_to_field, resource_id,
                        "403076" if e.error_code == "403076" else f"404({e})",
                    )
                    try:
                        self._branch_service.pick_to(pick_to_field, [resource_id])
                    except Exception as pick_err:
                        logger.warning(
                            "pick-to 失败: endpoint=%s id=%d → %s",
                            endpoint_key, resource_id, pick_err,
                        )
                        # 不立即返回，继续尝试父目录 pick-to
                    else:
                        # pick-to 成功 → 重试
                        try:
                            resp = self._do_request(ep, url, body, encoded_params, override_branch_id=None)
                            return Result.ok(self._unwrap_response(resp))
                        except ApiError:
                            pass  # 重试仍失败，继续尝试父目录 pick-to
                        except NetworkError as retry_err:
                            return Result.fail(str(retry_err))

                # ---- 第 2 层：pick-to 父目录（create/update 场景） ----
                folder_field = BranchService.get_folder_pick_to_field(endpoint_key)
                folder_id = BranchService.extract_folder_id(body)
                if folder_field and folder_id:
                    logger.info(
                        "pick-to 父目录自动触发: endpoint=%s folder_field=%s folder_id=%d",
                        endpoint_key, folder_field, folder_id,
                    )
                    try:
                        self._branch_service.pick_to(folder_field, [folder_id])
                    except Exception as pick_err:
                        logger.warning(
                            "pick-to 父目录失败: endpoint=%s folder_id=%d → %s",
                            endpoint_key, folder_id, pick_err,
                        )
                        return Result.fail(str(e), status_code=e.status_code)
                    # 父目录 pick-to 成功 → 重试原始操作
                    try:
                        resp = self._do_request(ep, url, body, encoded_params, override_branch_id=None)
                        return Result.ok(self._unwrap_response(resp))
                    except ApiError as retry_err:
                        return Result.fail(str(retry_err), status_code=retry_err.status_code)
                    except NetworkError as retry_err:
                        return Result.fail(str(retry_err))

            return Result.fail(str(e), status_code=e.status_code)
        except NetworkError as e:
            return Result.fail(str(e))

    # ------------------------------------------------------------------
    # 按域的高层便捷方法（语法糖）
    # ------------------------------------------------------------------
    # 每个方法内部通过 call_endpoint() 实现，提供类型安全的参数接口。
    # 这些方法按 Phase 3（Services 层）的需要逐步添加。
    #
    # 命名约定: {verb}_{resource}
    #   列表 → list_xxx()  返回 Result[list[dict]]
    #   详情 → get_xxx()   返回 Result[dict]
    #   创建 → create_xxx() 返回 Result[dict]
    #   更新 → update_xxx() 返回 Result[dict]
    #   删除 → delete_xxx() 返回 Result[dict]

    # === 项目信息（project, Layer 1）===

    def get_project_info(self, project_id: int) -> Result[dict[str, Any]]:
        """获取项目基本信息。"""
        return self.call_endpoint(
            "get_project_info",
            path_params={"project_id": project_id},
        )

    def get_project_settings(self) -> Result[dict[str, Any]]:
        """获取项目设置。"""
        return self.call_endpoint("get_project_settings")

    # === 环境管理（environment, Layer 2）===

    def list_environments(self, locale: str = "zh-CN") -> Result[dict[str, Any]]:
        """获取环境列表。"""
        return self.call_endpoint(
            "list_environments",
            query_params={"locale": locale},
        )

    def get_environment(self, environment_id: int) -> Result[dict[str, Any]]:
        """获取环境详情。"""
        return self.call_endpoint(
            "get_environment",
            path_params={"environment_id": environment_id},
        )

    def create_environment(
        self,
        name: str,
        base_urls: str,
        variables: str,
        visibility: str = "protected",
    ) -> Result[dict[str, Any]]:
        """创建新环境。"""
        return self.call_endpoint(
            "create_environment",
            body={
                "name": name,
                "baseUrls": base_urls,
                "variables": variables,
                "visibility": visibility,
            },
        )

    def update_environment(
        self,
        environment_id: int,
        name: str | None = None,
        base_urls: str | None = None,
        variables: str | None = None,
        visibility: str | None = None,
    ) -> Result[dict[str, Any]]:
        """更新环境。"""
        body: dict[str, Any] = {}
        if name is not None:
            body["name"] = name
        if base_urls is not None:
            body["baseUrls"] = base_urls
        if variables is not None:
            body["variables"] = variables
        if visibility is not None:
            body["visibility"] = visibility
        return self.call_endpoint(
            "update_environment",
            path_params={"environment_id": environment_id},
            body=body,
        )

    def delete_environment(self, environment_id: int) -> Result[dict[str, Any]]:
        """删除环境。"""
        return self.call_endpoint(
            "delete_environment",
            path_params={"environment_id": environment_id},
        )

    def download_json_url(self, url: str, timeout: float = 30.0) -> Result[dict[str, Any]]:
        """从 URL 下载 JSON 内容。

        用于 CDN 签名 URL 等场景（不走 Apifox API 认证），
        直接 HTTP GET 下载并解析 JSON。

        Args:
            url: 要下载的资源的完整 URL
            timeout: 超时时间（秒），默认 30

        Returns:
            Result.ok(data) 或 Result.fail(error)
        """
        import httpx
        try:
            with httpx.Client(timeout=timeout) as client:
                resp = client.get(url)
                resp.raise_for_status()
                return Result.ok(resp.json())
        except httpx.HTTPStatusError as e:
            return Result.fail(f"下载报告失败 (HTTP {e.response.status_code}): {e}")
        except httpx.TimeoutException:
            return Result.fail(f"下载报告超时 ({timeout}s)")
        except Exception as e:
            return Result.fail(f"下载报告失败: {e}")
