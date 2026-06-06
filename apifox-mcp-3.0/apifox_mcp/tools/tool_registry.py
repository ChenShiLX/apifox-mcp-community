"""
动态工具注册核心
===============

实现多维工具激活系统：支持按域 (domain)、按权限 (permission)、
按工具名 (tool_name) 三个轴任意组合过滤，AND 逻辑取交集。

参考: docs/architecture/03-dynamic-tool-system.md
PoC验证: test_list_changed/server.py
"""

import logging
from typing import Callable
from ..domain import ToolMeta
from ..domain.constants import (
    DOMAIN_NAMES,
    DOMAIN_LABELS,
    DOMAIN_TOOL_COUNTS,
    CORE_TOOL_NAMES,
    CLUSTER_DOMAIN_MAP,
)

logger = logging.getLogger("ApifoxMCP")

# ============================================================
# 全局状态
# ============================================================

# ============================================================
# 全局状态协作关系
# ============================================================
# 以下 5 个全局变量构成动态工具系统的核心状态，按职责分为三组：
#
#   【元数据持久层】— 工具的"出生证明"，一旦写入永不删除
#   TOOL_CATALOG     — 所有已知工具的完整清单（name→ToolMeta）
#                       工具首次注册后加入，后续反激活不删除。
#                       用于：检查工具是否曾经存在、获取工具元数据
#
#   【运行时可见层】— 工具的"开关状态"
#   ACTIVE_TOOLS     — 当前在 MCP 中活跃（对 AI 可见）的工具集合
#                       激活时 add，反激活时 remove。
#                       用于：工具可见性判断、batch_call 安全检查
#
#   【执行层】— 工具的实际可调用引用
#   TOOL_EXECUTORS   — 工具名→包装后函数（main.py _patched_mcp_tool 自动填充）
#                       每个 @mcp.tool() 注册的工具都自动加入。
#                       用于：batch_call 按名称查找并调用工具。
#                       ⚠️ 与 ACTIVE_TOOLS 独立——工具可能在此映射中但不在
#                       ACTIVE_TOOLS 中（已反激活），反之亦然（核心工具不经过
#                       工厂函数注册，直接加入 ACTIVE_TOOLS）。
#
#   【集群门禁层】— 会话级锁定
#   CLUSTER_MODE          — 当前集群名（design/testing/review/platform），
#                           None=非集群模式。设后永不更改。
#   CLUSTER_LOCKED_DOMAINS — 集群允许的域+权限映射。None=无限制。
#                           在 activate_tools 入口处进行门禁检查。
#
# 并发安全性：MCP 服务器运行在单线程事件循环中，所有激活/反激活操作
# 都在同一个线程内串行执行，因此这些全局变量无需加锁。

TOOL_CATALOG: dict[str, ToolMeta] = {}
"""所有已知工具的元数据清单（name → ToolMeta）。
工具首次通过工厂函数注册后加入此清单，不受后续移除影响。"""

ACTIVE_TOOLS: set[str] = set()
"""当前在 MCP 中处于激活状态的工具名集合。"""

CLUSTER_MODE: str | None = None
"""当前集群模式名称（design/testing/review/platform）。None 表示非集群模式。"""

CLUSTER_LOCKED_DOMAINS: dict[str, list[str]] | None = None
"""集群模式下允许的域及其权限映射。None 表示无限制。"""

TOOL_EXECUTORS: dict[str, Callable] = {}
"""工具名 → 可调用函数映射。batch_call 等元工具通过此映射查找并执行工具。
在 main.py 的 _patched_mcp_tool 中自动填充，每个通过 @mcp.tool() 注册的工具
都会自动加入此映射。"""


# ============================================================
# 向后兼容的派生状态
# ============================================================

def _get_active_domains_set() -> set[str]:
    """从 TOOL_CATALOG + ACTIVE_TOOLS 派生已激活的域集合。"""
    return {TOOL_CATALOG[n].domain for n in ACTIVE_TOOLS if n in TOOL_CATALOG}




# ============================================================
# 域 → 工具注册函数映射
# ============================================================
# 每个域对应一个 register_xxx_tools(mcp, container) -> list[ToolMeta] 工厂函数。
# 导入延迟到 activate_domain_tools() 内部，避免循环导入。

