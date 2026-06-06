"""
环境管理工具注册 - environment 域 (5 tools)
==========================================

Layer 2 域，管理项目环境（开发/测试/生产）。
完整 CRUD: list / get / create / update / delete。

工具清单:
    list_environments      — 获取环境列表
    get_environment_detail — 获取环境详情
    create_environment     — 创建新环境
    update_environment     — 修改环境
    delete_environment     — 删除环境
"""

import re
from urllib.parse import urlparse

from ...domain import EnvironmentVisibility
from ...domain.models import ToolMeta
from ...utils import ok, fail, paginated_result


# ------------------------------------------------------------------
# URL 校验 — 确保 base_urls 中的值近似合法的 HTTP(S) URL
# ------------------------------------------------------------------
_URL_SCHEME_RE = re.compile(r"^https?$")
_URL_HOST_RE = re.compile(r"^[a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?(\.[a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?)*$")


def _validate_base_urls(base_urls: dict) -> str | None:
    """校验 base_urls 字典中的每个值是否为近似合法的 HTTP(S) URL。

    校验规则（宽松，只拒绝明显不合法的值）:
        - scheme 必须是 http 或 https
        - 必须包含 netloc（主机名）

    Args:
        base_urls: 环境 URL 配置字典，如 {"default": "https://api.example.com"}

    Returns:
        错误消息字符串，合法时返回 None
    """
    if not isinstance(base_urls, dict) or not base_urls:
        return "base_urls 不能为空，格式: {\"default\": \"https://api.example.com\"}"

    for key, url in base_urls.items():
        if not isinstance(url, str) or not url.strip():
            return f"base_urls.{key} 的值不能为空字符串"
        try:
            parsed = urlparse(url.strip())
        except Exception:
            return f"base_urls.{key} 的值无法解析为 URL: {url!r}"
        if parsed.scheme and not _URL_SCHEME_RE.match(parsed.scheme):
            return (
                f"base_urls.{key} 的 scheme 无效: {parsed.scheme!r}，"
                f"仅支持 http/https，当前值: {url!r}"
            )
        if not parsed.netloc:
            return (
                f"base_urls.{key} 缺少主机名（netloc），"
                f"请提供完整 URL，如 https://api.example.com，当前值: {url!r}"
            )
    return None


