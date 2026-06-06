"""
HTTP 接口管理工具注册 - http_api 域 (10 tools)
==============================================

Layer 2 核心域，管理 HTTP 接口及目录。最常用且参数最复杂的域。
包含两个子组:
    1. 接口目录 (5 tools): list/get/create/update/delete api-detail-folders
    2. HTTP 接口 (5 tools): list/get/create/update/delete api-details

工具清单:
    list_api_folders        — 获取接口目录列表
    get_api_folder_detail   — 获取目录详情
    create_api_folder       — 创建接口目录
    update_api_folder       — 修改接口目录
    delete_api_folder       — 删除接口目录
    list_http_apis          — 获取 HTTP 接口列表
    get_http_api_detail     — 获取接口详情
    create_http_api         — 创建 HTTP 接口
    update_http_api         — 修改 HTTP 接口
    delete_http_api         — 删除 HTTP 接口
"""

from typing import Any
import json

from ...domain import ApiStatusV2, HttpMethod
from ...domain.models import ToolMeta
from ...utils import ok, fail, safe_json_decode, paginated_result, extract_items

# 有效的 HTTP 方法集合
_VALID_METHODS = {"get", "post", "put", "delete", "patch", "head", "options"}

# 对齐 web 端：新建接口时自动注入的默认 200 响应
_DEFAULT_INLINE_RESPONSE: dict[str, Any] = {
    "name": "成功",
    "code": 200,
    "contentType": "json",
    "jsonSchema": {"type": "object", "properties": {}},
    "itemSchema": {},
}


def _process_response_examples(
    examples: list | None,
    resp_list: list[dict[str, Any]] | None = None,
) -> list | None:
    """将 AI 友好的 response_examples 转为 Apifox API 格式（data dict → JSON 字符串）。

    Args:
        examples: 原始示例列表，每项含 name/data/responseId
        resp_list: 接口的 responses 列表，用于解析 responseId（HTTP 状态码 → 真实 ID）;
                   不传则保留原始 responseId 不做解析
    """
    if not examples:
        return None
    result: list[dict[str, Any]] = []
    for ex in examples:
        if not isinstance(ex, dict):
            continue
        item: dict[str, Any] = {"name": ex.get("name", "")}
        data = ex.get("data")
        if isinstance(data, (dict, list)):
            item["data"] = json.dumps(data, ensure_ascii=False)
        elif data is not None:
            item["data"] = str(data)
        # 如果 resp_list 可用，将 HTTP 状态码（如 "200"）解析为真实响应 ID
        if resp_list is not None:
            item["responseId"] = _resolve_response_id(
                ex.get("responseId"), resp_list,
            )
        elif ex.get("responseId"):
            item["responseId"] = ex["responseId"]
        result.append(item)
    return result if result else None


def _fetch_default_enabled_components(container) -> list[dict[str, Any]]:
    """查询项目中所有 defaultEnable=true 的响应组件引用列表。"""
    result = container.response_service.list_responses()
    components: list[dict[str, Any]] = []
    if result.success:
        for item in extract_items(result.data):
            if item.get("defaultEnable") is True:
                resp_id = item["id"]
                components.append({
                    "id": resp_id,
                    "referencedResponseId": resp_id,
                })
    return components


def _resolve_response_id(
    wanted: str | None, resp_list: list[dict[str, Any]]
) -> str:
    """将 AI 的 responseId 解析为真实响应 ID。

    AI 可传：空（自动取第一个）、HTTP 状态码如 "200"（按 code 匹配）、真实 ID。
    """
    if not resp_list:
        return ""
    if not wanted:
        return str(resp_list[0].get("id", ""))
    for r in resp_list:
        if str(r.get("code", "")) == wanted:
            return str(r.get("id", ""))
    return wanted


