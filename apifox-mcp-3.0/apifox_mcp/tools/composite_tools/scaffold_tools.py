"""
CRUD 脚手架工具注册 — scaffold 域 (1 tool)
===========================================

注册 scaffold_crud_module 工具：一键创建实体的完整 CRUD 模块。
"""

from ...domain.models import ToolMeta
from ...utils import ok, fail, safe_json_decode


def register_scaffold_tools(mcp, container) -> list[ToolMeta]:
    """注册 scaffold 域的所有工具。返回 ToolMeta 列表。"""
    svc = container.scaffold_service
    assert svc is not None, "scaffold_service must be initialized by ServiceContainer.create()"
    tools = []

    @mcp.tool()
    def scaffold_crud_module(
        entity_name: str,
        entity_name_plural: str,
        fields: str,
        base_path: str,
        description: str = "",
    ) -> dict:
        """一键创建实体的完整 CRUD 模块。

        自动创建: 数据模型目录 → 响应组件目录 → API 目录 → 数据模型
        → 200/404 响应组件 → 5 个标准 HTTP 端点 (GET 列表, GET 详情,
        POST 创建, PUT 修改, DELETE 删除)。

        Args:
            entity_name: 实体名称（单数），如 "User"
            entity_name_plural: 实体名称（复数），如 "Users"
            fields: 字段定义 JSON 字符串，
                    格式: [{"name": "id", "type": "integer", "required": true, "description": "..."}, ...]
                    支持类型: string, integer, number, boolean, array, object
            base_path: API 基础路径，如 "/api/v1"
            description: 模块描述

        Returns:
            成功: {"success": true, "data": {"schema_folder_id": 1, "api_ids": [...]}}
            失败: {"error": "错误描述"}

        Note:
            - 此工具执行 10+ 次 API 调用，建议设置 APIFOX_MCP_TOOL_TIMEOUT=30
            - 中途失败不会回滚已创建的资源，可安全重试
            - 生成的端点路径: {base_path}/{entity_name_plural} 和 {base_path}/{entity_name_plural}/{id}

        See Also:
            create_schema — 单独创建数据模型
            create_http_api — 单独创建 HTTP 接口
            batch_call — 批量调用多个工具
        """
        parsed_fields = safe_json_decode(fields, default=[])
        if not isinstance(parsed_fields, list) or len(parsed_fields) == 0:
            return fail("fields 参数必须为非空 JSON 数组，如 '[{\"name\":\"id\",\"type\":\"integer\"}]'")

        result = svc.scaffold_crud_module(
            entity_name=entity_name,
            entity_name_plural=entity_name_plural,
            fields=parsed_fields,
            base_path=base_path,
            description=description,
        )
        if result.success:
            return ok(result.data)
        return fail(result.error or "CRUD 模块创建失败")
    tools.append(ToolMeta("scaffold_crud_module", "scaffold", "write", "一键创建完整 CRUD 模块"))

    return tools
