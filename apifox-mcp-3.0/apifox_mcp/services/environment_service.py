"""
EnvironmentService — 环境管理服务
=================================

Layer 2 域，管理项目的运行环境（开发/测试/生产等）。
包含完整的 CRUD 操作: list / get / create / update / delete。

端点命名严格遵循 {verb}_environment 约定，可使用 BaseService CRUD 模板。
"""

from typing import Any
from .base_service import BaseService
from ..domain import Result, EnvironmentVisibility
from ..utils import safe_json_decode


class EnvironmentService(BaseService):
    """环境管理服务。

    管理项目的多环境配置，包含前端 URL、变量和可见性设置。
    支持完整的 CRUD 操作，是 Layer 2 动态注册的典型域。
    """

    def list_environments(self, locale: str = "zh-CN") -> Result[dict[str, Any]]:
        """获取项目的环境列表。

        对应端点: list_environments (GET /api/v1/environments)

        Args:
            locale: 返回语言 (zh-CN / en-US / ja-JP)

        Returns:
            Result.ok(data) — data 包含环境列表
        """
        return self._list("environment", locale=locale)

    def get_environment(self, environment_id: int) -> Result[dict[str, Any]]:
        """获取指定环境的详细信息。

        对应端点: get_environment (GET /api/v1/environments/{environment_id})

        Args:
            environment_id: 环境 ID

        Returns:
            Result.ok(data) — data 包含环境名称、baseUrls、变量等
        """
        return self._get(
            "environment",
            id_param="environment_id",
            id_value=environment_id,
        )

    def create_environment(
        self,
        name: str,
        base_urls: str | dict,
        variables: str | dict | list,
        visibility: EnvironmentVisibility = "protected",
    ) -> Result[dict[str, Any]]:
        """创建新环境。

        对应端点: create_environment (POST /api/v1/environments)

        Args:
            name: 环境名称（如 "Staging"、"Production"）
            base_urls: 前端 URL（JSON 字符串或 dict，如 '{"default":"https://api.example.com"}'）
            variables: 环境变量（JSON 字符串、dict 或 list）
            visibility: 可见性 (protected=共用 / private=私人)

        Returns:
            Result.ok(data) — data 包含创建的环境信息
        """
        return self._create(
            "environment",
            body={
                "name": name,
                "baseUrls": safe_json_decode(base_urls),
                "variables": safe_json_decode(variables),
                "visibility": visibility,
            },
        )

    def update_environment(
        self,
        environment_id: int,
        name: str | None = None,
        base_urls: str | dict | None = None,
        variables: str | dict | list | None = None,
        visibility: EnvironmentVisibility | None = None,
    ) -> Result[dict[str, Any]]:
        """更新已有环境（仅更新提供的字段）。

        对应端点: update_environment (PUT /api/v1/environments/{environment_id})

        Args:
            environment_id: 环境 ID
            name: 新名称（可选）
            base_urls: 新前端 URL（可选）
            variables: 新环境变量（可选）
            visibility: 新可见性（可选）

        Returns:
            Result.ok(data) — data 包含更新后的环境信息
        """
        body: dict[str, Any] = {}
        if name is not None:
            body["name"] = name
        if base_urls is not None:
            body["baseUrls"] = safe_json_decode(base_urls)
        if variables is not None:
            body["variables"] = safe_json_decode(variables)
        if visibility is not None:
            body["visibility"] = visibility
        return self._update(
            "environment",
            id_param="environment_id",
            id_value=environment_id,
            body=body,
        )

    def delete_environment(self, environment_id: int) -> Result[dict[str, Any]]:
        """删除指定环境。

        对应端点: delete_environment (DELETE /api/v1/environments/{environment_id})

        Args:
            environment_id: 环境 ID

        Returns:
            Result.ok(data) 或 Result.fail(error)
        """
        return self._delete(
            "environment",
            id_param="environment_id",
            id_value=environment_id,
        )
