"""
HttpApiService — HTTP 接口管理服务
==================================

Layer 2 核心域，管理项目的 HTTP 接口及接口目录。
包含两个子组:
    1. 接口目录 CRUD (5 端点): list/get/create/update/delete api-detail-folders
    2. 接口 CRUD (5 端点): list/get/create/update/delete api-details

端点命名不遵循标准 {verb}_{domain} 约定，使用 _call() 直接调用。
"""

import json
from typing import Any
from .base_service import BaseService
from ..domain import Result, ApiStatusV2

# 对齐 web 端创建接口时的默认行为：自动填充响应组件和公共参数
_DEFAULT_RESPONSES: list[dict[str, Any]] = [
    {
        "name": "成功",
        "code": 200,
        "contentType": "json",
        "jsonSchema": {"type": "object", "properties": {}},
        "itemSchema": {},
    }
]
_DEFAULT_COMMON_PARAMETERS: dict[str, Any] = {
    "query": [],
    "body": [],
    "cookie": [],
    "header": [],
}


class HttpApiService(BaseService):
    """HTTP 接口管理服务。

    管理项目的 HTTP 接口文档，包括接口目录和接口本身的完整 CRUD。
    这是 MCP 最核心的域，Layer 2 动态注册。
    """

    # ==================================================================
    # 接口目录 (api-detail-folders)
    # ==================================================================

    def list_api_folders(self) -> Result[dict[str, Any]]:
        """获取项目接口目录列表。

        对应端点: list_api_folders (GET /api/v1/api-detail-folders)

        Returns:
            Result.ok(data) — data 包含接口目录树
        """
        return self._call("list_api_folders")

    def get_api_folder(self, api_folder_id: int) -> Result[dict[str, Any]]:
        """获取指定接口目录的详细信息。

        对应端点: get_api_folder_detail
            (GET /api/v1/api-detail-folders/{api_folder_id})

        Args:
            api_folder_id: 接口目录 ID

        Returns:
            Result.ok(data) — data 包含目录名称、子目录和接口列表
        """
        return self._get(
            "api_folder", "api_folder_id", api_folder_id,
            endpoint_key="get_api_folder_detail",
        )

    def create_api_folder(
        self,
        name: str,
        parent_id: int,
        folder_type: str = "openapi",
        identity_pattern: str | None = None,
        description: str | None = None,
        pre_processors: str | None = None,
        post_processors: str | None = None,
        server_id: str | None = None,
        auth: str | None = None,
    ) -> Result[dict[str, Any]]:
        """创建接口目录。

        对应端点: create_api_folder (POST /api/v1/api-detail-folders)

        Args:
            name: 目录名称
            parent_id: 父目录 ID (0 表示根目录)
            folder_type: 目录类型 (默认 "openapi")
            identity_pattern: 标识模式
            description: 目录描述
            pre_processors: 前置处理器
            post_processors: 后置处理器
            server_id: 服务 ID
            auth: 认证信息

        Returns:
            Result.ok(data) — data 包含创建的目录信息
        """
        body: dict[str, Any] = {
            "name": name,
            "parentId": parent_id,
            "type": folder_type,
        }
        if identity_pattern is not None:
            body["identityPattern"] = identity_pattern
        if description is not None:
            body["description"] = description
        if pre_processors is not None:
            body["preProcessors"] = pre_processors
        if post_processors is not None:
            body["postProcessors"] = post_processors
        if server_id is not None:
            body["serverId"] = server_id
        if auth is not None:
            body["auth"] = auth
        return self._call("create_api_folder", body=body)

    def update_api_folder(
        self,
        api_folder_id: int,
        name: str | None = None,
        parent_id: int | None = None,
        folder_type: str | None = None,
        identity_pattern: str | None = None,
        description: str | None = None,
        pre_processors: str | None = None,
        post_processors: str | None = None,
        server_id: str | None = None,
        auth: str | None = None,
    ) -> Result[dict[str, Any]]:
        """修改指定接口目录。

        对应端点: update_api_folder
            (PUT /api/v1/api-detail-folders/{api_folder_id})

        Args:
            api_folder_id: 接口目录 ID
            name: 新目录名称
            parent_id: 新父目录 ID
            folder_type: 新目录类型
            identity_pattern: 新标识模式
            description: 新描述
            pre_processors: 新前置处理器
            post_processors: 新后置处理器
            server_id: 新服务 ID
            auth: 新认证信息

        Returns:
            Result.ok(data) — data 包含更新后的目录信息
        """
        body: dict[str, Any] = {}
        if name is not None:
            body["name"] = name
        if parent_id is not None:
            body["parentId"] = parent_id
        if folder_type is not None:
            body["type"] = folder_type
        if identity_pattern is not None:
            body["identityPattern"] = identity_pattern
        if description is not None:
            body["description"] = description
        if pre_processors is not None:
            body["preProcessors"] = pre_processors
        if post_processors is not None:
            body["postProcessors"] = post_processors
        if server_id is not None:
            body["serverId"] = server_id
        if auth is not None:
            body["auth"] = auth
        return self._call(
            "update_api_folder",
            path_params={"api_folder_id": api_folder_id},
            body=body,
        )

    def delete_api_folder(self, api_folder_id: int) -> Result[dict[str, Any]]:
        """删除指定接口目录。

        对应端点: delete_api_folder
            (DELETE /api/v1/api-detail-folders/{api_folder_id})

        Args:
            api_folder_id: 接口目录 ID

        Returns:
            Result.ok(data) 或 Result.fail(error)
        """
        return self._call(
            "delete_api_folder",
            path_params={"api_folder_id": api_folder_id},
        )

    # ==================================================================
    # HTTP 接口 (api-details)
    # ==================================================================

    def list_http_apis(self) -> Result[dict[str, Any]]:
        """获取项目 HTTP 接口列表。

        对应端点: list_http_apis (GET /api/v1/api-details)

        Returns:
            Result.ok(data) — data 包含 HTTP 接口列表
        """
        return self._list("http_api")

    def get_http_api(self, project_id: int, http_api_id: int) -> Result[dict[str, Any]]:
        """获取指定 HTTP 接口的详细信息。

        对应端点: get_http_api_detail
            (GET /api/v1/projects/{projectId}/http-apis/{httpApiId})

        Args:
            project_id: 项目 ID
            http_api_id: HTTP 接口 ID

        Returns:
            Result.ok(data) — data 包含接口的全部定义
        """
        return self._get(
            "http_api", "httpApiId", http_api_id,
            endpoint_key="get_http_api_detail",
            extra_path_params={"projectId": project_id},
        )

    def create_http_api(
        self,
        method: str,
        path: str,
        name: str | None = None,
        folder_id: int | None = None,
        status: ApiStatusV2 | None = None,
        responsible_id: int | None = None,
        server_id: str | None = None,
        description: str | None = None,
        common_parameters: str | None = None,
        responses: Any | None = None,
        response_examples: str | None = None,
        response_id: str | None = None,
        api_type: str | None = None,
        parameters: Any | None = None,
        request_body: Any | None = None,
        common_response_status: str | None = None,
        auth: str | None = None,
        advanced_settings: str | None = None,
        code_samples: str | None = None,
        tags: Any | None = None,
        response_children: str | None = None,
        custom_api_fields: str | None = None,
    ) -> Result[dict[str, Any]]:
        """创建 HTTP 接口。

        对应端点: create_http_api (POST /api/v1/api-details)

        Args:
            method: HTTP 方法 (GET/POST/PUT/DELETE 等)
            path: 接口路径 (如 /users/{id})
            name: 接口名称
            folder_id: 所属目录 ID
            status: 接口状态
            responsible_id: 责任人 ID
            server_id: 服务 ID (0 表示继承父级)
            description: 接口说明 (支持 Markdown)
            common_parameters: 公共参数 (JSON 字符串)
            responses: 响应定义 (JSON 字符串)
            response_examples: 响应示例 (JSON 字符串)
            api_type: 接口类型 (默认 http)
            parameters: 接口参数 (JSON 字符串)
            request_body: 请求 Body 参数 (JSON 字符串)
            common_response_status: 公共响应状态 (JSON 字符串)
            auth: Auth 信息 (JSON 字符串)
            advanced_settings: 高级设置 (JSON 字符串)
            code_samples: 代码示例 (JSON 字符串)
            tags: 接口标签 (JSON 字符串)
            response_children: 响应 ID 数组 (JSON 字符串)
            custom_api_fields: 自定义字段 (JSON 字符串)

        Returns:
            Result.ok(data) — data 包含创建的接口信息
        """
        body: dict[str, Any] = {
            "method": method,
            "path": path,
            # 对齐 web 端默认行为：自动填充 commonParameters 和 responses
            "commonParameters": _DEFAULT_COMMON_PARAMETERS if common_parameters is None else common_parameters,
            "responses": responses if responses is not None else _DEFAULT_RESPONSES,
        }
        if name is not None:
            body["name"] = name
        if folder_id is not None:
            body["folderId"] = folder_id
        if status is not None:
            body["status"] = status
        if responsible_id is not None:
            body["responsibleId"] = responsible_id
        if server_id is not None:
            body["serverId"] = server_id
        if description is not None:
            body["description"] = description
        if response_examples is not None:
            body["responseExamples"] = json.dumps(response_examples, ensure_ascii=False)
        if response_id is not None:
            body["responseId"] = response_id
        if api_type is not None:
            body["type"] = api_type
        if parameters is not None:
            body["parameters"] = parameters
        if request_body is not None:
            body["requestBody"] = request_body
        if common_response_status is not None:
            body["commonResponseStatus"] = common_response_status
        if auth is not None:
            body["auth"] = auth
        if advanced_settings is not None:
            body["advancedSettings"] = advanced_settings
        if code_samples is not None:
            body["codeSamples"] = code_samples
        if tags is not None:
            body["tags"] = tags
        if response_children is not None:
            body["responseChildren"] = response_children
        if custom_api_fields is not None:
            body["customApiFields"] = custom_api_fields
        return self._call("create_http_api", body=body)

    def update_http_api(
        self,
        http_api_id: int,
        name: str | None = None,
        method: str | None = None,
        path: str | None = None,
        folder_id: int | None = None,
        status: ApiStatusV2 | None = None,
        responsible_id: int | None = None,
        server_id: str | None = None,
        description: str | None = None,
        common_parameters: str | None = None,
        responses: Any | None = None,
        response_examples: str | None = None,
        api_type: str | None = None,
        parameters: Any | None = None,
        request_body: Any | None = None,
        common_response_status: str | None = None,
        auth: str | None = None,
        advanced_settings: str | None = None,
        code_samples: str | None = None,
        tags: Any | None = None,
        response_children: str | None = None,
        custom_api_fields: str | None = None,
        response_id: str | None = None,
    ) -> Result[dict[str, Any]]:
        """修改指定 HTTP 接口（仅更新提供的字段）。

        对应端点: update_http_api
            (PUT /api/v1/api-details/{http_api_id})

        Args:
            http_api_id: HTTP 接口 ID
            name: 新接口名称
            method: 新 HTTP 方法
            path: 新接口路径
            folder_id: 新所属目录 ID
            status: 新接口状态
            responsible_id: 新责任人 ID
            server_id: 新服务 ID
            description: 新接口说明
            common_parameters: 新公共参数
            responses: 新响应定义
            response_examples: 新响应示例
            api_type: 新接口类型
            parameters: 新接口参数
            request_body: 新请求 Body
            common_response_status: 新公共响应状态
            auth: 新 Auth 信息
            advanced_settings: 新高级设置
            code_samples: 新代码示例
            tags: 新接口标签
            response_children: 新响应 ID 数组
            custom_api_fields: 新自定义字段

        Returns:
            Result.ok(data) — data 包含更新后的接口信息
        """
        body: dict[str, Any] = {}
        if name is not None:
            body["name"] = name
        if method is not None:
            body["method"] = method
        if path is not None:
            body["path"] = path
        if folder_id is not None:
            body["folderId"] = folder_id
        if status is not None:
            body["status"] = status
        if responsible_id is not None:
            body["responsibleId"] = responsible_id
        if server_id is not None:
            body["serverId"] = server_id
        if description is not None:
            body["description"] = description
        if common_parameters is not None:
            body["commonParameters"] = common_parameters
        if responses is not None:
            body["responses"] = responses
        if response_examples is not None:
            body["responseExamples"] = json.dumps(response_examples, ensure_ascii=False)
        if api_type is not None:
            body["type"] = api_type
        if parameters is not None:
            body["parameters"] = parameters
        if request_body is not None:
            body["requestBody"] = request_body
        if common_response_status is not None:
            body["commonResponseStatus"] = common_response_status
        if auth is not None:
            body["auth"] = auth
        if advanced_settings is not None:
            body["advancedSettings"] = advanced_settings
        if code_samples is not None:
            body["codeSamples"] = code_samples
        if tags is not None:
            body["tags"] = tags
        if response_children is not None:
            body["responseChildren"] = response_children
        if custom_api_fields is not None:
            body["customApiFields"] = custom_api_fields
        if response_id is not None:
            body["responseId"] = response_id
        return self._call(
            "update_http_api",
            path_params={"http_api_id": http_api_id},
            body=body,
        )

    def delete_http_api(self, http_api_id: int) -> Result[dict[str, Any]]:
        """删除指定 HTTP 接口。

        对应端点: delete_http_api
            (DELETE /api/v1/api-details/{http_api_id})

        Args:
            http_api_id: HTTP 接口 ID

        Returns:
            Result.ok(data) 或 Result.fail(error)
        """
        return self._call(
            "delete_http_api",
            path_params={"http_api_id": http_api_id},
        )
