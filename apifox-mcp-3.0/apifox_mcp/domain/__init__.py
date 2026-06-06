"""
领域模型层 (Domain Layer)
========================

纯数据结构和常量定义，零外部依赖，可被所有上层引用。

子模块:
    models    — Result[T], EndpointDefinition
    enums     — 所有 Literal 类型约束
    errors    — 分层异常体系
    constants — 项目级常量
"""

from .models import Result, EndpointDefinition, ToolMeta
from .enums import (
    HttpMethod,
    ApiStatus,
    ApiStatusV2,
    ApiType,
    RequestBodyType,
    ResponseContentType,
    Locale,
    EnvironmentVisibility,
    DomainName,
    ExportFormat,
    OASVersion,
    ExportScopeType,
    ImportOverwriteBehavior,
    BatchCallOnError,
)
from .errors import (
    ConfigError,
    ValidationError,
    ApiError,
    AuthError,
    NotFoundError,
    ConflictError,
    NetworkError,
    DynamicToolError,
    OrchestrationError,
)
from .constants import (
    APIFOX_PUBLIC_API_BASE,
    APIFOX_API_VERSION,
    DEFAULT_LOCALE,
    DEFAULT_TIMEOUT,
    MAX_RETRIES,
    RETRY_BACKOFF_FACTOR,
    DOMAIN_NAMES,
    DOMAIN_LABELS,
    DOMAIN_TOOL_COUNTS,
    CORE_TOOL_COUNT,
    CORE_TOOL_NAMES,
    RUN_MODE_DYNAMIC,
    RUN_MODE_FULL,
    RUN_MODE_CLUSTER,
    RUN_MODES,
    CLUSTER_DOMAIN_MAP,
    VALID_CLUSTERS,
    APIFOX_BRANCH_ID,
    APIFOX_AI_BRANCH,
    AUTOMATION_HEADERS,
    AI_BRANCH_FIELDS,
    get_default_headers,
)

__all__ = [
    # models
    "Result",
    "EndpointDefinition",
    "ToolMeta",
    # enums
    "HttpMethod",
    "ApiStatus",
    "ApiStatusV2",
    "ApiType",
    "RequestBodyType",
    "ResponseContentType",
    "Locale",
    "EnvironmentVisibility",
    "DomainName",
    "ExportFormat",
    "OASVersion",
    "ExportScopeType",
    "ImportOverwriteBehavior",
    "BatchCallOnError",
    # errors
    "ConfigError",
    "ValidationError",
    "ApiError",
    "AuthError",
    "NotFoundError",
    "ConflictError",
    "NetworkError",
    "DynamicToolError",
    "OrchestrationError",
    # constants
    "APIFOX_PUBLIC_API_BASE",
    "APIFOX_API_VERSION",
    "DEFAULT_LOCALE",
    "DEFAULT_TIMEOUT",
    "MAX_RETRIES",
    "RETRY_BACKOFF_FACTOR",
    "DOMAIN_NAMES",
    "DOMAIN_LABELS",
    "DOMAIN_TOOL_COUNTS",
    "CORE_TOOL_COUNT",
    "CORE_TOOL_NAMES",
    "RUN_MODE_DYNAMIC",
    "RUN_MODE_FULL",
    "RUN_MODES",
    "APIFOX_BRANCH_ID",
    "APIFOX_AI_BRANCH",
    "AUTOMATION_HEADERS",
    "AI_BRANCH_FIELDS",
    "get_default_headers",
]
