"""
测试用例工具注册 - test_case 域 (6 tools)
=========================================

Layer 2 域，管理接口测试用例。
包含两个子组:
    1. 用例分类 (1 tool):  list_test_case_categories
    2. 测试用例 CRUD (5 tools): list/get/create/update/delete test-cases

工具清单:
    list_test_case_categories  — 获取测试用例分类
    list_test_cases            — 获取测试用例列表
    get_test_case_detail       — 获取测试用例详情
    create_test_case           — 创建测试用例
    update_test_case           — 修改测试用例
    delete_test_case           — 删除测试用例
"""

from ...domain.models import ToolMeta
from ...utils import ok, fail, paginated_result

def register_test_case_tools(mcp, container) -> list[ToolMeta]:
    """注册 test_case 域的所有工具。返回 ToolMeta 列表。"""
    svc = container.test_case_service
    tools = []

    # ==================================================================
    # 测试用例分类
    # ==================================================================

    @mcp.tool()
    def list_test_case_categories(
        limit: int = 50,
        detail: bool = False,
    ) -> dict:
        """获取测试用例分类列表。

        Args:
            limit: 返回条数上限（默认 50，0 = 不限制，最大 500）
            detail: 是否返回完整详情（默认 False=概要）

        Returns:
            成功: {"success": true, "data": [...], "total_count": N, "returned_count": N, "has_more": bool}
            失败: {"error": "错误描述"}
        """
        result = svc.list_test_case_categories(container.project_id)
        if result.success:
            return paginated_result(result.data, limit, detail=detail)
        return fail(result.error or "获取测试用例分类失败")
    tools.append(ToolMeta("list_test_case_categories", "test_case", "read", "获取测试用例分类列表"))

    # ==================================================================
    # 测试用例 CRUD (projects/{projectId}/test-cases)
    # ==================================================================

    @mcp.tool()
    def list_test_cases(
        limit: int = 50,
        detail: bool = False,
    ) -> dict:
        """获取项目测试用例列表。

        Args:
            limit: 返回条数上限（默认 50，0 = 不限制，最大 500）
            detail: 是否返回完整详情（默认 False=概要，True=含 steps/前置/后置脚本）

        Returns:
            成功: {"success": true, "data": [...], "total_count": N, "returned_count": N, "has_more": bool}
            失败: {"error": "错误描述"}

        See Also:
            get_test_case_detail — 获取用例详情
        """
        result = svc.list_test_cases(container.project_id)
        if result.success:
            return paginated_result(result.data, limit, detail=detail)
        return fail(result.error or "获取测试用例列表失败")
    tools.append(ToolMeta("list_test_cases", "test_case", "read", "获取测试用例列表"))

    @mcp.tool()
    def get_test_case_detail(
        test_case_id: int,
    ) -> dict:
        """获取指定测试用例详情。

        Args:
            test_case_id: 测试用例 ID（必填）。可通过 list_test_cases 获取

        Returns:
            成功: {"success": true, "data": {"id": 1, "name": "...", "steps": [...]}}
            失败: {"error": "错误描述"}
        """
        result = svc.get_test_case(container.project_id, test_case_id)
        if result.success:
            return ok(result.data)
        return fail(result.error or "获取测试用例详情失败")
    tools.append(ToolMeta("get_test_case_detail", "test_case", "read", "获取指定测试用例详情"))

    @mcp.tool()
    def create_test_case(
        body: dict,
    ) -> dict:
        """创建测试用例。

        Args:
            body: 测试用例数据（dict），常用字段:
                - name (str): 用例名称（必填）
                - apiDetailId (int): 关联的接口 ID（必填，通过 list_http_apis 获取）
                - categoryId (int): 分类 ID（必填，可通过 list_test_case_categories 获取）
                - type (str): 固定值 "TEST_CASE"，不传则 API 自动设置
                - path (str): 接口路径，如 "/api/v1/users/{id}"。不传则自动从 apiDetailId 关联的接口获取
                - responseId (str): 响应组件 ID 字符串，关联接口的某个响应定义（通过 list_responses 获取）。
                    不传则自动绑定接口的第一个 200 响应组件
                    Apifox会自动校验实际response是否与对应响应组件定义一致并写入报告
                - visibility (str): 可见性，默认 "INHERITED"
                - tagIds (list): 标签 ID 数组
                - securityScheme (dict): 安全方案，如 {"scopes": {}}
                - commonParameters (dict): 公共参数，格式 {"query":[],"body":[],"header":[],"cookie":[]}

                - parameters (dict): 请求参数，包含 4 个可选键，每个键下为参数对象数组。参数对象格式:
                    {"id": "唯一标识", "name": "参数名", "value": "值",
                     "type": "string|integer|number|boolean",
                     "description": "描述", "enable": true/false,
                     "isDelete": false, "relatedName": "参数名"}
                    - parameters.path (list): 路径参数列表，如 [{"id":"id#0","name":"id","value":"1","type":"integer",...}]
                    - parameters.query (list): Query 参数列表，格式同上
                    - parameters.header (list): Header 参数列表，格式同上
                    - parameters.cookie (list): Cookie 参数列表，格式同上

                - requestBody (dict): 请求体定义，结构:
                    {"parameters": [], "type": "application/json",
                     "data": "{\\"key\\": \\"value\\"}",  // 注意: data 是 JSON 字符串，不是对象
                     "generateMode": "normal"}

                - preProcessors (list): 前置操作。前置脚本格式:
                    [{"type":"script","data":{"content":"脚本内容"},"enable":true}]
                    分隔线格式:
                    [{"type":"placeholder","renderType":"dynamicValueDivider","defaultEnable":false,"enable":false}]

                - postProcessors (list): 后置操作。断言格式:
                    [{"type":"assertion","data":{"statements":[{"target":"response.status","comparison":"equals","expect":"200"}]},"enable":true}]

                - auth (dict): 鉴权配置，如 {} 或 {"type":"bearer","props":{}}
                - advancedSettings (dict): 高级设置，如:
                    {"isDefaultUrlEncoding":1,"disabledSystemHeaders":{},"SSLValidate":false,"followRedirects":true,"enableJsonc":false}

                - inheritPreProcessors (dict): 继承的前置处理器，默认 {}
                - inheritPostProcessors (dict): 继承的后置处理器，默认 {}
                - inheritPreProcessorsSnapshot (list): 继承前置处理器快照，默认 []
                - inheritPostProcessorsSnapshot (list): 继承后置处理器快照，默认 []

                - testSuiteId (int): 测试套件 ID，默认 0

        Returns:
            成功: {"success": true, "data": {"id": 1, "name": "新用例", ...}}
            失败: {"error": "错误描述"}

        See Also:
            list_http_apis — 获取要测试的接口 ID (apiDetailId)
            list_responses — 获取响应组件 ID (responseId)
            list_test_case_categories — 获取分类 ID (categoryId)
            list_test_cases — 查看已有用例
        """
        # 必填字段校验
        if "name" not in body:
            return fail("缺少必填字段: name（用例名称）")
        if "apiDetailId" not in body:
            return fail("缺少必填字段: apiDetailId（关联的接口 ID）")
        if "categoryId" not in body:
            return fail("缺少必填字段: categoryId（测试用例分类 ID），可通过 list_test_case_categories 获取")

        result = svc.create_test_case(container.project_id, body=body)
        if result.success:
            return ok(result.data)
        return fail(result.error or "创建测试用例失败")
    tools.append(ToolMeta("create_test_case", "test_case", "write", "创建测试用例"))

    @mcp.tool()
    def update_test_case(
        test_case_id: int,
        body: dict,
    ) -> dict:
        """修改测试用例。

        Args:
            test_case_id: 测试用例 ID（必填）。可通过 list_test_cases 获取
            body: 更新数据（dict），只传需要修改的字段。
                常用字段同 create_test_case（name/apiDetailId/categoryId/parameters/requestBody/
                preProcessors/postProcessors 等）。
                清空字段: 字符串传 ""，数组传 []；null 会被忽略。
                - postProcessors: 支持 Postman 风格 statements 断言（自动转换为 Apifox 内部格式）。

        Returns:
            成功: {"success": true, "data": {"id": 1, "name": "修改后", ...}}
            失败: {"error": "错误描述"}

        Note:
            - 此接口为部分更新，只修改 body 中传入的字段

        See Also:
            get_test_case_detail — 获取当前用例内容
            list_test_cases — 查找用例 ID
        """
        result = svc.update_test_case(container.project_id, test_case_id, body=body)
        if result.success:
            return ok(result.data)
        return fail(result.error or "更新测试用例失败")
    tools.append(ToolMeta("update_test_case", "test_case", "write", "修改测试用例"))

    @mcp.tool()
    def delete_test_case(
        test_case_id: int,
    ) -> dict:
        """删除指定测试用例（不可恢复）。

        永久删除测试用例及其步骤和断言。

        Args:
            test_case_id: 测试用例 ID（必填）。可通过 list_test_cases 获取

        Returns:
            成功: {"success": true, "data": null}
            失败: {"error": "错误描述"}

        Note:
            ⚠️ 此操作不可撤销。

        See Also:
            list_test_cases — 查找要删除的用例 ID
            get_test_case_detail — 删除前确认用例内容
        """
        result = svc.delete_test_case(container.project_id, test_case_id)
        if result.success:
            return ok(None)
        return fail(result.error or "删除测试用例失败")
    tools.append(ToolMeta("delete_test_case", "test_case", "write", "删除指定测试用例"))

    return tools
