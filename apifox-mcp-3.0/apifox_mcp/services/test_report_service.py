"""
TestReportService — 测试报告服务
================================

Layer 2 域，查询自动化测试报告。
包含 2 个只读端点: list + get detail。
"""

from typing import Any
from .base_service import BaseService
from ..domain import Result


class TestReportService(BaseService):
    """测试报告服务。

    查询自动化测试报告列表和详情（只读）。
    Layer 2 动态注册。
    """

    __test__ = False  # 防止 pytest 收集为测试类

    def list_test_reports(
        self,
        project_id: int,
        page: int = 1,
        per_page: int = 20,
    ) -> Result[dict[str, Any]]:
        """获取项目测试报告列表。

        对应端点: list_test_reports
            (GET /api/v1/projects/{project_id}/api-test-reports)

        Args:
            project_id: 项目 ID
            page: 页码，API 参数 page（默认 1）
            per_page: 每页条数，API 参数 perPage（默认 20）

        Returns:
            Result.ok(data) — data 包含报告列表
        """
        return self._list(
            "test_report",
            path_params={"project_id": project_id},
            page=page, prePage=per_page,
        )

    def get_test_report(
        self, project_id: int, test_report_id: int
    ) -> Result[dict[str, Any]]:
        """获取测试报告详情。

        对应端点: get_test_report_detail
            (GET /api/v1/projects/{project_id}/api-test-reports/{test_report_id})

        Args:
            project_id: 项目 ID
            test_report_id: 报告 ID

        Returns:
            Result.ok(data) — data 包含报告详细信息
        """
        return self._get(
            "test_report", "test_report_id", test_report_id,
            endpoint_key="get_test_report_detail",
            extra_path_params={"project_id": str(project_id)},
        )