# 为什么用字符串而非直接导入？
# ============================================================
# DOMAIN_TOOL_FACTORIES 存储注册函数的完整限定名（字符串），而非直接
# import 模块。这是刻意为之的延迟加载设计：
#
#   1. 启动性能：dynamic 模式下 MCP 启动时尚未激活任何域，
#      直接 import 所有 14 个域模块会导致不必要的 I/O 和内存开销。
#   2. 循环导入防护：域工具模块 import container（间接依赖 tool_registry），
#      tool_registry 直接 import 域工具模块会形成循环依赖。
#   3. 集群模式减载：cluster 模式下只加载集群预设的域，其余模块从不 import。
#
# 实际 import 发生在 activate_tools() 调用 _import_factory() 时。

DOMAIN_TOOL_FACTORIES: dict[str, str] = {
    "http_api": "apifox_mcp.tools.domain_tools.http_api_tools.register_http_api_tools",
    "schema": "apifox_mcp.tools.domain_tools.schema_tools.register_schema_tools",
    "response": "apifox_mcp.tools.domain_tools.response_tools.register_response_tools",
    "environment": "apifox_mcp.tools.domain_tools.environment_tools.register_environment_tools",
    "global_param": "apifox_mcp.tools.domain_tools.global_param_tools.register_global_param_tools",
    "test_case": "apifox_mcp.tools.domain_tools.test_case_tools.register_test_case_tools",
    "test_scenario": "apifox_mcp.tools.domain_tools.test_scenario_tools.register_test_scenario_tools",
    "test_report": "apifox_mcp.tools.domain_tools.test_report_tools.register_test_report_tools",
    "doc": "apifox_mcp.tools.domain_tools.doc_tools.register_doc_tools",
    "custom_endpoint": "apifox_mcp.tools.domain_tools.custom_endpoint_tools.register_custom_endpoint_tools",
    "websocket": "apifox_mcp.tools.domain_tools.websocket_tools.register_websocket_tools",
    "import_export": "apifox_mcp.tools.domain_tools.import_export_tools.register_import_export_tools",
    "scaffold": "apifox_mcp.tools.composite_tools.scaffold_tools.register_scaffold_tools",
    "analysis": "apifox_mcp.tools.composite_tools.analysis_tools.register_analysis_tools",
}
"""功能域 → 注册函数的完整限定名映射。

使用字符串延迟导入，避免 tools 层启动时加载所有域模块。
"""


# ============================================================
# 工具导入
# ============================================================

def _import_factory(factory_path: str) -> Callable:
    """从字符串路径动态导入注册函数。

    Args:
        factory_path: 如 "apifox_mcp.tools.domain_tools.http_api_tools.register_http_api_tools"

    Returns:
        注册函数 callable

    Raises:
        ImportError: 模块或函数不存在
    """
    module_path, func_name = factory_path.rsplit(".", 1)
    import importlib
    module = importlib.import_module(module_path)
    return getattr(module, func_name)


# ============================================================
# 权限判定工具
# ============================================================

def _tool_matches_filter(
    meta: ToolMeta,
    *,
    domains: set[str] | None = None,
    permissions: set[str] | None = None,
    tool_names: set[str] | None = None,
) -> bool:
    """检查 ToolMeta 是否匹配多维过滤器（AND 逻辑）。

    至少一个过滤条件非空；所有非空条件必须同时满足。
    """
    if domains and meta.domain not in domains:
        return False
    if permissions and meta.permission not in permissions:
        return False
    if tool_names and meta.name not in tool_names:
        return False
    return True


# ============================================================
# 核心：多维工具激活
# ============================================================

