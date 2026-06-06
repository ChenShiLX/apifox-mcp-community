"""
测试场景工具注册 - test_scenario 域 (6 tools)
=============================================

Layer 2 域，管理自动化测试场景。

工具清单:
    list_test_scenario_tree  — 获取测试场景目录树
    create_test_scenario     — 新建测试场景
    get_test_scenario_detail — 获取测试场景详情
    update_test_scenario     — 修改测试场景
    delete_test_scenario     — 删除测试场景
    get_test_scenario_steps  — 获取测试场景步骤
"""

import uuid
from datetime import datetime, timezone

from ...domain.models import ToolMeta
from ...utils import ok, fail, paginated_result


def _build_scenario_steps(steps_input: list, scenario_id: int, container) -> list:
    """将简化步骤格式转换为 Apifox 所需的完整步骤格式。

    支持两种步骤类型:
        Type A — API 直接绑定 (无 caseId):
            [{"type": "http", "apiDetailId": 123}]
            → 创建绑定到 API 的新 DEBUG_CASE，参数取 API 默认值

        Type B — 引用已有测试用例 (有 caseId):
            [{"type": "http", "apiDetailId": 123, "caseId": 456}]
            → 复制测试用例数据，参数/断言均来自原用例
            → bind=false, method="", path=null

    Apifox API 的 POST /api/v1/api-test/cases 创建端点不接受 steps 字段，
    步骤必须通过 PUT /api/v1/api-test/cases/{id} 更新端点添加。

    Args:
        steps_input: 简化步骤列表
        scenario_id: 已创建的场景 ID
        container: ServiceContainer，用于获取 API 和测试用例详情

    Returns:
        Apifox 完整步骤格式列表
    """
    built: list[dict] = []
    http_svc = container.http_api_service
    test_case_svc = container.test_case_service
    project_id = container.project_id

    for i, step in enumerate(steps_input):
        if not isinstance(step, dict):
            continue
        case_id = step.get("caseId")
        api_id = step.get("apiDetailId")
        if not api_id and not case_id:
            continue

        if case_id and test_case_svc:
            built.append(_build_test_case_step(
                step, case_id, api_id, i, scenario_id, project_id,
                http_svc, test_case_svc,
            ))
        elif api_id:
            built.append(_build_api_step(
                step, api_id, i, scenario_id, project_id, http_svc,
            ))

    return built


def _build_api_step(
    step: dict, api_id: int, index: int,
    scenario_id: int, project_id: int, http_svc,
) -> dict:
    """构建 Type A 步骤 — API 直接绑定。"""
    step_id = str(uuid.uuid4())
    temp_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")

    # 获取 API 详情
    api_result = http_svc.get_http_api(project_id, api_id)
    if api_result.success:
        api_info = api_result.data
        method = api_info.get("method", "")
        path = api_info.get("path", "")
        api_name = api_info.get("name", "")
        module_id = api_info.get("moduleId", 0)
        api_params = api_info.get("parameters", {})
        api_responses = api_info.get("responses", [])
        first_resp_id = str(api_responses[0].get("id", "0")) if api_responses else "0"
    else:
        method = ""
        path = ""
        api_name = f"API #{api_id}"
        module_id = 0
        api_params = {}
        first_resp_id = "0"

    label = step.get("name") or api_name or f"Step {index+1}"

    return {
        "id": step_id,
        "type": step.get("type", "http"),
        "disable": False,
        "name": label,
        "bindId": api_id,
        "bindType": "API",
        "syncMode": "MANUAL",
        "number": index + 1,
        "httpApiCase": {
            "type": "DEBUG_CASE",
            "method": method,
            "name": f"__STEP__{label}",
            "testSuiteId": scenario_id,
            "apiDetailId": api_id,
            "categoryId": 0,
            "parameters": api_params,
            "commonParameters": {},
            "requestBody": {"type": "none"},
            "responseId": first_resp_id,
            "projectId": project_id,
            "moduleId": module_id,
            "creatorId": 0,
            "editorId": 0,
            "auth": {},
            "securityScheme": {"schemeGroups": [], "required": False},
            "advancedSettings": {"disabledSystemHeaders": {}},
            "options": {},
            "ordering": index,
            "preProcessors": [],
            "postProcessors": [],
            "inheritPostProcessors": {},
            "inheritPreProcessors": {},
            "inheritPreProcessorsSnapshot": [],
            "inheritPostProcessorsSnapshot": [],
            "createdAt": now,
            "updatedAt": now,
            "tempId": temp_id,
            "path": path,
        },
    }


