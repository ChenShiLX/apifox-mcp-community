"""
文档管理工具注册 - doc 域 (5 tools)
==================================

Layer 2 域，管理项目在线文档。
完整 CRUD: list / get / create / update / delete。

工具清单:
    list_docs      — 获取文档列表
    get_doc_detail — 获取文档详情
    create_doc     — 创建文档
    update_doc     — 修改文档
    delete_doc     — 删除文档
"""

from ...domain.models import ToolMeta
from ...utils import ok, fail, paginated_result


def register_doc_tools(mcp, container) -> list[ToolMeta]:
    """注册 doc 域的所有工具。返回 ToolMeta 列表。"""
    svc = container.doc_service
    tools = []

    @mcp.tool()
    def list_docs(
        limit: int = 50,
        detail: bool = False,
    ) -> dict:
        """获取项目文档列表。

        Args:
            limit: 返回条数上限（默认 50，0 = 不限制，最大 500）
            detail: 是否返回完整详情（默认 False=概要，True=含 content Markdown 全文）

        Returns:
            成功: {"success": true, "data": [...], "total_count": N, "returned_count": N, "has_more": bool}
            失败: {"error": "错误描述"}

        See Also:
            get_doc_detail — 获取指定文档内容
        """
        result = svc.list_docs()
        if result.success:
            return paginated_result(result.data, limit, detail=detail)
        return fail(result.error or "获取文档列表失败")
    tools.append(ToolMeta("list_docs", "doc", "read", "获取项目文档列表"))

    @mcp.tool()
    def get_doc_detail(
        doc_id: int,
    ) -> dict:
        """获取指定文档的详细内容。

        Args:
            doc_id: 文档 ID（必填）。可通过 list_docs 获取

        Returns:
            成功: {"success": true, "data": {"id": 1, "title": "...", "content": "..."}}
            失败: {"error": "错误描述"}

        See Also:
            list_docs — 获取文档列表
        """
        result = svc.get_doc(doc_id)
        if result.success:
            return ok(result.data)
        return fail(result.error or "获取文档详情失败")
    tools.append(ToolMeta("get_doc_detail", "doc", "read", "获取指定文档详细内容"))

    @mcp.tool()
    def create_doc(
        body: dict,
    ) -> dict:
        """创建文档。

        Args:
            body: 文档数据（dict），字段:
                - name (str): 文档标题（必填）。注意：创建时字段名为 name，查询返回时为 title
                - content (str): 文档正文（必填，支持 Markdown），如 "# 接口说明\n\n## 认证\n..."
                - folderId (int): 所属目录 ID。可通过 list_api_folders 获取
                - status (str): 文档状态

        Returns:
            成功: {"success": true, "data": {"id": 1, "name": "新文档", ...}}
            失败: {"error": "错误描述"}

        See Also:
            list_docs — 查看已有文档
            update_doc — 修改文档
        """
        result = svc.create_doc(body=body)
        if result.success:
            return ok(result.data)
        return fail(result.error or "创建文档失败")
    tools.append(ToolMeta("create_doc", "doc", "write", "创建文档"))

    @mcp.tool()
    def update_doc(
        doc_id: int,
        body: dict,
    ) -> dict:
        """修改指定文档。

        Args:
            doc_id: 文档 ID（必填）。可通过 list_docs 获取
            body: 更新数据（dict），只传需要修改的字段，如:
                {"name": "新标题", "content": "新内容"}
                清空字段: 字符串传 ""，数组传 []；null 会被忽略
                注：标题字段为 name，非 title。

        Returns:
            成功: {"success": true, "data": {"id": 1, "name": "新标题", ...}}
            失败: {"error": "错误描述"}

        Note:
            - 此接口为部分更新，只修改 body 中传入的字段

        See Also:
            get_doc_detail — 获取当前文档内容
            list_docs — 查找文档 ID
        """
        result = svc.update_doc(doc_id=doc_id, body=body)
        if result.success:
            return ok(result.data)
        return fail(result.error or "更新文档失败")
    tools.append(ToolMeta("update_doc", "doc", "write", "修改指定文档"))

    @mcp.tool()
    def delete_doc(
        doc_id: int,
    ) -> dict:
        """删除指定文档（不可恢复）。

        永久删除文档及其内容。

        Args:
            doc_id: 文档 ID（必填）。可通过 list_docs 获取

        Returns:
            成功: {"success": true, "data": null}
            失败: {"error": "错误描述"}

        Note:
            ⚠️ 此操作不可撤销，删除前请确认文档内容已备份。

        See Also:
            list_docs — 查找要删除的文档 ID
            get_doc_detail — 删除前确认文档内容
        """
        result = svc.delete_doc(doc_id)
        if result.success:
            return ok(None)
        return fail(result.error or "删除文档失败")
    tools.append(ToolMeta("delete_doc", "doc", "write", "删除指定文档"))

    return tools
