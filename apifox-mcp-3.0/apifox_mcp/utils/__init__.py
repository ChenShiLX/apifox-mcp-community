"""
工具函数 - 辅助模块
==================

薄辅助层，提供 Tools 层公用的格式化函数、JSON 安全解析和分页截断。
"""

from .response_helpers import ok, fail
from .json_helpers import safe_json_decode
from .pagination import paginated_result, extract_items, DEFAULT_LIMIT, MAX_LIMIT

__all__ = [
    "ok",
    "fail",
    "safe_json_decode",
    "paginated_result",
    "extract_items",
    "DEFAULT_LIMIT",
    "MAX_LIMIT",
]
