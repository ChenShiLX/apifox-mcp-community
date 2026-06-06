"""
数据访问层 (Repository Layer)
=============================

封装所有对 Apifox REST API 的 HTTP 通信。

子模块:
    http_client       — 通用 HTTP 客户端（认证、重试、错误映射）
    endpoint_registry — 端点元数据注册表（79 个端点）
    apifox_client     — Apifox 专用客户端（参数编码、Result 包装）
"""

from .http_client import HttpClient
from .apifox_client import ApifoxClient
from .endpoint_registry import ENDPOINTS, DOMAIN_ENDPOINTS

__all__ = [
    "HttpClient",
    "ApifoxClient",
    "ENDPOINTS",
    "DOMAIN_ENDPOINTS",
]
