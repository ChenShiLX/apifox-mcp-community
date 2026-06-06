"""
类型约束定义
===========

所有 MCP 工具参数的 Literal 类型集中定义于此。
每个 Literal 对应 Apifox API 文档中的有效枚举值，
用于约束 AI 调用工具时的参数输入，避免无效值。

注意：v3 使用 typing.Literal 而非 (str, Enum)，
因为 FastMCP 将 Literal 参数直接映射为 MCP tool schema 的 enum 约束。
"""

from typing import Literal

# ============================================================
# HTTP 方法
# ============================================================

HttpMethod = Literal[
    "GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS"
]

# ============================================================
# 接口状态（旧版 4 值，部分旧端点使用）
# ============================================================

ApiStatus = Literal[
    "developing",   # 开发中
    "testing",      # 测试中
    "released",     # 已发布
    "deprecated",   # 已废弃
]

# ============================================================
# 接口状态（新版 10 值，POST/PUT /api/v1/api-details 使用）
# ============================================================

ApiStatusV2 = Literal[
    "designing",    # 设计中
    "pending",      # 待处理
    "developing",   # 开发中
    "integrating",  # 集成中
    "testing",      # 测试中
    "tested",       # 已测试
    "released",     # 已发布
    "deprecated",   # 已废弃
    "exception",    # 异常
    "obsolete",     # 已过时
]

# ============================================================
# 接口类型
# ============================================================

ApiType = Literal[
    "http",     # HTTP 接口
    "socket",   # WebSocket 接口
    "webhook",  # Webhook 接口
]

# ============================================================
# 请求体类型
# ============================================================

RequestBodyType = Literal[
    "none",                      # 无请求体
    "form-data",                 # 表单数据
    "x-www-form-urlencoded",     # URL 编码表单
    "json",                      # JSON
    "xml",                       # XML
    "binary",                    # 二进制
    "raw",                       # 原始文本
    "msgpack",                   # MessagePack
]

# ============================================================
# 响应内容类型
# ============================================================

ResponseContentType = Literal[
    "json",          # JSON
    "xml",           # XML
    "html",          # HTML
    "raw",           # 原始文本
    "binary",        # 二进制
    "noContent",     # 无内容
    "msgpack",       # MessagePack
    "eventStream",   # Server-Sent Events
]

# ============================================================
# 区域/语言
# ============================================================

Locale = Literal[
    "zh-CN",    # 简体中文
    "en-US",    # English
    "ja-JP",    # 日本語
]

# ============================================================
# 环境可见性
# ============================================================

EnvironmentVisibility = Literal[
    "protected",    # 共用（团队成员可见）
    "private",      # 私人（仅创建者可见）
]

# defaultEnable 参数使用 bool 类型（API 接受 true/false）

# ============================================================
# 功能域名称（activate_domain / deactivate_domain 参数）
# ============================================================

DomainName = Literal[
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
]

# ============================================================
# OpenAPI 导出格式
# ============================================================

ExportFormat = Literal[
    "JSON",     # JSON 格式
    "YAML",     # YAML 格式
]

# ============================================================
# OpenAPI 规范版本（导出）
# ============================================================

OASVersion = Literal[
    "3.1",      # OpenAPI 3.1
    "3.0",      # OpenAPI 3.0
    "2.0",      # Swagger 2.0
]

# ============================================================
# 导出范围类型
# ============================================================

ExportScopeType = Literal[
    "ALL",                  # 全部接口
    "SELECTED_TAGS",        # 按标签筛选
    "SELECTED_ENDPOINTS",   # 按接口 ID 筛选
    "SELECTED_FOLDERS",     # 按目录筛选
]

# ============================================================
# 导入覆盖策略
# ============================================================

ImportOverwriteBehavior = Literal[
    "OVERWRITE_EXISTING",   # 覆盖已有（同名更新）
    "AUTO_MERGE",           # 自动合并
    "KEEP_EXISTING",        # 保留已有（跳过同名）
    "CREATE_NEW",           # 始终新建
]

# ============================================================
# batch_call 错误处理策略
# ============================================================

BatchCallOnError = Literal[
    "stop",       # 首次失败立即返回
    "continue",   # 收集所有错误后返回
]