def _process_request_examples(
    examples: list | None,
    default_media_type: str = "application/json",
) -> list | None:
    """将 AI 友好的 request_examples 转为 Apifox API 格式（value dict → JSON 字符串）。

    请求示例与响应示例的关键区别:
    - 使用 "value" 字段而非 "data"
    - 需要 "mediaType" 字段绑定到具体请求体类型

    Args:
        examples: [{"name": "示例1", "value": {"key": "val"}, "mediaType": "application/json"}]
        default_media_type: 未指定 mediaType 时的默认值

    Returns:
        None — 未传 request_examples（不要修改 requestBody）
        []  — 显式传入空数组（清空已有示例）
        [...] — 处理后的示例列表
    """
    if examples is None:
        return None
    result: list[dict[str, Any]] = []
    for ex in examples:
        if not isinstance(ex, dict):
            continue
        value = ex.get("value")
        if value is None:
            continue  # 跳过缺少 value 的无效项
        item: dict[str, Any] = {"name": ex.get("name", "")}
        if isinstance(value, (dict, list)):
            item["value"] = json.dumps(value, ensure_ascii=False)
        else:
            item["value"] = str(value)
        item["mediaType"] = ex.get("mediaType", default_media_type)
        result.append(item)
    return result


def _build_request_body(
    user_request_body: dict | None,
    processed_examples: list | None,
) -> dict[str, Any]:
    """构建完整的 requestBody，合并请求示例。

    对齐 web 端行为：始终发送完整 requestBody 结构（包括 type="none" 时）。
    如果传入了示例但未指定 type，自动推断为 "application/json"。

    Args:
        user_request_body: 用户传入的 request_body，None 表示未提供
        processed_examples: 处理后的请求示例列表

    Returns:
        完整的 requestBody dict
    """
    base: dict[str, Any] = {
        "type": "none",
        "parameters": [],
        "required": True,
        "mediaType": "",
        "examples": [],
        "oasExtensions": "",
    }

    if user_request_body:
        base.update(user_request_body)

    if processed_examples is not None:
        base["examples"] = processed_examples
        # 有示例但 type 为空/none/json 时，统一规范化为 application/json
        current_type = base.get("type", "none")
        if current_type in ("none", "", None, "json"):
            base["type"] = "application/json"

    return base


def _convert_parameters(
    params: list | dict | None,
) -> dict | None:
    """将 AI 友好的扁平参数数组转换为 Apifox API 的分组对象格式。

    Apifox API 期望参数按位置分组:
        {
            "path": [{"name": "id", "type": "string", "required": true, "id": "id#0", "enable": true, "example": ""}],
            "query": [...],
            "header": [...],
            "cookie": [...]
        }

    MCP 接收 AI 友好的扁平数组:
        [{"name": "id", "type": "string", "in": "path", "required": true, "description": "..."}]

    此函数执行格式转换。

    Args:
        params: 扁平数组、已是分组对象、或 None

    Returns:
        None — 未传参数
        分组对象 — {"path": [...], "query": [...], "header": [...], "cookie": [...]}
    """
    if params is None:
        return None

    # 已是分组对象格式 — 直接返回（向后兼容）
    if isinstance(params, dict):
        return params

    # 扁平数组 — 按 in 字段分组
    if isinstance(params, list):
        grouped: dict[str, list] = {
            "path": [],
            "query": [],
            "header": [],
            "cookie": [],
        }
        for idx, p in enumerate(params):
            if not isinstance(p, dict):
                continue
            pos = p.get("in", "query")
            if pos not in grouped:
                grouped[pos] = []
            # 构建 Apifox API 格式，补充缺失的默认字段
            p_name = p.get("name", "")
            item: dict[str, Any] = {
                "name": p_name,
                "type": p.get("type", "string"),
                "required": p.get("required", False),
                "description": p.get("description", ""),
                "enable": p.get("enable", True),
                "example": p.get("example", ""),
            }
            # id: path 参数格式为 "name#index"，其他用 name
            if p.get("id"):
                item["id"] = p["id"]
            elif pos == "path":
                item["id"] = f"{p_name}#{idx}"
            else:
                item["id"] = p_name
            grouped[pos].append(item)
        return grouped

    return None


