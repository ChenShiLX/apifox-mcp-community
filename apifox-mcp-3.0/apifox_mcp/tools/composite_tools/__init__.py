"""
组合工具注册 — Layer 3 跨域组合工具
===================================

这一层提供跨域编排和元工具的 MCP 注册。
与 Layer 2 域工具不同，这些工具调用多个域服务而非单个 API 端点。

工具列表:
    scaffold_crud_module   — 一键创建完整 CRUD 模块 (scaffold 域)
    analyze_project_health — 跨域分析项目健康状态 (analysis 域)
    batch_call             — 批量调用任意工具 (project 域, 注册在 core_tools.py)
"""

from .scaffold_tools import register_scaffold_tools
from .analysis_tools import register_analysis_tools

__all__ = [
    "register_scaffold_tools",
    "register_analysis_tools",
]
