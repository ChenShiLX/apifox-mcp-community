"""
响应组件工具注册 - response 域 (9 tools)
========================================

Layer 2 域，管理响应组件及目录。
包含两个子组:
    1. 响应组件目录 (5 tools): list/get/create/update/delete
    2. 响应组件 (4 tools): list/create/update/delete

工具清单:
    list_response_folders          — 获取响应组件目录列表
    get_response_folder_detail     — 获取目录详情
    create_response_folder         — 创建目录
    update_response_folder         — 修改目录
    delete_response_folder         — 删除目录
    list_responses                 — 获取响应组件列表
    create_response                — 创建响应组件
    update_response                — 修改响应组件
    delete_response                — 删除响应组件
"""

import json
from typing import Any
from ...domain import ResponseContentType
from ...domain.models import ToolMeta
from ...utils import ok, fail, paginated_result

def register_response_tools(mcp, container) -> list[ToolMeta]:
    """注册 response 域的所有工具。返回 ToolMeta 列表。"""
    svc = container.response_service
    tools = []

    # ==================================================================
    # 响应组件目录
    # ==================================================================

    @mcp.tool()
    def list_response_folders(
        limit: int = 50,
        detail: bool = False,
    ) -> dict:
        """获取项目响应组件目录列表。

        Args:
            limit: 返回顶层目录数上限（默认 50，0 = 不限制，最大 500）
            detail: 是否返回完整详情（默认 False=概要）

        Returns:
            成功: {"success": true, "data": [...], "total_count": N, "returned_count": N, "has_more": bool}
            失败: {"error": "错误描述"}

        See Also:
            get_response_folder_detail — 获取目录详情
        """
        result = svc.list_response_folders(container.project_id)
        if result.success:
            return paginated_result(result.data, limit, detail=detail)
        return fail(result.error or "获取响应组件目录列表失败")
    tools.append(ToolMeta("list_response_folders", "response", "read", "获取响应组件目录列表"))

    @mcp.tool()
    def get_response_folder_detail(
        response_folder_id: int,
    ) -> dict:
        """获取指定响应组件目录的详细信息。

        Args:
            response_folder_id: 目录 ID（必填）。可通过 list_response_folders 获取

        Returns:
            成功: {"success": true, "data": {"id": 1, "name": "通用响应", ...}}
            失败: {"error": "错误描述"}
        """
        result = svc.get_response_folder(container.project_id, response_folder_id)
        if result.success:
            return ok(result.data)
        return fail(result.error or "获取响应组件目录详情失败")
    tools.append(ToolMeta("get_response_folder_detail", "response", "read", "获取响应组件目录详情"))

    @mcp.tool()
    def create_response_folder(
        name: str,
        parent_id: int,
    ) -> dict:
        """创建响应组件目录。

        Args:
            name: 目录名称（必填）
            parent_id: 父目录 ID（必填）。0 表示根目录

        Returns:
            成功: {"success": true, "data": {"id": 1, "name": "新建目录", ...}}
            失败: {"error": "错误描述"}

        See Also:
            list_response_folders — 查看已有目录
        """
        result = svc.create_response_folder(
            project_id=container.project_id,
            name=name,
            parent_id=parent_id,
        )
        if result.success:
            return ok(result.data)
        return fail(result.error or "创建响应组件目录失败")
    tools.append(ToolMeta("create_response_folder", "response", "write", "创建响应组件目录"))

    @mcp.tool()
    def update_response_folder(
        response_folder_id: int,
        name: str | None = None,
        parent_id: int | None = None,
    ) -> dict:
        """修改响应组件目录（部分更新）。

        Args:
            response_folder_id: 目录 ID（必填）。可通过 list_response_folders 获取
            name: 新目录名称，None 表示不修改；传 "" 可清空
            parent_id: 新父目录 ID，None 表示不修改

        Returns:
            成功: {"success": true, "data": {"id": 1, "name": "修改后", ...}}
            失败: {"error": "错误描述"}

        Note:
            - 此接口为部分更新，只修改传入的字段
            - 清空字符串字段：传 ""（null/None 会被忽略）
        """
        result = svc.update_response_folder(
            project_id=container.project_id,
            response_folder_id=response_folder_id,
            name=name,
            parent_id=parent_id,
        )
        if result.success:
            return ok(result.data)
        return fail(result.error or "更新响应组件目录失败")
    tools.append(ToolMeta("update_response_folder", "response", "write", "修改响应组件目录"))

    @mcp.tool()
    def delete_response_folder(
        response_folder_id: int,
    ) -> dict:
        """删除指定响应组件目录（不可恢复）。

        Args:
            response_folder_id: 目录 ID（必填）。可通过 list_response_folders 获取

        Returns:
            成功: {"success": true, "data": null}
            失败: {"error": "错误描述"}

        Note:
            ⚠️ 此操作不可撤销。子目录会级联删除；目录下的响应组件不会被删除，变为根目录级。
            该工具可能影响目录下的多个响应组件，调用之前必须向用户询问并征得同意。
            建议先用 list_responses 确认该目录下的响应组件和子目录。

        See Also:
            list_response_folders — 查找要删除的目录 ID
            list_responses — 确认目录下的响应组件
        """
        result = svc.delete_response_folder(container.project_id, response_folder_id)
        if result.success:
            return ok(None)
        return fail(result.error or "删除响应组件目录失败")
    tools.append(ToolMeta("delete_response_folder", "response", "write", "删除响应组件目录"))

    # ==================================================================
    # 响应组件
    # ==================================================================

    @mcp.tool()
    def list_responses(
        limit: int = 50,
        detail: bool = False,
    ) -> dict:
        """获取项目响应组件列表。

        Args:
            limit: 返回条数上限（默认 50，0 = 不限制，最大 500）
            detail: 是否返回完整详情（默认 False=概要，True=含 jsonSchema/examples 完整定义）

        Returns:
            成功: {"success": true, "data": [...], "total_count": N, "returned_count": N, "has_more": bool}
            失败: {"error": "错误描述"}

        See Also:
            create_response — 创建响应组件
        """
        result = svc.list_responses()
        if result.success:
            return paginated_result(result.data, limit, detail=detail)
        return fail(result.error or "获取响应组件列表失败")
    tools.append(ToolMeta("list_responses", "response", "read", "获取响应组件列表"))

    @mcp.tool()
    def create_response(
        name: str,
        code: int,
        content_type: ResponseContentType,
        default_enable: bool = True,
        json_schema: dict | None = None,
        response_examples: list | None = None,
        folder_id: int | None = None,
    ) -> dict:
        """创建响应组件。

        响应组件是可复用的 HTTP 响应模板，可被多个接口引用。

        Args:
            name: 响应组件名称（必填），如 "成功响应"、"参数错误"
            code: HTTP 状态码（必填），如 200, 404, 500
            content_type: 响应内容类型，可选值: json/xml/html/raw/binary/noContent/msgpack/eventStream
            default_enable: 是否默认启用 — true=启用, false=禁用（默认 true）
            json_schema: JSON Schema 定义，None 表示无结构
                格式: {"type": "object", "properties": {"id": {"type": "integer"}}, "required": ["id"]}
            response_examples: 响应示例列表，None 表示无示例
                格式: [{"name": "示例1", "data": {"id": 1, "name": "foo"}}]
            folder_id: 所属响应组件目录 ID，None 表示根目录。可通过 list_response_folders 获取

        Returns:
            成功: {"success": true, "data": {"id": 1, "name": "成功响应", ...}}
            失败: {"error": "错误描述"}

        See Also:
            list_responses — 查看已有响应组件
            list_response_folders — 获取目录 ID
        """
        if not (100 <= code <= 599):
            return fail(f"无效的 HTTP 状态码: {code}。有效范围为 100-599。")

        # 将 AI 友好的 response_examples 转为 Apifox API 格式（data dict → JSON 字符串）
        if response_examples:
            processed: list[dict[str, Any]] = []
            for ex in response_examples:
                if not isinstance(ex, dict):
                    continue
                item: dict[str, Any] = {"name": ex.get("name", "")}
                data = ex.get("data")
                if isinstance(data, (dict, list)):
                    item["data"] = json.dumps(data, ensure_ascii=False)
                elif data is not None:
                    item["data"] = str(data)
                if ex.get("responseId"):
                    item["responseId"] = ex["responseId"]
                processed.append(item)
            response_examples = processed

        result = svc.create_response(
            name=name,
            code=code,
            content_type=content_type,
            default_enable=default_enable,
            json_schema=json_schema,
            response_examples=response_examples,
            folder_id=folder_id,
        )
        if result.success:
            return ok(result.data)
        return fail(result.error or "创建响应组件失败")
    tools.append(ToolMeta("create_response", "response", "write", "创建响应组件"))

    @mcp.tool()
    def update_response(
        response_id: int,
        name: str | None = None,
        code: int | None = None,
        content_type: ResponseContentType | None = None,
        default_enable: bool | None = None,
        json_schema: dict | None = None,
        response_examples: list | None = None,
    ) -> dict:
        """修改响应组件（部分更新）。

        仅更新传入的非 None 字段。

        Args:
            response_id: 响应组件 ID（必填）。可通过 list_responses 获取
            name: 新名称，None 表示不修改；传 "" 可清空
            code: 新 HTTP 状态码，None 表示不修改
            content_type: 新内容类型，None 表示不修改
            default_enable: 是否默认启用，None 表示不修改
            json_schema: 新 JSON Schema，None 表示不修改；传 {} 可清空
            response_examples: 新响应示例，None 表示不修改；传 [] 可清空
                格式: [{"name": "示例1", "data": {"id": 1, "name": "foo"}}]

        Returns:
            成功: {"success": true, "data": {"id": 1, "name": "修改后", ...}}
            失败: {"error": "错误描述"}

        Note:
            - 此接口为部分更新，只修改传入的字段
            - 清空字段：字符串传 ""，数组传 []，对象传 {}；null/None 会被忽略

        See Also:
            list_responses — 查找响应组件 ID
        """
        if code is not None and not (100 <= code <= 599):
            return fail(f"无效的 HTTP 状态码: {code}。有效范围为 100-599。")

        # 将 AI 友好的 response_examples 转为 Apifox API 格式（data dict → JSON 字符串）
        if response_examples:
            processed: list[dict[str, Any]] = []
            for ex in response_examples:
                if not isinstance(ex, dict):
                    continue
                item: dict[str, Any] = {"name": ex.get("name", "")}
                data = ex.get("data")
                if isinstance(data, (dict, list)):
                    item["data"] = json.dumps(data, ensure_ascii=False)
                elif data is not None:
                    item["data"] = str(data)
                if ex.get("responseId"):
                    item["responseId"] = ex["responseId"]
                processed.append(item)
            response_examples = processed

        result = svc.update_response(
            response_id=response_id,
            name=name,
            code=code,
            content_type=content_type,
            default_enable=default_enable,
            json_schema=json_schema,
            response_examples=response_examples,
        )
        if result.success:
            return ok(result.data)
        return fail(result.error or "更新响应组件失败")
    tools.append(ToolMeta("update_response", "response", "write", "修改响应组件"))

    @mcp.tool()
    def delete_response(
        response_id: int,
    ) -> dict:
        """删除指定响应组件（不可恢复）。

        永久删除响应组件。如果该组件被接口引用，删除后接口将丢失对应响应。

        Args:
            response_id: 响应组件 ID（必填）。可通过 list_responses 获取

        Returns:
            成功: {"success": true, "data": null}
            失败: {"error": "错误描述"}

        Note:
            ⚠️ 此操作不可撤销。被接口引用的响应组件删除后将导致接口丢失对应响应定义。
            当前无直接的反向引用查询工具，建议先用 search_project 搜索响应组件名称找关联接口。
            不确定时请在 Apifox UI 中确认依赖关系。

        See Also:
            list_responses — 查找要删除的响应组件 ID
            search_project — 搜索可能引用此组件的接口
        """
        result = svc.delete_response(response_id)
        if result.success:
            return ok(None)
        return fail(result.error or "删除响应组件失败")
    tools.append(ToolMeta("delete_response", "response", "write", "删除指定响应组件"))

    return tools
