"""
分页/截断辅助函数
================

所有 list_* 工具统一使用 paginated_result() 进行客户端截断，
确保响应格式一致、架构收敛。

使用示例:
    >>> from apifox_mcp.utils import paginated_result
    >>> result = svc.list_http_apis()
    >>> if result.success:
    ...     return paginated_result(result.data, limit=50)
"""

from typing import Any

from .response_helpers import ok

# 默认返回条数
DEFAULT_LIMIT = 50

# limit 上限（0 = 不限制，>0 的最大值）
MAX_LIMIT = 500

# detail=false 时被移除的重字段（减少 AI 上下文消耗）
_SUMMARY_STRIP_KEYS = frozenset({
    "requestBody",
    "responses",
    "responseExamples",
    "response_examples",
    "jsonSchema",
    "itemSchema",
    "parameters",
    "commonParameters",
    "commonResponseStatus",
    "preProcessors",
    "postProcessors",
    "inheritPreProcessors",
    "inheritPostProcessors",
    "advancedSettings",
    "customApiFields",
    "oasExtensions",
    "codeSamples",
    "mockScript",
    "auth",
    "steps",
    "content",
    "baseUrls",
    "variables",
    "examples",
})


def to_summary(item: Any) -> Any:
    """递归剥离 item 中的重字段，仅保留概要信息。

    对树形结构（含 children 字段）会递归处理子树节点。

    Args:
        item: 单个 API 对象（dict）、列表或 None

    Returns:
        剥离重字段后的浅拷贝（不影响原始数据）
    """
    if isinstance(item, dict):
        result: dict[str, Any] = {}
        for k, v in item.items():
            if k in _SUMMARY_STRIP_KEYS:
                continue
            if k == "children" and isinstance(v, list):
                result[k] = [to_summary(child) for child in v]
            else:
                result[k] = v
        return result
    if isinstance(item, list):
        return [to_summary(i) for i in item]
    return item


def extract_items(data: Any) -> list:
    """从 Apifox API 返回的 data 中安全提取列表。

    处理 Apifox API 返回格式不统一的问题：
    - data 本身是 list → 直接返回
    - data 是 {"data": [...]} → 提取内层 data
    - data 是 {"items": [...]} → 提取 items
    - data 是 {"list": [...]} → 提取 list
    - data 是 None / 空 → 返回空列表
    - 其他 → 包裹为单元素列表（兜底）

    Args:
        data: API 返回的 data 字段（经过 _unwrap_response 解包）

    Returns:
        list: 提取出的列表，保证可被切片

    Examples:
        >>> extract_items([{"id": 1}])
        [{"id": 1}]
        >>> extract_items({"data": [{"id": 1}]})
        [{"id": 1}]
        >>> extract_items(None)
        []
    """
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in ("data", "items", "list"):
            val = data.get(key)
            if isinstance(val, list):
                return val
        # 递归探测：{"data": {"data": [...]}} 双层嵌套
        if "data" in data and isinstance(data["data"], dict):
            return extract_items(data["data"])
    if data is None:
        return []
    # 兜底：非预期类型，包裹为列表
    return [data]


def paginated_result(
    data: Any,
    limit: int = DEFAULT_LIMIT,
    detail: bool = False,
) -> dict[str, Any]:
    """所有 list_* 工具的统一定长截断。

    将数据截断为前 limit 条，并在响应中附加分页元数据。
    这是 MCP 层唯一的截断实现——所有 list 工具复用此函数。

    Args:
        data: 完整数据列表（或可被 extract_items 提取的数据结构）
        limit: 返回上限。
            - 正整数 (1-500): 截断到最多 limit 条
            - 0: 不限制（返回全部）
            - 超出 MAX_LIMIT → 自动 clamp 到 MAX_LIMIT
        detail: 是否返回完整详情。
            - False (默认): 仅返回概要，剥离 requestBody/responses/jsonSchema 等重字段
            - True: 返回完整定义

    Returns:
        {
            "success": true,
            "data": [...],            # 截断后的数据（可能经 to_summary 精简）
            "total_count": 320,       # 完整数据总条数
            "returned_count": 50,     # 本次实际返回条数
            "has_more": true,         # 是否还有更多
            "hint": "..."             # 仅 has_more=true 时出现
        }

    Note:
        - 此函数不涉及 HTTP 调用，仅在 MCP 层做客户端截断
        - 底层 Apifox API 仍返回全量数据（list_test_reports 除外）
        - 对树形数据（如 list_api_folders），limit 作用于顶层节点
    """
    items = extract_items(data)
    total = len(items)

    # Clamp limit：不在有效范围的按默认值处理
    if limit < 0:
        effective_limit = DEFAULT_LIMIT
    elif limit > MAX_LIMIT:
        effective_limit = MAX_LIMIT
    else:
        effective_limit = limit

    # 截断
    if effective_limit == 0 or effective_limit >= total:
        truncated = items
    else:
        truncated = items[:effective_limit]

    # 概要模式：剥离重字段
    if not detail:
        truncated = to_summary(truncated)

    returned = len(truncated)
    has_more = 0 < effective_limit < total

    result = ok(truncated, total_count=total, returned_count=returned, has_more=has_more)

    if has_more:
        result["hint"] = (
            f"已返回前 {returned}/{total} 条。"
            f"需要更多？增大 limit 参数（最大 {MAX_LIMIT}）获取更多结果，"
            f"或用 search_project 精准搜索。"
        )

    return result
