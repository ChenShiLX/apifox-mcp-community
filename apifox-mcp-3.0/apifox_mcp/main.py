"""
Apifox MCP v3 服务器入口
=======================

FastMCP 入口点，负责:
- 读取环境变量配置
- Monkey-patch create_initialization_options（声明 tools_changed=True）
- 按运行模式注册工具（full / dynamic / cluster）
- 支持多维工具激活（domain × permission × tool_name）
- 启动 MCP 服务器

运行:
    python -m apifox_mcp.main

环境变量:
    APIFOX_TOKEN          — Apifox API Token（必填）
    APIFOX_PROJECT_ID     — 目标项目 ID（必填）
    APIFOX_MCP_MODE       — 运行模式: full(默认) / dynamic / cluster
    APIFOX_MCP_CLUSTER    — 集群场景: design / testing / review / platform
    APIFOX_MCP_CUSTOM_TOOLS — 自定义工具列表(逗号分隔), 如 "list_http_apis,get_http_api_detail"
    APIFOX_MCP_TOOL_TIMEOUT — 工具级超时秒数（默认 3.0，超时自动返回错误让 Agent 重试）
    APIFOX_HTTP_TIMEOUT   — HTTP 请求超时秒数（默认 30.0）
    APIFOX_MAX_RETRIES    — HTTP 最大重试次数（默认 2）
    APIFOX_BRANCH_ID      — 指定已有分支 ID，路由到此分支
    APIFOX_AI_BRANCH      — AI 分支名称，启动时自动创建/复用（启用写保护隔离）
"""

import concurrent.futures
import functools
import os
import logging
from mcp.server.fastmcp import FastMCP
from mcp.server.lowlevel.server import NotificationOptions

from .containers import ServiceContainer
from .domain.constants import (
    CORE_TOOL_COUNT,
    RUN_MODE_FULL,
    RUN_MODE_CLUSTER,
    RUN_MODES,
    VALID_CLUSTERS,
)

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("ApifoxMCP")

# ============================================================
# Monkey-patch：声明 tools_changed=True
# ============================================================
# FastMCP 默认不声明 tools.listChanged 能力，导致客户端
# 忽略 tools/list_changed 通知。通过 monkey-patch 注入。
# PoC 验证: test_list_changed/server.py
# 参考: docs/architecture/03-dynamic-tool-system.md §4


def _apply_tools_changed_patch(mcp_server: FastMCP) -> None:
    """Monkey-patch create_initialization_options 以声明 tools_changed=True。"""

    _original = mcp_server._mcp_server.create_initialization_options

    def _patched_create_init_opts(
        notification_options=None,
        experimental_capabilities=None,
    ):
        if notification_options is None:
            notification_options = NotificationOptions(tools_changed=True)
        elif not notification_options.tools_changed:
            notification_options.tools_changed = True
        result = _original(
            notification_options=notification_options,
            experimental_capabilities=experimental_capabilities,
        )
        logger.info(
            "📋 create_initialization_options: tools_changed=%s → capabilities.tools=%s",
            notification_options.tools_changed,
            result.capabilities.tools,
        )
        return result

    mcp_server._mcp_server.create_initialization_options = _patched_create_init_opts
    logger.info("✅ Monkey-patch applied: tools.listChanged=True declared")


# ============================================================
# MCP 服务器实例
# ============================================================

mcp = FastMCP(name="Apifox-MCP-v3")


# ============================================================
# 工具超时兜底机制
# ============================================================
# AI Agent 调用工具后，如果指定时间内未返回（MCP 内部卡顿或
# Apifox API 超时），自动返回超时错误让 Agent 稍后重试，避免卡死。
#
# 原理: monkey-patch mcp.tool()，将每个工具函数提交到线程池执行，
#       主线程用 future.result(timeout=N) 等待。超时则立即返回
#       {"success": False, "error": "..."}，不再阻塞 Agent。
#       后台线程继续执行直到 httpx 超时后自行结束。
#
# 环境变量:
#   APIFOX_MCP_TOOL_TIMEOUT — 工具超时秒数（默认 3.0）


_TOOL_TIMEOUT: float = float(os.getenv("APIFOX_MCP_TOOL_TIMEOUT", "3.0"))
"""单个工具调用的最大等待时间（秒）。"""

# 共享线程池，避免每次工具调用创建/销毁池
_TOOL_EXECUTOR: concurrent.futures.ThreadPoolExecutor | None = None


def _get_executor() -> concurrent.futures.ThreadPoolExecutor:
    """懒加载共享线程池（daemon 线程，进程退出时自动清理）。"""
    global _TOOL_EXECUTOR
    if _TOOL_EXECUTOR is None:
        _TOOL_EXECUTOR = concurrent.futures.ThreadPoolExecutor(
            max_workers=10,
            thread_name_prefix="apifox-tool-",
        )
    return _TOOL_EXECUTOR


