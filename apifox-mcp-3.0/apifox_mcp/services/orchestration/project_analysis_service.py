"""
ProjectAnalysisService — 跨域项目健康分析
==========================================

只读分析服务，跨域交叉比对 API、Schema、Response、TestCase，
发现文档完整性和一致性问题。

设计原则:
    - 不继承 BaseService，不持有 ApifoxClient
    - 通过构造函数注入域服务
    - 所有操作只读，不产生任何副作用
    - 使用 ThreadPoolExecutor 并行获取 API 详情
"""

import concurrent.futures
import logging
from typing import Any
from .. import HttpApiService, SchemaService, ResponseService, TestCaseService
from ...domain import Result

logger = logging.getLogger("ApifoxMCP")


def _safe_extract_list(data: Any) -> list:
    """从 API 返回的 data 中安全提取列表。

    处理三种情况：data 本身是 list、data 是 {"data": [...]} 的 dict、data 为 None。

    Args:
        data: API 返回的 data 字段

    Returns:
        提取出的列表（失败时返回空列表）
    """
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        return data.get("data", []) or []
    return []


class ProjectAnalysisService:
    """跨域项目健康分析服务。

    组合 4 个域服务的只读方法，交叉比对发现:
        - 缺少响应定义的接口
        - 引用不存在 Schema 的接口
        - 未被引用的孤儿 Schema
        - 缺少测试用例的接口
        - 未被引用的孤儿响应组件
        - 缺少描述说明的接口
        - 引用不存在响应组件的接口
    """

    def __init__(
        self,
        project_id: int,
        http_api_service: HttpApiService,
        schema_service: SchemaService,
        response_service: ResponseService,
        test_case_service: TestCaseService,
    ) -> None:
        """初始化分析服务。

        Args:
            project_id: 项目 ID
            http_api_service: HTTP 接口域服务
            schema_service: 数据模型域服务
            response_service: 响应组件域服务
            test_case_service: 测试用例域服务
        """
        self._project_id = project_id
        self._http_api = http_api_service
        self._schema = schema_service
        self._response = response_service
        self._test_case = test_case_service

    # ------------------------------------------------------------------
    # 公共方法
    # ------------------------------------------------------------------

    def analyze_project_health(self) -> Result[dict[str, Any]]:
        """跨域分析项目健康状态。

        并行获取所有 API、Schema、Response、TestCase 的列表和详情，
        交叉比对发现文档完整性和一致性问题。

        Returns:
            Result.ok({
                "summary": {
                    "total_apis": int,
                    "total_schemas": int,
                    "total_responses": int,
                    "total_test_cases": int,
                    "issues_count": int
                },
                "issues": {
                    "apis_without_responses": [...],
                    "apis_without_descriptions": [...],
                    "orphan_schemas": [...],
                    "orphan_responses": [...],
                    "apis_without_test_cases": [...],
                    "apis_referencing_missing_schemas": [...],
                    "apis_referencing_missing_responses": [...]
                }
            })
        """
        # 1. 获取基础列表
        apis_result = self._http_api.list_http_apis()
        schemas_result = self._schema.list_schemas()
        responses_result = self._response.list_responses()
        test_cases_result = self._test_case.list_test_cases(self._project_id)

        # 检查列表获取是否成功
        for name, r in [
            ("APIs", apis_result),
            ("Schemas", schemas_result),
            ("Responses", responses_result),
            ("Test Cases", test_cases_result),
        ]:
            if not r.success:
                return Result.fail(f"获取{name}列表失败: {r.error}")

        api_list = _safe_extract_list(apis_result.data)
        schema_list = _safe_extract_list(schemas_result.data)
        response_list = _safe_extract_list(responses_result.data)
        tc_list = _safe_extract_list(test_cases_result.data)

        # 2. 构建索引集合
        all_schema_ids: set[int] = {s.get("id") for s in schema_list if s.get("id")}
        all_response_ids: set[int] = {r.get("id") for r in response_list if r.get("id")}

        # 3. 构建测试用例到 API 的映射
        api_to_tc: dict[int, list[dict]] = {}
        for tc in tc_list:
            api_id = tc.get("apiDetailId") if tc.get("apiDetailId") is not None else tc.get("api_id")
            if api_id:
                api_to_tc.setdefault(api_id, []).append(tc)

        # 4. 并行获取每个 API 的详情（用于检查 $ref 引用）
        api_details: dict[int, dict] = {}
        fetch_failures: list[dict[str, Any]] = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:
            futures = {
                executor.submit(self._http_api.get_http_api, self._project_id, api.get("id")): api
                for api in api_list if api.get("id")
            }
            for future in concurrent.futures.as_completed(futures):
                api = futures[future]
                api_id = api.get("id")
                api_name = api.get("name", "")
                try:
                    detail_result = future.result()
                    if detail_result.success:
                        api_details[api_id] = detail_result.data if isinstance(detail_result.data, dict) else {}
                    else:
                        logger.warning("获取 API %s (%s) 详情失败: %s", api_id, api_name, detail_result.error)
                        fetch_failures.append({"id": api_id, "name": api_name, "error": detail_result.error})
                except Exception as e:
                    logger.warning("获取 API %s (%s) 详情异常: %s", api_id, api_name, e)
                    fetch_failures.append({"id": api_id, "name": api_name, "error": str(e)})

        # 5. 分析各项问题
        issues = self._analyze_issues(
            api_list, api_details, all_schema_ids, all_response_ids, api_to_tc,
            schema_list, response_list,
        )

        # 统计问题总数
        total_issues = sum(len(v) for v in issues.values())

        return Result.ok({
            "summary": {
                "total_apis": len(api_list),
                "total_schemas": len(schema_list),
                "total_responses": len(response_list),
                "total_test_cases": len(tc_list),
                "issues_count": total_issues,
                "apis_analyzed": len(api_details),
                "fetch_failures": len(fetch_failures),
            },
            "issues": issues,
            "fetch_failures": fetch_failures if fetch_failures else None,
        })

    # ------------------------------------------------------------------
    # 私有分析方法
    # ------------------------------------------------------------------

    def _analyze_issues(
        self,
        api_list: list[dict],
        api_details: dict[int, dict],
        all_schema_ids: set[int],
        all_response_ids: set[int],
        api_to_tc: dict[int, list[dict]],
        schema_list: list[dict],
        response_list: list[dict],
    ) -> dict[str, list[dict]]:
        """执行所有维度的分析并汇总问题。"""

        # 构建被引用的 Schema/Response 集合
        referenced_schema_ids: set[int] = set()
        referenced_response_ids: set[int] = set()

        apis_without_responses: list[dict] = []
        apis_without_descriptions: list[dict] = []
        apis_referencing_missing_schemas: list[dict] = []
        apis_referencing_missing_responses: list[dict] = []
        apis_without_test_cases: list[dict] = []

        for api in api_list:
            api_id = api.get("id")
            api_name = api.get("name", "")
            api_method = api.get("method", "")
            api_path = api.get("path", "")
            api_desc = api.get("description", "")

            detail = api_details.get(api_id, {})

            # 检查缺少响应定义
            responses = detail.get("responses", [])
            if not responses:
                apis_without_responses.append({
                    "id": api_id, "name": api_name,
                    "method": api_method, "path": api_path,
                })

            # 检查引用不存在 Schema 和响应组件
            request_body = detail.get("requestBody", {}) or {}
            json_schema = request_body.get("jsonSchema", {}) or {}
            ref = json_schema.get("$ref", "")
            if ref:
                ref_id = self._extract_ref_id(ref)
                if ref_id and ref_id not in all_schema_ids:
                    apis_referencing_missing_schemas.append({
                        "id": api_id, "name": api_name,
                        "method": api_method, "path": api_path,
                        "missing_schema_id": ref_id,
                    })
                elif ref_id:
                    referenced_schema_ids.add(ref_id)

            # 检查响应组件引用
            # 仅处理含有 referencedResponseId 的条目（组件引用），
            # 内联响应（API 自有响应，无此字段）不参与缺失检测。
            for resp in responses:
                ref_id = resp.get("referencedResponseId")
                if ref_id is not None:
                    if ref_id not in all_response_ids:
                        apis_referencing_missing_responses.append({
                            "id": api_id, "name": api_name,
                            "method": api_method, "path": api_path,
                            "missing_response_id": ref_id,
                        })
                    else:
                        referenced_response_ids.add(ref_id)

                # 检查响应中的 Schema 引用
                resp_schema = resp.get("jsonSchema", {}) or {}
                ref = resp_schema.get("$ref", "")
                if ref:
                    ref_id = self._extract_ref_id(ref)
                    if ref_id:
                        referenced_schema_ids.add(ref_id)

            # 检查缺少描述
            if not api_desc or not api_desc.strip():
                apis_without_descriptions.append({
                    "id": api_id, "name": api_name,
                    "method": api_method, "path": api_path,
                })

            # 检查缺少测试用例
            if api_id not in api_to_tc or not api_to_tc[api_id]:
                apis_without_test_cases.append({
                    "id": api_id, "name": api_name,
                    "method": api_method, "path": api_path,
                })

        # 孤儿 Schema（未被任何接口引用）
        schema_name_map = {s.get("id"): s.get("name", "") for s in schema_list if s.get("id")}
        orphan_schemas = [
            {"id": sid, "name": schema_name_map.get(sid, "")}
            for sid in (all_schema_ids - referenced_schema_ids)
        ]

        # 孤儿响应组件（未被任何接口引用）
        response_name_map = {r.get("id"): r.get("name", "") for r in response_list if r.get("id")}
        orphan_responses = [
            {"id": rid, "name": response_name_map.get(rid, "")}
            for rid in (all_response_ids - referenced_response_ids)
        ]

        return {
            "apis_without_responses": apis_without_responses,
            "apis_without_descriptions": apis_without_descriptions,
            "orphan_schemas": orphan_schemas,
            "orphan_responses": orphan_responses,
            "apis_without_test_cases": apis_without_test_cases,
            "apis_referencing_missing_schemas": apis_referencing_missing_schemas,
            "apis_referencing_missing_responses": apis_referencing_missing_responses,
        }

    @staticmethod
    def _extract_ref_id(ref: str) -> int | None:
        """从 $ref 字符串中提取 Schema ID。

        格式: "#/definitions/12345"

        Args:
            ref: $ref 字符串

        Returns:
            Schema ID 或 None
        """
        if not ref or not isinstance(ref, str):
            return None
        parts = ref.rsplit("/", 1)
        if len(parts) == 2:
            try:
                return int(parts[1])
            except (ValueError, TypeError):
                return None
        return None
