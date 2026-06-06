"""
常量定义
=======

v3 项目级常量集中定义于此，作为单一数据源。
不可变常量直接定义为模块级变量；可变常量通过工厂函数返回副本。

可通过环境变量覆盖的常量（均提供合理默认值）：
    APIFOX_API_VERSION  — X-Apifox-Version 请求头
    APIFOX_PUBLIC_API_BASE — API 基础 URL（通过 containers.py 注入）
"""

import os
from typing import Literal

# ============================================================
# Apifox API 配置
# ============================================================

APIFOX_PUBLIC_API_BASE: str = "https://api.apifox.com"
"""Apifox 公开 API 基础 URL（端点路径已包含 /api/v1/ 前缀）。

可通过环境变量 APIFOX_PUBLIC_API_BASE 覆盖（私有部署场景）。
"""

APIFOX_API_VERSION: str = os.getenv("APIFOX_API_VERSION", "2025-09-01")
"""API 版本号，用于请求头 X-Apifox-Api-Version。

可通过环境变量 APIFOX_API_VERSION 覆盖。默认 "2025-09-01"。
"""

DEFAULT_LOCALE: Literal["zh-CN"] = "zh-CN"
"""默认语言区域。"""

# ============================================================
# HTTP 客户端配置
# ============================================================

DEFAULT_TIMEOUT: float = 30.0
"""HTTP 请求默认超时（秒）。"""

MAX_RETRIES: int = 2
"""HTTP 请求失败后最大重试次数。"""

RETRY_BACKOFF_FACTOR: float = 0.5
"""重试退避因子（指数退避：delay = backoff * (2 ** retry_num)）。"""

# ============================================================
# 功能域配置
# ============================================================

DOMAIN_NAMES: tuple[str, ...] = (
    "project",
    "http_api",
    "schema",
    "response",
    "environment",
    "global_param",
    "test_case",
    "test_scenario",
    "test_report",
    "doc",
    "custom_endpoint",
    "websocket",
    "import_export",
    "scaffold",
    "analysis",
)
"""所有功能域名称（15 个）。"""

DOMAIN_LABELS: dict[str, str] = {
    "project": "项目信息",
    "http_api": "HTTP 接口管理",
    "schema": "数据模型 Schema",
    "response": "响应组件",
    "environment": "环境管理",
    "global_param": "全局参数/变量",
    "test_case": "测试用例",
    "test_scenario": "测试场景",
    "test_report": "测试报告",
    "doc": "文档管理",
    "custom_endpoint": "通用接口文档",
    "websocket": "WebSocket 接口",
    "import_export": "导入/导出",
    "scaffold": "CRUD 脚手架",
    "analysis": "项目健康分析",
}
"""功能域中文名称映射。"""

DOMAIN_TOOL_COUNTS: dict[str, int] = {
    "project": 5,
    "http_api": 10,
    "schema": 10,
    "response": 9,
    "environment": 5,
    "global_param": 5,
    "test_case": 6,
    "test_scenario": 6,
    "test_report": 2,
    "doc": 5,
    "custom_endpoint": 5,
    "websocket": 5,
    "import_export": 2,
    "scaffold": 1,
    "analysis": 1,
}
"""各功能域的工具数量。"""

# ============================================================
# Layer 1 核心工具配置
# ============================================================

CORE_TOOL_NAMES: tuple[str, ...] = (
    "get_project_info",
    "search_project",
    "list_tool_domains",
    "activate_domain",
    "deactivate_domain",
    "get_active_domains",
    "get_tool_summary",
    "import_openapi",
    "export_openapi",
)
"""Layer 1 核心工具名称（用于 full 模式下的去重判断）。"""

CORE_TOOL_COUNT = len(CORE_TOOL_NAMES)
"""Layer 1 常驻工具数（自动从 CORE_TOOL_NAMES 推导）。"""

# ============================================================
# 运行模式
# ============================================================

RUN_MODE_DYNAMIC: str = "dynamic"
RUN_MODE_FULL: str = "full"
RUN_MODE_CLUSTER: str = "cluster"

RUN_MODES: tuple[str, ...] = (
    RUN_MODE_DYNAMIC, RUN_MODE_FULL, RUN_MODE_CLUSTER
)
"""有效的运行模式（minimal 已废弃，功能与 dynamic 重复）。"""