def _wrap_with_timeout(fn):
    """将同步工具函数包装为带超时保护的版本。

    超时后返回 {"success": False, "error": "..."} 让 Agent 重试，
    而非无限阻塞。
    """

    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        future = _get_executor().submit(fn, *args, **kwargs)
        try:
            return future.result(timeout=_TOOL_TIMEOUT)
        except concurrent.futures.TimeoutError:
            logger.warning("工具 '%s' 执行超时 (%.1f秒)", fn.__name__, _TOOL_TIMEOUT)
            return {
                "success": False,
                "error": f"工具调用超时（{_TOOL_TIMEOUT}秒），请稍后重试",
            }

    return wrapper


# Monkey-patch mcp.tool() — 所有后续工具注册自动获得超时保护
_original_mcp_tool = mcp.tool


def _patched_mcp_tool(*args, **kwargs):
    """拦截 mcp.tool() 装饰器，为所有工具函数注入超时包装并注册到 TOOL_EXECUTORS。

    所有通过 @mcp.tool() 注册的工具都会自动加入 TOOL_EXECUTORS 映射，
    供 batch_call 等元工具通过工具名查找并调用。
    """

    # Case 1: @mcp.tool（无括号）→ args[0] 是函数本身
    if args and callable(args[0]):
        fn = args[0]
        wrapped = _wrap_with_timeout(fn)
        from .tools.tool_registry import TOOL_EXECUTORS
        TOOL_EXECUTORS[fn.__name__] = wrapped
        return _original_mcp_tool(wrapped)

    # Case 2: @mcp.tool() 或 @mcp.tool(name="...") → 返回装饰器
    def decorator(fn):
        wrapped = _wrap_with_timeout(fn)
        from .tools.tool_registry import TOOL_EXECUTORS
        TOOL_EXECUTORS[fn.__name__] = wrapped
        return _original_mcp_tool(*args, **kwargs)(wrapped)

    return decorator


mcp.tool = _patched_mcp_tool
logger.info("工具超时兜底已启用: %.1f秒", _TOOL_TIMEOUT)


# ============================================================
# 降级模式：无配置时仅注册配置检查和工具概要
# ============================================================

def _register_config_check_only(mcp_server: FastMCP) -> None:
    """仅注册配置检查工具（环境变量缺失时的降级模式）。"""

    @mcp_server.tool()
    def check_apifox_config() -> dict:
        """检查 Apifox 配置状态。

        验证环境变量 APIFOX_TOKEN 和 APIFOX_PROJECT_ID 是否正确配置。

        Returns:
            成功: {"success": true, "message": "配置就绪"}
            失败: {"error": "缺少环境变量: ..."}
        """
        missing = []
        if not os.getenv("APIFOX_TOKEN"):
            missing.append("APIFOX_TOKEN")
        if not os.getenv("APIFOX_PROJECT_ID"):
            missing.append("APIFOX_PROJECT_ID")
        if missing:
            return {
                "error": f"缺少环境变量: {', '.join(missing)}，"
                f"请设置后重新启动服务",
            }
        return {"success": True, "message": "环境变量配置就绪，请重新启动服务以加载完整工具集"}

    @mcp_server.tool()
    def get_tool_summary() -> dict:
        """列出所有可用工具及其功能说明。

        Returns:
            工具概要信息
        """
        return {
            "success": True,
            "message": "当前为精简模式（环境变量未配置）。设置 APIFOX_TOKEN 和 APIFOX_PROJECT_ID 后重新启动以加载完整 70+ 工具。",
            "available_tools": ["check_apifox_config", "get_tool_summary"],
        }

    logger.info("已注册 check_apifox_config, get_tool_summary (精简模式)")


# ============================================================
# 主入口
# ============================================================

