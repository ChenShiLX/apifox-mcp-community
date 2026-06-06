"""
数据模型工具注册 - schema 域 (10 tools)
=======================================

Layer 2 域，管理数据模型 (Schema) 及目录。
包含两个子组:
    1. 模型目录 (5 tools): list/get/create/update/delete
    2. 数据模型 (5 tools): list/get/create/update/delete

工具清单:
    list_schema_folders          — 获取模型目录列表
    get_schema_folder_detail     — 获取目录详情
    create_schema_folder         — 创建模型目录
    update_schema_folder         — 修改模型目录
    delete_schema_folder         — 删除模型目录
    list_schemas                 — 获取数据模型列表
    get_schema_detail            — 获取数据模型详情
    create_schema                — 创建数据模型
    update_schema                — 修改数据模型
    delete_schema                — 删除数据模型
"""

from ...domain.models import ToolMeta
from ...utils import ok, fail, paginated_result


def register_schema_tools(mcp, container) -> list[ToolMeta]:
    """注册 schema 域的所有工具。返回 ToolMeta 列表。"""
    svc = container.schema_service
    tools = []

    # ==================================================================
    # 模型目录
    # ==================================================================

    @mcp.tool()
    def list_schema_folders(
        limit: int = 50,
        detail: bool = False,
    ) -> dict:
        """获取项目数据模型目录列表。

        Args:
            limit: 返回顶层目录数上限（默认 50，0 = 不限制，最大 500）
            detail: 是否返回完整详情（默认 False=概要）

        Returns:
            成功: {"success": true, "data": [...], "total_count": N, "returned_count": N, "has_more": bool}
            失败: {"error": "错误描述"}

        See Also:
            get_schema_folder_detail — 获取目录详情
        """
        result = svc.list_schema_folders()
        if result.success:
            return paginated_result(result.data, limit, detail=detail)
        return fail(result.error or "获取模型目录列表失败")
    tools.append(ToolMeta("list_schema_folders", "schema", "read", "获取数据模型目录列表"))

    @mcp.tool()
    def get_schema_folder_detail(
        schema_folder_id: int,
    ) -> dict:
        """获取指定数据模型目录的详细信息。

        Args:
            schema_folder_id: 模型目录 ID（必填）。可通过 list_schema_folders 获取

        Returns:
            成功: {"success": true, "data": {"id": 1, "name": "用户模型", ...}}
            失败: {"error": "错误描述"}
        """
        result = svc.get_schema_folder(schema_folder_id)
        if result.success:
            return ok(result.data)
        return fail(result.error or "获取模型目录详情失败")
    tools.append(ToolMeta("get_schema_folder_detail", "schema", "read", "获取模型目录详情"))

    @mcp.tool()
    def create_schema_folder(
        name: str,
        parent_id: int,
    ) -> dict:
        """创建数据模型目录。

        Args:
            name: 目录名称（必填）
            parent_id: 父目录 ID（必填）。0 表示根目录

        Returns:
            成功: {"success": true, "data": {"id": 1, "name": "新建目录", ...}}
            失败: {"error": "错误描述"}

        See Also:
            list_schema_folders — 查看已有目录
        """
        result = svc.create_schema_folder(name=name, parent_id=parent_id)
        if result.success:
            return ok(result.data)
        return fail(result.error or "创建模型目录失败")
    tools.append(ToolMeta("create_schema_folder", "schema", "write", "创建数据模型目录"))

    @mcp.tool()
    def update_schema_folder(
        schema_folder_id: int,
        name: str | None = None,
        parent_id: int | None = None,
    ) -> dict:
        """修改数据模型目录（部分更新）。

        Args:
            schema_folder_id: 模型目录 ID（必填）。可通过 list_schema_folders 获取
            name: 新目录名称，None 表示不修改；传 "" 可清空
            parent_id: 新父目录 ID，None 表示不修改

        Returns:
            成功: {"success": true, "data": {"id": 1, "name": "修改后", ...}}
            失败: {"error": "错误描述"}

        Note:
            - 此接口为部分更新，只修改传入的字段
            - 清空字符串字段：传 ""（null/None 会被忽略）
        """
        result = svc.update_schema_folder(
            schema_folder_id=schema_folder_id,
            name=name,
            parent_id=parent_id,
        )
        if result.success:
            if not result.data:
                detail = svc.get_schema_folder(schema_folder_id)
                if detail.success:
                    return ok(detail.data)
            return ok(result.data)
        return fail(result.error or "更新模型目录失败")
    tools.append(ToolMeta("update_schema_folder", "schema", "write", "修改数据模型目录"))

    @mcp.tool()
    def delete_schema_folder(
        schema_folder_id: int,
    ) -> dict:
        """删除指定数据模型目录（不可恢复）。

        Args:
            schema_folder_id: 模型目录 ID（必填）。可通过 list_schema_folders 获取

        Returns:
            成功: {"success": true, "data": null}
            失败: {"error": "错误描述"}

        Note:
            ⚠️ 此操作不可撤销。子目录会级联删除；目录下的模型不会被删除，变为根目录级。
            该工具可能影响目录下的多个模型，调用之前必须向用户询问并征得同意。
            建议先用 list_schemas 确认该目录下的模型和子目录。

        See Also:
            list_schema_folders — 查找要删除的目录 ID
            list_schemas — 确认目录下的模型
        """
        result = svc.delete_schema_folder(schema_folder_id)
        if result.success:
            return ok(None)
        return fail(result.error or "删除模型目录失败")
    tools.append(ToolMeta("delete_schema_folder", "schema", "write", "删除数据模型目录"))

    # ==================================================================
    # 数据模型
    # ==================================================================

    @mcp.tool()
    def list_schemas(
        limit: int = 50,
        detail: bool = False,
    ) -> dict:
        """获取项目数据模型列表。

        Args:
            limit: 返回条数上限（默认 50，0 = 不限制，最大 500）
            detail: 是否返回完整详情（默认 False=概要，True=含 jsonSchema 完整定义）

        Returns:
            成功: {"success": true, "data": [...], "total_count": N, "returned_count": N, "has_more": bool}
            失败: {"error": "错误描述"}

        See Also:
            get_schema_detail — 获取模型详情
        """
        result = svc.list_schemas()
        if result.success:
            return paginated_result(result.data, limit, detail=detail)
        return fail(result.error or "获取数据模型列表失败")
    tools.append(ToolMeta("list_schemas", "schema", "read", "获取数据模型列表"))

    @mcp.tool()
    def get_schema_detail(
        schema_id: int,
    ) -> dict:
        """获取指定数据模型的完整定义。

        Args:
            schema_id: 数据模型 ID（必填）。可通过 list_schemas 获取

        Returns:
            成功: {"success": true, "data": {"id": 1, "name": "User", "jsonSchema": {...}}}
            失败: {"error": "错误描述"}

        See Also:
            list_schemas — 获取模型列表
        """
        result = svc.get_schema(schema_id)
        if result.success:
            return ok(result.data)
        return fail(result.error or "获取数据模型详情失败")
    tools.append(ToolMeta("get_schema_detail", "schema", "read", "获取数据模型完整定义"))

    @mcp.tool()
    def create_schema(
        name: str,
        folder_id: int,
        description: str,
        json_schema: dict,
        display_name: str | None = None,
    ) -> dict:
        """创建数据模型。

        数据模型定义了可复用的数据结构，可被接口的请求体和响应引用。

        Args:
            name: 模型名称（必填），如 "User", "Order"
            folder_id: 所属目录 ID（必填）。可通过 list_schema_folders 获取
            description: 模型描述（必填）
            json_schema: JSON Schema 定义（必填）
                格式: {"type": "object", "properties": {"id": {"type": "integer"}, "name": {"type": "string"}}, "required": ["id", "name"]}
            display_name: 显示名称，不传则由 Apifox 默认设置（通常为空字符串）

        Returns:
            成功: {"success": true, "data": {"id": 1, "name": "User", ...}}
            失败: {"error": "错误描述"}

        Note:
            创建后可在 create_http_api 或 update_http_api 中通过 $ref 引用此模型。
            引用格式: request_body.jsonSchema.$ref = "#/definitions/{schema_id}"（用返回的 id 替换）
            - name 不可为空。

        See Also:
            list_schemas — 查看已有模型
            list_schema_folders — 获取目录 ID
            create_http_api — 在接口请求体/响应中引用此模型
        """
        if not name or not name.strip():
            return fail("name 不能为空")
        result = svc.create_schema(
            name=name,
            folder_id=folder_id,
            description=description,
            json_schema=json_schema,
            display_name=display_name,
        )
        if result.success:
            return ok(result.data)
        return fail(result.error or "创建数据模型失败")
    tools.append(ToolMeta("create_schema", "schema", "write", "创建数据模型"))

    @mcp.tool()
    def update_schema(
        schema_id: int,
        name: str | None = None,
        folder_id: int | None = None,
        description: str | None = None,
        json_schema: dict | None = None,
        display_name: str | None = None,
    ) -> dict:
        """修改数据模型（部分更新）。

        仅更新传入的非 None 字段。

        Args:
            schema_id: 数据模型 ID（必填）。可通过 list_schemas 获取
            name: 新模型名称，None 表示不修改；传 "" 可清空
            folder_id: 新所属目录 ID，None 表示不修改
            description: 新描述，None 表示不修改；传 "" 可清空
            json_schema: 新 JSON Schema，None 表示不修改；传 {} 可清空
            display_name: 新显示名称，None 表示不修改；传 "" 可清空

        Returns:
            成功: {"success": true, "data": {"id": 1, "name": "修改后", ...}}
            失败: {"error": "错误描述"}

        Note:
            - 此接口为部分更新，只修改传入的字段
            - 清空字段：字符串传 ""，对象传 {}；null/None 会被忽略

        See Also:
            get_schema_detail — 获取当前模型定义
            list_schemas — 查找模型 ID
        """
        result = svc.update_schema(
            schema_id=schema_id,
            name=name,
            folder_id=folder_id,
            description=description,
            json_schema=json_schema,
            display_name=display_name,
        )
        if result.success:
            return ok(result.data)
        return fail(result.error or "更新数据模型失败")
    tools.append(ToolMeta("update_schema", "schema", "write", "修改数据模型"))

    @mcp.tool()
    def delete_schema(
        schema_id: int,
    ) -> dict:
        """删除指定数据模型（不可恢复）。

        永久删除数据模型。如果该模型被接口引用，删除后接口将丢失对应结构定义。

        Args:
            schema_id: 数据模型 ID（必填）。可通过 list_schemas 获取

        Returns:
            成功: {"success": true, "data": null}
            失败: {"error": "错误描述"}

        Note:
            ⚠️ 此操作不可撤销。被接口引用的模型删除后将导致接口丢失对应结构定义。
            当前无直接的反向引用查询工具，建议: (1) 先用 search_project 搜索模型名称找关联接口
            (2) 或用 get_schema_detail 确认内容后再决定。不确定时请在 Apifox UI 中确认依赖关系。

        See Also:
            list_schemas — 查找要删除的模型 ID
            get_schema_detail — 删除前确认模型内容
            search_project — 搜索可能引用此模型的接口
        """
        result = svc.delete_schema(schema_id)
        if result.success:
            return ok(None)
        return fail(result.error or "删除数据模型失败")
    tools.append(ToolMeta("delete_schema", "schema", "write", "删除指定数据模型"))

    return tools
