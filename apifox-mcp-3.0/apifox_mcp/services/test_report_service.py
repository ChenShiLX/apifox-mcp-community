"""
TestReportService — 测试报告服务
================================

Layer 2 域，查询自动化测试报告。
包含 2 个只读端点: list + get detail。
"""

import logging
from typing import Any
from .base_service import BaseService
from ..domain import Result

logger = logging.getLogger("ApifoxMCP.TestReportService")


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
        """获取测试报告详情（3 步增强流程）。

        流程:
            ① GET /api-test-reports/{test_report_id} → 获取 runnerId
            ② GET /api-test-report-details/{runner_id}/{runner_id} → 获取签名 URL
            ③ GET 签名 URL → 下载完整 JSON（含 steps/assertions/responseValidation）

        Args:
            project_id: 项目 ID
            test_report_id: 报告 ID

        Returns:
            Result.ok(data) — data 包含完整的报告详情（steps、断言结果等）
        """
        # ① 获取基本信息（含 runnerId）
        basic_result = self._get(
            "test_report", "test_report_id", test_report_id,
            endpoint_key="get_test_report_detail",
            extra_path_params={"project_id": str(project_id)},
        )
        if not basic_result.success:
            return basic_result

        basic_data = basic_result.data
        runner_id = basic_data.get("runnerId") if isinstance(basic_data, dict) else None
        if not runner_id:
            # 无 runnerId（报告尚未执行），返回基本信息
            return basic_result

        # ② 获取签名下载 URL
        url_result = self._call(
            "get_test_report_detail_url",
            path_params={"project_id": str(project_id), "runner_id": runner_id},
        )
        if not url_result.success:
            logger.warning(
                "获取报告 %s 签名 URL 失败: %s，回退到基本数据",
                test_report_id, url_result.error,
            )
            return basic_result

        # Apifox 返回 {"success":true, "data":"https://..."} → _unwrap_response 解包后
        # data 是 URL 字符串本身，或包含 data 键的 dict
        raw = url_result.data
        signed_url: str | None = None
        if isinstance(raw, str) and raw.startswith("http"):
            signed_url = raw
        elif isinstance(raw, dict):
            signed_url = raw.get("data") or raw.get("url")
        if not signed_url:
            logger.warning(
                "获取报告 %s 签名 URL 为空，回退到基本数据", test_report_id,
            )
            return basic_result

        # ③ 下载完整报告 JSON
        full_result = self._client.download_json_url(signed_url)
        if not full_result.success:
            logger.warning(
                "下载报告 %s 完整 JSON 失败: %s，回退到基本数据",
                test_report_id, full_result.error,
            )
            return basic_result

        return full_result
