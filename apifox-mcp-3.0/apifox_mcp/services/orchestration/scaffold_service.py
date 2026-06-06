"""
ScaffoldService — 一键创建完整 CRUD 模块
========================================

跨域编排：在 Schema、Response、HTTP API 三个域之间协调操作，
一次调用创建完整的数据模型 + 接口族 + 响应组件。

设计原则:
    - 不继承 BaseService，不持有 ApifoxClient
    - 通过构造函数注入域服务
    - 严格顺序执行（后步依赖前步返回值）
    - 任一步失败立即返回，附带已完成的步骤信息
    - 不进行回滚——调用方可安全重试
"""

import json
from typing import Any
from .. import SchemaService, HttpApiService, ResponseService
from ...domain import Result


class ScaffoldService:
    """跨域 CRUD 脚手架服务。

    组合 SchemaService、HttpApiService、ResponseService 三个域服务，
    一键生成实体的完整 CRUD 接口模块。
    """

    def __init__(
        self,
        schema_service: SchemaService,
        http_api_service: HttpApiService,
        response_service: ResponseService,
        project_id: int,
    ) -> None:
        """初始化脚手架服务。

        Args:
            schema_service: 数据模型域服务
            http_api_service: HTTP 接口域服务
            response_service: 响应组件域服务
            project_id: 项目 ID
        """
        self._schema = schema_service
        self._http_api = http_api_service
        self._response = response_service
        self._project_id = project_id

    # ------------------------------------------------------------------
    # 公共方法
    # ------------------------------------------------------------------

    def scaffold_crud_module(
        self,
        entity_name: str,
        entity_name_plural: str,
        fields: list[dict[str, Any]],
        base_path: str,
        description: str = "",
    ) -> Result[dict[str, Any]]:
        """一键创建实体的完整 CRUD 模块。

        自动创建: 数据模型目录 → 响应组件目录 → API 目录 → 数据模型
        → 成功/404 响应组件 → 5 个标准 HTTP 端点 (GET list, GET detail,
        POST, PUT, DELETE)。

        Args:
            entity_name: 实体名称（单数），如 "User"
            entity_name_plural: 实体名称（复数），如 "Users"
            fields: 字段定义列表，
                    [{"name": "id", "type": "integer"}, {"name": "name", "type": "string"}]
            base_path: API 基础路径，如 "/api/v1"
            description: 模块描述

        Returns:
            Result.ok({
                "schema_folder_id": int,
                "response_folder_id": int,
                "api_folder_id": int,
                "schema_id": int,
                "response_ids": {"success_200": int, "not_found_404": int},
                "api_ids": [int, int, int, int, int],
                "summary": "Created CRUD module 'Users' with 5 endpoints at /api/v1/users"
            })
            Result.fail(error) — 含 completed_steps 信息
        """
        completed: list[str] = []

        # 1. 创建 Schema 目录
        result = self._schema.create_schema_folder(
            name=f"{entity_name} 模型", parent_id=0
        )
        if not result.success:
            return Result.fail(
                f"创建 Schema 目录失败: {result.error}",
            )
        schema_folder_id = result.data["id"]
        completed.append("schema_folder")

        # 2. 创建响应组件目录
        result = self._response.create_response_folder(
            project_id=self._project_id,
            name=f"{entity_name} 响应",
            parent_id=0,
        )
        if not result.success:
            return Result.fail(
                f"创建响应组件目录失败: {result.error}",
            )
        response_folder_id = result.data["id"]
        completed.append("response_folder")

        # 3. 创建 API 目录
        result = self._http_api.create_api_folder(
            name=f"{entity_name} 管理", parent_id=0
        )
        if not result.success:
            return Result.fail(
                f"创建 API 目录失败: {result.error}",
            )
        api_folder_id = result.data["id"]
        completed.append("api_folder")

        # 4. 创建数据模型
        json_schema = self._build_json_schema(fields)
        result = self._schema.create_schema(
            name=entity_name,
            folder_id=schema_folder_id,
            description=description or f"{entity_name} 数据模型",
            json_schema=json_schema,
        )
        if not result.success:
            return Result.fail(
                f"创建数据模型失败: {result.error}",
            )
        schema_id = result.data["id"]
        completed.append("schema")

        # 5. 创建成功响应 (200)
        success_response_schema = {
            "type": "object",
            "properties": {
                "code": {"type": "integer", "description": "状态码"},
                "message": {"type": "string", "description": "响应消息"},
                "data": {"$ref": f"#/definitions/{schema_id}"},
            },
        }
        result = self._response.create_response(
            name=f"{entity_name} 成功响应",
            code=200,
            content_type="json",
            default_enable=False,
            json_schema=success_response_schema,
            folder_id=response_folder_id,
        )
        if not result.success:
            return Result.fail(
                f"创建成功响应组件失败: {result.error}",
            )
        resp_200_id = result.data["id"]
        completed.append("response_200")

        # 6. 创建未找到响应 (404)
        error_response_schema = {
            "type": "object",
            "properties": {
                "code": {"type": "integer", "description": "错误码"},
                "message": {"type": "string", "description": "错误信息"},
            },
        }
        result = self._response.create_response(
            name=f"{entity_name} 未找到",
            code=404,
            content_type="json",
            default_enable=False,
            json_schema=error_response_schema,
            folder_id=response_folder_id,
        )
        if not result.success:
            return Result.fail(
                f"创建 404 响应组件失败: {result.error}",
            )
        resp_404_id = result.data["id"]
        completed.append("response_404")

        # 7. 创建 5 个 HTTP 端点
        plural_path = f"{base_path.rstrip('/')}/{entity_name_plural.lower()}"
        detail_path = f"{plural_path}/{{id}}"
        path_params = self._build_path_params(entity_name)

        api_results: list[dict[str, Any]] = []
        api_definitions = [
            # (method, path, name, parameters, request_body, resp_ids)
            ("get", plural_path, f"获取{entity_name}列表",
             None, None, [resp_200_id]),
            ("get", detail_path, f"获取指定{entity_name}详情",
             path_params, None, [resp_200_id, resp_404_id]),
            ("post", plural_path, f"创建{entity_name}",
             None, self._build_request_body(schema_id), [resp_200_id]),
            ("put", detail_path, f"修改指定{entity_name}",
             path_params, self._build_request_body(schema_id), [resp_200_id, resp_404_id]),
            ("delete", detail_path, f"删除指定{entity_name}",
             path_params, None, [resp_200_id, resp_404_id]),
        ]

        api_ids: list[int] = []
        for method, path, name, params, req_body, resp_ids in api_definitions:
            response_children = json.dumps(
                [f"COMPONENT.{rid}" for rid in resp_ids]
            )
            result = self._http_api.create_http_api(
                method=method,
                path=path,
                name=name,
                folder_id=api_folder_id,
                parameters=params,
                request_body=req_body,
                response_children=response_children,
                description=f"{description + ' — ' if description else ''}{name}",
            )
            if not result.success:
                return Result.fail(
                    f"创建 {method} {path} 失败: {result.error}",
                )
            api_ids.append(result.data["id"])
            api_results.append({
                "method": method,
                "path": path,
                "id": result.data["id"],
            })
        completed.append("http_apis")

        return Result.ok({
            "schema_folder_id": schema_folder_id,
            "response_folder_id": response_folder_id,
            "api_folder_id": api_folder_id,
            "schema_id": schema_id,
            "response_ids": {
                "success_200": resp_200_id,
                "not_found_404": resp_404_id,
            },
            "api_ids": api_ids,
            "api_details": api_results,
            "summary": (
                f"Created CRUD module '{entity_name_plural}' with 5 endpoints "
                f"at {plural_path}"
            ),
        })

    # ------------------------------------------------------------------
    # 私有辅助方法
    # ------------------------------------------------------------------

    @staticmethod
    def _build_json_schema(fields: list[dict[str, Any]]) -> dict[str, Any]:
        """从字段列表构建 JSON Schema。

        Args:
            fields: [{"name": "id", "type": "integer", "description": "..."}, ...]

        Returns:
            {"type": "object", "properties": {...}, "required": [...]}
        """
        properties: dict[str, dict[str, Any]] = {}
        required: list[str] = []

        for field in fields:
            name = field.get("name", "")
            field_type = field.get("type", "string")
            desc = field.get("description", "")
            is_required = field.get("required", False)

            prop: dict[str, Any] = {"type": field_type}
            if desc:
                prop["description"] = desc
            properties[name] = prop

            if is_required:
                required.append(name)

        schema: dict[str, Any] = {
            "type": "object",
            "properties": properties,
        }
        if required:
            schema["required"] = required

        return schema

    @staticmethod
    def _build_request_body(schema_id: int) -> dict[str, Any]:
        """构建引用 Schema 的请求体定义（完整字段，与 create_http_api 工具对齐）。

        Args:
            schema_id: 数据模型 ID

        Returns:
            完整 requestBody dict，含 required/mediaType/examples/parameters/oasExtensions
        """
        return {
            "type": "json",
            "jsonSchema": {"$ref": f"#/definitions/{schema_id}"},
            "parameters": [],
            "required": True,
            "mediaType": "",
            "examples": [],
            "oasExtensions": "",
        }

    @staticmethod
    def _build_path_params(entity_name: str) -> dict[str, Any]:
        """为含 {id} 路径参数的路由构建 parameters 定义。

        Args:
            entity_name: 实体名称（用于 description），如 "Product"

        Returns:
            {"path": [...], "query": [], "header": [], "cookie": []}
        """
        return {
            "path": [
                {
                    "name": "id",
                    "type": "integer",
                    "in": "path",
                    "required": True,
                    "description": f"{entity_name} ID",
                }
            ],
            "query": [],
            "header": [],
            "cookie": [],
        }
