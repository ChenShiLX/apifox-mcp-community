"""
响应格式化辅助函数
================

Tools 层所有工具函数返回 dict，本模块提供统一的
Result → dict 转换函数，减少样板代码。

使用示例:
    >>> from apifox_mcp.utils import ok, fail
    >>> result = service.list_environments()
    >>> if result.success:
    ...     return ok(result.data, count=len(result.data))
    ... return fail(result.error)
"""

from typing import Any


def ok(data: Any = None, **extra: Any) -> dict[str, Any]:
    """构建成功响应 dict。

    Args:
        data: 响应数据，默认 None
        **extra: 额外顶层字段（如 count, total 等）

    Returns:
        {"success": True, "data": data, ...extra}
    """
    result: dict[str, Any] = {"success": True}
    if data is not None:
        result["data"] = data
    result.update(extra)
    return result


def fail(error: str) -> dict[str, Any]:
    """构建失败响应 dict。

    Args:
        error: 错误描述信息

    Returns:
        {"success": False, "error": "错误描述"}
    """
    return {"success": False, "error": error}