def activate_tools(
    mcp, container,
    *,
    domains: list[str] | None = None,
    permissions: list[str] | None = None,
    tool_names: list[str] | None = None,
) -> list[str]:
    """多维工具激活 —— 三轴 AND 过滤。

    按 domain / permission / tool_name 任意组合筛选工具并注册到 MCP。
    至少需要一个过滤条件；多个条件取交集。

    实现策略：两阶段"全量加载 + 后置移除"
    ============================================

    为什么采用"先全部加载再移除不匹配的"而非"选择性加载"？

    问题背景：
        域注册函数（如 register_http_api_tools）是原子操作——调用一次
        会通过 @mcp.tool() 装饰器注册该域的全部工具。无法只注册其中几个。

    策略选择：
        A. 改造每个域的注册函数，使其接受过滤参数 → 需要改动 14 个模块，
           且每个模块都要实现相同的过滤逻辑，代码重复严重。
        B. 先调用工厂函数注册全部工具，再调用 mcp.remove_tool() 移除
           不匹配的 → 只需在 tool_registry 中集中处理一次。

    选择 B：集中式后置清理，改动最小、逻辑集中、易于维护。

    三阶段流程：
        Phase 1: 确定需要加载的域
            - 如果指定了 domains → 直接使用（需过集群门禁）
            - 如果指定了 tool_names 但未指定 domains → 推断：加载所有可用域
              （因为不确定工具属于哪个域，需要全部加载后由 Phase 3 筛选）
            - 如果只指定了 permissions → 加载所有域

        Phase 2: 调用工厂函数注册工具
            - 每个域只调用一次（幂等：已在 TOOL_CATALOG 中的域跳过重新加载，
              除非存在升级场景：域已加载但部分工具因权限过滤未激活，
              现在需要重新激活它们）
            - 工厂函数内部通过 @mcp.tool() 将工具函数注册到 MCP 实例

        Phase 3: 后置清理
            - 在 TOOL_CATALOG 中找出所有匹配过滤条件的工具 → candidates
            - 对已注册但不匹配的工具调用 mcp.remove_tool() 移除
            - 仅清理本次加载的域（domains_to_load），不触碰其他域已激活的工具
            - 更新 ACTIVE_TOOLS 全局状态

    Args:
        mcp: FastMCP 实例
        container: ServiceContainer 实例
        domains:     按域过滤，如 ["http_api", "schema"]
        permissions: 按权限过滤，如 ["read"] 或 ["read", "write"]
        tool_names:  按工具名精确过滤，如 ["list_http_apis"]

    Returns:
        本次新激活的工具名列表

    Raises:
        ValueError: 无过滤条件，或未知域
    """
    if not any([domains, permissions, tool_names]):
        raise ValueError("至少需要一个过滤条件（domains / permissions / tool_names）")

    domain_set = set(domains) if domains else None
    perm_set = set(permissions) if permissions else None
    name_set = set(tool_names) if tool_names else None

    # 1. 确定需要加载的域
    domains_to_load: set[str] = set()
    if domain_set:
        for d in domain_set:
            if d not in DOMAIN_TOOL_FACTORIES:
                raise ValueError(
                    f"未知功能域: {d}。可用域: {', '.join(DOMAIN_TOOL_FACTORIES.keys())}"
                )
            # 集群门禁
            if CLUSTER_MODE is not None and CLUSTER_LOCKED_DOMAINS is not None:
                if d not in CLUSTER_LOCKED_DOMAINS:
                    raise ValueError(
                        f"集群模式 '{CLUSTER_MODE}' 下 '{d}' 域不可用。"
                        f"当前集群支持: {', '.join(sorted(CLUSTER_LOCKED_DOMAINS))}。"
                        f"如需使用 '{d}' 域，请切换到其他集群或全量模式"
                    )
            domains_to_load.add(d)
    else:
        # 没有指定域 → 从 tool_names 推断或加载全部
        if name_set:
            domains_to_load = {
                d for d in DOMAIN_TOOL_FACTORIES
                if CLUSTER_MODE is None or CLUSTER_LOCKED_DOMAINS is None
                or d in CLUSTER_LOCKED_DOMAINS
            }
        else:
            domains_to_load = set(DOMAIN_TOOL_FACTORIES.keys())

    # 2. 加载域（工厂函数负责 @mcp.tool() 注册）
    newly_activated: list[str] = []
    for domain in domains_to_load:
        # ----------------------------------------------------------------
        # 幂等性判断：是否需要调用工厂函数？
        # ----------------------------------------------------------------
        # 有两种情况需要加载：
        #
        #   Case A: 域从未加载过
        #     TOOL_CATALOG 中没有任何此域的工具 → 首次加载，
        #     必须调用工厂函数注册全部工具。
        #
        #   Case B: 域升级（如 readonly → full）
        #     域的部分工具已在 TOOL_CATALOG 中但不在 ACTIVE_TOOLS 中
        #     （因为它们在上次激活时被权限过滤器排除了）。
        #     现在过滤器可能更宽（如 permissions=["read","write"]），
        #     需要重新调用工厂函数注册那些之前被移除的写工具。
        #     此时工厂函数会通过 @mcp.tool() 重新注册被移除的工具。
        #
        #   Case C: 域已全部激活
        #     域的全部工具都在 ACTIVE_TOOLS 中 → 跳过，无需重新加载。
        # ----------------------------------------------------------------
        domain_tools_in_catalog = {
            n for n, m in TOOL_CATALOG.items() if m.domain == domain
        }
        domain_needs_load = not domain_tools_in_catalog
        if not domain_needs_load:
            # 检查是否有未激活的工具匹配当前过滤条件（升级场景）
            inactive_tools = domain_tools_in_catalog - ACTIVE_TOOLS
            if inactive_tools:
                for name in inactive_tools:
                    meta = TOOL_CATALOG[name]
                    if _tool_matches_filter(
                        meta, domains=domain_set, permissions=perm_set, tool_names=name_set
                    ):
                        domain_needs_load = True
                        break

        if domain_needs_load:
            factory_path = DOMAIN_TOOL_FACTORIES[domain]
            factory = _import_factory(factory_path)
            all_metas: list[ToolMeta] = factory(mcp, container)

            # 更新清单（合并，不覆盖已有条目）
            for meta in all_metas:
                if meta.name not in TOOL_CATALOG:
                    TOOL_CATALOG[meta.name] = meta

    # 3. 后置过滤：在清单中选出候选，移除不匹配的
    # ----------------------------------------------------------------
    # 策略：先收集所有匹配过滤条件的工具 → candidates，
    #       然后在本次加载的域范围内，移除不匹配的工具。
    #
    # 为什么只移除 domains_to_load 域内的工具？
    #   避免跨域误删：如果某个域之前已激活了一批工具（如 readonly 激活
    #   的 http_api 读工具），后来通过 activate_domain("schema") 只激活
    #   schema 域，我们不应该触碰 http_api 的已激活工具。
    #   只清理当前正在加载的域，保证隔离性。
    # ----------------------------------------------------------------
    candidates: set[str] = set()
    for name, meta in TOOL_CATALOG.items():
        if name in ACTIVE_TOOLS:
            continue  # 已激活，跳过
        if _tool_matches_filter(meta, domains=domain_set, permissions=perm_set, tool_names=name_set):
            candidates.add(name)

    # 移除在清单中但不匹配过滤条件的工具
    # 仅移除当前加载域中的工具，避免跨域误删已在之前调用中移除的工具
    for name, meta in TOOL_CATALOG.items():
        if name in ACTIVE_TOOLS:
            continue
        if meta.domain not in domains_to_load:
            continue  # 不触碰其他域的工具
        if name not in candidates:
            try:
                mcp.remove_tool(name)
            except Exception:
                pass  # 工具可能尚未注册（已在之前调用中移除，或新域中不匹配的工具）

    # 4. 更新激活状态
    ACTIVE_TOOLS.update(candidates)
    newly_activated.extend(sorted(candidates))

    return newly_activated