# ============================================================
# 集群配置（APIFOX_MCP_CLUSTER 环境变量）
# ============================================================
# 格式: { 集群名: { 域: [权限列表] } }
#   - 权限 "read" = 仅注册 list_*/get_*/search_* 查询工具
#   - 权限 "write" = 注册 create_*/update_*/delete_* 变更工具
# Core 层 9 个工具始终加载，不在此配置中。

CLUSTER_DOMAIN_MAP: dict[str, dict[str, list[str]]] = {
    "design": {
        "http_api":  ["read", "write"],
        "schema":    ["read", "write"],
        "response":  ["read", "write"],
        "doc":       ["read", "write"],
        "environment": ["read"],
        "scaffold":  ["read", "write"],
        "analysis":  ["read"],
    },
    "testing": {
        "test_case":     ["read", "write"],
        "test_scenario": ["read", "write"],
        "test_report":   ["read", "write"],
        "http_api":      ["read"],
        "schema":        ["read"],
        "environment":   ["read"],
        "response":      ["read"],
        "global_param":  ["read"],
    },
    "review": {
        "http_api":        ["read"],
        "schema":          ["read"],
        "response":        ["read"],
        "environment":     ["read"],
        "global_param":    ["read"],
        "test_case":       ["read"],
        "test_scenario":   ["read"],
        "test_report":     ["read"],
        "doc":             ["read"],
        "custom_endpoint": ["read"],
        "websocket":       ["read"],
        "analysis":        ["read"],
    },
    "platform": {
        "custom_endpoint": ["read", "write"],
        "websocket":       ["read", "write"],
        "environment":     ["read", "write"],
        "global_param":    ["read", "write"],
        "http_api":        ["read"],
    },
}
"""集群名 → {域: 权限列表}。Core 层 9 个工具始终加载，不在此配置中。"""

VALID_CLUSTERS: tuple[str, ...] = tuple(CLUSTER_DOMAIN_MAP.keys())
"""有效的集群名称。"""


# ============================================================
# AI 分支配置
# ============================================================

APIFOX_BRANCH_ID: str = os.getenv("APIFOX_BRANCH_ID", "")
"""指定已有分支 ID（普通或 AI），所有操作路由到此分支。"""

APIFOX_AI_BRANCH: str = os.getenv("APIFOX_AI_BRANCH", "")
"""AI 分支名称。MCP 启动时自动创建（从 main fork）或复用已存在的。"""

# ============================================================
# Automation Caller 请求头
# ============================================================
# 当 APIFOX_AI_BRANCH 有值时自动启用，触发 Apifox 服务端的
# Automation Caller 行为：写 main 被拦截（403075），写 AI 分支放行。

AUTOMATION_HEADERS: dict[str, str] = {
    "User-Agent": "apifox-cli/2.2.2",
    "X-Client-Mode": "cli",
}
"""CLI User-Agent 请求头，服务端据此识别 Automation Caller。"""

# ============================================================
# AI 分支创建必需字段
# ============================================================
# 这些字段不在 CLI schema 中（CLI schema 有 additionalProperties: false
# 的客户端校验），但服务端接受并据此判断是否为 AI 分支。
# 缺少任一字段 → 退化为普通 sprint 分支。

AI_BRANCH_FIELDS: dict = {
    "createAutomation": True,
    "purpose": "AUTOMATION_FORK",
    "creatorType": "AUTOMATION_CALLER",
    "editableCallerType": "AUTOMATION_CALLER",
}
"""创建 AI 分支时必需携带的 Automation 字段。"""

# ============================================================
# 工厂函数（可变默认值）
# ============================================================

def get_default_headers(project_id: str) -> dict[str, str]:
    """获取默认 HTTP 请求头。

    Args:
        project_id: 项目 ID，注入到 X-Project-Id header。

    Returns:
        包含 X-Project-Id 和 X-Apifox-Version 的 header 字典副本。
    """
    headers = {
        "X-Project-Id": str(project_id),
        "X-Apifox-Version": APIFOX_API_VERSION,
    }
    if APIFOX_BRANCH_ID:
        headers["X-Branch-Id"] = str(APIFOX_BRANCH_ID)
    return headers
