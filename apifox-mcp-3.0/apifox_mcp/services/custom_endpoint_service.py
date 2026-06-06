"""
CustomEndpointService — 通用接口文档服务
=========================================

Layer 2 域，管理非 HTTP 标准的通用接口文档。
包含完整的 CRUD: list/get/create/update/delete custom-endpoints。
"""

import json
from typing import Any
from .base_service import BaseService
from ..domain import Result


class CustomEndpointService(BaseService):
    """通用接口文档管理服务。

    管理非 HTTP 标准的接口文档（如 gRPC、GraphQL 等）。
    Layer 2 动态注册。
    """

    def list_custom_endpoints(self, project_id: int) -> Result[dict[str, Any]]:
        """获取通用接口文档列表。

        对应端点: list_custom_endpoints
            (GET /api/v1/projects/{projectId}/custom-endpoints)

        Args:
            project_id: 项目 ID

        Returns:
            Result.ok(data) — data 包含文档列表
        """
        return self._list(
            "custom_endpoint",
            path_params={"projectId": project_id},
        )

    def get_custom_endpoint(
        self, project_id: int, endpoint_id: int
    ) -> Result[dict[str, Any]]:
        """获取通用接口文档详情。

        对应端点: get_custom_endpoint_detail
            (GET /api/v1/projects/{projectId}/custom-endpoints/{id})

        Args:
            project_id: 项目 ID
            endpoint_id: 文档 ID

        Returns:
            Result.ok(data) — data 包含文档详情
        """
        return self._get(
            "custom_endpoint", "id", endpoint_id,
            endpoint_key="get_custom_endpoint_detail",
            extra_path_params={"projectId": project_id},
        )

    def create_custom_endpoint(
        self,
        project_id: int,
        name: str,
        folder_id: int,
        content: str | dict | list,
        protocol: str,
        ordering: int | None = None,
        maintainer_id: int | None = None,
        status: str | None = None,
        tags: list | None = None,
        path: str | None = None,
        server_id: str | None = None,
    ) -> Result[dict[str, Any]]:
        """新建通用接口文档。

        对应端点: create_custom_endpoint
            (POST /api/v1/projects/{projectId}/custom-endpoints)

        Args:
            project_id: 项目 ID
            name: 文档名称（必填）
            folder_id: 所属目录 ID（必填），0 表示根目录
            content: 文档内容（必填，JSON 字符串等）
            protocol: 协议类型（必填），如 grpc, graphql, dubbo 等
            ordering: 排序序号
            maintainer_id: 维护者 ID
            status: 文档状态
            tags: 标签列表
            path: 请求路径
            server_id: 服务 ID

        Returns:
            Result.ok(data) — data 包含创建的文档信息
        """
        # content: API Schema 要求 type=string — dict/list 需 json.dumps 序列化
        body: dict[str, Any] = {
            "name": name,
            "folderId": folder_id,
            "content": content if isinstance(content, str) else json.dumps(content),
            "protocol": protocol,
            "status": status if status is not None else "released",  # API 隐式必填
        }
        if ordering is not None:
            body["ordering"] = ordering
        if maintainer_id is not None:
            body["maintainerId"] = maintainer_id
        if tags is not None:
            body["tags"] = tags
        if path is not None:
            body["path"] = path
        if server_id is not None:
            body["serverId"] = server_id
        return self._call(
            "create_custom_endpoint",
            path_params={"projectId": project_id},
            body=body,
        )

    def update_custom_endpoint(
        self, project_id: int, endpoint_id: int, body: dict[str, Any]
    ) -> Result[dict[str, Any]]:
        """修改通用接口文档。

        对应端点: update_custom_endpoint
            (PUT /api/v1/projects/{projectId}/custom-endpoints/{id})

        Args:
            project_id: 项目 ID
            endpoint_id: 文档 ID
            body: 更新数据

        Returns:
            Result.ok(data) — data 包含更新后的文档信息
        """
        return self._call(
            "update_custom_endpoint",
            path_params={"projectId": project_id, "id": endpoint_id},
            body=body,
        )

    def delete_custom_endpoint(
        self, project_id: int, endpoint_id: int
    ) -> Result[dict[str, Any]]:
        """删除通用接口文档。

        对应端点: delete_custom_endpoint
            (DELETE /api/v1/projects/{projectId}/custom-endpoints/{id})

        Args:
            project_id: 项目 ID
            endpoint_id: 文档 ID

        Returns:
            Result.ok(data) 或 Result.fail(error)
        """
        return self._call(
            "delete_custom_endpoint",
            path_params={"projectId": project_id, "id": endpoint_id},
        )