# ============================================================
# 向后兼容：按域激活（原有 API）
# ============================================================

def activate_domain_tools(mcp, domain: str, container, readonly: bool = False) -> list[str]:
    """激活指定功能域，注册其所有工具（向后兼容的便捷方法）。

    这是 activate_tools() 的简化包装，专为 MCP 工具 activate_domain 设计。
    API 语义：activate_domain("http_api") → 激活该域的全部工具。

    与 activate_tools() 的关系：
        本函数先执行幂等性检查（该域的全部工具是否已在 ACTIVE_TOOLS 中），
        然后委托给 activate_tools()。这一层主要是为了适配旧的 API 约定
        （单个 domain 字符串 → 新的多维 filters 格式）。

    注意：集群模式下不使用 readonly 参数——权限由集群预设决定，
    确保集群门禁不可被客户端绕过。

    Args:
        mcp: FastMCP 实例
        domain: 功能域名称（如 "environment", "http_api"）
        container: ServiceContainer 实例
        readonly: True = 仅注册读工具，False = 注册全部工具（默认）
                  （集群模式下此参数被忽略）

    Returns:
        新注册的工具名列表（已激活域返回空列表）

    Raises:
        ValueError: 未知功能域，或集群门禁拒绝
    """
    # 集群门禁
    if CLUSTER_MODE is not None and CLUSTER_LOCKED_DOMAINS is not None:
        if domain not in CLUSTER_LOCKED_DOMAINS:
            raise ValueError(
                f"集群模式 '{CLUSTER_MODE}' 下 '{domain}' 域不可用。"
                f"当前集群支持: {', '.join(sorted(CLUSTER_LOCKED_DOMAINS))}。"
                f"如需使用 '{domain}' 域，请切换到其他集群或全量模式"
            )
        # 集群模式下使用集群预设的权限
        allowed_perms = CLUSTER_LOCKED_DOMAINS[domain]
        permissions = list(allowed_perms)
    elif readonly:
        permissions = ["read"]
    else:
        permissions = ["read", "write"]

    # 检查是否全部已激活
    domain_tools_active = {
        n for n in ACTIVE_TOOLS
        if n in TOOL_CATALOG and TOOL_CATALOG[n].domain == domain
    }
    domain_tools_all = {
        n for n, m in TOOL_CATALOG.items()
        if m.domain == domain
    }
    if domain_tools_active and domain_tools_active == domain_tools_all:
        return []

    return activate_tools(mcp, container, domains=[domain], permissions=permissions)