def main() -> None:
    """启动 Apifox MCP v3 服务器。"""
    token = os.getenv("APIFOX_TOKEN")
    project_id = os.getenv("APIFOX_PROJECT_ID")
    mode = os.getenv("APIFOX_MCP_MODE", RUN_MODE_FULL)
    cluster = os.getenv("APIFOX_MCP_CLUSTER")
    custom_tools = os.getenv("APIFOX_MCP_CUSTOM_TOOLS")

    # 集群模式检测：仅在 APIFOX_MCP_MODE=cluster 时读取 APIFOX_MCP_CLUSTER
    if mode == RUN_MODE_CLUSTER:
        if not cluster:
            logger.warning(
                f"运行模式为 cluster 但未设置 APIFOX_MCP_CLUSTER，"
                f"回退为 {RUN_MODE_FULL} 模式。"
                f"有效集群: {', '.join(VALID_CLUSTERS)}"
            )
            mode = RUN_MODE_FULL
        elif cluster not in VALID_CLUSTERS:
            logger.warning(
                f"未知集群: {cluster}，回退为 {RUN_MODE_FULL} 模式。"
                f"有效集群: {', '.join(VALID_CLUSTERS)}"
            )
            mode = RUN_MODE_FULL
    elif cluster:
        logger.warning(
            f"APIFOX_MCP_CLUSTER={cluster} 已设置但 APIFOX_MCP_MODE={mode}，"
            f"忽略 CLUSTER 参数。如需集群模式请设置 APIFOX_MCP_MODE=cluster"
        )

    # 验证运行模式
    if mode not in RUN_MODES:
        logger.warning(
            f"未知运行模式: {mode}，回退为: {RUN_MODE_FULL}。"
            f"有效值: {', '.join(RUN_MODES)}"
        )
        mode = RUN_MODE_FULL

    # Monkey-patch（所有模式都需要，包括 cluster）
    _apply_tools_changed_patch(mcp)

    # 环境变量检查
    if not token or not project_id:
        logger.error(
            "APIFOX_TOKEN 或 APIFOX_PROJECT_ID 未设置，"
            "仅注册 check_apifox_config 和 get_tool_summary 工具"
        )
        logger.error("请设置环境变量后重新启动")
        _register_config_check_only(mcp)
        logger.info("正在启动 Apifox MCP 服务器 v3.0.0 (精简模式)...")
        mcp.run()
        return

    # 完整初始化
    container = ServiceContainer.create(token=token, project_id=project_id)
    logger.info(f"项目 ID: {project_id}, 运行模式: {mode}")

    # AI 分支模式摘要
    if container.branch_service is not None:
        bs = container.branch_service
        src = bs.source_branch_id
        logger.info(
            "AI 分支隔离已激活: branch_id=%d source=%s automation_mode=True",
            bs.active_branch_id, str(src) if src else "main",
        )
    elif os.getenv("APIFOX_BRANCH_ID"):
        logger.info("手动分支路由: branch_id=%s", os.getenv("APIFOX_BRANCH_ID"))

    if mode == RUN_MODE_FULL:
        _start_full_mode(container)
    elif mode == RUN_MODE_CLUSTER:
        _start_cluster_mode(container, cluster)
    elif custom_tools:
        _start_custom_mode(container, custom_tools)
    else:  # dynamic
        _start_dynamic_mode(container)


def _start_dynamic_mode(container: ServiceContainer) -> None:
    """动态模式：Layer 1 常驻 + 按需激活 Layer 2。"""
    from .tools.core_tools import register_core_tools

    core_names = register_core_tools(mcp, container, mode="dynamic")
    logger.info(
        f"已注册 {len(core_names)} 个 Layer 1 核心工具: {', '.join(core_names[:5])}..."
    )
    logger.info(
        f"Layer 2 功能域可通过 activate_domain 按需激活。"
        f"使用 list_tool_domains 查看可用域。"
    )
    logger.info("正在启动 Apifox MCP 服务器 v3.0.0 (dynamic 模式)...")
    mcp.run()


def _start_full_mode(container: ServiceContainer) -> None:
    """全量模式：注册全部工具（兼容不支持 list_changed 的客户端）。"""
    from .tools import register_all_tools

    total = register_all_tools(mcp, container)
    logger.info(f"已注册 {CORE_TOOL_COUNT} 个 Layer 1 核心工具 + {total} 个 Layer 2 工具")
    logger.info("正在启动 Apifox MCP 服务器 v3.0.0 (full 模式)...")
    mcp.run()


def _start_custom_mode(container: ServiceContainer, custom_tools: str) -> None:
    """自定义模式：按 APIFOX_MCP_CUSTOM_TOOLS 环境变量指定工具列表启动。"""
    from .tools.core_tools import register_core_tools
    from .tools.tool_registry import activate_tools

    core_names = register_core_tools(mcp, container, mode="custom")
    logger.info(f"已注册 {len(core_names)} 个 Layer 1 核心工具")

    tool_names = [t.strip() for t in custom_tools.split(",") if t.strip()]
    if tool_names:
        try:
            activated = activate_tools(mcp, container, tool_names=tool_names)
            logger.info(f"自定义工具: 激活了 {len(activated)} 个工具: {', '.join(activated[:10])}...")
        except ValueError as e:
            logger.warning(f"自定义工具加载失败: {e}")

    logger.info(
        f"正在启动 Apifox MCP 服务器 v3.0.0 (custom 模式, "
        f"{len(core_names)} 核心 + 自定义工具)..."
    )
    mcp.run()


def _start_cluster_mode(container: ServiceContainer, cluster_name: str) -> None:
    """集群模式：启动时注册预定义集群的所有工具（会话稳定）。

    工具列表在整个 session 生命周期内不变，零缓存失效。
    不支持 activate_domain / deactivate_domain 动态切换。
    """
    from .tools.tool_registry import register_cluster_tools

    total = register_cluster_tools(mcp, container, cluster_name)
    logger.info(
        f"集群模式 '{cluster_name}': "
        f"{CORE_TOOL_COUNT} 个核心工具 + {total} 个领域工具已就绪"
    )
    logger.info(
        f"正在启动 Apifox MCP 服务器 v3.0.0 "
        f"(cluster/{cluster_name} 模式, 会话稳定)..."
    )
    mcp.run()


if __name__ == "__main__":
    main()
