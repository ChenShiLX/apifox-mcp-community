"""
WebSocketService — WebSocket 接口管理服务
==========================================

Layer 2 域，管理项目的 WebSocket 接口。
包含完整的 CRUD: list/get/create/update/delete websocket-apis。
"""

from typing import Any
from .base_service import BaseService
from ..domain import Result


class WebSocketService(BaseService):
    """WebSocket 接口管理服务。

    管理项目的 WebSocket 接口定义。
    Layer 2 动态注册。
    """

    def list_websocket_apis(self, project_id: int) -> Result[dict[str, Any]]:
        """获取项目 WebSocket 接口列表。

        对应端点: list_websocket_apis
            (GET /api/v1/projects/{project_id}/websocket-apis)

        Args:
            project_id: 项目 ID

        Returns:
            Result.ok(data) — data 包含 WebSocket 接口列表
        """
        return self._list(
            "websocket",
            endpoint_key="list_websocket_apis",
            path_params={"project_id": project_id},
        )

    def get_websocket_api(
        self, project_id: int, websocket_api_id: int
    ) -> Result[dict[str, Any]]:
        """获取指定 WebSocket 接口详情。

        对应端点: get_websocket_api_detail
            (GET /api/v1/projects/{project_id}/websocket-apis/{websocket_api_id})

        Args:
            project_id: 项目 ID
            websocket_api_id: WebSocket 接口 ID

        Returns:
            Result.ok(data) — data 包含接口详情
        """
        return self._get(
            "websocket", "websocket_api_id", websocket_api_id,
            endpoint_key="get_websocket_api_detail",
            extra_path_params={"project_id": project_id},
        )

    def create_websocket_api(
        self, project_id: int, body: dict[str, Any]
    ) -> Result[dict[str, Any]]:
        """创建 WebSocket 接口。

        对应端点: create_websocket_api
            (POST /api/v1/projects/{project_id}/websocket-apis)

        Args:
            project_id: 项目 ID
            body: 接口数据

        Returns:
            Result.ok(data) — data 包含创建的接口信息
        """
        return self._call(
            "create_websocket_api",
            path_params={"project_id": project_id},
            body=body,
        )

    def update_websocket_api(
        self, project_id: int, websocket_api_id: int, body: dict[str, Any]
    ) -> Result[dict[str, Any]]:
        """修改指定 WebSocket 接口。

        对应端点: update_websocket_api
            (PUT /api/v1/projects/{project_id}/websocket-apis/{websocket_api_id})

        Args:
            project_id: 项目 ID
            websocket_api_id: WebSocket 接口 ID
            body: 更新数据

        Returns:
            Result.ok(data) — data 包含更新后的接口信息
        """
        return self._call(
            "update_websocket_api",
            path_params={
                "project_id": project_id,
                "websocket_api_id": websocket_api_id,
            },
            body=body,
        )

    def delete_websocket_api(
        self, project_id: int, websocket_api_id: int
    ) -> Result[dict[str, Any]]:
        """删除指定 WebSocket 接口。

        对应端点: delete_websocket_api
            (DELETE /api/v1/projects/{project_id}/websocket-apis/{websocket_api_id})

        Args:
            project_id: 项目 ID
            websocket_api_id: WebSocket 接口 ID

        Returns:
            Result.ok(data) 或 Result.fail(error)
        """
        return self._call(
            "delete_websocket_api",
            path_params={
                "project_id": project_id,
                "websocket_api_id": websocket_api_id,
            },
        )
