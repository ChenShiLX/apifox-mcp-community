"""
TestCaseService — 测试用例管理服务
===================================

Layer 2 域，管理接口测试用例。
包含两个子组:
    1. 测试用例分类 (1 端点): list test-case-categories
    2. 测试用例 CRUD (5 端点): CRUD via projects/{projectId}/test-cases
"""

from typing import Any
from .base_service import BaseService
from ..domain import Result


class TestCaseService(BaseService):
    """测试用例管理服务。

    管理接口测试用例，包含 CRUD 和用例分类。
    Layer 2 动态注册。
    """

    __test__ = False  # 防止 pytest 收集为测试类

    # ==================================================================
    # 测试用例分类
    # ==================================================================

    def list_test_case_categories(self, project_id: int) -> Result[dict[str, Any]]:
        """获取测试用例分类列表。

        对应端点: list_test_case_categories
            (GET /api/v1/projects/{projectId}/test-case-categories)

        Args:
            project_id: 项目 ID

        Returns:
            Result.ok(data) — data 包含分类列表
        """
        return self._call(
            "list_test_case_categories",
            path_params={"projectId": project_id},
        )

    # ==================================================================
    # 测试用例 CRUD (projects/{projectId}/test-cases)
    # ==================================================================

    def list_test_cases(self, project_id: int) -> Result[dict[str, Any]]:
        """获取接口的测试用例列表。

        对应端点: list_test_cases
            (GET /api/v1/projects/{projectId}/test-cases)

        Args:
            project_id: 项目 ID

        Returns:
            Result.ok(data) — data 包含测试用例列表
        """
        return self._list("test_case", path_params={"projectId": project_id})

    def get_test_case(self, project_id: int, test_case_id: int) -> Result[dict[str, Any]]:
        """获取指定测试用例详情。

        对应端点: get_test_case_detail
            (GET /api/v1/projects/{projectId}/test-cases/{id})

        Args:
            project_id: 项目 ID
            test_case_id: 测试用例 ID

        Returns:
            Result.ok(data) — data 包含用例完整信息
        """
        return self._get(
            "test_case", "id", test_case_id,
            endpoint_key="get_test_case_detail",
            extra_path_params={"projectId": project_id},
        )

    # 创建时自动补齐的默认值，与 Apifox Web UI 行为一致
    _CREATE_DEFAULTS: dict[str, Any] = {
        "responseId": "0",
        "parameters": {"path": [], "query": [], "header": [], "cookie": []},
        "commonParameters": {"query": [], "body": [], "header": [], "cookie": []},
        "requestBody": {"parameters": [], "type": "none", "data": ""},
        "securityScheme": {"use": {}},
        "auth": {},
        "advancedSettings": {
            "disabledSystemHeaders": {},
            "SSLValidate": False,
            "followRedirects": True,
            "enableJsonc": False,
        },
        "inheritPreProcessors": {},
        "inheritPostProcessors": {},
        "inheritPreProcessorsSnapshot": [],
        "inheritPostProcessorsSnapshot": [],
        "tagIds": [],
        "preProcessors": [],
        "postProcessors": [],
    }

    @classmethod
    def _find_default_response_id(cls, api_data: dict[str, Any]) -> str | None:
        """从 API 详情中提取第一个 200 响应组件的 ID。"""
        responses = api_data.get("responses") or []
        for r in responses:
            if isinstance(r, dict) and r.get("code") == 200 and "id" in r:
                return str(r["id"])
        return None

    # Postman 风格断言 → Apifox 内部格式 映射
    _COMPARISON_MAP: dict[str, str] = {
        "equals": "equal",
        "not_equals": "notEqual",
        "notEquals": "notEqual",
        "eq": "equal",
        "neq": "notEqual",
        "not_equal": "notEqual",
        "exists": "exist",
        "isArray": "is_array",
        "is_array": "is_array",
        "contains": "contain",
        "not_contains": "not_contain",
        "notContains": "not_contain",
        "not_contain": "not_contain",
        # 自身即 Apifox 格式，保持原样
        "equal": "equal",
        "notEqual": "notEqual",
        "exist": "exist",
        "contain": "contain",
        "not_contain": "not_contain",
        "gte": "gte",
        "lte": "lte",
        "gt": "gt",
        "lt": "lt",
    }

    @classmethod
    def _parse_target(cls, target: str) -> tuple[str, str]:
        """将 Postman 风格 target 解析为 (subject, path)。

        例:
            response.status          → ("httpCode", "")
            response.json.code       → ("responseJson", "$.code")
            response.body.data.name  → ("responseJson", "$.data.name")
            response.header.X-Custom → ("responseHeader", "X-Custom")
        """
        if target == "response.status":
            return ("httpCode", "")
        if target.startswith("response.header."):
            header_name = target[len("response.header."):]
            return ("responseHeader", header_name)
        # response.json.xxx 或 response.body.xxx
        if target.startswith("response.json."):
            return ("responseJson", "$." + target[len("response.json."):])
        if target.startswith("response.body."):
            return ("responseJson", "$." + target[len("response.body."):])
        # 无法识别，保持原样
        return ("", target)

    @classmethod
    def _normalize_assertions(cls, post_processors: list[dict]) -> list[dict]:
        """将 Postman 风格 statements 断言转换为 Apifox 内部格式。

        检测条件: item["data"] 中有 "statements" 字段 → Postman 风格。
        一个 Postman assertion block 可能展开为多个 Apifox assertion block。
        """
        result: list[dict] = []
        for item in post_processors:
            if item.get("type") != "assertion":
                result.append(item)
                continue

            data = item.get("data", {})
            statements = data.get("statements")
            if not statements:
                # 已是 Apifox 内部格式，直接保留
                result.append(item)
                continue

            # Postman 风格：每条 statement 展开为一个独立 assertion block
            enable = item.get("enable", True)
            for i, stmt in enumerate(statements):
                subject, path = cls._parse_target(stmt.get("target", ""))
                comparison = cls._COMPARISON_MAP.get(stmt.get("comparison", ""), stmt.get("comparison", ""))

                apifox_data: dict[str, Any] = {
                    "name": stmt.get("name", f"断言{i+1}"),
                    "subject": subject,
                    "comparison": comparison,
                    "value": stmt.get("expect", ""),
                    "multipleValue": [],
                }
                if path:
                    apifox_data["path"] = path
                    apifox_data["extractSettings"] = {
                        "expression": path,
                        "continueExtractorSettings": {
                            "isContinueExtractValue": False,
                            "JsonArrayValueIndexValue": "",
                        },
                    }

                result.append({
                    "type": "assertion",
                    "data": apifox_data,
                    "defaultEnable": False,
                    "enable": enable,
                })

        return result

    def create_test_case(
        self,
        project_id: int,
        body: dict[str, Any],
    ) -> Result[dict[str, Any]]:
        """创建测试用例。

        对应端点: create_test_case
            (POST /api/v1/projects/{projectId}/test-cases)

        Args:
            project_id: 项目 ID
            body: 测试用例数据（包含 apiDetailId、categoryId 等）

        Returns:
            Result.ok(data) — data 包含创建的用例信息
        """
        # 自动补齐 path 和 responseId —— 从关联的 HTTP 接口获取
        api_data: dict[str, Any] | None = None
        if "apiDetailId" in body:
            need_path = "path" not in body
            need_response = body.get("responseId") in (None, "0")
            if need_path or need_response:
                api_result = self._call(
                    "get_http_api_detail",
                    path_params={"projectId": project_id, "httpApiId": body["apiDetailId"]},
                )
                if api_result.success and isinstance(api_result.data, dict):
                    api_data = api_result.data
                    if need_path:
                        api_path = api_data.get("path")
                        if api_path:
                            body["path"] = api_path
                    if need_response:
                        default_resp = self._find_default_response_id(api_data)
                        if default_resp:
                            body["responseId"] = default_resp

        # 自动补齐 parameters 的 4 个子键（网页端依赖全部 4 个 key 来渲染）
        if "parameters" in body:
            for slot in ("path", "query", "header", "cookie"):
                if slot not in body["parameters"]:
                    body["parameters"][slot] = []

        # 自动补齐 Web UI 默认值（不覆盖调用方已传入的值）
        for key, default in self._CREATE_DEFAULTS.items():
            if key not in body:
                body[key] = default

        # 自动转换 Postman 风格断言为 Apifox 内部格式
        if body.get("postProcessors"):
            body["postProcessors"] = self._normalize_assertions(body["postProcessors"])

        return self._call(
            "create_test_case",
            path_params={"projectId": project_id},
            body=body,
        )

    def update_test_case(
        self,
        project_id: int,
        test_case_id: int,
        body: dict[str, Any],
    ) -> Result[dict[str, Any]]:
        """修改测试用例。

        对应端点: update_test_case
            (PUT /api/v1/projects/{projectId}/test-cases/{id})

        Args:
            project_id: 项目 ID
            test_case_id: 测试用例 ID
            body: 更新数据

        Returns:
            Result.ok(data) — data 包含更新后的用例信息
        """
        # 自动转换 Postman 风格断言为 Apifox 内部格式
        if body.get("postProcessors"):
            body["postProcessors"] = self._normalize_assertions(body["postProcessors"])

        return self._call(
            "update_test_case",
            path_params={"projectId": project_id, "id": test_case_id},
            body=body,
        )

    def delete_test_case(
        self, project_id: int, test_case_id: int
    ) -> Result[dict[str, Any]]:
        """删除测试用例。

        对应端点: delete_test_case
            (DELETE /api/v1/projects/{projectId}/test-cases/{id})

        Args:
            project_id: 项目 ID
            test_case_id: 测试用例 ID

        Returns:
            Result.ok(data) 或 Result.fail(error)
        """
        return self._call(
            "delete_test_case",
            path_params={"projectId": project_id, "id": test_case_id},
        )
