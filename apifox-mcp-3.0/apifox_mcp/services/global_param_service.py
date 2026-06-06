"""
GlobalParamService — 全局参数 & 全局变量服务
============================================

Layer 2 域，管理项目的全局参数和全局变量。
包含两个子组:
    1. 全局参数 (3 端点): list/create/update common-parameters
    2. 全局变量 (2 端点): get/update global-variables

全局参数和全局变量是环境配置的重要补充，
允许在多个接口间共享参数和变量值。
"""

from typing import Any
from .base_service import BaseService
from ..domain import Result
from ..utils import safe_json_decode


class GlobalParamService(BaseService):
    """全局参数 & 全局变量管理服务。

    管理可在多个接口间共享的公共参数和变量。
    Layer 2 动态注册。
    """

    # ==================================================================
    # 全局参数 (common-parameters)
    # ==================================================================

    def list_global_params(self) -> Result[dict[str, Any]]:
        """获取项目全局参数列表。

        对应端点: list_global_params (GET /api/v1/common-parameters)

        Returns:
            Result.ok(data) — data 包含全局参数列表
        """
        return self._list("global_param")

    def create_global_param(self, parameters: str | dict | list) -> Result[dict[str, Any]]:
        """创建项目全局参数。

        对应端点: create_global_param (POST /api/v1/common-parameters)

        Args:
            parameters: 参数定义 (JSON 字符串、dict 或 list)

        Returns:
            Result.ok(data) — data 包含创建的全局参数信息
        """
        return self._call(
            "create_global_param",
            body={"parameters": safe_json_decode(parameters)},
        )

    def update_global_param(
        self,
        common_parameter_id: int,
        parameters: str | dict | list,
    ) -> Result[dict[str, Any]]:
        """修改指定全局参数。

        对应端点: update_global_param
            (PUT /api/v1/common-parameters/{common_parameter_id})

        Args:
            common_parameter_id: 全局参数 ID
            parameters: 新参数定义 (JSON 字符串、dict 或 list)

        Returns:
            Result.ok(data) — data 包含更新后的参数信息
        """
        return self._call(
            "update_global_param",
            path_params={"common_parameter_id": common_parameter_id},
            body={"parameters": safe_json_decode(parameters)},
        )

    # ==================================================================
    # 全局变量 (global-variables)
    # ==================================================================

    def get_global_variables(self) -> Result[dict[str, Any]]:
        """获取项目全局变量。

        对应端点: get_global_variables (GET /api/v1/global-variables)

        Returns:
            Result.ok(data) — data 包含全局变量字典
        """
        return self._call("get_global_variables")

    def update_global_variables(self, variables: str | dict) -> Result[dict[str, Any]]:
        """修改项目全局变量。

        对应端点: update_global_variables (PUT /api/v1/global-variables)

        Args:
            variables: 变量定义 (JSON 字符串 或 dict)

        Returns:
            Result.ok(data) — data 包含更新后的变量信息
        """
        return self._call(
            "update_global_variables",
            body={"variables": safe_json_decode(variables)},
        )
