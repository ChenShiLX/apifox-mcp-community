"""
TestScenarioService — 测试场景管理服务
=======================================

Layer 2 域，管理自动化测试场景。
包含:
    - 目录树 (1 端点): list
    - 场景 CRUD (4 端点): create/get/update/delete
    - 步骤查询 (1 端点): get steps
"""

from typing import Any
from .base_service import BaseService
from ..domain import Result


class TestScenarioService(BaseService):
    """测试场景管理服务。

    管理自动化测试场景（测试套件运行配置）。
    Layer 2 动态注册。
    """

    __test__ = False  # 防止 pytest 收集为测试类

    def list_test_scenario_tree(self, project_id: int) -> Result[dict[str, Any]]:
        """获取项目自动化测试目录树。

        对应端点: list_test_scenario_tree
            (GET /api/v1/projects/{project_id}/test-scenario/tree-list)

        Args:
            project_id: 项目 ID

        Returns:
            Result.ok(data) — data 包含测试目录树
        """
        return self._call(
            "list_test_scenario_tree",
            path_params={"project_id": project_id},
        )

    def create_test_scenario(self, body: dict[str, Any]) -> Result[dict[str, Any]]:
        """新建测试场景。

        对应端点: create_test_scenario (POST /api/v1/api-test/cases)

        Args:
            body: 场景数据（名称、目录、步骤等）

        Returns:
            Result.ok(data) — data 包含创建的场景信息
        """
        return self._call("create_test_scenario", body=body)

    def get_test_scenario(self, scenario_id: int) -> Result[dict[str, Any]]:
        """获取测试场景详情。

        对应端点: get_test_scenario_detail
            (GET /api/v1/api-test/cases/{id})

        Args:
            scenario_id: 场景 ID

        Returns:
            Result.ok(data) — data 包含场景完整信息
        """
        return self._get(
            "test_scenario", "id", scenario_id,
            endpoint_key="get_test_scenario_detail",
        )

    def update_test_scenario(
        self, scenario_id: int, body: dict[str, Any]
    ) -> Result[dict[str, Any]]:
        """修改测试场景。

        对应端点: update_test_scenario
            (PUT /api/v1/api-test/cases/{id})

        Args:
            scenario_id: 场景 ID
            body: 更新数据

        Returns:
            Result.ok(data) — data 包含更新后的场景信息
        """
        return self._call(
            "update_test_scenario",
            path_params={"id": scenario_id},
            body=body,
        )

    def delete_test_scenario(self, scenario_id: int) -> Result[dict[str, Any]]:
        """删除测试场景。

        对应端点: delete_test_scenario
            (DELETE /api/v1/api-test/cases/{id})

        Args:
            scenario_id: 场景 ID

        Returns:
            Result.ok(data) 或 Result.fail(error)
        """
        return self._call(
            "delete_test_scenario",
            path_params={"id": scenario_id},
        )

    def get_test_scenario_steps(self, scenario_id: int) -> Result[dict[str, Any]]:
        """获取测试场景所有步骤。

        对应端点: get_test_scenario_steps
            (GET /api/v1/api-test/cases/{caseId}/steps)

        .. note::
            方法参数名为 scenario_id，但在 API 路径中映射为 {caseId}。
            这是 Apifox API 本身的命名约定。
            必须传 withCaseDetail=true，否则 API 返回空。

        Args:
            scenario_id: 场景 ID（映射到 API 的 caseId 路径参数）

        Returns:
            Result.ok(data) — data 包含步骤列表
        """
        return self._get(
            "test_scenario", "caseId", scenario_id,
            endpoint_key="get_test_scenario_steps",
            withCaseDetail="true",
        )
