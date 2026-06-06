"""
导入导出工具注册 - import_export 域 (占位)
==========================================

Layer 2+3 域，import_openapi / export_openapi 已在 Layer 1 core_tools 中注册。
本文件作为 DOMAIN_TOOL_FACTORIES 映射的占位存在，
activate_domain("import_export") 调用时不注册额外工具。

如果将来有新的导入导出端点，在此添加。
"""

from ...domain.models import ToolMeta


def register_import_export_tools(mcp, container) -> list[ToolMeta]:
    """注册 import_export 域的工具。

    导入导出工具 (import_openapi / export_openapi) 已在
    Layer 1 core_tools 中常驻注册，此处返回空列表。

    Returns:
        空列表（无新增工具）
    """
    return []