def _fetch_default_responses(container) -> list[dict[str, Any]]:
    """默认 200 响应 + 所有 defaultEnable=true 的响应组件。"""
    return [_DEFAULT_INLINE_RESPONSE] + _fetch_default_enabled_components(container)

def register_http_api_tools(mcp, container) -> list[ToolMeta]:
    """注册 http_api 域的所有工具。返回 ToolMeta 列表。"""
    svc = container.http_api_service
    tools = []

    # ==================================================================
    # 接口目录
    # ==================================================================

    @mcp.tool()
    def list_api_folders(
        limit: int = 50,
        detail: bool = False,
    ) -> dict:
        """获取项目接口目录列表。

        Args:
            limit: 返回顶层目录数上限（默认 50，0 = 不限制，最大 500）
            detail: 是否返回完整详情（默认 False=概要，True=含所有嵌套字段）

        Returns:
            成功: {"success": true, "data": [...], "total_count": N, "returned_count": N, "has_more": bool}
            失败: {"error": "错误描述"}

        See Also:
            get_api_folder_detail — 获取目录详情
            list_http_apis — 获取目录下的接口
        """
        result = svc.list_api_folders()
        if result.success:
            return paginated_result(result.data, limit, detail=detail)
        return fail(result.error or "获取接口目录列表失败")
    tools.append(ToolMeta("list_api_folders", "http_api", "read", "获取项目接口目录列表"))

    @mcp.tool()
    def get_api_folder_detail(
        api_folder_id: int,
    ) -> dict:
        """获取指定接口目录的详细信息。

        Args:
            api_folder_id: 接口目录 ID（必填）。可通过 list_api_folders 获取

        Returns:
            成功: {"success": true, "data": {"id": 1, "name": "用户模块", ...}}
            失败: {"error": "错误描述"}
        """
        result = svc.get_api_folder(api_folder_id)
        if result.success:
            return ok(result.data)
        return fail(result.error or "获取接口目录详情失败")
    tools.append(ToolMeta("get_api_folder_detail", "http_api", "read", "获取指定接口目录详情"))

    @mcp.tool()
    def create_api_folder(
        name: str,
        parent_id: int,
        description: str | None = None,
    ) -> dict:
        """创建接口目录。

        Args:
            name: 目录名称（必填），如 "用户模块"
            parent_id: 父目录 ID（必填）。0 表示根目录
            description: 目录描述，支持 Markdown

        Returns:
            成功: {"success": true, "data": {"id": 1, "name": "新建目录", ...}}
            失败: {"error": "错误描述"}

        See Also:
            list_api_folders — 查看已有目录结构
        """
        if not name or not name.strip():
            return fail("name 不能为空")
        result = svc.create_api_folder(
            name=name,
            parent_id=parent_id,
            description=description,
        )
        if result.success:
            return ok(result.data)
        return fail(result.error or "创建接口目录失败")
    tools.append(ToolMeta("create_api_folder", "http_api", "write", "创建接口目录"))

    @mcp.tool()
    def update_api_folder(
        api_folder_id: int,
        name: str | None = None,
        parent_id: int | None = None,
        description: str | None = None,
    ) -> dict:
        """修改接口目录（部分更新）。

        仅更新传入的非 None 字段。

        Args:
            api_folder_id: 接口目录 ID（必填）。可通过 list_api_folders 获取
            name: 新目录名称，None 表示不修改；传 "" 可清空
            parent_id: 新父目录 ID，None 表示不修改
            description: 新描述，None 表示不修改；传 "" 可清空

        Returns:
            成功: {"success": true, "data": {"id": 1, "name": "修改后", ...}}
            失败: {"error": "错误描述"}

        Note:
            - 此接口为部分更新，只修改传入的字段
            - 清空字符串字段：传 ""（null/None 会被忽略）
        """
        result = svc.update_api_folder(
            api_folder_id=api_folder_id,
            name=name,
            parent_id=parent_id,
            description=description,
        )
        if result.success:
            if not result.data:
                detail = svc.get_api_folder(api_folder_id)
                if detail.success:
                    return ok(detail.data)
            return ok(result.data)
        return fail(result.error or "更新接口目录失败")
    tools.append(ToolMeta("update_api_folder", "http_api", "write", "修改接口目录"))

    @mcp.tool()
    def delete_api_folder(
        api_folder_id: int,
    ) -> dict:
        """删除指定接口目录（不可恢复）。

        永久删除接口目录。目录下的接口不会自动删除。

        Args:
            api_folder_id: 接口目录 ID（必填）。可通过 list_api_folders 获取

        Returns:
            成功: {"success": true, "data": null}
            失败: {"error": "错误描述"}

        Note:
            ⚠️ 此操作不可撤销。子目录会级联删除；目录下的接口不会被删除，变为根目录级。
            该工具可能影响目录下的多个接口，调用之前必须向用户询问并征得同意。
            建议先用 list_http_apis(folder_id=...) 确认目录下的接口和子目录。

        See Also:
            list_api_folders — 查找要删除的目录 ID
            list_http_apis — 确认目录下的接口
        """
        result = svc.delete_api_folder(api_folder_id)
        if result.success:
            return ok(None)
        return fail(result.error or "删除接口目录失败")
    tools.append(ToolMeta("delete_api_folder", "http_api", "write", "删除接口目录"))

    # ==================================================================
    # HTTP 接口
    # ==================================================================

    @mcp.tool()
    def list_http_apis(
        folder_id: int | None = None,
        status: ApiStatusV2 | None = None,
        limit: int = 50,
        detail: bool = False,
    ) -> dict:
        """获取项目 HTTP 接口列表。

        支持按目录和状态筛选，不传参数则返回全部接口。

        Args:
            folder_id: 接口目录 ID，不传则返回所有目录的接口。可通过 list_api_folders 获取
            status: 按接口状态筛选，不传则不筛选
                可选值: designing/pending/developing/integrating/testing/tested/released/deprecated/exception/obsolete
            limit: 返回条数上限（默认 50，0 = 不限制，最大 500）
            detail: 是否返回完整详情（默认 False=概要，True=含 requestBody/responses/examples 等完整定义）

        Returns:
            成功: {"success": true, "data": [...], "total_count": N, "returned_count": N, "has_more": bool}
            失败: {"error": "错误描述"}

        See Also:
            get_http_api_detail — 获取指定接口完整定义
            create_http_api — 创建新接口
        """
        result = svc.list_http_apis()
        if result.success:
            apis = extract_items(result.data)
            # 客户端筛选（Apifox API 不支持服务端 folder_id/status 筛选）
            if folder_id is not None:
                apis = [a for a in apis if a.get("folderId") == folder_id]
            if status is not None:
                apis = [a for a in apis if a.get("status") == status]
            return paginated_result(apis, limit, detail=detail)
        return fail(result.error or "获取 HTTP 接口列表失败")
    tools.append(ToolMeta("list_http_apis", "http_api", "read", "获取 HTTP 接口列表"))

    @mcp.tool()
    def get_http_api_detail(
        http_api_id: int,
    ) -> dict:
        """获取指定 HTTP 接口的完整定义。

        返回接口的所有信息：参数、请求体、响应、认证、高级设置等。

        Args:
            http_api_id: HTTP 接口 ID（必填）。可通过 list_http_apis 获取

        Returns:
            成功: {"success": true, "data": {"id": 1, "name": "获取用户", "method": "GET", "path": "/users/{id}", "parameters": [...], ...}}
            失败: {"error": "错误描述"}

        See Also:
            list_http_apis — 查找接口 ID
        """
        result = svc.get_http_api(container.project_id, http_api_id)
        if result.success:
            return ok(result.data)
        return fail(result.error or "获取 HTTP 接口详情失败")
    tools.append(ToolMeta("get_http_api_detail", "http_api", "read", "获取 HTTP 接口完整定义"))

    @mcp.tool()
    def create_http_api(
        method: str,
        path: str,
        name: str | None = None,
        folder_id: int | None = None,
        status: ApiStatusV2 | None = "testing",
        description: str | None = None,
        parameters: dict | list | None = None,
        request_body: dict | list | None = None,
        request_examples: list | None = None,
        responses: dict | list | None = None,
        response_examples: list | None = None,
        tags: list | None = None,
        server_id: str | None = None,
        auth: dict | None = None,
        advanced_settings: dict | None = None,
        common_parameters: dict | None = None,
    ) -> dict:
        """创建 HTTP 接口。

        在项目中新建一个 HTTP 接口定义。method 和 path 为必填项。

        Args:
            method: HTTP 请求方法（必填）。可选值: GET/POST/PUT/DELETE/PATCH/HEAD/OPTIONS
            path: 接口路径（必填），以 / 开头。如 /users/{id}
            name: 接口名称，不传则自动生成
            folder_id: 所属目录 ID。0 表示根目录（默认）。可通过 list_api_folders 获取
            status: 接口状态，不传则默认为 testing。
                可选值: designing/pending/developing/integrating/testing/tested/released/deprecated/exception/obsolete
            description: 接口说明，支持 Markdown
            parameters: 请求参数定义
                格式: [{"name": "id", "type": "string", "in": "path", "required": true, "description": "用户 ID"}]
            request_body: 请求体定义
                格式: {"type": "json", "jsonSchema": {"type": "object", "properties": {...}}}
                如需引用已有数据模型，jsonSchema.$ref 使用 "#/definitions/{schema_int_id}" 格式
            request_examples: 请求体示例
                格式: [{"name": "示例1", "value": {"key": "val"}, "mediaType": "application/json"}]
                - value 支持 dict/list（自动序列化为 JSON 字符串）或字符串
                - mediaType 绑定到具体请求体类型（如 "application/json"、"application/xml"）
                - 每个请求体类型可绑定多个示例
            responses: 响应定义
                格式: [{"name": "成功", "code": 200, "jsonSchema": {"type": "object", "properties": {"id": {"type": "integer"}}}, "contentType": "json"}]
                不传则自动填充默认 200 响应 + 项目中 defaultEnable=true 的响应组件
            response_examples: 响应示例
                格式: [{"name": "示例1", "data": {"id": 1, "name": "foo"}}]
                responseId 不传则绑定到第一个响应；传 HTTP 状态码字符串（如 "404"）则按 code 匹配
            tags: 接口标签
            server_id: 服务（前置 URL）ID，关联项目设置中的 servers 配置
            auth: 接口鉴权配置（dict），如 {"type": "bearer", "props": {}}
            advanced_settings: 高级设置（dict），如 {"followRedirects": true, "SSLValidate": false}
            common_parameters: 公共参数配置（dict），如 {"query": [], "body": [], "cookie": [], "header": []}

        Returns:
            成功: {"success": true, "data": {"id": 123, "name": "新建接口", "method": "GET", "path": "/api/test"}}
            失败: {"error": "错误原因"}

        Note:
            - 推荐工作流: list_schemas 查可复用模型 → create_http_api 一次性定义 → create_test_case 建测试
            - 引用已有数据模型: request_body.jsonSchema.$ref 使用 "#/definitions/{schema_id}"（schema_id 由 list_schemas 获取）
            - 引用已有响应组件: responses 数组中使用 {"id": response_id}（response_id 由 list_responses 获取）
            - 请求示例通过 request_examples 单独传入，自动合并到 requestBody 中

        See Also:
            list_http_apis — 查看已有接口
            list_schemas — 查找可复用的数据模型 ID
            create_response — 创建可复用的响应组件
            update_http_api — 补充参数、$ref 引用和响应定义
            create_test_case — 为接口创建测试用例
        """
        # ================================================================
        # 参数校验与归一化
        # ================================================================
        method = method.lower().strip()
        if method not in _VALID_METHODS:
            return fail(f"无效的 HTTP 方法: '{method}'。可选值: {', '.join(sorted(_VALID_METHODS))}")
        if name is not None and (not name or not name.strip()):
            return fail("name 不能为空字符串")

        if not path.startswith("/"):
            path = "/" + path

        if folder_id is not None and folder_id < 0:
            return fail(f"folder_id 必须为非负整数，当前值: {folder_id}")

        # ================================================================
        # 重复检测：检查是否已存在相同 method+path 的接口
        # ================================================================
        existing = svc.list_http_apis()
        if existing.success:
            apis = extract_items(existing.data)
            for api in apis:
                api_method = (api.get("method") or "").lower()
                api_path = (api.get("path") or "").rstrip("/")
                if api_method == method and api_path == path.rstrip("/"):
                    return fail(
                        f"接口 {method} {path} 已存在（ID: {api.get('id')}，名称: {api.get('name', '未知')}）。"
                        f"如需修改请使用 update_http_api，如需创建请使用不同的 method/path 组合。"
                    )

        # ================================================================
        # 对齐 web 端：自动注入 defaultEnable=true 的响应组件
        # ================================================================
        user_responses = safe_json_decode(responses)
        if user_responses is None:
            user_responses = _fetch_default_responses(container)
        else:
            user_responses = list(user_responses) + _fetch_default_enabled_components(container)

        # ================================================================
        # 请求体示例处理：对齐 web 端格式（value + mediaType）
        # ================================================================
        decoded_request_body = safe_json_decode(request_body)
        raw_req_examples = safe_json_decode(request_examples)
        processed_req_examples = _process_request_examples(raw_req_examples)
        final_request_body = _build_request_body(
            decoded_request_body, processed_req_examples,
        )

        # Step 1: 创建接口（不含 response_examples，API 返回后才有真实响应 ID）
        raw_examples = safe_json_decode(response_examples)
        result = svc.create_http_api(
            method=method,
            path=path,
            name=name,
            folder_id=folder_id,
            status=status,
            description=description,
            parameters=_convert_parameters(safe_json_decode(parameters)),
            request_body=final_request_body,
            responses=user_responses,
            tags=safe_json_decode(tags),
            server_id=server_id,
            auth=safe_json_decode(auth),
            advanced_settings=safe_json_decode(advanced_settings),
            common_parameters=safe_json_decode(common_parameters),
        )
        if not result.success:
            return fail(result.error or "创建 HTTP 接口失败")

        # Step 2: create 返回已含真实响应 ID，直接提取绑定示例
        api_data = result.data
        if raw_examples and isinstance(api_data, dict) and api_data.get("id"):
            api_id = api_data["id"]
            resp_list = api_data.get("responses", [])
            processed = _process_response_examples(raw_examples, resp_list)
            if processed:
                update_result = svc.update_http_api(
                    http_api_id=api_id,
                    response_examples=processed,
                    response_id=processed[0]["responseId"],
                    responses=resp_list,
                    response_children=api_data.get("responseChildren"),
                )
                if update_result.success:
                    # PUT 返回无 data，GET 获取最终完整状态
                    detail = svc.get_http_api(container.project_id, api_id)
                    if detail.success and detail.data:
                        api_data = detail.data
                # update 失败不阻塞——接口已创建成功，examples 丢失为可接受降级

        return ok(api_data)
    tools.append(ToolMeta("create_http_api", "http_api", "write", "创建 HTTP 接口"))

    @mcp.tool()
    def update_http_api(
        http_api_id: int,
        name: str | None = None,
        method: str | None = None,
        path: str | None = None,
        folder_id: int | None = None,
        status: ApiStatusV2 | None = None,
        description: str | None = None,
        parameters: dict | list | None = None,
        request_body: dict | list | None = None,
        request_examples: list | None = None,
        responses: dict | list | None = None,
        response_examples: list | None = None,
        response_children: list | None = None,
        tags: list | None = None,
        server_id: str | None = None,
        auth: dict | None = None,
        advanced_settings: dict | None = None,
        common_parameters: dict | None = None,
    ) -> dict:
        """修改 HTTP 接口（部分更新）。

        仅更新传入的非 None 字段，未传入的字段保持不变。

        Args:
            http_api_id: 要修改的 HTTP 接口 ID（必填）。可通过 list_http_apis 获取
            name: 新接口名称，None 表示不修改；传 "" 可清空
            method: 新 HTTP 方法，None 表示不修改
            path: 新接口路径，None 表示不修改
            folder_id: 新所属目录 ID，None 表示不修改
            status: 新接口状态，None 表示不修改
            description: 新接口说明，None 表示不修改；传 "" 可清空
            parameters: 新请求参数，None 表示不修改，格式同 create_http_api
            request_body: 新请求体，None 表示不修改，
                格式同 create_http_api。
                如需引用已有数据模型，使用 `$ref: "#/definitions/{schema_int_id}"` 格式
            request_examples: 新请求体示例，None 表示不修改，格式同 create_http_api。
                仅传此参数时自动从现有接口获取 requestBody 并合并示例
            responses: 新响应定义，None 表示不修改，格式同 create_http_api
            response_examples: 新响应示例，None 表示不修改，格式同 create_http_api
            response_children: 新响应引用列表，None 表示不修改。
                格式: ["BLANK.{inline_id}", "COMPONENT.{component_id}"]，如 ["BLANK.171146946", "COMPONENT.342173909"]
            tags: 新接口标签，None 表示不修改；传 [] 可清空
            server_id: 新服务（前置 URL）ID，None 表示不修改
            auth: 新鉴权配置（dict），None 表示不修改，如 {"type": "bearer", "props": {}}
            advanced_settings: 新高级设置（dict），None 表示不修改
            common_parameters: 新公共参数配置（dict），None 表示不修改

        Returns:
            成功: {"success": true, "data": {"id": 123, "name": "修改后的名称", ...}}
            失败: {"error": "错误原因"}

        Note:
            - 部分更新：只传需要修改的字段，其余字段保持不变
            - 清空字段：字符串传 ""，数组传 []，对象传 {}；null/None 会被忽略

        See Also:
            get_http_api_detail — 获取当前完整定义
            list_schemas — 查找可引用的数据模型 ID
            list_responses — 查找可引用的响应组件 ID
        """
        # 参数归一化
        if method is not None:
            method = method.lower().strip()
            if method not in _VALID_METHODS:
                return fail(f"无效的 HTTP 方法: '{method}'。可选值: {', '.join(sorted(_VALID_METHODS))}")
        if path is not None and not path.startswith("/"):
            path = "/" + path
        if folder_id is not None and folder_id < 0:
            return fail(f"folder_id 必须为非负整数，当前值: {folder_id}")

        raw_examples = safe_json_decode(response_examples)

        # ================================================================
        # 请求体示例处理：对齐 web 端格式（value + mediaType）
        # ================================================================
        decoded_request_body = safe_json_decode(request_body)
        raw_req_examples = safe_json_decode(request_examples)
        processed_req_examples = _process_request_examples(raw_req_examples)

        # response_examples 需要配合 responses 和 response_id 才能生效（API 校验引用）；
        # 同时保护已有 response_examples：如果用户传了 responses 但没传 response_examples，
        # 需要从现有接口获取 response_examples 一并发送，避免被 API 清空。
        #
        # 同理，response_children 引用 BLANK.{inline_id} 必须与 responses 中的
        # 内联响应一致，否则 Apifox API 会静默丢弃 BLANK 引用并清空 responses。
        # 因此当用户仅传 response_children 时，需要自动补齐当前 responses。
        user_responses = safe_json_decode(responses)
        rc_decoded = safe_json_decode(response_children)
        existing = None
        need_existing = (
            (raw_examples and user_responses is None) or
            (user_responses is not None and raw_examples is None) or
            (rc_decoded is not None and user_responses is None) or
            # 仅传 request_examples 未传 request_body 时，需获取现有 requestBody 再合并
            (processed_req_examples is not None and decoded_request_body is None)
        )
        if need_existing:
            existing = svc.get_http_api(container.project_id, http_api_id)

        # 响应示例 / 响应组件 的自动补齐
        if raw_examples and user_responses is None:
            if existing and existing.success and isinstance(existing.data, dict):
                user_responses = existing.data.get("responses")

        if rc_decoded is not None and user_responses is None:
            if existing and existing.success and isinstance(existing.data, dict):
                user_responses = existing.data.get("responses")

        if user_responses is not None and raw_examples is None:
            if existing and existing.success and isinstance(existing.data, dict):
                raw_examples = existing.data.get("responseExamples")

        # 在 user_responses 解析完成后才处理 response_examples，
        # 确保 resp_list 可用，以便将 "200"/"422" 等 HTTP 状态码解析为真实响应 ID
        processed_examples = _process_response_examples(raw_examples, user_responses)

        # 仅传 request_examples（含空数组）时，自动从现有接口获取 requestBody 并合并
        if processed_req_examples is not None and decoded_request_body is None:
            if existing and existing.success and isinstance(existing.data, dict):
                decoded_request_body = existing.data.get("requestBody")

        final_request_body = None
        if processed_req_examples is not None or decoded_request_body is not None:
            final_request_body = _build_request_body(
                decoded_request_body, processed_req_examples,
            )

        result = svc.update_http_api(
            http_api_id=http_api_id,
            name=name,
            method=method,
            path=path,
            folder_id=folder_id,
            status=status,
            description=description,
            parameters=_convert_parameters(safe_json_decode(parameters)),
            request_body=final_request_body,
            responses=user_responses,
            response_examples=processed_examples,
            response_children=rc_decoded,
            response_id=processed_examples[0]["responseId"] if processed_examples else None,
            tags=safe_json_decode(tags),
            server_id=server_id,
            auth=safe_json_decode(auth),
            advanced_settings=safe_json_decode(advanced_settings),
            common_parameters=safe_json_decode(common_parameters),
        )
        if result.success:
            if not result.data:
                detail = svc.get_http_api(container.project_id, http_api_id)
                if detail.success:
                    return ok(detail.data)
            return ok(result.data)
        return fail(result.error or "更新 HTTP 接口失败")
    tools.append(ToolMeta("update_http_api", "http_api", "write", "修改 HTTP 接口"))

    @mcp.tool()
    def delete_http_api(
        http_api_id: int,
    ) -> dict:
        """删除 HTTP 接口（不可恢复）。

        永久删除指定的 HTTP 接口及其关联数据。

        Args:
            http_api_id: HTTP 接口 ID（必填）。可通过 list_http_apis 获取

        Returns:
            成功: {"success": true, "data": null}
            失败: {"error": "错误原因"}（如接口不存在返回 404）

        Note:
            ⚠️ 此操作不可撤销。删除前建议先通过 get_http_api_detail 确认接口内容。
            关联的测试用例不会自动删除——它们将变成孤立数据。
            建议先用 search_project 搜索接口名称，评估关联的测试用例和场景。

        See Also:
            get_http_api_detail — 删除前确认接口内容
            list_http_apis — 查找要删除的接口 ID
            search_project — 查找关联的测试用例和场景
        """
        result = svc.delete_http_api(http_api_id)
        if result.success:
            return ok(None)
        return fail(result.error or "删除 HTTP 接口失败")
    tools.append(ToolMeta("delete_http_api", "http_api", "write", "删除 HTTP 接口"))

    return tools
