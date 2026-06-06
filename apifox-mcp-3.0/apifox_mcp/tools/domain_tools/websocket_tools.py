"""
WebSocket 接口工具注册 - websocket 域 (5 tools)
===============================================

Layer 2 域，管理 WebSocket 接口定义。
完整 CRUD: list / get / create / update / delete。

工具清单:
    list_websocket_apis       — 获取 WebSocket 接口列表
    get_websocket_api_detail  — 获取 WebSocket 接口详情
    create_websocket_api      — 创建 WebSocket 接口
    update_websocket_api      — 修改 WebSocket 接口
    delete_websocket_api      — 删除 WebSocket 接口
"""

from ...domain.models import ToolMeta
from ...utils import ok, fail, paginated_result

def register_websocket_tools(mcp, container) -> list[ToolMeta]:
    """注册 websocket 域的所有工具。返回 ToolMeta 列表。"""
    svc = container.websocket_service
    tools = []

    @mcp.tool()
    def list_websocket_apis(
        limit: int = 50,
        detail: bool = False,
    ) -> dict:
        """获取项目 WebSocket 接口列表。

        Args:
            limit: 返回条数上限（默认 50，0 = 不限制，最大 500）
            detail: 是否返回完整详情（默认 False=概要）

        Returns:
            成功: {"success": true, "data": [...], "total_count": N, "returned_count": N, "has_more": bool}
            失败: {"error": "错误描述"}

        See Also:
            get_websocket_api_detail — 获取指定接口详情
        """
        result = svc.list_websocket_apis(container.project_id)
        if result.success:
            return paginated_result(result.data, limit, detail=detail)
        return fail(result.error or "获取 WebSocket 接口列表失败")
    tools.append(ToolMeta("list_websocket_apis", "websocket", "read", "获取 WebSocket 接口列表"))

    @mcp.tool()
    def get_websocket_api_detail(
        websocket_api_id: int,
    ) -> dict:
        """获取指定 WebSocket 接口的详细定义。

        Args:
            websocket_api_id: WebSocket 接口 ID（必填）。可通过 list_websocket_apis 获取

        Returns:
            成功: {"success": true, "data": {"id": 1, "name": "...", "path": "ws://...", "serverId": "...", ...}}
            失败: {"error": "错误描述"}

        See Also:
            list_websocket_apis — 获取接口列表
        """
        result = svc.get_websocket_api(container.project_id, websocket_api_id)
        if result.success:
            return ok(result.data)
        return fail(result.error or "获取 WebSocket 接口详情失败")
    tools.append(ToolMeta("get_websocket_api_detail", "websocket", "read", "获取 WebSocket 接口详细定义"))

    @mcp.tool()
    def create_websocket_api(
        body: dict,
    ) -> dict:
        """创建 WebSocket 接口。

        Args:
            body: 接口数据（dict），字段:
                - name (str): 接口名称，如 "实时消息推送"
                - path (str): WebSocket 地址，如 ws://echo.example.com（注意：字段名是 path 不是 url）
                - folderId (int): 所属目录 ID。可通过 list_api_folders 获取，不传默认根目录
                - description (str): 接口说明，支持 Markdown
                - serverId (str): 前置 URL 服务 ID，关联项目设置中的服务器地址

        Returns:
            成功: {"success": true, "data": {"id": 1, "name": "新接口", ...}}
            失败: {"error": "错误描述"}

        See Also:
            list_websocket_apis — 查看已有接口
        """
        result = svc.create_websocket_api(container.project_id, body=body)
        if result.success:
            return ok(result.data)
        return fail(result.error or "创建 WebSocket 接口失败")
    tools.append(ToolMeta("create_websocket_api", "websocket", "write", "创建 WebSocket 接口"))

    @mcp.tool()
    def update_websocket_api(
        websocket_api_id: int,
        body: dict,
    ) -> dict:
        """修改指定 WebSocket 接口。

        Args:
            websocket_api_id: WebSocket 接口 ID（必填）。可通过 list_websocket_apis 获取
            body: 更新数据（dict），只传需要修改的字段。
                清空字段: 字符串传 ""，数组传 []；null 会被忽略

        Returns:
            成功: {"success": true, "data": {"id": 1, "name": "修改后", ...}}
            失败: {"error": "错误描述"}

        Note:
            - 此接口为部分更新，只修改 body 中传入的字段

        See Also:
            get_websocket_api_detail — 获取当前接口定义
            list_websocket_apis — 查找接口 ID
        """
        result = svc.update_websocket_api(container.project_id, websocket_api_id, body=body)
        if result.success:
            if not result.data:
                detail = svc.get_websocket_api(container.project_id, websocket_api_id)
                if detail.success:
                    return ok(detail.data)
            return ok(result.data)
        return fail(result.error or "更新 WebSocket 接口失败")
    tools.append(ToolMeta("update_websocket_api", "websocket", "write", "修改指定 WebSocket 接口"))

    @mcp.tool()
    def delete_websocket_api(
        websocket_api_id: int,
    ) -> dict:
        """删除指定 WebSocket 接口（不可恢复）。

        永久删除 WebSocket 接口及其定义。

        Args:
            websocket_api_id: WebSocket 接口 ID（必填）。可通过 list_websocket_apis 获取

        Returns:
            成功: {"success": true, "data": null}
            失败: {"error": "错误描述"}

        Note:
            ⚠️ 此操作不可撤销。

        See Also:
            list_websocket_apis — 查找要删除的接口 ID
            get_websocket_api_detail — 删除前确认接口内容
        """
        result = svc.delete_websocket_api(container.project_id, websocket_api_id)
        if result.success:
            return ok(None)
        return fail(result.error or "删除 WebSocket 接口失败")
    tools.append(ToolMeta("delete_websocket_api", "websocket", "write", "删除指定 WebSocket 接口"))

    return tools