def _build_test_case_step(
    step: dict, case_id: int, api_id: int | None, index: int,
    scenario_id: int, project_id: int,
    http_svc, test_case_svc,
) -> dict:
    """构建 Type B 步骤 — 引用已有测试用例。"""
    step_id = str(uuid.uuid4())
    temp_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")

    # 获取测试用例详情
    case_result = test_case_svc.get_test_case(project_id, case_id)
    case_name = f"Case #{case_id}"
    case_params = {}
    case_request_body = {}
    case_pre = []
    case_post = []
    case_category = 0
    case_tags = []
    resolved_api_id = api_id or 0

    if case_result.success and isinstance(case_result.data, dict):
        case_data = case_result.data
        case_name = case_data.get("name") or case_name
        case_params = case_data.get("parameters") or {}
        case_request_body = case_data.get("requestBody") or {}
        case_pre = case_data.get("preProcessors") or []
        case_post = case_data.get("postProcessors") or []
        case_category = case_data.get("categoryId") or 0
        case_tags = case_data.get("tagIds") or []
        if not resolved_api_id:
            resolved_api_id = case_data.get("apiDetailId") or 0

    # 获取 API 名称用于步骤标签
    api_name = ""
    if resolved_api_id:
        api_result = http_svc.get_http_api(project_id, resolved_api_id)
        if api_result.success:
            api_name = api_result.data.get("name", "")

    base_label = step.get("name") or api_name or f"API #{resolved_api_id}"
    label = f"{base_label} ({case_name})"

    return {
        "id": step_id,
        "type": step.get("type", "http"),
        "disable": False,
        "name": label,
        "bind": False,
        "bindId": resolved_api_id,
        "bindType": "API",
        "syncMode": "MANUAL",
        "number": index + 1,
        "httpApiCase": {
            "type": "DEBUG_CASE",
            "method": "",
            "name": case_name,
            "testSuiteId": scenario_id,
            "apiDetailId": resolved_api_id,
            "categoryId": case_category,
            "tagIds": case_tags,
            "parameters": case_params,
            "commonParameters": {},
            "requestBody": case_request_body,
            "responseId": "0",
            "projectId": project_id,
            "moduleId": 0,
            "creatorId": 0,
            "editorId": 0,
            "auth": {},
            "securityScheme": {"schemeGroups": [], "required": False},
            "advancedSettings": {"disabledSystemHeaders": {}},
            "options": {},
            "ordering": index,
            "preProcessors": case_pre,
            "postProcessors": case_post,
            "inheritPostProcessors": {},
            "inheritPreProcessors": {},
            "inheritPreProcessorsSnapshot": [],
            "inheritPostProcessorsSnapshot": [],
            "createdAt": now,
            "updatedAt": now,
            "tempId": temp_id,
            "path": None,
        },
    }


