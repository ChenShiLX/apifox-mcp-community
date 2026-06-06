"""
项目健康分析工具注册 — analysis 域 (1 tool)
============================================

注册 analyze_project_health 工具：跨域交叉比对，发现文档完整性问题。
"""

from ...domain.models import ToolMeta
from ...utils import ok, fail


def register_analysis_tools(mcp, container) -> list[ToolMeta]:
    """注册 analysis 域的所有工具。返回 ToolMeta 列表。"""
    svc = container.project_analysis_service
    assert svc is not None, "project_analysis_service must be initialized by ServiceContainer.create()"
    tools = []

    @mcp.tool()
    def analyze_project_health() -> dict:
        """跨域分析项目 API 文档的健康状态。

        交叉比对 HTTP 接口、数据模型、响应组件、测试用例，
        发现以下问题:
        - 缺少响应定义的接口
        - 引用不存在 Schema 的接口
        - 未被任何接口引用的孤儿 Schema
        - 缺少测试用例的接口
        - 未被任何接口引用的孤儿响应组件
        - 缺少描述说明的接口
        - 引用不存在响应组件的接口

        Returns:
            成功: {"success": true, "data": {"summary": {...}, "issues": {...}}}
            失败: {"error": "错误描述"}

        Note:
            - 纯只读操作，无副作用
            - 对于大型项目（200+ 接口），分析可能需要数秒
            - 每个 issues 列表项包含具体资源 ID、名称、路径等定位信息

        See Also:
            search_project — 按关键词搜索项目内容
            get_project_info — 获取项目基本信息
        """
        result = svc.analyze_project_health()
        if result.success:
            return ok(result.data)
        return fail(result.error or "分析项目健康状态失败")
    tools.append(ToolMeta("analyze_project_health", "analysis", "read", "跨域分析项目健康状态"))

    return tools
