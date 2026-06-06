"""
BranchService — AI 分支生命周期管理
===================================

负责 AI 分支的创建、复用和资源导入（pick-to）。
当 APIFOX_AI_BRANCH 有值时激活。APIFOX_BRANCH_ID 可选指定来源分支。

与其它 Service 不同：BranchService 直接使用 HttpClient
而非 ApifoxClient，因为分支端点使用 v2 API（version=2026-05-28），
需要绕过 ApifoxClient 的 endpoint_registry 查找。
"""

import logging
from typing import Any
from ..repository.http_client import HttpClient
from ..domain.constants import AI_BRANCH_FIELDS

logger = logging.getLogger("ApifoxMCP.BranchService")

# v2 分支 API 版本
BRANCH_API_VERSION = "2026-05-28"

# 非资源 ID 的路径参数（pick-to 时排除）
_NON_RESOURCE_PATH_PARAMS = {"project_id", "projectId", "branch_id", "branchId"}


class BranchService:
    """AI 分支管理。

    职责：
        - ensure_ai_branch(): 启动时查找/创建 AI 分支
        - pick_to(): 将主分支资源导入 AI 分支（UPDATE/DELETE 前必需）
        - 提供 endpoint → pick-to 字段映射

    使用示例:
        >>> branch_svc = BranchService(http_client, 8359012)
        >>> branch_id = branch_svc.ensure_ai_branch("mcp-sandbox")
        >>> branch_svc.pick_to("endpointIds", [466585483])
    """

    # ================================================================
    # Endpoint key → pick-to 请求体字段名
    # ================================================================
    # 仅包含分支隔离的资源类型。项目级资源（environments、global params
    # 等）不在分支范围内，不需要 pick-to。
    PICK_TO_FIELD_MAP: dict[str, str] = {
        # HTTP APIs
        "update_http_api": "endpointIds",
        "delete_http_api": "endpointIds",
        # Schemas
        "update_schema": "dataSchemaIds",
        "delete_schema": "dataSchemaIds",
        # Docs
        "update_doc": "docIds",
        "delete_doc": "docIds",
        # Response components
        "update_response": "responseComponentIds",
        "delete_response": "responseComponentIds",
        # Test cases
        "update_test_case": "testCaseIds",
        "delete_test_case": "testCaseIds",
        # Test scenarios
        "update_test_scenario": "testScenarioIds",
        "delete_test_scenario": "testScenarioIds",
        # Custom endpoints
        "update_custom_endpoint": "customEndpointIds",
        "delete_custom_endpoint": "customEndpointIds",
        # WebSocket APIs（CLI 将其归类为 endpointIds）
        "update_websocket_api": "endpointIds",
        "delete_websocket_api": "endpointIds",
        # API folders
        "update_api_folder": "apiFolderIds",
        "delete_api_folder": "apiFolderIds",
        # Schema folders
        "update_schema_folder": "dataSchemaFolderIds",
        "delete_schema_folder": "dataSchemaFolderIds",
        # Response folders
        "update_response_folder": "responseComponentFolderIds",
        "delete_response_folder": "responseComponentFolderIds",
    }

    def __init__(self, http_client: HttpClient, project_id: int):
        self._http = http_client
        self._project_id = project_id
        self._branch_id: int | None = None
        self._source_branch_id: int | None = None

    @property
    def source_branch_id(self) -> int | None:
        """AI 分支的 fork 来源分支 ID。None 表示从 main fork。"""
        return self._source_branch_id

    # ------------------------------------------------------------------
    # 内部方法
    # ------------------------------------------------------------------

    @staticmethod
    def _unwrap_response(resp: dict[str, Any]) -> Any:
        """解包 HttpClient 的双层包裹响应。

        HttpClient._handle_response() 将原始 API 响应包裹了一层
        {"success": True, "data": <raw_api_body>, "status_code": 200}，
        而原始 API 响应本身也是 {"success": true, "data": <payload>}。
        此方法剥离两层包裹，返回纯业务数据。

        Args:
            resp: HttpClient.request() 的返回值。

        Returns:
            纯业务数据（dict / list / None）。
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

    # ------------------------------------------------------------------
    # 公共 API
    # ------------------------------------------------------------------

    @property
    def active_branch_id(self) -> int | None:
        """当前活跃的 AI 分支 ID。ensure_ai_branch() 调用后可用。"""
        return self._branch_id

    def ensure_ai_branch(self, branch_name: str, source_branch_id: int | None = None) -> int:
        """确保 AI 分支存在（创建或复用）。

        流程：
        1. GET /sprint-branches 列出所有分支
        2. 查找同名且 automationLifecycleStatus=ACTIVE 的分支 → 复用
        3. 不存在 → POST /sprint-branches 创建（从 source_branch_id fork）
        4. 缓存 branch_id 并返回

        Args:
            branch_name: AI 分支名称。
            source_branch_id: 来源分支 ID。None 时自动查找 main 分支。

        Returns:
            分支 ID（整数）。

        Raises:
            RuntimeError: API 调用失败或未找到来源分支。
        """
        # 1. 列出所有分支
        list_url = f"/api/v1/projects/{self._project_id}/sprint-branches"
        resp = self._http.request(
            "GET",
            list_url,
            api_version=BRANCH_API_VERSION,
        )
        branches: list[dict] = self._unwrap_response(resp) or []
        if not isinstance(branches, list):
            raise RuntimeError(
                f"列出分支失败: 预期数组，实际为 {type(branches).__name__}。"
                f"响应: {resp}"
            )
        logger.info("列出 %d 个分支", len(branches))

        # 2. 确定来源分支
        fork_from_id: int | None = source_branch_id
        existing_ai_branch_id: int | None = None

        for b in branches:
            purpose = b.get("purpose")
            auto_status = b.get("automationLifecycleStatus")
            name = b.get("name", "")

            # 如果未指定来源，自动找 main 分支
            if fork_from_id is None and purpose is None and auto_status is None:
                fork_from_id = b.get("id")
                logger.info("自动发现 main 分支: id=%d", fork_from_id)

            # 查找同名 ACTIVE AI 分支
            if name == branch_name and auto_status == "ACTIVE":
                existing_ai_branch_id = b.get("id")
                logger.info("发现同名 ACTIVE AI 分支: id=%d, name=%s",
                            existing_ai_branch_id, branch_name)

        # 3. 复用或创建
        if existing_ai_branch_id is not None:
            self._branch_id = existing_ai_branch_id
            if source_branch_id is not None:
                self._source_branch_id = source_branch_id
            else:
                # 从分支数据中查找 forkFromBranchId；缺失时回退到发现的主分支
                for b in branches:
                    if b.get("id") == existing_ai_branch_id:
                        fork_from = b.get("forkFromBranchId")
                        self._source_branch_id = (
                            fork_from if fork_from and fork_from != 0
                            else fork_from_id
                        )
                        break
                # 仍未设置则用主分支
                if self._source_branch_id is None:
                    self._source_branch_id = fork_from_id
            logger.info(
                "复用已有 AI 分支: id=%d, source=%s",
                self._branch_id,
                self._source_branch_id or "main",
            )
            return self._branch_id

        if fork_from_id is None:
            raise RuntimeError(
                f"未找到来源分支，无法 fork AI 分支 '{branch_name}'。"
                f"可用分支: {[b.get('name') for b in branches]}"
            )

        # 4. 创建新 AI 分支
        self._source_branch_id = fork_from_id
        body: dict[str, Any] = {
            "name": branch_name,
            "forkFromBranchId": fork_from_id,
        }
        body.update(AI_BRANCH_FIELDS)

        create_url = f"/api/v1/projects/{self._project_id}/sprint-branches"
        create_resp = self._http.request(
            "POST",
            create_url,
            json_data=body,
            api_version=BRANCH_API_VERSION,
        )
        new_branch = self._unwrap_response(create_resp)
        if not isinstance(new_branch, dict):
            raise RuntimeError(
                f"AI 分支创建失败: 预期对象，实际为 {type(new_branch).__name__}。"
                f"响应: {create_resp}"
            )
        self._branch_id = new_branch.get("id")
        if not self._branch_id:
            raise RuntimeError(
                f"AI 分支创建失败: 响应中缺少 id 字段。"
                f"响应: {create_resp}"
            )

        logger.info(
            "已创建 AI 分支: id=%d, name=%s, forkFrom=%d",
            self._branch_id, branch_name, fork_from_id,
        )
        return self._branch_id

    def pick_to(self, field_name: str, resource_ids: list[int]) -> None:
        """将主分支资源导入到 AI 分支。

        POST /api/v1/projects/{projectId}/sprint-branches/{sourceBranchId}/pick-to

        请求格式与 Apifox Web UI 一致：
            - URL 中的 {branchId} = source 分支 ID（从哪个分支拣选）
            - X-Branch-Id header = target/AI 分支 ID（拣选到哪个分支）
            - Body: {"targetBranchId": <AI>, "pickIds": {<field>: [<ids>]}}

        Args:
            field_name: pick-to 请求体字段名（如 "endpointIds", "dataSchemaIds"）。
            resource_ids: 要导入的资源 ID 列表。

        Raises:
            RuntimeError: 未初始化 branch_id 或 API 调用失败。
        """
        if not self._branch_id:
            raise RuntimeError(
                "pick_to() 调用前必须先调用 ensure_ai_branch()"
            )

        # URL 的 branchId 是 source（从哪里拣选），不是 target
        source_id = self._source_branch_id
        if not source_id:
            raise RuntimeError(
                "pick_to() 需要 source_branch_id，但未设置。"
                "请检查 ensure_ai_branch() 是否正确发现了主分支。"
            )

        # 请求体格式与 Web UI 一致：
        # {"targetBranchId": <target>, "pickIds": {"endpointIds": [1,2,3]}}
        body = {
            "targetBranchId": self._branch_id,
            "pickIds": {field_name: resource_ids},
        }
        url = (
            f"/api/v1/projects/{self._project_id}"
            f"/sprint-branches/{source_id}/pick-to"
        )

        # X-Branch-Id 设为目标/AI 分支（通过 override_branch_id）
        resp = self._http.request(
            "POST",
            url,
            json_data=body,
            api_version=BRANCH_API_VERSION,
            override_branch_id=str(self._branch_id),
        )
        logger.info(
            "pick-to: source=%d → target=%d field=%s ids=%s → %s",
            source_id, self._branch_id, field_name, resource_ids,
            "成功" if resp.get("success") else f"失败: {resp}",
        )

    # ------------------------------------------------------------------
    # 辅助方法
    # ------------------------------------------------------------------

    # ================================================================
    # 父目录 pick-to 映射（create/update 资源时自动导入其所属目录）
    # ================================================================
    # 当 create/update 操作因父目录不在 AI 分支中而返回 404 时，
    # call_endpoint 会自动 pick-to 父目录后重试，对 AI 完全透明。
    PARENT_FOLDER_PICK_TO: dict[str, str] = {
        # HTTP APIs / WebSocket → API folders
        "create_http_api": "apiFolderIds",
        "update_http_api": "apiFolderIds",
        "create_websocket_api": "apiFolderIds",
        "update_websocket_api": "apiFolderIds",
        # Schemas → Schema folders
        "create_schema": "dataSchemaFolderIds",
        "update_schema": "dataSchemaFolderIds",
        # Response components → Response folders
        "create_response": "responseComponentFolderIds",
        # Docs
        "create_doc": "docIds",
        "update_doc": "docIds",
        # Custom endpoints → API folders
        "create_custom_endpoint": "apiFolderIds",
        "update_custom_endpoint": "apiFolderIds",
        # Test scenarios — 复用 testScenarioIds
        "create_test_scenario": "testScenarioIds",
        "update_test_scenario": "testScenarioIds",
        # Test cases — 无独立目录系统，不映射
    }

    # body 中表示父目录的字段名列表（按优先级）
    _FOLDER_ID_KEYS = ("folderId", "folder_id", "categoryId")

    @classmethod
    def get_pick_to_field(cls, endpoint_key: str) -> str | None:
        """查询 endpoint 对应的 pick-to 字段名。

        Args:
            endpoint_key: 端点注册表中的键名（如 "update_http_api"）。

        Returns:
            pick-to 字段名，如果该 endpoint 不需要 pick-to 则返回 None。
        """
        return cls.PICK_TO_FIELD_MAP.get(endpoint_key)

    @classmethod
    def get_folder_pick_to_field(cls, endpoint_key: str) -> str | None:
        """查询 endpoint 对应的父目录 pick-to 字段名。

        Args:
            endpoint_key: 端点注册表中的键名（如 "create_http_api"）。

        Returns:
            目录 pick-to 字段名，不支持时返回 None。
        """
        return cls.PARENT_FOLDER_PICK_TO.get(endpoint_key)

    @classmethod
    def extract_folder_id(cls, body: dict[str, Any] | None) -> int | None:
        """从请求体中提取父目录 ID。

        尝试常见字段名：folderId / folder_id / categoryId。

        Args:
            body: create/update 操作的请求体。

        Returns:
            目录 ID（整数），无法提取时返回 None。
        """
        if not body:
            return None
        for key in cls._FOLDER_ID_KEYS:
            value = body.get(key)
            if isinstance(value, int) and value > 0:
                return value
            if isinstance(value, str) and value.isdigit():
                return int(value)
        return None

    @staticmethod
    def extract_resource_id(path_params: dict[str, Any] | None) -> int | None:
        """从路径参数中提取资源 ID。

        排除 project_id、branch_id 等非资源 ID 参数后，
        返回第一个整数值。

        Args:
            path_params: call_endpoint() 传入的路径参数字典。

        Returns:
            资源 ID（整数），无法提取时返回 None。
        """
        if not path_params:
            return None
        for key, value in path_params.items():
            if key in _NON_RESOURCE_PATH_PARAMS:
                continue
            if isinstance(value, int):
                return value
            if isinstance(value, str) and value.isdigit():
                return int(value)
        return None
