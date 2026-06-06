"""
编排服务层 (Orchestration Services)
==================================

跨域组合服务，不继承 BaseService，不直接调用 ApifoxClient。
通过依赖注入接收多个域服务，编排跨域操作。

服务列表:
    ScaffoldService          — 一键创建完整 CRUD 模块
    ProjectAnalysisService   — 跨域分析项目健康状态
"""

from .scaffold_service import ScaffoldService
from .project_analysis_service import ProjectAnalysisService

__all__ = ["ScaffoldService", "ProjectAnalysisService"]