def register_test_scenario_tools(mcp, container) -> list[ToolMeta]:
    """注册 test_scenario 域的所有工具。返回 ToolMeta 列表。"""
    svc = container.test_scenario_service
    tools = []

    @mcp.tool()
    def list_test_scenario_tree(
        limit: int = 50,
        detail: bool = False,
    ) -> dict:
        """获取项目测试场景目录树。

        Args:
            limit: 返回顶层节点数上限（默认 50，0 = 不限制，最大 500）
            detail: 是否返回完整详情（默认 False=概要，True=含 steps 定义）

        Returns:
            成功: {"success": true, "data": [...], "total_count": N, "returned_count": N, "has_more": bool}
            失败: {"error": "错误描述"}

        See Also:
            get_test_scenario_detail — 获取指定场景详情
        """
        result = svc.list_test_scenario_tree(container.project_id)
        if result.success:
            return paginated_result(result.data, limit, detail=detail)
        return fail(result.error or "获取测试场景目录树失败")
    tools.append(ToolMeta("list_test_scenario_tree", "test_scenario", "read", "获取测试场景目录树"))

    @mcp.tool()
    def create_test_scenario(
        body: dict,
    ) -> dict:
        """新建测试场景。

        Args:
            body: 场景数据（dict），字段:
                - name (str): 场景名称，如 "用户模块回归测试"（必填）
                - description (str): 场景描述（必填）。Apifox API 要求此字段，缺失会返回 "Invalid Parameter"
                - folderId (int): 所属目录 ID。可通过 list_test_scenario_tree 获取目录结构
                - steps (list): 测试步骤列表。支持两种步骤类型：
                  Type A — API 直接绑定: {"type":"http","apiDetailId":469477322,"name":"步骤名"}
                  Type B — 引用已有测试用例: {"type":"http","apiDetailId":469477322,"caseId":381802229,"name":"步骤名"}
                  caseId 通过 list_test_cases 获取。引用后步骤的 parameters/postProcessors 等均来自原用例。

        Returns:
            成功: {"success": true, "data": {"id": 1, "name": "新场景", ...}}
            失败: {"error": "错误描述"}

        See Also:
            list_test_scenario_tree — 查看已有场景和目录
            get_test_scenario_steps — 查看已有场景的步骤结构作为格式参考
        """
        # 参数校验
        if not body.get("name"):
            return fail("缺少必填字段: body.name（场景名称）")
        if "description" not in body or not body["description"]:
            return fail("缺少必填字段: body.description（场景描述）。即使为空也需传 \"\"，如 {\"name\":\"测试\",\"description\":\"\",...}")

        # Apifox API 的 POST /api/v1/api-test/cases 请求体不含 steps 字段，
        # 步骤必须通过 PUT /api/v1/api-test/cases/{id} 添加。
        # 因此采用两步流程：先创建场景，再通过 update 添加步骤。
        steps_input = body.pop("steps", None) if isinstance(body, dict) else None

        # 对齐 web 端：注入默认 options
        if "options" not in body:
            body["options"] = {
                "useDataSetId": -1,
                "threadCount": 1,
                "iterationCount": 1,
                "delayItem": 0,
                "saveVariables": True,
                "saveReportDetail": "all",
                "readGlobalCookie": False,
                "saveGlobalCookie": False,
                "onError": "ignore",
                "runnerId": 0,
            }

        result = svc.create_test_scenario(body=body)
        if not result.success:
            return fail(result.error or "创建测试场景失败")

        scenario_data = result.data

        # 如果提供了 steps，通过 update 端点添加
        if steps_input and isinstance(steps_input, list) and len(steps_input) > 0:
            scenario_id = scenario_data.get("id") if isinstance(scenario_data, dict) else None
            if scenario_id:
                try:
                    built_steps = _build_scenario_steps(steps_input, scenario_id, container)
                    update_result = svc.update_test_scenario(
                        scenario_id, body={"steps": built_steps}
                    )
                    if update_result.success:
                        # 重新获取场景数据以包含步骤
                        refresh = svc.get_test_scenario_steps(scenario_id)
                        if refresh.success:
                            scenario_data = refresh.data
                except Exception:
                    pass  # 步骤添加失败不影响场景本身已创建成功的事实

        return ok(scenario_data)
    tools.append(ToolMeta("create_test_scenario", "test_scenario", "write", "新建测试场景"))

    @mcp.tool()
    def get_test_scenario_detail(
        scenario_id: int,
    ) -> dict:
        """获取指定测试场景的详细信息。

        Args:
            scenario_id: 测试场景 ID（必填）。可通过 list_test_scenario_tree 获取

        Returns:
            成功: {"success": true, "data": {"id": 1, "name": "...", "steps": [...]}}
            失败: {"error": "错误描述"}

        See Also:
            list_test_scenario_tree — 获取场景列表
            get_test_scenario_steps — 获取场景步骤
        """
        result = svc.get_test_scenario(scenario_id)
        if result.success:
            return ok(result.data)
        return fail(result.error or "获取测试场景详情失败")
    tools.append(ToolMeta("get_test_scenario_detail", "test_scenario", "read", "获取测试场景详细信息"))

    @mcp.tool()
    def update_test_scenario(
        scenario_id: int,
        body: dict,
    ) -> dict:
        """修改指定测试场景。

        Args:
            scenario_id: 测试场景 ID（必填）。可通过 list_test_scenario_tree 获取
            body: 更新数据（dict），只传需要修改的字段。
                清空字段: 字符串传 ""，数组传 []；null 会被忽略。
                steps 字段支持简化格式（含 caseId），传入后全量替换。

        Returns:
            成功: {"success": true, "data": {"id": 1, "name": "修改后", ...}}
            失败: {"error": "错误描述"}

        Note:
            - 此接口为部分更新，只修改 body 中传入的字段

        See Also:
            get_test_scenario_detail — 获取当前场景配置
        Note:
            - steps 支持与 create_test_scenario 相同的简化格式（含 caseId 引用）
            - 传入 steps 将**全量替换**现有步骤，如需追加请先 get_test_scenario_steps
        """
        # 步骤转换：对齐 create 行为，简化格式 → 完整格式
        steps_input = body.pop("steps", None)
        if steps_input is not None and isinstance(steps_input, list):
            body["steps"] = _build_scenario_steps(steps_input, scenario_id, container)

        result = svc.update_test_scenario(scenario_id, body=body)
        if result.success:
            return ok(result.data)
        return fail(result.error or "更新测试场景失败")
    tools.append(ToolMeta("update_test_scenario", "test_scenario", "write", "修改指定测试场景"))

    @mcp.tool()
    def delete_test_scenario(
        scenario_id: int,
    ) -> dict:
        """删除指定测试场景（不可恢复）。

        永久删除测试场景及其步骤。

        Args:
            scenario_id: 测试场景 ID（必填）。可通过 list_test_scenario_tree 获取

        Returns:
            成功: {"success": true, "data": null}
            失败: {"error": "错误描述"}

        Note:
            ⚠️ 此操作不可撤销。

        See Also:
            list_test_scenario_tree — 查找要删除的场景 ID
            get_test_scenario_detail — 删除前确认场景内容
        """
        result = svc.delete_test_scenario(scenario_id)
        if result.success:
            return ok(None)
        return fail(result.error or "删除测试场景失败")
    tools.append(ToolMeta("delete_test_scenario", "test_scenario", "write", "删除指定测试场景"))

    @mcp.tool()
    def get_test_scenario_steps(
        scenario_id: int,
    ) -> dict:
        """获取测试场景的所有步骤。

        Args:
            scenario_id: 测试场景 ID（必填）。可通过 list_test_scenario_tree 获取

        Returns:
            成功: {"success": true, "data": [{"id": 1, "type": "http", ...}, ...]}
            失败: {"error": "错误描述"}

        See Also:
            get_test_scenario_detail — 获取场景完整信息
        """
        result = svc.get_test_scenario_steps(scenario_id)
        if result.success:
            return ok(result.data)
        return fail(result.error or "获取测试场景步骤失败")
    tools.append(ToolMeta("get_test_scenario_steps", "test_scenario", "read", "获取测试场景所有步骤"))

    return tools
