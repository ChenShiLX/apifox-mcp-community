"""
ProjectService — 项目信息服务
=============================

Layer 1 常驻域，提供项目基本信息的只读查询。
对应 4 个端点: get_project_info, get_project_settings,
get_project_states, get_project_summary。

设计说明:
    - 项目域不遵循 CRUD 命名约定，方法直接使用 _call()
    - 所有方法返回 Result[dict]，由 Tools 层解包
"""

from typing import Any
from .base_service import BaseService
from ..domain import Result


class ProjectService(BaseService):
    """项目信息服务。

    提供项目基本信息、设置、统计数据和摘要的查询。
    Layer 1 常驻 — 这些工具在 MCP 服务器启动时立即可用。
    """

    def get_project_info(self, project_id: int) -> Result[dict[str, Any]]:
        """获取指定项目的基本信息。

        对应端点: get_project_info (GET /api/v1/projects/{project_id})

        Args:
            project_id: 项目 ID（整数）

        Returns:
            Result.ok(data) — data 包含项目名称、描述等基本信息
        """
        return self._call(
            "get_project_info",
            path_params={"project_id": project_id},
        )

    def get_project_settings(self) -> Result[dict[str, Any]]:
        """获取当前项目的设置信息。

        对应端点: get_project_settings (GET /api/v1/project-setting)
        项目 ID 由 ApifoxClient 通过 X-Project-Id header 自动注入。

        Returns:
            Result.ok(data) — data 包含项目设置（语言、时区等）
        """
        return self._call("get_project_settings")

    def get_project_states(self) -> Result[dict[str, Any]]:
        """获取当前项目的统计信息。

        对应端点: get_project_states (GET /api/v1/project-states)
        返回 API 数量、Schema 数量、测试用例数量等统计数据。

        Returns:
            Result.ok(data) — data 包含项目各维度的统计数字
        """
        return self._call("get_project_states")

    def get_project_summary(
        self,
        project_id: int,
        with_fields: str | None = None,
        branch_id: int | None = None,
    ) -> Result[dict[str, Any]]:
        """获取项目摘要信息。

        对应端点: get_project_summary (GET /api/v1/projects/{projectId}/summary)

        Args:
            project_id: 项目 ID
            with_fields: 额外返回字段，多值逗号分隔。
                         可选: endpointFolders, schemaFolders,
                         testScenarioFolders, testCaseCategories, testSuiteFolders
            branch_id: 分支 ID，不传则使用主分支

        Returns:
            Result.ok(data) — data 包含项目摘要及可选的额外字段
        """
        query: dict[str, Any] = {}
        if with_fields is not None:
            query["with"] = with_fields
        if branch_id is not None:
            query["branchId"] = branch_id
        return self._call(
            "get_project_summary",
            path_params={"projectId": project_id},
            query_params=query if query else None,
        )
