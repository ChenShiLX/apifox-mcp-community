"""
核心工具注册 - Layer 1 常驻工具
===============================

MCP 服务器启动时自动注册，始终对 AI 可见。
提供项目信息查询、域发现/激活/去激活、导入导出等全局功能。

工具分层:
    - 通用工具 (3-4 个):
        get_project_info, search_project, export_openapi (全模式)
        import_openapi (除 review 集群外的所有模式，review 零写入)
    - 动态管理工具 (5 个，仅 dynamic 模式): list_tool_domains, activate_domain,
      deactivate_domain, get_active_domains, get_tool_summary
"""

import asyncio
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any

from mcp.server.fastmcp import Context

from ..domain import DomainName, ExportFormat, OASVersion, ExportScopeType, ImportOverwriteBehavior, BatchCallOnError
from ..domain.constants import DOMAIN_LABELS, DOMAIN_TOOL_COUNTS
from ..domain.models import ToolMeta
from ..utils import ok, fail, DEFAULT_LIMIT, MAX_LIMIT
from .tool_registry import (
    TOOL_CATALOG,
    ACTIVE_TOOLS,
    activate_domain_tools,
    deactivate_domain_tools,
    get_active_domains as _get_active_domains,
    get_domain_info,
)

def register_core_tools(mcp, container, mode: str = "dynamic", cluster_name: str | None = None) -> list[str]:
    """注册 Layer 1 常驻工具。返回工具名列表。

    根据运行模式注册不同的工具组合：
        ┌──────────────┬──────────────────────────────────────────────┐
        │ 模式         │ 注册的工具                                   │
        ├──────────────┼──────────────────────────────────────────────┤
        │ dynamic      │ 全部 9 个：get_project_info, search_project, │
        │              │ batch_call, import_openapi, export_openapi,  │
        │              │ list_tool_domains, activate_domain,          │
        │              │ deactivate_domain, get_active_domains,       │
        │              │ get_tool_summary                             │
        ├──────────────┼──────────────────────────────────────────────┤
        │ full/custom  │ 4 个通用：get_project_info, search_project,  │
        │              │ batch_call, import_openapi, export_openapi   │
        │              │ （不含动态管理工具——full 模式下所有工具已     │
        │              │  预加载，无需 activate/deactivate）          │
        ├──────────────┼──────────────────────────────────────────────┤
        │ cluster      │ 同 full，但 review 集群跳过 import_openapi   │
        │              │ （确保零写入风险）                            │
        └──────────────┴──────────────────────────────────────────────┘

    Args:
        mcp: FastMCP 实例
        container: ServiceContainer 实例
        mode: 运行模式 ("dynamic" | "full" | "cluster" | "custom")
        cluster_name: 集群名称（仅 mode="cluster" 时有效）。
              review 集群跳过 import_openapi 以确保零写入风险。

    Returns:
        已注册的工具名列表
    """
    names = []

    # ================================================================
    # 1. get_project_info
    # ================================================================

    @mcp.tool()
    def get_project_info(
    ) -> dict:
        """获取项目综合信息（摘要 + 统计 + 设置）。

        聚合项目的多项基本信息，一次调用即可获得项目全貌。

        Returns:
            成功: {"success": true, "data": {"info": {...}, "stats": {...}, "settings": {...}}}
            失败: {"error": "错误描述"}
        """
        svc = container.project_service

        # 获取基本信息
        info_result = svc.get_project_info(container.project_id)
        if not info_result.success:
            return fail(info_result.error or "获取项目信息失败")

        # 获取统计信息
        stats_result = svc.get_project_states()
        stats_data = stats_result.data if stats_result.success else None

        # 获取项目设置
        settings_result = svc.get_project_settings()
        settings_data = settings_result.data if settings_result.success else None

        return ok({
            "info": info_result.data,
            "stats": stats_data,
            "settings": settings_data,
        })
    names.append("get_project_info")

    # ================================================================
    # 2. search_project
    # ================================================================

    @mcp.tool()
    def search_project(
        query: str,
        domain: DomainName | None = None,
        max_results: int = 30,
    ) -> dict:
        """跨域搜索项目内容。

        在项目摘要中搜索匹配 query 关键词的内容。
        可指定域缩小搜索范围。

        Args:
            query: 搜索关键词（匹配接口名、路径、Schema 名等）
            domain: 限定搜索的功能域，不传则搜索所有域
                可选值: http_api | schema | response | environment | global_param |
                        test_case | test_scenario | test_report | doc |
                        custom_endpoint | websocket
            max_results: 最大返回条数（默认 30，0 = 不限制，最大 500）

        Returns:
            成功: {"success": true, "matches": [{"domain": "http_api", "name": "获取用户", "id": 123}, ...]}
            失败: {"error": "错误描述"}

        Note:
            不指定 domain 时会并发查询所有域，可能超时。建议指定 domain 缩小范围。
        """
        query_lower = query.lower()
        matches: list[dict[str, Any]] = []

        # === 第 1 层：搜索摘要树（目录/分类名称） ===
        svc = container.project_service
        with_fields = []
        if domain is None or domain == "http_api":
            with_fields.append("endpointFolders")
        if domain is None or domain == "schema":
            with_fields.append("schemaFolders")
        if domain is None or domain == "test_scenario":
            with_fields.append("testScenarioFolders")
        if domain is None or domain == "test_case":
            with_fields.append("testCaseCategories")
        if domain is None:
            with_fields.extend(["testSuiteFolders"])

        if with_fields:
            result = svc.get_project_summary(
                project_id=container.project_id,
                with_fields=",".join(with_fields),
            )
            if result.success:
                for m in _search_in_summary(result.data, query_lower):
                    m.setdefault("domain", "summary")
                    matches.append(m)

        # === 第 2 层：搜索各域 list API（单个资源名称） ===
        # 直接引用 container 属性，避免硬编码字符串导致重构时静默失败
        import logging
        _search_logger = logging.getLogger("ApifoxMCP")

        # DOMAIN_SEARCHERS 的 needs_pid 参数说明：
        #   True  = 该域的 list 端点需要 project_id 作为路径参数
        #           （如 /api/v1/projects/{projectId}/test-cases）
        #   False = 该域的 list 端点不需要 project_id
        #           （如 /api/v1/api-details，project_id 在 X-Project-Id header 中）
        # 这个差异来自 Apifox API 本身的设计不统一——部分端点用路径参数，
        # 部分用 header，需要在此区分。
        _DOMAIN_SEARCHERS: list[tuple[str, Any, str, bool]] = [
            ("http_api",       container.http_api_service,       "list_http_apis",          False),
            ("schema",         container.schema_service,         "list_schemas",            False),
            ("environment",    container.environment_service,    "list_environments",       False),
            ("global_param",   container.global_param_service,   "list_global_params",      False),
            ("response",       container.response_service,       "list_responses",          False),
            ("test_case",      container.test_case_service,      "list_test_cases",         True),
            ("test_scenario",  container.test_scenario_service,  "list_test_scenario_tree", True),
            ("test_report",    container.test_report_service,    "list_test_reports",       True),
            ("doc",            container.doc_service,             "list_docs",               False),
            ("custom_endpoint",container.custom_endpoint_service, "list_custom_endpoints",   True),
            ("websocket",      container.websocket_service,       "list_websocket_apis",     True),
        ]

        def _search_domain(dom_key, service, method_name, needs_pid):
            """单个域的搜索任务（供线程池并行执行）。

            Returns:
                dict: {"matches": [...], "error": str | None}
            """
            result: dict[str, Any] = {"matches": [], "error": None}
            try:
                method = getattr(service, method_name, None)
                if method is None:
                    _search_logger.warning(
                        "search_project: method '%s' not found on %s service",
                        method_name, dom_key,
                    )
                    result["error"] = f"method '{method_name}' not found on {dom_key} service"
                    return result
                args = (container.project_id,) if needs_pid else ()
                call_result = method(*args)
                if call_result.success:
                    for m in _search_in_list(call_result.data, query_lower, dom_key):
                        result["matches"].append(m)
                else:
                    _search_logger.warning(
                        "search_project: domain '%s' search returned error: %s",
                        dom_key, call_result.error,
                    )
                    result["error"] = call_result.error
            except Exception as e:
                _search_logger.warning(
                    "search_project: domain '%s' search failed: %s", dom_key, e
                )
                result["error"] = str(e)
            return result

        # 并行执行各域搜索，将 12 次串行 HTTP 调用降为单次最慢调用时间
        active_searchers = [
            (dom_key, service, method_name, needs_pid)
            for dom_key, service, method_name, needs_pid in _DOMAIN_SEARCHERS
            if domain is None or domain == dom_key
        ]
        failed_domains: list[dict[str, str]] = []
        if active_searchers:
            with ThreadPoolExecutor(max_workers=min(len(active_searchers), 8)) as executor:
                futures = {
                    executor.submit(_search_domain, dom_key, service, method_name, needs_pid): dom_key
                    for dom_key, service, method_name, needs_pid in active_searchers
                }
                for future in as_completed(futures):
                    dom_result = future.result()
                    matches.extend(dom_result["matches"])
                    if dom_result["error"]:
                        failed_domains.append({
                            "domain": futures[future],
                            "error": dom_result["error"],
                        })

        # 去重（按 domain + id 或 domain + name）
        seen = set()
        unique = []
        for m in matches:
            key = (m.get("domain", ""), m.get("id") or m.get("name", ""))
            if key not in seen:
                seen.add(key)
                unique.append(m)

        # 截断（max_results 控制）
        total_found = len(unique)
        effective_limit = max_results
        if effective_limit < 0:
            effective_limit = DEFAULT_LIMIT
        elif effective_limit > MAX_LIMIT:
            effective_limit = MAX_LIMIT

        if effective_limit > 0 and effective_limit < total_found:
            unique = unique[:effective_limit]

        response_data: dict[str, Any] = {
            "matches": unique,
            "query": query,
            "total_found": total_found,
            "has_more": 0 < effective_limit < total_found,
        }
        if response_data["has_more"]:
            response_data["hint"] = (
                f"已返回前 {len(unique)}/{total_found} 条匹配。"
                f"需要更多？增大 max_results 参数（最大 {MAX_LIMIT}），或用 domain 参数缩小搜索范围。"
            )
        if failed_domains:
            response_data["failed_domains"] = failed_domains
            response_data["search_hint"] = "部分域搜索失败，结果可能不完整。详见 failed_domains 字段。"
        return ok(response_data)

    def _search_in_summary(
        data: Any, query_lower: str
    ) -> list[dict[str, Any]]:
        """递归搜索摘要树中的匹配项（目录/分类名称）。

        对于 dict 中的每个键值对：
        - 如果当前节点有 name/path 匹配 query → 加入结果
        - 递归进入子节点继续搜索
        - 显式跳过已检查的字段（name, id, type），避免在已匹配的
          节点上重复递归，同时也防止将 id 等数字字段作为搜索目标
        """
        matches: list[dict[str, Any]] = []

        if isinstance(data, dict):
            name = str(data.get("name", "") or "")
            path = str(data.get("path", "") or "")
            if (name and query_lower in name.lower()) or (path and query_lower in path.lower()):
                match: dict[str, Any] = {"name": name}
                if data.get("type"):
                    match["type"] = data["type"]
                if "id" in data:
                    match["id"] = data["id"]
                if path:
                    match["path"] = path
                matches.append(match)

            for key, value in data.items():
                # 跳过已检查的叶子字段：name/id/type 已经在上面处理过，
                # 它们没有子节点可递归，跳过避免无意义的栈深度
                if key in ("name", "id", "type"):
                    continue
                matches.extend(_search_in_summary(value, query_lower))

        elif isinstance(data, list):
            for item in data:
                if isinstance(item, dict):
                    matches.extend(_search_in_summary(item, query_lower))

        return matches

    def _search_in_list(
        data: Any, query_lower: str, domain_label: str
    ) -> list[dict[str, Any]]:
        """搜索 list API 返回结果中的匹配项（单个资源名称）。

        Apifox 不同域的 list API 返回格式不统一，需要兼容多种嵌套结构：
            - 纯列表: [{"name": "...", "id": ...}, ...]
            - 单层 data: {"data": [...]}
            - 双层 data: {"data": {"data": [...]}}
              （某些端点如 list_http_apis 经过 apifox_client 的自动解包后
               仍有一层 data 包裹——解包逻辑见 apifox_client.py:155-163）
            - 场景树: {"testScenarios": [...]}
            - 通用 items/list 键: {"items": [...]} 或 {"list": [...]}

        策略：优先探测已知键（data/testScenarios/items/list），
        未找到列表结构时回退到递归搜索（_search_in_summary）。
        """
        matches: list[dict[str, Any]] = []
        items: list[Any] = []

        if isinstance(data, list):
            items = data
        elif isinstance(data, dict):
            # 递归探测嵌套的 data 键，直到找到列表
            # 双层嵌套的原因：apifox_client 只剥离了一层 data 包裹，
            # 但某些旧端点（如 list_http_apis）的响应本身包含
            # {"success": true, "data": {"data": [...]}} 结构，
            # 经过 client 解包后变成 {"data": [...]}，这里再处理一次。
            cursor: Any = data
            while isinstance(cursor, dict):
                found = False
                for candidate_key in ("data", "testScenarios", "items", "list"):
                    candidate = cursor.get(candidate_key)
                    if isinstance(candidate, list):
                        items = candidate
                        found = True
                        break
                    elif isinstance(candidate, dict):
                        # 进入内层 dict（处理双层 data 嵌套）
                        cursor = candidate
                        found = True
                        break
                if found:
                    break
            if not items:
                # 兜底：没有找到列表键 → 递归搜索 dict 中的 name 字段
                return _search_in_summary(data, query_lower)

        for item in items:
            if not isinstance(item, dict):
                continue
            name = str(item.get("name", "") or "")
            path = str(item.get("path", "") or "")
            method = str(item.get("method", "") or "")
            description = str(item.get("description", "") or "")
            if (
                (name and query_lower in name.lower())
                or (path and query_lower in path.lower())
                or (method and query_lower in method.lower())
                or (description and query_lower in description.lower())
            ):
                match: dict[str, Any] = {"domain": domain_label, "name": name}
                if "id" in item:
                    match["id"] = item["id"]
                if item.get("method"):
                    match["method"] = item["method"]
                if item.get("path"):
                    match["path"] = item["path"]
                matches.append(match)
            # 递归处理嵌套 children（如场景树）
            if "children" in item and isinstance(item["children"], list):
                matches.extend(_search_in_list(item["children"], query_lower, domain_label))

        return matches

    names.append("search_project")

    # ================================================================
    # 以下工具仅在 dynamic 模式下注册
    # ================================================================

    if mode == "dynamic":

        # ================================================================
        # 3. list_tool_domains
        # ================================================================

        @mcp.tool()
        def list_tool_domains() -> dict:
            """列出所有可用功能域及工具数量。

            查看 15 个功能域的名称、中文描述、工具数量和激活状态。
            用于决定需要激活哪个域。

            `active` 字段反映域的运行时注册状态（是否已调用 activate_domain）。

            Returns:
                成功: {"success": true, "domains": [{"name": "http_api", "label": "HTTP 接口管理", "tool_count": 10, "active": false}, ...]}
            """
            domains = get_domain_info()
            return ok({
                "domains": domains,
                "total_domains": len(domains),
                "active_domains": _get_active_domains(),
                "total_tools": sum(d["tool_count"] for d in domains),
                "hint": "使用 activate_domain 激活需要的域后即可使用对应工具",
            })
        names.append("list_tool_domains")

        # ================================================================
        # 4. activate_domain
        # ================================================================

        @mcp.tool()
        async def activate_domain(
            domain: DomainName,
            ctx: Context,
            readonly: bool = False,
        ) -> dict:
            """激活功能域，动态注册该域的所有工具。

            调用后指定域的 CRUD 工具将通过 tools/list_changed 通知动态加载，
            AI 即可调用该域的所有操作。

            重复激活已激活的域是安全的（幂等操作）。

            Args:
                domain: 要激活的功能域名称
                    可选值: http_api | schema | response | environment | global_param |
                            test_case | test_scenario | test_report | doc |
                            custom_endpoint | websocket | import_export
                readonly: 仅注册读工具（list_*/get_*/search_*），
                    False（默认）注册全部工具。适用于审查/审计场景。

            Returns:
                成功: {"success": true, "activated": ["list_http_apis", ...], "domain": "http_api"}
                失败: {"error": "未知功能域: xxx"}

            See Also:
                deactivate_domain — 移除域的工具
                list_tool_domains — 查看所有可用域
            """
            try:
                tool_names = activate_domain_tools(mcp, domain, container, readonly=readonly)
            except ValueError as e:
                return fail(str(e))
            except ImportError as e:
                return fail(f"加载域 '{domain}' 失败: {e}")

            # 如果有新注册的工具，发送 list_changed 通知
            if tool_names:
                try:
                    await ctx.session.send_tool_list_changed()
                    await asyncio.sleep(1)  # 等待客户端拉取更新后的工具列表
                except Exception:
                    pass  # list_changed 通知发送失败不影响注册结果

            perm_note = "（只读）" if readonly else ""
            return ok({
                "domain": domain,
                "activated": tool_names,
                "count": len(tool_names),
                "hint": (
                    f"已激活 {DOMAIN_LABELS.get(domain, domain)} 域{perm_note}。"
                    "若调用新工具失败，可能是客户端工具列表正在更新，稍后重试即可。"
                ),
            })
        names.append("activate_domain")

        # ================================================================
        # 5. deactivate_domain
        # ================================================================

        @mcp.tool()
        async def deactivate_domain(
            domain: DomainName,
            ctx: Context,
        ) -> dict:
            """移除功能域，注销该域的所有工具。

            调用后指定域的工具将被移除，客户端通过 tools/list_changed
            通知感知变化。释放 Token 上下文空间。

            Args:
                domain: 要移除的功能域名称

            Returns:
                成功: {"success": true, "deactivated": ["list_http_apis", ...], "domain": "http_api"}
                失败: {"error": "未知功能域: xxx"}

            See Also:
                activate_domain — 激活域的工具
                get_active_domains — 查看当前激活的域
            """
            tool_names = deactivate_domain_tools(mcp, domain)

            if tool_names:
                try:
                    await ctx.session.send_tool_list_changed()
                    await asyncio.sleep(1)  # 等待客户端拉取更新后的工具列表
                except Exception:
                    pass

            return ok({
                "domain": domain,
                "deactivated": tool_names,
                "count": len(tool_names),
                "hint": (
                    f"已移除 {DOMAIN_LABELS.get(domain, domain)} 域的工具。"
                    "若仍看到已移除的工具，客户端工具列表可能尚未更新，稍后即会同步。"
                ),
            })
        names.append("deactivate_domain")

        # ================================================================
        # 6. get_active_domains
        # ================================================================

        @mcp.tool()
        def get_active_domains() -> dict:
            """查看当前激活的功能域及其工具数量。

            Returns:
                成功: {"success": true, "active_domains": ["http_api"], "domain_count": 1}
            """
            active = _get_active_domains()
            details = [
                {
                    "name": d,
                    "label": DOMAIN_LABELS.get(d, d),
                    "tool_count": DOMAIN_TOOL_COUNTS.get(d, 0),
                }
                for d in active
            ]
            return ok({
                "active_domains": active,
                "domain_count": len(active),
                "details": details,
            })
        names.append("get_active_domains")

        # ================================================================
        # 7. get_tool_summary
        # ================================================================

        @mcp.tool()
        def get_tool_summary() -> dict:
            """获取所有工具的概要说明。

            列出 Layer 1 核心工具和所有 Layer 2 功能域的概要信息，
            包括每个域的工具数量和中文描述。

            Returns:
                成功: {"success": true, "core_tools": [...], "domains": [...], "total_tools": 79}
            """
            core_info = [
                {"name": "get_project_info", "description": "获取项目综合信息（摘要+统计+设置）"},
                {"name": "search_project", "description": "跨域搜索项目内容（接口/模型/用例等）"},
                {"name": "batch_call", "description": "批量调用多个工具，支持前一步结果引用"},
                {"name": "list_tool_domains", "description": "列出所有可用功能域及工具数量"},
                {"name": "activate_domain", "description": "激活指定域，动态注册其所有工具"},
                {"name": "deactivate_domain", "description": "移除指定域，注销其所有工具"},
                {"name": "get_active_domains", "description": "查看当前已激活的功能域"},
                {"name": "get_tool_summary", "description": "本工具 — 列出所有工具的概要说明"},
                {"name": "import_openapi", "description": "导入 OpenAPI/Swagger 格式数据到项目"},
                {"name": "export_openapi", "description": "导出项目为 OpenAPI/Swagger 格式"},
            ]

            domains = get_domain_info()
            total_domain_count = sum(d["tool_count"] for d in domains)
            # project 域的 5 个工具（含 batch_call）已包含在 core_tools 中，避免重复计数
            project_domain_count = next((d["tool_count"] for d in domains if d["name"] == "project"), 0)

            return ok({
                "core_tools": core_info,
                "domains": domains,
                "total_core_tools": len(core_info),
                "total_domain_tools": total_domain_count - project_domain_count,
                "total_tools": len(core_info) + total_domain_count - project_domain_count,
                "hint": "使用 activate_domain 激活需要的域后即可使用对应工具",
            })
        names.append("get_tool_summary")

    # ================================================================
    # 8. import_openapi（review 集群跳过，确保零写入）
    # ================================================================

    if cluster_name != "review":
        @mcp.tool()
        def import_openapi(
            data: str,
            format: str = "openapi",
            overwrite_behavior: ImportOverwriteBehavior = "KEEP_EXISTING",
        ) -> dict:
            """导入 OpenAPI/Swagger 数据到项目。

            将外部 OpenAPI 规范文件的 JSON/YAML 内容导入到 Apifox 项目中，
            自动创建接口、Schema 和目录结构。

            Args:
                data: OpenAPI/Swagger 规范的完整 JSON 或 YAML 字符串
                format: 数据格式（openapi=OpenAPI 3.x, swagger=Swagger 2.0）
                overwrite_behavior: 同名接口覆盖策略
                    - OVERWRITE_EXISTING: 覆盖已有接口
                    - AUTO_MERGE: 自动合并
                    - KEEP_EXISTING: 保留已有（默认，跳过同名）
                    - CREATE_NEW: 始终新建

            Returns:
                成功: {"success": true, "data": {"importedApiCount": 10, "importedSchemaCount": 5, "errors": [], "warnings": []}}
                其中 errors 列出导入失败的条目及原因（冲突、格式错误等）。即使 success=true 也应检查 errors 数组。
                失败: {"error": "导入失败原因"}

            Note:
                ⚠️ 此操作可能批量创建/覆盖多个接口、模型和响应组件，造成不可逆后果。
                调用之前必须向用户询问并征得同意。
                - 导入是异步操作，大文件可能需要较长时间
                - 导入前请确认 format 参数与数据格式一致
                - overwrite_behavior=OVERWRITE_EXISTING 会覆盖同名接口，数据不可恢复
                - 返回 success=true 不代表全部成功——检查 data.errors 确认是否有部分接口被跳过

            See Also:
                export_openapi — 导出项目为 OpenAPI 格式
            """
            svc = container.import_export_service
            result = svc.import_openapi(
                project_id=container.project_id,
                file_data=data,
                format=format,
                overwrite_behavior=overwrite_behavior,
            )
            if result.success:
                return ok(result.data)
            return fail(result.error or "导入失败")
        names.append("import_openapi")

    # ================================================================
    # 9. export_openapi
    # ================================================================

    @mcp.tool()
    def export_openapi(
        output_dir: str = ".",
        export_format: ExportFormat = "JSON",
        version: OASVersion = "3.1",
        api_scope: ExportScopeType = "ALL",
        api_scope_ids: str | None = None,
    ) -> dict:
        """导出项目为 OpenAPI 文件，返回摘要信息。

        完整 OpenAPI 数据写入本地文件以避免返回过长 JSON 撑爆上下文，
        工具仅返回文件路径、大小、paths/schemas 数量等摘要。

        Args:
            output_dir: 文件输出目录，默认 "."（当前目录）。如 "./exports"。建议使用绝对路径
            export_format: 导出格式。
                - JSON: JSON 格式（推荐）
                - YAML: 写入 .yaml 文件
            version: OpenAPI 规范版本。
                - 3.1: OpenAPI 3.1（推荐）
                - 3.0: OpenAPI 3.0
                - 2.0: 注意——Swagger 2.0 当前版本不支持，会导致 Internal Error。请使用 3.0 或 3.1
            api_scope: 导出范围
                - ALL: 全部接口（默认）
                - SELECTED_TAGS: 按标签筛选
                - SELECTED_ENDPOINTS: 按接口 ID 筛选
                - SELECTED_FOLDERS: 按目录筛选
            api_scope_ids: 范围限定 ID（api_scope 非 ALL 时必传）

        Returns:
            成功: {"success": true, "data": {"file": "/abs/path/to/openapi.json", "size_kb": 123.5,
                    "summary": {"openapi": "3.1.0", "paths_count": 45, "schemas_count": 12,
                    "endpoints_count": 45}}}
            失败: {"error": "导出失败原因"}

        See Also:
            import_openapi — 导入 OpenAPI 数据
        """
        svc = container.import_export_service
        result = svc.export_openapi(
            project_id=container.project_id,
            export_format=export_format,
            version=version,
            api_scope=api_scope,
            api_scope_ids=api_scope_ids,
        )
        if not result.success:
            return fail(result.error or "导出失败")

        data = result.data

        # ============================================================
        # YAML / JSON 格式处理
        # ============================================================
        # Apifox API 在 YAML 格式下返回 {"raw": "<yaml_string>"}，
        # JSON 格式下直接返回解析后的 dict。
        # 需要统一两个路径：文件写入 和 summary 构建。
        if export_format == "YAML":
            try:
                import yaml
            except ImportError:
                return fail("需要 pyyaml 库才能导出 YAML 格式。请运行: pip install pyyaml")

            file_ext = "yaml"
            if isinstance(data, dict) and "raw" in data and isinstance(data["raw"], str):
                # API 返回了 raw YAML 字符串 → 直接写入，同时解析用于 summary
                file_content = data["raw"]
                try:
                    parsed = yaml.safe_load(data["raw"])
                    if not isinstance(parsed, dict):
                        parsed = {}
                except yaml.YAMLError:
                    parsed = {}
            else:
                # 兼容 API 直接返回 JSON dict 的情况 → dump 为 YAML
                try:
                    file_content = yaml.dump(data, allow_unicode=True, default_flow_style=False, sort_keys=False)
                    parsed = data if isinstance(data, dict) else {}
                except Exception as e:
                    return fail(f"JSON→YAML 转换失败: {e}")
        else:
            file_content = json.dumps(data, ensure_ascii=False, indent=2)
            file_ext = "json"
            parsed = data if isinstance(data, dict) else {}

        # ============================================================
        # 写入本地文件
        # ============================================================
        target_dir = os.path.abspath(output_dir) if output_dir else os.getcwd()
        try:
            os.makedirs(target_dir, exist_ok=True)
        except OSError as e:
            return fail(f"无法创建输出目录 {target_dir}: {e}")

        safe_project_id = "".join(c for c in str(container.project_id) if c.isalnum() or c in "-_")
        scope_suffix = f"_{api_scope.lower()}" if api_scope != "ALL" else ""
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        filename = f"apifox_openapi_{safe_project_id}{scope_suffix}_{timestamp}.{file_ext}"
        filepath = os.path.join(target_dir, filename)

        try:
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(file_content)
        except OSError as e:
            return fail(f"写入文件失败 {filepath}: {e}")

        # ============================================================
        # 构建摘要（统一从 parsed dict 提取）
        # ============================================================
        file_size = os.path.getsize(filepath)
        paths = parsed.get("paths", {})
        schemas = parsed.get("components", {}).get("schemas", {})

        summary = {
            "openapi": parsed.get("openapi", ""),
            "paths_count": len(paths),
            "schemas_count": len(schemas),
            "endpoints_count": sum(len(methods) for methods in paths.values()) if paths else 0,
        }

        return ok({
            "file": filepath,
            "size_kb": round(file_size / 1024, 1),
            "size_bytes": file_size,
            "summary": summary,
        })
    names.append("export_openapi")

    # ================================================================
    # 5. batch_call — 批量调用元工具（所有模式）
    # ================================================================
    # 该工具是所有模式下的核心工具，允许 AI 在一次调用中批量执行多个工具，
    # 支持 $N.data.field 引用前一步返回结果。

    @mcp.tool()
    def batch_call(
        calls: str,
        on_error: BatchCallOnError = "stop",
    ) -> dict:
        """批量调用多个工具，支持前一步结果引用。

        将多个工具调用打包为一次请求，减少 AI 往返次数。
        支持通过 $N.data.field 语法引用前一步的返回结果。

        Args:
            calls: 工具调用列表 JSON 字符串，格式:
                   [{"tool_name": "create_schema", "params": {"name": "User", ...}},
                    {"tool_name": "create_http_api", "params": {"method": "GET", "path": "/users",
                     "request_body": {"jsonSchema": {"$ref": "#/definitions/$0.data.id"}}}}]
            on_error: 错误处理策略，"stop"=首次失败立即返回（默认），"continue"=收集所有错误继续执行

        Returns:
            {"success": true, "data": {"results": [...], "total": N, "all_succeeded": bool}}
            每个 result: {"index": i, "tool_name": "...", "success": bool, "result": {...} | "error": "..."}

        Note:
            - $N 引用第 N 个调用（0-indexed）的完整返回，如 $0.data.id
            - 不能递归调用 batch_call 自身
            - 工具名称必须是已注册的有效 MCP 工具

        See Also:
            scaffold_crud_module — 一键创建 CRUD 模块（组合工具）
        """
        import json
        import re

        from .tool_registry import TOOL_EXECUTORS

        # 解析 calls JSON
        try:
            call_list = json.loads(calls)
        except json.JSONDecodeError as e:
            return fail(f"calls 参数 JSON 解析失败: {e}")

        if not isinstance(call_list, list):
            return fail("calls 参数必须为 JSON 数组")
        if len(call_list) == 0:
            return fail("calls 数组不能为空")
        if len(call_list) > 50:
            return fail(f"单次批量调用最多 50 个工具，实际 {len(call_list)}")

        results: list[dict] = []
        result_context: list[dict] = []
        """前序步骤的完整返回结果（按调用顺序）。

        $ref 解析器依赖此列表：$N.data.field 从 result_context[N] 中提取值。
        每个步骤执行后会将其原始返回 dict push 到此列表，无论成功或失败。
        这样即使步骤失败，后续步骤仍然可以引用其错误信息。
        """

        # $ref 解析器: "$0.data.id" -> result_context[0]["data"]["id"]
        # 正则分组: $1 = 索引数字, $2 = 点号分隔的字段路径
        ref_pattern = re.compile(r'^\$(\d+)\.(.+)$')

        for i, call in enumerate(call_list):
            tool_name = call.get("tool_name", "") if isinstance(call, dict) else ""
            params = call.get("params", {}) if isinstance(call, dict) else {}

            if not tool_name:
                err_result = {"index": i, "tool_name": "", "success": False, "error": "缺少 tool_name 字段"}
                results.append(err_result)
                if on_error == "stop":
                    return ok({"results": results, "total": len(results), "all_succeeded": False})
                continue

            # 禁止递归
            if tool_name == "batch_call":
                err_result = {"index": i, "tool_name": tool_name, "success": False, "error": "不允许递归调用 batch_call"}
                results.append(err_result)
                if on_error == "stop":
                    return ok({"results": results, "total": len(results), "all_succeeded": False})
                continue

            # ============================================================
            # 两层安全检查：防止越权调用
            # ============================================================
            # Layer 1: 工具是否存在且可执行？
            #   TOOL_EXECUTORS 由 main.py 的 _patched_mcp_tool 维护，
            #   所有通过 @mcp.tool() 注册过的工具都在此映射中。
            #
            # Layer 2: 工具当前是否对 AI 可见（在激活集中）？
            #   ACTIVE_TOOLS 由 tool_registry 的 activate/deactivate 维护，
            #   反映当前 session 的工具可见性状态。
            #
            # 为什么需要两层？
            #   仅检查 TOOL_EXECUTORS 不够——工具可能已被 deactivate_domain
            #   移除但仍在 TOOL_EXECUTORS 中（执行器不清理）。
            #   如果只检查 TOOL_EXECUTORS，AI 可以通过 batch_call 绕过
            #   工具可见性限制，调用已反激活的工具。
            # ============================================================

            # 检查工具是否存在且对 AI 可见
            if tool_name not in TOOL_EXECUTORS:
                err_result = {"index": i, "tool_name": tool_name, "success": False,
                              "error": f"未知工具: {tool_name}，请检查工具名是否正确"}
                results.append(err_result)
                if on_error == "stop":
                    return ok({"results": results, "total": len(results), "all_succeeded": False})
                continue

            # 安全检查：工具必须在当前激活集中，防止越权调用
            if tool_name not in ACTIVE_TOOLS:
                err_result = {"index": i, "tool_name": tool_name, "success": False,
                              "error": f"工具 {tool_name} 当前未激活，无法通过 batch_call 调用"}
                results.append(err_result)
                if on_error == "stop":
                    return ok({"results": results, "total": len(results), "all_succeeded": False})
                continue

            # ============================================================
            # $ref 引用解析
            # ============================================================
            # 格式: $N.field1.field2...
            #   N     = 前序步骤的索引（0-indexed），引用 result_context[N]
            #   field = 点号分隔的 JSON 路径，如 $0.data.id
            #
            # 解析过程：
            #   1. 正则匹配 $N.field 模式
            #   2. 从 result_context[N] 获取该步骤的原始返回 dict
            #   3. 按点号逐层取值 val = val.get(field)
            #
            # 容错：
            #   - 引用超出范围 → 错误（无法引用尚未执行的步骤）
            #   - 路径中某层字段不存在 → 该字段解析为 None
            #   - 非字符串值 → 保持原样（不需要解析）
            # ============================================================
            resolved_params: dict = {}
            ref_failed = False
            if isinstance(params, dict):
                for key, value in params.items():
                    if isinstance(value, str):
                        m = ref_pattern.match(value)
                        if m:
                            ref_idx = int(m.group(1))
                            path_segments = m.group(2).split(".")
                            if ref_idx < len(result_context):
                                val = result_context[ref_idx]
                                for seg in path_segments:
                                    if isinstance(val, dict):
                                        val = val.get(seg)
                                    else:
                                        val = None
                                        break
                                resolved_params[key] = val
                            else:
                                err_result = {"index": i, "tool_name": tool_name, "success": False,
                                              "error": f"引用 $ {ref_idx} 超出范围（当前仅有 {len(result_context)} 个结果）"}
                                results.append(err_result)
                                if on_error == "stop":
                                    return ok({"results": results, "total": len(results), "all_succeeded": False})
                                ref_failed = True
                                break
                        else:
                            resolved_params[key] = value
                    else:
                        resolved_params[key] = value
                # 如果 $ref 解析失败且 on_error="continue"，跳过本次工具调用
                if ref_failed:
                    continue
            else:
                resolved_params = params

            # 执行工具
            try:
                fn = TOOL_EXECUTORS[tool_name]
                call_result = fn(**resolved_params)
                results.append({
                    "index": i,
                    "tool_name": tool_name,
                    "success": call_result.get("success", False),
                    "result": call_result,
                })
                result_context.append(call_result)
                if not call_result.get("success") and on_error == "stop":
                    return ok({"results": results, "total": len(results), "all_succeeded": False})
            except Exception as e:
                err_result = {"index": i, "tool_name": tool_name, "success": False, "error": str(e)}
                results.append(err_result)
                result_context.append(err_result)
                if on_error == "stop":
                    return ok({"results": results, "total": len(results), "all_succeeded": False})

        all_ok = all(r.get("success", False) for r in results)
        return ok({
            "results": results,
            "total": len(results),
            "all_succeeded": all_ok,
        })
    names.append("batch_call")

    # 将 core 工具元数据写入全局清单
    _core_metas = [
        ToolMeta("get_project_info", "project", "read", "获取项目综合信息（摘要+统计+设置）"),
        ToolMeta("search_project", "project", "read", "跨域搜索项目内容（接口/模型/用例等）"),
        ToolMeta("batch_call", "project", "write", "批量调用多个工具，支持前一步结果引用"),
        ToolMeta("export_openapi", "import_export", "read", "导出项目为 OpenAPI/Swagger 格式"),
    ]
    # review 集群不注册 import_openapi，确保零写入风险
    if cluster_name != "review":
        _core_metas.append(
            ToolMeta("import_openapi", "import_export", "write", "导入 OpenAPI/Swagger 格式数据到项目"),
        )
    if mode == "dynamic":
        _core_metas += [
            ToolMeta("list_tool_domains", "project", "read", "列出所有可用功能域及工具数量"),
            ToolMeta("activate_domain", "project", "write", "激活指定功能域，动态注册其所有工具"),
            ToolMeta("deactivate_domain", "project", "write", "移除指定功能域，注销其所有工具"),
            ToolMeta("get_active_domains", "project", "read", "查看当前已激活的功能域"),
            ToolMeta("get_tool_summary", "project", "read", "列出所有工具的概要说明"),
        ]
    for meta in _core_metas:
        TOOL_CATALOG[meta.name] = meta
        ACTIVE_TOOLS.add(meta.name)

    return names
