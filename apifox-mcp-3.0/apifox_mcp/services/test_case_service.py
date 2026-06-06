"""
TestCaseService — 测试用例管理服务
===================================

Layer 2 域，管理接口测试用例。
包含两个子组:
    1. 测试用例分类 (1 端点): list test-case-categories
    2. 测试用例 CRUD (5 端点): CRUD via projects/{projectId}/test-cases
"""

from typing import Any
from .base_service import BaseService
from ..domain import Result


class TestCaseService(BaseService):
    """测试用例管理服务。

    管理接口测试用例，包含 CRUD 和用例分类。
    Layer 2 动态注册。
    """

    __test__ = False  # 防止 pytest 收集为测试类

    # ==================================================================
    # 测试用例分类
    # ==================================================================

    def list_test_case_categories(self, project_id: int) -> Result[dict[str, Any]]:
        """获取测试用例分类列表。

        对应端点: list_test_case_categories
            (GET /api/v1/projects/{projectId}/test-case-categories)

        Args:
            project_id: 项目 ID

        Returns:
            Result.ok(data) — data 包含分类列表
        """
        return self._call(
            "list_test_case_categories",
            path_params={"projectId": project_id},
        )

    # ==================================================================
    # 测试用例 CRUD (projects/{projectId}/test-cases)
    # ==================================================================

    def list_test_cases(self, project_id: int) -> Result[dict[str, Any]]:
        """获取接口的测试用例列表。

        对应端点: list_test_cases
            (GET /api/v1/projects/{projectId}/test-cases)

        Args:
            project_id: 项目 ID

        Returns:
            Result.ok(data) — data 包含测试用例列表
        """
        return self._list("test_case", path_params={"projectId": project_id})

    def get_test_case(self, project_id: int, test_case_id: int) -> Result[dict[str, Any]]:
        """获取指定测试用例详情。

        对应端点: get_test_case_detail
            (GET /api/v1/projects/{projectId}/test-cases/{id})

        Args:
            project_id: 项目 ID
            test_case_id: 测试用例 ID

        Returns:
            Result.ok(data) — data 包含用例完整信息
        """
        return self._get(
            "test_case", "id", test_case_id,
            endpoint_key="get_test_case_detail",
            extra_path_params={"projectId": project_id},
        )

    def create_test_case(
        self,
        project_id: int,
        body: dict[str, Any],
    ) -> Result[dict[str, Any]]:
        """创建测试用例。

        对应端点: create_test_case
            (POST /api/v1/projects/{projectId}/test-cases)

        Args:
            project_id: 项目 ID
            body: 测试用例数据（包含 apiId、categoryId 等）

        Returns:
            Result.ok(data) — data 包含创建的用例信息
        """
        return self._call(
            "create_test_case",
            path_params={"projectId": project_id},
            body=body,
        )

    def update_test_case(
        self,
        project_id: int,
        test_case_id: int,
        body: dict[str, Any],
    ) -> Result[dict[str, Any]]:
        """修改测试用例。

        对应端点: update_test_case
            (PUT /api/v1/projects/{projectId}/test-cases/{id})

        Args:
            project_id: 项目 ID
            test_case_id: 测试用例 ID
            body: 更新数据

        Returns:
            Result.ok(data) — data 包含更新后的用例信息
        """
        return self._call(
            "update_test_case",
            path_params={"projectId": project_id, "id": test_case_id},
            body=body,
        )

    def delete_test_case(
        self, project_id: int, test_case_id: int
    ) -> Result[dict[str, Any]]:
        """删除测试用例。

        对应端点: delete_test_case
            (DELETE /api/v1/projects/{projectId}/test-cases/{id})

        Args:
            project_id: 项目 ID
            test_case_id: 测试用例 ID

        Returns:
            Result.ok(data) 或 Result.fail(error)
        """
        return self._call(
            "delete_test_case",
            path_params={"projectId": project_id, "id": test_case_id},
        )
