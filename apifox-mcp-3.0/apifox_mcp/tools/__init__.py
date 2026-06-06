"""
Tools 层 — 动态工具注册系统
==========================

MCP 薄适配层，将 Service 方法包装为 MCP 工具，并支持多维工具激活。

三层注册模型:
    Layer 1: 核心工具常驻（启动时注册，始终可用）
    Layer 2: 按域激活（调用 activate_domain 后注册）
    Layer 3: 点播工具（import/export，也常驻注册）

多维过滤:
    activate_tools(mcp, container, domains=[...], permissions=[...], tool_names=[...])

关键函数:
    activate_tools(mcp, container, ...) → 多维工具激活（新）
    activate_domain_tools(mcp, domain, container) → 按域激活（向后兼容）
    deactivate_domain_tools(mcp, domain) → 移除域的所有工具
"""

from .tool_registry import (
    # 全局状态
    TOOL_CATALOG,
    ACTIVE_TOOLS,
    DOMAIN_TOOL_FACTORIES,
    # 核心函数 — 多维激活
    activate_tools,
    # 核心函数 — 按域激活（向后兼容）
    activate_domain_tools,
    deactivate_domain_tools,
    get_active_domains,
    get_domain_info,
    get_tool_catalog_summary,
    # 批量注册
    register_all_tools,
    register_cluster_tools,
)

__all__ = [
    "TOOL_CATALOG",
    "ACTIVE_TOOLS",
    "DOMAIN_TOOL_FACTORIES",
    "activate_tools",
    "activate_domain_tools",
    "deactivate_domain_tools",
    "get_active_domains",
    "get_domain_info",
    "get_tool_catalog_summary",
    "register_all_tools",
    "register_cluster_tools",
]
