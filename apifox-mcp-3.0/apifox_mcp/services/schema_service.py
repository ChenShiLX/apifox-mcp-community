"""
SchemaService — 数据模型管理服务
=================================

Layer 2 域，管理项目的数据模型 (Schema) 及模型目录。
包含两个子组:
    1. Schema 目录 CRUD (5 端点): list/get/create/update/delete api-schema-folders
    2. Schema CRUD (5 端点): list/get/create/update/delete api-schemas

端点命名遵循标准 {verb}_schema 约定，大部分方法可使用 BaseService CRUD 模板。
"""

from typing import Any
from .base_service import BaseService
from ..domain import Result
from ..utils import safe_json_decode


class SchemaService(BaseService):
    """数据模型管理服务。

    管理项目的数据模型定义，包括模型目录和模型本身的完整 CRUD。
    Layer 2 动态注册。
    """

    # ==================================================================
    # Schema 目录 (api-schema-folders)
    # ==================================================================

    def list_schema_folders(self) -> Result[dict[str, Any]]:
        """获取项目数据模型目录列表。

        对应端点: list_schema_folders (GET /api/v1/api-schema-folders)

        Returns:
            Result.ok(data) — data 包含模型目录树
        """
        return self._call("list_schema_folders")

    def get_schema_folder(self, schema_folder_id: int) -> Result[dict[str, Any]]:
        """获取指定数据模型目录的详细信息。

        对应端点: get_schema_folder_detail
            (GET /api/v1/api-schema-folders/{schema_folder_id})

        Args:
            schema_folder_id: 模型目录 ID

        Returns:
            Result.ok(data) — data 包含目录详情
        """
        return self._get(
            "schema_folder", "schema_folder_id", schema_folder_id,
            endpoint_key="get_schema_folder_detail",
        )

    def create_schema_folder(
        self,
        name: str,
        parent_id: int,
    ) -> Result[dict[str, Any]]:
        """创建数据模型目录。

        对应端点: create_schema_folder (POST /api/v1/api-schema-folders)

        Args:
            name: 目录名称
            parent_id: 父目录 ID (0 表示根目录)

        Returns:
            Result.ok(data) — data 包含创建的目录信息
        """
        return self._call(
            "create_schema_folder",
            body={"name": name, "parentId": parent_id},
        )

    def update_schema_folder(
        self,
        schema_folder_id: int,
        name: str | None = None,
        parent_id: int | None = None,
    ) -> Result[dict[str, Any]]:
        """修改指定数据模型目录。

        对应端点: update_schema_folder
            (PUT /api/v1/api-schema-folders/{schema_folder_id})

        Args:
            schema_folder_id: 模型目录 ID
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
            "update_schema_folder",
            path_params={"schema_folder_id": schema_folder_id},
            body=body,
        )

    def delete_schema_folder(self, schema_folder_id: int) -> Result[dict[str, Any]]:
        """删除指定数据模型目录。

        对应端点: delete_schema_folder
            (DELETE /api/v1/api-schema-folders/{schema_folder_id})

        Args:
            schema_folder_id: 模型目录 ID

        Returns:
            Result.ok(data) 或 Result.fail(error)
        """
        return self._call(
            "delete_schema_folder",
            path_params={"schema_folder_id": schema_folder_id},
        )

    # ==================================================================
    # Schema (api-schemas)
    # ==================================================================

    def list_schemas(self) -> Result[dict[str, Any]]:
        """获取项目数据模型列表。

        对应端点: list_schemas (GET /api/v1/api-schemas)

        Returns:
            Result.ok(data) — data 包含数据模型列表
        """
        return self._list("schema")

    def get_schema(self, schema_id: int) -> Result[dict[str, Any]]:
        """获取指定数据模型的详细信息。

        对应端点: get_schema_detail (GET /api/v1/api-schemas/{schema_id})

        Args:
            schema_id: 数据模型 ID

        Returns:
            Result.ok(data) — data 包含模型名称、JSON Schema 定义等
        """
        return self._get(
            "schema", "schema_id", schema_id,
            endpoint_key="get_schema_detail",
        )

    def create_schema(
        self,
        name: str,
        folder_id: int,
        description: str,
        json_schema: str | dict,
        display_name: str | None = None,
    ) -> Result[dict[str, Any]]:
        """创建数据模型。

        对应端点: create_schema (POST /api/v1/api-schemas)

        Args:
            name: 模型名称
            folder_id: 所属目录 ID
            description: 模型描述
            json_schema: JSON Schema 定义 (JSON 字符串 或 dict)
            display_name: 显示名称

        Returns:
            Result.ok(data) — data 包含创建的模型信息
        """
        body: dict[str, Any] = {
            "name": name,
            "folderId": folder_id,
            "description": description,
            "jsonSchema": safe_json_decode(json_schema),
            "displayName": display_name if display_name is not None else name,
        }
        return self._call("create_schema", body=body)

    def update_schema(
        self,
        schema_id: int,
        name: str | None = None,
        folder_id: int | None = None,
        description: str | None = None,
        json_schema: str | dict | None = None,
        display_name: str | None = None,
    ) -> Result[dict[str, Any]]:
        """修改指定数据模型（仅更新提供的字段）。

        对应端点: update_schema (PUT /api/v1/api-schemas/{schema_id})

        Args:
            schema_id: 数据模型 ID
            name: 新模型名称
            folder_id: 新所属目录 ID
            description: 新模型描述
            json_schema: 新 JSON Schema 定义 (JSON 字符串 或 dict)
            display_name: 新显示名称

        Returns:
            Result.ok(data) — data 包含更新后的模型信息
        """
        body: dict[str, Any] = {}
        if name is not None:
            body["name"] = name
        if folder_id is not None:
            body["folderId"] = folder_id
        if description is not None:
            body["description"] = description
        if json_schema is not None:
            body["jsonSchema"] = safe_json_decode(json_schema)
        if display_name is not None:
            body["displayName"] = display_name
        return self._call(
            "update_schema",
            path_params={"schema_id": schema_id},
            body=body,
        )

    def delete_schema(self, schema_id: int) -> Result[dict[str, Any]]:
        """删除指定数据模型。

        对应端点: delete_schema (DELETE /api/v1/api-schemas/{schema_id})

        Args:
            schema_id: 数据模型 ID

        Returns:
            Result.ok(data) 或 Result.fail(error)
        """
        return self._call(
            "delete_schema",
            path_params={"schema_id": schema_id},
        )
