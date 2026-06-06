"""
JSON 安全解析工具
================

统一的 JSON 字符串 → Python 对象转换函数，内置异常保护。
所有 Service 和 Tools 层需要解析 JSON 字符串时统一使用此模块。

使用示例:
    >>> from apifox_mcp.utils import safe_json_decode
    >>> safe_json_decode('{"key": "value"}')
    {"key": "value"}
    >>> safe_json_decode({"key": "value"})
    {"key": "value"}
    >>> safe_json_decode(None)
    None
    >>> safe_json_decode("invalid json")
    None  # 返回 default 而非抛出异常
    >>> safe_json_decode("invalid json", default={})
    {}
"""

import json
import logging
from typing import Any

logger = logging.getLogger("ApifoxMCP")


def safe_json_decode(
    value: str | dict | list | None,
    *,
    default: Any = None,
) -> Any:
    """安全地将 JSON 字符串或原生 dict/list 统一解码为 Python 对象。

    处理三种情况:
        - str  → json.loads() 解析，解析失败则返回 default 并记录 warning
        - dict / list → 直接透传（已是 Python 对象）
        - None → 返回 None

    此函数绝不会抛出异常——所有 JSON 解析错误被捕获并降级。

    Args:
        value: 输入值（JSON 字符串、dict、list 或 None）
        default: JSON 解析失败时的默认返回值（默认 None）

    Returns:
        解析后的 Python 对象，或 default（解析失败时）

    Examples:
        >>> safe_json_decode('{"id": 1}')
        {'id': 1}
        >>> safe_json_decode({"id": 1})
        {'id': 1}
        >>> safe_json_decode(None)
        None
        >>> safe_json_decode("not json", default={})
        {}
    """
    if value is None:
        return None
    if isinstance(value, (dict, list)):
        return value
    if isinstance(value, str):
        try:
            return json.loads(value)
        except json.JSONDecodeError as e:
            logger.warning("JSON 解析失败: %s (输入前 100 字符: %r)", e, value[:100])
            return default
    # 非 str/dict/list/None 类型（如 int, bool）→ 原样返回
    return value
