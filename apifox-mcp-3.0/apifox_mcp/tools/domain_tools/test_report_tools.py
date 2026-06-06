"""
测试报告工具注册 - test_report 域 (2 tools)
==========================================

Layer 2 域，只读查询测试报告。

工具清单:
    list_test_reports      — 获取测试报告列表
    get_test_report_detail — 获取测试报告详情
"""

from ...domain.models import ToolMeta
from ...utils import ok, fail
from ...utils.pagination import to_summary

def register_test_report_tools(mcp, container) -> list[ToolMeta]:
    """注册 test_report 域的所有工具。返回 ToolMeta 列表。"""
    svc = container.test_report_service
    tools = []

    @mcp.tool()
    def list_test_reports(
        page: int = 1,
        per_page: int = 20,
        detail: bool = False,
    ) -> dict:
        """获取项目测试报告列表。

        Args:
            page: 页码（默认 1）。Apifox API 使用 1-based 分页，page 必须 ≥ 1
            per_page: 每页条数（默认 20）。有效范围 1-100
            detail: 是否返回完整详情（默认 False=概要，True=含 summary/results）

        Returns:
            成功: {"success": true, "data": [{"id": 1, "name": "回归测试报告", ...}, ...]}
            失败: {"error": "错误描述"}

        See Also:
            get_test_report_detail — 获取指定报告的详细信息
        """
        # 参数校验（Apifox API 1-based 分页，page=0 会导致 Internal Error）
        if page < 1:
            return fail(f"page 必须 ≥ 1（Apifox API 使用 1-based 分页），当前值: {page}")
        if per_page < 1:
            return fail(f"per_page 必须 ≥ 1，当前值: {per_page}")
        if per_page > 100:
            return fail(f"per_page 不能超过 100，当前值: {per_page}")

        result = svc.list_test_reports(project_id=container.project_id, page=page, per_page=per_page)
        if result.success:
            data = result.data
            if not detail:
                data = to_summary(data)
            return ok(data)
        return fail(result.error or "获取测试报告列表失败")
    tools.append(ToolMeta("list_test_reports", "test_report", "read", "获取测试报告列表"))

    @mcp.tool()
    def get_test_report_detail(
        test_report_id: int,
    ) -> dict:
        """获取指定测试报告的详细信息。

        Args:
            test_report_id: 测试报告 ID（必填）。可通过 list_test_reports 获取

        Returns:
            成功: {"success": true, "data": {"id": 1, "name": "...", "summary": {...}, "results": [...]}}
            失败: {"error": "错误描述"}

        See Also:
            list_test_reports — 获取测试报告列表
        """
        result = svc.get_test_report(container.project_id, test_report_id)
        if result.success:
            return ok(result.data)
        return fail(result.error or "获取测试报告详情失败")
    tools.append(ToolMeta("get_test_report_detail", "test_report", "read", "获取测试报告详情"))

    return tools
