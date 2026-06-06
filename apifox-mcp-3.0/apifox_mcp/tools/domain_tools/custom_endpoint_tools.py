"""
通用接口文档工具注册 - custom_endpoint 域 (5 tools)
===================================================

Layer 2 域，管理非 HTTP 标准的通用接口文档（gRPC、GraphQL 等）。
完整 CRUD: list / get / create / update / delete。

工具清单:
    list_custom_endpoints       — 获取通用接口文档列表
    get_custom_endpoint_detail  — 获取文档详情
    create_custom_endpoint      — 新建通用接口文档
    update_custom_endpoint      — 修改通用接口文档
    delete_custom_endpoint      — 删除通用接口文档
"""

import json

from ...domain.models import ToolMeta
from ...utils import ok, fail, safe_json_decode, paginated_result

def register_custom_endpoint_tools(mcp, container) -> list[ToolMeta]:
    """注册 custom_endpoint 域的所有工具。返回 ToolMeta 列表。"""
    svc = container.custom_endpoint_service
    tools = []

    @mcp.tool()
    def list_custom_endpoints(
        limit: int = 50,
        detail: bool = False,
    ) -> dict:
        """获取项目通用接口文档列表。

        Args:
            limit: 返回条数上限（默认 50，0 = 不限制，最大 500）
            detail: 是否返回完整详情（默认 False=概要，True=含 content 完整定义）

        Returns:
            成功: {"success": true, "data": [...], "total_count": N, "returned_count": N, "has_more": bool}
            失败: {"error": "错误描述"}

        See Also:
            get_custom_endpoint_detail — 获取指定文档详情
        """
        result = svc.list_custom_endpoints(container.project_id)
        if result.success:
            return paginated_result(result.data, limit, detail=detail)
        return fail(result.error or "获取通用接口文档列表失败")
    tools.append(ToolMeta("list_custom_endpoints", "custom_endpoint", "read", "获取通用接口文档列表"))

    @mcp.tool()
    def get_custom_endpoint_detail(
        endpoint_id: int,
    ) -> dict:
        """获取指定通用接口文档的详细信息。

        Args:
            endpoint_id: 文档 ID（必填）。可通过 list_custom_endpoints 获取

        Returns:
            成功: {"success": true, "data": {"id": 1, "name": "...", "protocol": "grpc", ...}}
            失败: {"error": "错误描述"}

        See Also:
            list_custom_endpoints — 获取文档列表
        """
        result = svc.get_custom_endpoint(container.project_id, endpoint_id)
        if result.success:
            return ok(result.data)
        return fail(result.error or "获取通用接口文档详情失败")
    tools.append(ToolMeta("get_custom_endpoint_detail", "custom_endpoint", "read", "获取指定通用接口文档详情"))

    @mcp.tool()
    def create_custom_endpoint(
        name: str,
        folder_id: int,
        content: dict | list,
        protocol: str,
        ordering: int | None = None,
        maintainer_id: int | None = None,
        status: str | None = None,
        tags: list | None = None,
        path: str | None = None,
        server_id: str | None = None,
    ) -> dict:
        """新建通用接口文档。

        用于创建非 HTTP 标准的接口文档（如 gRPC、GraphQL、Dubbo 等）。

        Args:
            name: 文档名称（必填）
            folder_id: 所属目录 ID（必填），0 表示根目录
            content: 文档内容（必填）
            protocol: 协议类型（必填），如 grpc, graphql, dubbo
            ordering: 排序序号
            maintainer_id: 维护者用户 ID
            status: 文档状态
            tags: 标签列表
            path: 请求路径
            server_id: 服务 ID

        Returns:
            成功: {"success": true, "data": {"id": 1, "name": "新文档", ...}}
            失败: {"error": "错误描述"}

        See Also:
            list_custom_endpoints — 查看已有文档
        """
        tag_list = safe_json_decode(tags)
        result = svc.create_custom_endpoint(
            project_id=container.project_id,
            name=name,
            folder_id=folder_id,
            content=content,
            protocol=protocol,
            ordering=ordering,
            maintainer_id=maintainer_id,
            status=status,
            tags=tag_list,
            path=path,
            server_id=server_id,
        )
        if result.success:
            return ok(result.data)
        return fail(result.error or "创建通用接口文档失败")
    tools.append(ToolMeta("create_custom_endpoint", "custom_endpoint", "write", "新建通用接口文档"))

    @mcp.tool()
    def update_custom_endpoint(
        endpoint_id: int,
        body: dict,
    ) -> dict:
        """修改通用接口文档。

        content 字段传入 dict/list 即可，工具会自动序列化。

        Args:
            endpoint_id: 文档 ID（必填）。可通过 list_custom_endpoints 获取
            body: 更新数据（dict），只传需要修改的字段。
                常用字段: name, content, protocol, folderId
                清空字段: 字符串传 ""，数组传 []；null 会被忽略

        Returns:
            成功: {"success": true, "data": {"id": 1, "name": "修改后", ...}}
            失败: {"error": "错误描述"}

        Note:
            - 此接口为部分更新，只修改 body 中传入的字段
            - 清空字符串字段：body 中传 ""（不是 null）

        See Also:
            get_custom_endpoint_detail — 获取当前文档内容
            list_custom_endpoints — 查找文档 ID
        """
        if "content" in body and isinstance(body["content"], (dict, list)):
            body = {**body, "content": json.dumps(body["content"], ensure_ascii=False)}
        result = svc.update_custom_endpoint(container.project_id, endpoint_id, body=body)
        if result.success:
            return ok(result.data)
        return fail(result.error or "更新通用接口文档失败")
    tools.append(ToolMeta("update_custom_endpoint", "custom_endpoint", "write", "修改通用接口文档"))

    @mcp.tool()
    def delete_custom_endpoint(
        endpoint_id: int,
    ) -> dict:
        """删除指定通用接口文档（不可恢复）。

        永久删除通用接口文档及其定义。

        Args:
            endpoint_id: 文档 ID（必填）。可通过 list_custom_endpoints 获取

        Returns:
            成功: {"success": true, "data": null}
            失败: {"error": "错误描述"}

        Note:
            ⚠️ 此操作不可撤销。

        See Also:
            list_custom_endpoints — 查找要删除的文档 ID
            get_custom_endpoint_detail — 删除前确认文档内容
        """
        result = svc.delete_custom_endpoint(container.project_id, endpoint_id)
        if result.success:
            return ok(None)
        return fail(result.error or "删除通用接口文档失败")
    tools.append(ToolMeta("delete_custom_endpoint", "custom_endpoint", "write", "删除指定通用接口文档"))

    return tools
