"""
Services 层 — 业务逻辑封装
=========================

每个域一个 Service 模块，封装对 ApifoxClient 的调用。
所有方法返回 Result[T]，不向上层（Tools 层）抛出异常。

导出架构:
    - BaseService: 所有 Service 的基类，提供通用调用辅助方法
    - 逐域 Service: 每个域的功能封装
"""

from .base_service import BaseService
from .project_service import ProjectService
from .environment_service import EnvironmentService
from .http_api_service import HttpApiService
from .schema_service import SchemaService
from .response_service import ResponseService
from .global_param_service import GlobalParamService
from .test_case_service import TestCaseService
from .test_scenario_service import TestScenarioService
from .test_report_service import TestReportService
from .import_export_service import ImportExportService
from .doc_service import DocService
from .custom_endpoint_service import CustomEndpointService
from .websocket_service import WebSocketService
from .branch_service import BranchService

__all__ = [
    "BaseService",
    "ProjectService",
    "EnvironmentService",
    "HttpApiService",
    "SchemaService",
    "ResponseService",
    "GlobalParamService",
    "TestCaseService",
    "TestScenarioService",
    "TestReportService",
    "ImportExportService",
    "DocService",
    "CustomEndpointService",
    "WebSocketService",
    "BranchService",
]