def deactivate_domain_tools(mcp, domain: str) -> list[str]:
    """移除指定功能域的所有工具。

    如果域未激活，返回空列表（幂等操作）。
    移除完成后由调用方负责发送 tools/list_changed 通知。

    集群模式下始终返回空列表——会话工具列表保持静态。

    Args:
        mcp: FastMCP 实例
        domain: 功能域名称

    Returns:
        被移除的工具名列表（未激活域返回空列表）
    """
    # 集群模式下禁止反激活：
    # 集群的工具列表在启动时确定，整个 session 生命周期不变。
    # 允许反激活会破坏"零缓存失效"的设计目标——客户端在集群模式下
    # 不需要订阅 tools/list_changed，因为工具列表从不改变。
    if CLUSTER_MODE is not None:
        logger.info(
            f"集群模式 '{CLUSTER_MODE}': 不允许反激活域 '{domain}'（会话工具列表保持静态）"
        )
        return []

    # 找出该域的所有激活工具
    to_remove = {
        n for n in ACTIVE_TOOLS
        if n in TOOL_CATALOG and TOOL_CATALOG[n].domain == domain
    }

    if not to_remove:
        return []

    removed_names: list[str] = []
    for name in sorted(to_remove):
        try:
            mcp.remove_tool(name)
            removed_names.append(name)
        except (KeyError, AttributeError) as e:
            logger.warning(f"移除工具 '{name}' 失败: {e}")

    ACTIVE_TOOLS.difference_update(to_remove)
    return removed_names


# ============================================================
# 查询操作
# ============================================================

def get_active_domains() -> list[str]:
    """获取当前已激活的功能域列表。

    Returns:
        已激活的域名称列表（按字母排序）
    """
    return sorted(_get_active_domains_set())


def get_domain_info() -> list[dict]:
    """获取所有可用功能域的信息。

    Returns:
        域信息列表，每项包含 name, label, tool_count, active 字段
    """
    active_domains = _get_active_domains_set()
    return [
        {
            "name": domain,
            "label": DOMAIN_LABELS.get(domain, domain),
            "tool_count": DOMAIN_TOOL_COUNTS.get(domain, 0),
            "active": domain in active_domains,
        }
        for domain in DOMAIN_NAMES
    ]


def get_tool_catalog_summary() -> dict[str, dict]:
    """获取工具清单摘要（按域分组，含权限信息）。

    Returns:
        {domain: {"tools": [...], "read_count": N, "write_count": N}}
    """
    result: dict[str, dict] = {}
    for meta in TOOL_CATALOG.values():
        entry = result.setdefault(meta.domain, {"tools": [], "read_count": 0, "write_count": 0})
        entry["tools"].append({
            "name": meta.name,
            "permission": meta.permission,
            "description": meta.description,
            "active": meta.name in ACTIVE_TOOLS,
        })
        if meta.permission == "read":
            entry["read_count"] += 1
        else:
            entry["write_count"] += 1
    return result


# ============================================================
# 批量注册（full 模式）
# ============================================================

