"""
ResponseService — 响应组件管理服务
===================================

Layer 2 域，管理项目的响应组件及组件目录。
包含两个子组:
    1. 响应组件目录 CRUD (5 端点): list/get/create/update/delete
       response folders (需 project_id 路径参数)
    2. 响应组件 CRUD (4 端点): list/create/update/delete
       responses (无 get 详情端点)
"""

import json
from typing import Any
from .base_service import BaseService
from ..domain import Result, ResponseContentType
from ..utils import safe_json_decode


class ResponseService(BaseService):
    """响应组件管理服务。

    管理可复用的 HTTP 响应组件，支持按目录组织。
    Layer 2 动态注册。
    """

    # ==================================================================
    # 响应组件目录 (http-api-response-folders)
    # ==================================================================

    def list_response_folders(self, project_id: int) -> Result[dict[str, Any]]:
        """获取项目响应组件目录列表。

        对应端点: list_response_folders
            (GET /api/v1/projects/{project_id}/http-api-response-folders)

        Args:
            project_id: 项目 ID

        Returns:
            Result.ok(data) — data 包含响应组件目录列表
        """
        return self._list(
            "response_folder", endpoint_key="list_response_folders",
            path_params={"project_id": project_id},
        )

    def get_response_folder(
        self, project_id: int, response_folder_id: int
    ) -> Result[dict[str, Any]]:
        """获取指定响应组件目录详情。

        对应端点: get_response_folder_detail
            (GET /api/v1/projects/{project_id}/http-api-response-folders/{response_folder_id})

        Args:
            project_id: 项目 ID
            response_folder_id: 响应组件目录 ID

        Returns:
            Result.ok(data) — data 包含目录名称、子目录等
        """
        return self._get(
            "response_folder", "response_folder_id", response_folder_id,
            endpoint_key="get_response_folder_detail",
            extra_path_params={"project_id": project_id},
        )

    def create_response_folder(
        self,
        project_id: int,
        name: str,
        parent_id: int,
    ) -> Result[dict[str, Any]]:
        """创建响应组件目录。

        对应端点: create_response_folder
            (POST /api/v1/projects/{project_id}/http-api-response-folders)

        Args:
            project_id: 项目 ID
            name: 目录名称
            parent_id: 父目录 ID (0 表示根目录)

        Returns:
            Result.ok(data) — data 包含创建的目录信息
        """
        return self._call(
            "create_response_folder",
            path_params={"project_id": project_id},
            body={"name": name, "parentId": parent_id},
        )

    def update_response_folder(
        self,
        project_id: int,
        response_folder_id: int,
        name: str | None = None,
        parent_id: int | None = None,
    ) -> Result[dict[str, Any]]:
        """修改指定响应组件目录。

        对应端点: update_response_folder
            (PUT /api/v1/projects/{project_id}/http-api-response-folders/{response_folder_id})

        Args:
            project_id: 项目 ID
            response_folder_id: 响应组件目录 ID
            name: 新目录名称
            parent_id: 新父目录 ID

        Returns:
            Result.ok(data) — data 包含更新后的目录信息
        """
        body: dict[str, Any] = {}
        if name is not None:
            body["name"] = name
        if parent_id is not None:
            body["parentId"] = parent_id
        return self._call(
            "update_response_folder",
            path_params={
                "project_id": project_id,
                "response_folder_id": response_folder_id,
            },
            body=body,
        )

    def delete_response_folder(
        self, project_id: int, response_folder_id: int
    ) -> Result[dict[str, Any]]:
        """删除指定响应组件目录。

        对应端点: delete_response_folder
            (DELETE /api/v1/projects/{project_id}/http-api-response-folders/{response_folder_id})

        Args:
            project_id: 项目 ID
            response_folder_id: 响应组件目录 ID

        Returns:
            Result.ok(data) 或 Result.fail(error)
        """
        return self._call(
            "delete_response_folder",
            path_params={
                "project_id": project_id,
                "response_folder_id": response_folder_id,
            },
        )

    # ==================================================================
    # 响应组件 (api-responses)
    # ==================================================================

    def list_responses(self) -> Result[dict[str, Any]]:
        """获取项目响应组件列表。

        对应端点: list_responses (GET /api/v1/api-responses)

        Returns:
            Result.ok(data) — data 包含响应组件列表
        """
        return self._list("response")

    def create_response(
        self,
        name: str,
        code: int,
        content_type: ResponseContentType,
        default_enable: bool = True,
        json_schema: str | dict | None = None,
        response_examples: list | None = None,
        folder_id: int | None = None,
    ) -> Result[dict[str, Any]]:
        """创建响应组件。

        对应端点: create_response (POST /api/v1/api-responses)

        Args:
            name: 响应组件名称
            code: HTTP 状态码 (如 200, 404)
            content_type: 响应内容类型 (json/xml/html/raw/binary 等)
            default_enable: 是否默认启用 ("1"=启用, "0"=禁用)
            json_schema: JSON Schema 定义 (JSON 字符串 或 dict)
            response_examples: 响应示例数组

        Returns:
            Result.ok(data) — data 包含创建的响应组件信息
        """
        body: dict[str, Any] = {
            "name": name,
            "code": code,
            "contentType": content_type,
            "defaultEnable": default_enable,
        }
        if json_schema is not None:
            body["jsonSchema"] = safe_json_decode(json_schema)
        if response_examples is not None:
            body["responseExamples"] = json.dumps(response_examples, ensure_ascii=False)
        if folder_id is not None:
            body["folderId"] = folder_id
        return self._call("create_response", body=body)

    def update_response(
        self,
        response_id: int,
        name: str | None = None,
        code: int | None = None,
        content_type: ResponseContentType | None = None,
        default_enable: bool | None = None,
        json_schema: str | dict | None = None,
        response_examples: list | None = None,
    ) -> Result[dict[str, Any]]:
        """修改指定响应组件。

        对应端点: update_response
            (PUT /api/v1/api-responses/{response_id})

        Args:
            response_id: 响应组件 ID
            name: 新名称
            code: 新 HTTP 状态码
            content_type: 新内容类型
            default_enable: 新默认启用状态
            json_schema: 新 JSON Schema 定义 (JSON 字符串 或 dict)
            response_examples: 新响应示例数组

        Returns:
            Result.ok(data) — data 包含更新后的响应组件信息
        """
        body: dict[str, Any] = {}
        if name is not None:
            body["name"] = name
        if code is not None:
            body["code"] = code
        if content_type is not None:
            body["contentType"] = content_type
        if default_enable is not None:
            body["defaultEnable"] = default_enable
        if json_schema is not None:
            body["jsonSchema"] = safe_json_decode(json_schema)
        if response_examples is not None:
            body["responseExamples"] = json.dumps(response_examples, ensure_ascii=False)
        return self._call(
            "update_response",
            path_params={"response_id": response_id},
            body=body,
        )

    def delete_response(self, response_id: int) -> Result[dict[str, Any]]:
        """删除指定响应组件。

        对应端点: delete_response
            (DELETE /api/v1/api-responses/{response_id})

        Args:
            response_id: 响应组件 ID

        Returns:
            Result.ok(data) 或 Result.fail(error)
        """
        return self._call(
            "delete_response",
            path_params={"response_id": response_id},
        )
