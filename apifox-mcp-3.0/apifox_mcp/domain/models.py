"""
领域模型定义
===========

v3 核心数据类：Result[T] 错误传播单子 + EndpointDefinition 端点元数据
+ ToolMeta 多维工具元数据。
纯 dataclass，零外部依赖，可被所有层引用。
"""

from dataclasses import dataclass, field
from typing import TypeVar, Generic, Any, Literal
from .constants import APIFOX_API_VERSION

T = TypeVar("T")


@dataclass
class Result(Generic[T]):
    """统一操作结果类型。

    替代异常+字符串混用的旧模式。所有 Service 和 Repository 方法
    必须返回 Result[T]，禁止向 tools 层抛出未捕获异常。

    使用示例:
        >>> Result.ok({"id": 1, "name": "test"})
        Result(success=True, data={"id": 1, "name": "test"})

        >>> Result.fail("资源不存在", status_code=404)
        Result(success=False, error="资源不存在", status_code=404)
    """

    success: bool
    data: T | None = None
    error: str | None = None
    status_code: int | None = None

    @staticmethod
    def ok(data: T) -> "Result[T]":
        """创建成功结果。"""
        return Result(success=True, data=data)

    @staticmethod
    def fail(error: str, status_code: int | None = None) -> "Result[T]":
        """创建失败结果。"""
        return Result(success=False, error=error, status_code=status_code)


@dataclass
class EndpointDefinition:
    """API 端点元数据定义。

    由 endpoint_registry.py 使用，描述一个 Apifox API 端点的
    完整调用信息。repository 层据此组装 HTTP 请求。

    字段说明:
        id: Apifox 内部端点 ID（如 "00a468815ec90da0"）
        method: HTTP 方法（GET/POST/PUT/DELETE/PATCH）
        path: API 路径模板（如 "/api/v1/api-details/{http_api_id}"）
        description: 端点功能的中文描述
        domain: 所属功能域（如 "http_api", "schema"）
        path_params: 路径中的参数名列表（从 path 模板提取）
        required_body_fields: POST/PUT 请求体的必填字段
        optional_body_fields: POST/PUT 请求体的可选字段
    """

    id: str
    method: str
    path: str
    description: str
    domain: str
    path_params: list[str] = field(default_factory=list)
    required_body_fields: list[str] = field(default_factory=list)
    optional_body_fields: list[str] = field(default_factory=list)
    api_version: str = APIFOX_API_VERSION
    """X-Apifox-Version 请求头值。默认取自环境变量 APIFOX_API_VERSION。
    分支端点显式覆盖为 "2026-05-28"（v2 API 必需）。"""


@dataclass(frozen=True)
class ToolMeta:
    """工具元数据 —— 多维工具激活系统的原子单位。

    每个 MCP 工具对应一个 ToolMeta 实例，声明其名称、所属域、
    权限级别和描述。激活器根据这些元数据进行多维过滤
    (domain × permission × tool_name)。

    permission 判定规则:
        - "read":  list_*, get_*, search_* — 查询类，零副作用
        - "write": create_*, update_*, delete_*, import_*, export_* — 变更类

    Fields:
        name:        工具函数名（如 "list_http_apis"）
        domain:      所属功能域（如 "http_api"）
        permission:  权限级别 — "read" = 查询类, "write" = 变更类
        description: 工具功能的中文描述（用于 get_tool_summary）
    """

    name: str
    domain: str
    permission: Literal["read", "write"]
    description: str = ""