def register_all_tools(mcp, container) -> int:
    """全量注册所有 Layer 2 域的工具（full 模式）。

    跳过已在 Layer 1 注册的 import_export 域，
    避免 import_openapi / export_openapi 重复注册。

    Args:
        mcp: FastMCP 实例
        container: ServiceContainer 实例

    Returns:
        注册的工具总数（不含 Layer 1 已注册的）
    """
    from .core_tools import register_core_tools

    # 先注册 Layer 1
    register_core_tools(mcp, container, mode="full")

    # 再注册所有 Layer 2 域（全权限）
    # 跳过 import_export：它的两个工具 (import_openapi, export_openapi)
    # 已在 core_tools 中作为 Layer 1 常驻工具注册。
    # 如果这里再次注册，会导致 FastMCP 抛出重复工具名异常。
    total = 0
    for domain in DOMAIN_TOOL_FACTORIES:
        if domain == "import_export":
            continue
        try:
            names = activate_tools(mcp, container, domains=[domain], permissions=["read", "write"])
            total += len(names)
        except (ImportError, ValueError) as e:
            logger.warning(f"全量注册跳过域 '{domain}': {e}")

    return total


# ============================================================
# 集群模式注册
# ============================================================

def register_cluster_tools(mcp, container, cluster_name: str) -> int:
    """集群模式：启动时按预定义集群注册工具（会话稳定）。

    根据 CLUSTER_DOMAIN_MAP 中定义的域和权限加载工具。
    注册完成后设置全局集群门禁，activate_domain / deactivate_domain
    将受集群门禁限制。

    Args:
        mcp: FastMCP 实例
        container: ServiceContainer 实例
        cluster_name: 集群名称（design / testing / review / platform）

    Returns:
        注册的 Layer 2 工具总数

    Raises:
        ValueError: 未知集群名称
    """
    global CLUSTER_MODE, CLUSTER_LOCKED_DOMAINS

    from .core_tools import register_core_tools

    if cluster_name not in CLUSTER_DOMAIN_MAP:
        raise ValueError(
            f"未知集群: {cluster_name}。"
            f"可用集群: {', '.join(CLUSTER_DOMAIN_MAP.keys())}"
        )

    cluster_config = CLUSTER_DOMAIN_MAP[cluster_name]

    # ================================================================
    # ⚠️ 顺序依赖：必须先设置全局 CLUSTER_MODE / CLUSTER_LOCKED_DOMAINS，
    # 再调用 register_core_tools 和 activate_tools。
    #
    # 原因：
    #   1. core_tools 需要 CLUSTER_MODE 来决定是否注册 import_openapi
    #      （review 集群跳过，确保零写入）。
    #   2. activate_tools 在入口处检查 CLUSTER_LOCKED_DOMAINS 进行门禁，
    #      如果先调用 activate_tools 再设置门禁，集群限制将失效。
    #
    # 这两个全局变量在设置后永不更改——整个 session 生命周期内
    # 集群配置是固定的。
    # ================================================================

    # 先锁定集群状态，确保 activate_tools 的门禁生效
    CLUSTER_MODE = cluster_name
    CLUSTER_LOCKED_DOMAINS = dict(cluster_config)
    logger.info(
        f"集群模式 '{cluster_name}': 锁定域 "
        f"{ {d: p for d, p in sorted(cluster_config.items())} }"
    )

    # Layer 1: 核心工具（review 集群跳过 import_openapi 确保零写入）
    core_names = register_core_tools(mcp, container, mode="cluster", cluster_name=cluster_name)
    logger.info(f"已注册 {len(core_names)} 个核心工具")

    # Layer 2: 集群域工具（按集群预设权限）
    total = 0
    for domain, perms in cluster_config.items():
        try:
            names = activate_tools(mcp, container, domains=[domain], permissions=perms)
            total += len(names)
            perm_label = "/".join(perms)
            logger.info(f"  {domain} ({perm_label}): {len(names)} 个工具")
        except (ImportError, ValueError) as e:
            logger.warning(f"注册域 '{domain}' 失败: {e}")

    logger.info(
        f"集群模式 '{cluster_name}' 启动完成: "
        f"{len(core_names)} 核心 + {total} 领域 = {len(core_names) + total} 总工具"
    )
    return total
