"""
全局参数 & 全局变量工具注册 - global_param 域 (5 tools)
=======================================================

Layer 2 域，管理项目全局参数和全局变量。

工具清单:
    list_global_params       — 获取全局参数列表
    create_global_param      — 创建全局参数
    update_global_param      — 修改全局参数
    get_global_variables     — 获取全局变量
    update_global_variables  — 修改全局变量
"""

from ...domain.models import ToolMeta
from ...utils import ok, fail, paginated_result


def register_global_param_tools(mcp, container) -> list[ToolMeta]:
    """注册 global_param 域的所有工具。返回 ToolMeta 列表。"""
    svc = container.global_param_service
    tools = []

    @mcp.tool()
    def list_global_params(
        limit: int = 50,
        detail: bool = False,
    ) -> dict:
        """获取项目全局参数列表。

        Args:
            limit: 返回条数上限（默认 50，0 = 不限制，最大 500）
            detail: 是否返回完整详情（默认 False=概要）

        Returns:
            成功: {"success": true, "data": [...], "total_count": N, "returned_count": N, "has_more": bool}
            失败: {"error": "错误描述"}

        See Also:
            create_global_param — 创建全局参数
        """
        result = svc.list_global_params()
        if result.success:
            return paginated_result(result.data, limit, detail=detail)
        return fail(result.error or "获取全局参数列表失败")
    tools.append(ToolMeta("list_global_params", "global_param", "read", "获取项目全局参数列表"))

    @mcp.tool()
    def create_global_param(
        parameters: dict | list,
    ) -> dict:
        """创建项目全局参数。

        全局参数可在多个接口间共享，避免在每个接口中重复定义。

        Args:
            parameters: 参数定义
                格式: [{"name": "Authorization", "type": "string", "in": "header", "required": true}]

        Returns:
            成功: {"success": true, "data": {"id": 1, ...}}
            失败: {"error": "错误描述"}

        See Also:
            list_global_params — 查看已有全局参数
            update_global_param — 修改全局参数
        """
        result = svc.create_global_param(parameters=parameters)
        if result.success:
            return ok(result.data)
        return fail(result.error or "创建全局参数失败")
    tools.append(ToolMeta("create_global_param", "global_param", "write", "创建项目全局参数"))

    @mcp.tool()
    def update_global_param(
        common_parameter_id: int,
        parameters: dict | list,
    ) -> dict:
        """修改指定全局参数（⚠️ 全量覆盖）。

        ⚠️ 此操作为**全量覆盖**——不传的参数将被**永久删除**，不可恢复。
        必须传入完整的参数列表，而非增量。

        Args:
            common_parameter_id: 全局参数 ID（必填）。可通过 list_global_params 获取
            parameters: 新参数定义（完整列表，不是增量）
                格式: [{"name": "Authorization", "type": "string", "in": "header", "required": true}]

        Returns:
            成功: {"success": true, "data": {"id": 1, ...}}
            失败: {"error": "错误描述"}

        See Also:
            list_global_params — 更新前获取当前参数，避免意外覆盖
        """
        result = svc.update_global_param(
            common_parameter_id=common_parameter_id,
            parameters=parameters,
        )
        if result.success:
            return ok(result.data)
        return fail(result.error or "更新全局参数失败")
    tools.append(ToolMeta("update_global_param", "global_param", "write", "修改指定全局参数"))

    @mcp.tool()
    def get_global_variables() -> dict:
        """获取项目全局变量。

        全局变量存储项目的共享变量值（如 BASE_URL），
        供环境和接口引用。

        Returns:
            成功: {"success": true, "data": {"variables": {"BASE_URL": "https://...", ...}}}
            失败: {"error": "错误描述"}

        See Also:
            update_global_variables — 修改全局变量
        """
        result = svc.get_global_variables()
        if result.success:
            return ok(result.data)
        return fail(result.error or "获取全局变量失败")
    tools.append(ToolMeta("get_global_variables", "global_param", "read", "获取项目全局变量"))

    @mcp.tool()
    def update_global_variables(
        variables: dict,
    ) -> dict:
        """修改项目全局变量（⚠️ 全量覆盖整个项目环境）。

        ⚠️ 此操作为**全量覆盖整个项目环境**——不传的变量将被**永久删除**，不可恢复。
        强烈建议先用 get_global_variables 获取当前值，合并后再传入。

        Args:
            variables: 变量定义（完整键值对，不是增量）
                格式: {"BASE_URL": "https://api.example.com", "API_KEY": "xxx"}

        Returns:
            成功: {"success": true, "data": {"variables": {...}}}
            失败: {"error": "错误描述"}

        See Also:
            get_global_variables — 更新前获取当前值，避免意外覆盖
        """
        result = svc.update_global_variables(variables=variables)
        if result.success:
            if not result.data:
                detail = svc.get_global_variables()
                if detail.success:
                    return ok(detail.data)
            return ok(result.data)
        return fail(result.error or "更新全局变量失败")
    tools.append(ToolMeta("update_global_variables", "global_param", "write", "⚠️ 全量覆盖：不传的变量将被删除。建议先用 get_global_variables 获取当前值"))

    return tools