def register_environment_tools(mcp, container) -> list[ToolMeta]:
    """注册 environment 域的所有工具。返回 ToolMeta 列表。"""
    svc = container.environment_service
    tools = []

    @mcp.tool()
    def list_environments(
        limit: int = 50,
        detail: bool = False,
    ) -> dict:
        """获取项目所有环境列表。

        Args:
            limit: 返回条数上限（默认 50，0 = 不限制，最大 500）
            detail: 是否返回完整详情（默认 False=概要，True=含 baseUrls/variables 完整定义）

        Returns:
            成功: {"success": true, "data": [...], "total_count": N, "returned_count": N, "has_more": bool}
            失败: {"error": "错误描述"}

        See Also:
            get_environment_detail — 获取指定环境详情
            create_environment — 创建新环境
        """
        result = svc.list_environments()
        if result.success:
            return paginated_result(result.data, limit, detail=detail)
        return fail(result.error or "获取环境列表失败")
    tools.append(ToolMeta("list_environments", "environment", "read", "获取项目环境列表"))

    @mcp.tool()
    def get_environment_detail(
        environment_id: int,
    ) -> dict:
        """获取指定环境的详细信息。

        Args:
            environment_id: 环境 ID（必填）。可通过 list_environments 获取

        Returns:
            成功: {"success": true, "data": {"id": 1, "name": "Staging", "baseUrls": {...}, "variables": [...]}}
            失败: {"error": "错误描述"}

        See Also:
            list_environments — 获取环境列表
        """
        result = svc.get_environment(environment_id)
        if result.success:
            return ok(result.data)
        return fail(result.error or "获取环境详情失败")
    tools.append(ToolMeta("get_environment_detail", "environment", "read", "获取指定环境详细信息"))

    @mcp.tool()
    def create_environment(
        name: str,
        base_urls: dict,
        variables: dict | list,
        visibility: EnvironmentVisibility = "protected",
    ) -> dict:
        """创建新环境。

        Args:
            name: 环境名称（如 "Staging", "Production"）
            base_urls: 环境 URL 配置
                格式: {"default": "https://api.example.com"}
            variables: 环境变量
                格式: [{"name": "TOKEN", "value": "xxx"}]
            visibility: 可见性 — protected=团队成员可见（默认）, private=仅自己可见

        Returns:
            成功: {"success": true, "data": {"id": 1, "name": "Staging", ...}}
            失败: {"error": "错误描述"}

        See Also:
            list_environments — 查看已有环境
        """
        # 校验 base_urls
        url_err = _validate_base_urls(base_urls)
        if url_err is not None:
            return fail(url_err)

        result = svc.create_environment(
            name=name,
            base_urls=base_urls,
            variables=variables,
            visibility=visibility,
        )
        if result.success:
            return ok(result.data)
        return fail(result.error or "创建环境失败")
    tools.append(ToolMeta("create_environment", "environment", "write", "创建新环境"))

    @mcp.tool()
    def update_environment(
        environment_id: int,
        name: str | None = None,
        base_urls: dict | None = None,
        variables: dict | list | None = None,
        visibility: EnvironmentVisibility | None = None,
    ) -> dict:
        """修改已有环境（部分更新）。

        仅更新传入的非 None 字段，未传入的字段保持不变。

        Args:
            environment_id: 环境 ID（必填）。可通过 list_environments 获取
            name: 新环境名称，None 表示不修改；传 "" 可清空
            base_urls: 新 URL 配置，None 表示不修改；传 {} 可清空
                格式: {"default": "https://api.example.com"}
            variables: 新环境变量，None 表示不修改；传 [] 可清空
                格式: [{"name": "TOKEN", "value": "xxx"}]
            visibility: 新可见性，None 表示不修改

        Returns:
            成功: {"success": true, "data": {"id": 1, "name": "更新后的名称", ...}}
            失败: {"error": "错误描述"}

        Note:
            - 此接口为部分更新，只修改传入的字段，其余字段保持不变
            - 清空字段：字符串字段传 ""，数组字段传 []，对象字段传 {}
            - null/None 会被忽略（等同于不修改）

        See Also:
            get_environment_detail — 获取当前环境配置
        """
        # 校验 base_urls（如果提供）
        if base_urls is not None:
            url_err = _validate_base_urls(base_urls)
            if url_err is not None:
                return fail(url_err)

        result = svc.update_environment(
            environment_id=environment_id,
            name=name,
            base_urls=base_urls,
            variables=variables,
            visibility=visibility,
        )
        if result.success:
            if not result.data:
                detail = svc.get_environment(environment_id)
                if detail.success:
                    return ok(detail.data)
            return ok(result.data)
        return fail(result.error or "更新环境失败")
    tools.append(ToolMeta("update_environment", "environment", "write", "修改环境配置"))

    @mcp.tool()
    def delete_environment(
        environment_id: int,
    ) -> dict:
        """删除指定环境（不可恢复）。

        永久删除指定环境及其配置。

        Args:
            environment_id: 环境 ID（必填）。可通过 list_environments 获取

        Returns:
            成功: {"success": true, "data": null}
            失败: {"error": "错误原因"}（如环境不存在）

        Note:
            ⚠️ 此操作不可撤销。删除后引用该环境 server 的接口将无法获取对应 base URL。
            建议先用 get_environment_detail 确认环境配置。

        See Also:
            list_environments — 查找要删除的环境 ID
            get_environment_detail — 删除前确认环境内容
        """
        result = svc.delete_environment(environment_id)
        if result.success:
            return ok(None)
        return fail(result.error or "删除环境失败")
    tools.append(ToolMeta("delete_environment", "environment", "write", "删除指定环境"))

    return tools
