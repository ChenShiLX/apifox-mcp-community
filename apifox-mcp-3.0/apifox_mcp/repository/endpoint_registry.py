"""
端点注册表（自动生成）
====================

本文件由 scripts/generate_endpoint_registry.py 从
endpoint_details_normalized/*.json 自动生成。

手动编辑此文件不安全——请修改生成脚本后重新运行。

结构:
    ENDPOINTS: dict[str, EndpointDefinition]
        端点键名 → 端点元数据

    DOMAIN_ENDPOINTS: dict[str, list[str]]
        功能域 → 该域的端点键名列表

端点键名命名约定:
    {verb}_{resource}_{suffix}
    示例: list_api_folders, get_http_api_detail, create_environment
"""

from ..domain.models import EndpointDefinition

# ============================================================
# 端点定义（74 个，按域分组）
# ============================================================

ENDPOINTS: dict[str, EndpointDefinition] = {
    # ──────────────────────────────────────────────────────
    # 项目信息 (project, Layer 1) — 4 个
    # ──────────────────────────────────────────────────────
    "get_project_settings": EndpointDefinition(
        id="0ae93caed7189edb",
        method="GET",
        path="/api/v1/project-setting",
        description="获取项目设置",
        domain="project",
    ),
    "get_project_info": EndpointDefinition(
        id="f464bd5aaa2955f6",
        method="GET",
        path="/api/v1/projects/{project_id}",
        description="获取指定项目详情",
        domain="project",
        path_params=["project_id"],
    ),
    "get_project_states": EndpointDefinition(
        id="f5dfa89d37b8f004",
        method="GET",
        path="/api/v1/project-states",
        description="获取项目统计信息",
        domain="project",
    ),
    "get_project_summary": EndpointDefinition(
        id="fda4ea03296da599",
        method="GET",
        path="/api/v1/projects/{projectId}/summary",
        description="获取项目摘要",
        domain="project",
        path_params=["projectId"],
    ),

    # ──────────────────────────────────────────────────────
    # HTTP 接口管理 (http_api, Layer 2) — 10 个
    # ──────────────────────────────────────────────────────
    # --- 目录操作 ---
    "list_api_folders": EndpointDefinition(
        id="00a468815ec90da0",
        method="GET",
        path="/api/v1/api-detail-folders",
        description="获取项目接口目录列表",
        domain="http_api",
    ),
    "get_api_folder_detail": EndpointDefinition(
        id="a412289b6666f45d",
        method="GET",
        path="/api/v1/api-detail-folders/{api_folder_id}",
        description="获取指定接口目录详情",
        domain="http_api",
        path_params=["api_folder_id"],
    ),
    "create_api_folder": EndpointDefinition(
        id="a669aaa8a7136b83",
        method="POST",
        path="/api/v1/api-detail-folders",
        description="创建接口目录",
        domain="http_api",
    ),
    "update_api_folder": EndpointDefinition(
        id="c93ebecd075ad562",
        method="PUT",
        path="/api/v1/api-detail-folders/{api_folder_id}",
        description="修改指定接口目录",
        domain="http_api",
        path_params=["api_folder_id"],
    ),
    "delete_api_folder": EndpointDefinition(
        id="3c42be782cc27742",
        method="DELETE",
        path="/api/v1/api-detail-folders/{api_folder_id}",
        description="删除指定接口目录",
        domain="http_api",
        path_params=["api_folder_id"],
    ),

    # --- 接口 CRUD ---
    "list_http_apis": EndpointDefinition(
        id="e4c6a0e13631d75d",
        method="GET",
        path="/api/v1/api-details",
        description="获取项目 HTTP 接口列表",
        domain="http_api",
    ),
    "get_http_api_detail": EndpointDefinition(
        id="6666e4dad62579ea",
        method="GET",
        path="/api/v1/projects/{projectId}/http-apis/{httpApiId}",
        description="获取指定 HTTP 接口详情",
        domain="http_api",
        path_params=["projectId", "httpApiId"],
    ),
    "create_http_api": EndpointDefinition(
        id="efbb58bd77ff7240",
        method="POST",
        path="/api/v1/api-details",
        description="创建 HTTP 接口",
        domain="http_api",
        required_body_fields=["method", "path"],
        optional_body_fields=[
            "name", "folderId", "status", "responsibleId", "serverId",
            "description", "commonParameters", "responses", "responseExamples",
            "type", "parameters", "requestBody", "commonResponseStatus",
            "auth", "advancedSettings", "codeSamples", "tags",
            "responseChildren", "customApiFields",
        ],
    ),
    "update_http_api": EndpointDefinition(
        id="2d746ea6388a898f",
        method="PUT",
        path="/api/v1/api-details/{http_api_id}",
        description="修改指定 HTTP 接口",
        domain="http_api",
        path_params=["http_api_id"],
        optional_body_fields=[
            "name", "method", "path", "folderId", "status",
            "responsibleId", "serverId", "description", "commonParameters",
            "responses", "responseExamples", "type", "parameters",
            "requestBody", "commonResponseStatus", "auth",
            "advancedSettings", "codeSamples", "tags",
            "responseChildren", "customApiFields",
        ],
    ),
    "delete_http_api": EndpointDefinition(
        id="c679c622b45c2285",
        method="DELETE",
        path="/api/v1/api-details/{http_api_id}",
        description="删除指定 HTTP 接口",
        domain="http_api",
        path_params=["http_api_id"],
    ),

    # ──────────────────────────────────────────────────────
    # 数据模型 Schema (schema, Layer 2) — 10 个
    # ──────────────────────────────────────────────────────
    # --- 目录操作 ---
    "list_schema_folders": EndpointDefinition(
        id="c63ff048dd4d33b7",
        method="GET",
        path="/api/v1/api-schema-folders",
        description="获取项目数据模型目录列表",
        domain="schema",
    ),
    "get_schema_folder_detail": EndpointDefinition(
        id="4fc7e04f014b2c49",
        method="GET",
        path="/api/v1/api-schema-folders/{schema_folder_id}",
        description="获取指定数据模型目录详情",
        domain="schema",
        path_params=["schema_folder_id"],
    ),
    "create_schema_folder": EndpointDefinition(
        id="d00d1a556fb62d95",
        method="POST",
        path="/api/v1/api-schema-folders",
        description="创建数据模型目录",
        domain="schema",
    ),
    "update_schema_folder": EndpointDefinition(
        id="6b788732686fb4b3",
        method="PUT",
        path="/api/v1/api-schema-folders/{schema_folder_id}",
        description="修改指定数据模型目录",
        domain="schema",
        path_params=["schema_folder_id"],
    ),
    "delete_schema_folder": EndpointDefinition(
        id="8d601601c1a84f4f",
        method="DELETE",
        path="/api/v1/api-schema-folders/{schema_folder_id}",
        description="删除指定数据模型目录",
        domain="schema",
        path_params=["schema_folder_id"],
    ),

    # --- Schema CRUD ---
    "list_schemas": EndpointDefinition(
        id="9bbb5b98b1a6a909",
        method="GET",
        path="/api/v1/api-schemas",
        description="获取项目数据模型列表",
        domain="schema",
    ),
    "get_schema_detail": EndpointDefinition(
        id="9b7a91d2f33fc687",
        method="GET",
        path="/api/v1/api-schemas/{schema_id}",
        description="获取指定数据模型详情",
        domain="schema",
        path_params=["schema_id"],
    ),
    "create_schema": EndpointDefinition(
        id="421b658419038ba2",
        method="POST",
        path="/api/v1/api-schemas",
        description="创建数据模型",
        domain="schema",
    ),
    "update_schema": EndpointDefinition(
        id="e28963673fe4cc00",
        method="PUT",
        path="/api/v1/api-schemas/{schema_id}",
        description="修改指定数据模型",
        domain="schema",
        path_params=["schema_id"],
    ),
    "delete_schema": EndpointDefinition(
        id="de0ab6b96b11e065",
        method="DELETE",
        path="/api/v1/api-schemas/{schema_id}",
        description="删除指定数据模型",
        domain="schema",
        path_params=["schema_id"],
    ),

    # ──────────────────────────────────────────────────────
    # 响应组件 (response, Layer 2) — 9 个
    # ──────────────────────────────────────────────────────
    # --- 目录操作 ---
    "list_response_folders": EndpointDefinition(
        id="df632067404b6adb",
        method="GET",
        path="/api/v1/projects/{project_id}/http-api-response-folders",
        description="获取项目响应组件目录列表",
        domain="response",
        path_params=["project_id"],
    ),
    "get_response_folder_detail": EndpointDefinition(
        id="6f13af06fdb701ac",
        method="GET",
        path="/api/v1/projects/{project_id}/http-api-response-folders/{response_folder_id}",
        description="获取指定响应组件目录详情",
        domain="response",
        path_params=["project_id", "response_folder_id"],
    ),
    "create_response_folder": EndpointDefinition(
        id="4538f8f6a91b0e18",
        method="POST",
        path="/api/v1/projects/{project_id}/http-api-response-folders",
        description="创建响应组件目录",
        domain="response",
        path_params=["project_id"],
    ),
    "update_response_folder": EndpointDefinition(
        id="35dc56f49f7bd273",
        method="PUT",
        path="/api/v1/projects/{project_id}/http-api-response-folders/{response_folder_id}",
        description="修改指定响应组件目录",
        domain="response",
        path_params=["project_id", "response_folder_id"],
    ),
    "delete_response_folder": EndpointDefinition(
        id="988fa30a53576e11",
        method="DELETE",
        path="/api/v1/projects/{project_id}/http-api-response-folders/{response_folder_id}",
        description="删除指定响应组件目录",
        domain="response",
        path_params=["project_id", "response_folder_id"],
    ),

    # --- 响应 CRUD ---
    "list_responses": EndpointDefinition(
        id="cdb7259665095092",
        method="GET",
        path="/api/v1/api-responses",
        description="获取项目响应组件列表",
        domain="response",
    ),
    "create_response": EndpointDefinition(
        id="bc061573936df91b",
        method="POST",
        path="/api/v1/api-responses",
        description="创建响应组件",
        domain="response",
    ),
    "update_response": EndpointDefinition(
        id="3f1078d3ae1945d6",
        method="PUT",
        path="/api/v1/api-responses/{response_id}",
        description="修改指定响应组件",
        domain="response",
        path_params=["response_id"],
    ),
    "delete_response": EndpointDefinition(
        id="7ada85f5c58ea88f",
        method="DELETE",
        path="/api/v1/api-responses/{response_id}",
        description="删除指定响应组件",
        domain="response",
        path_params=["response_id"],
    ),

    # ──────────────────────────────────────────────────────
    # 环境管理 (environment, Layer 2) — 5 个
    # ──────────────────────────────────────────────────────
    "list_environments": EndpointDefinition(
        id="b0c8e57a23e385ac",
        method="GET",
        path="/api/v1/environments",
        description="获取项目环境列表",
        domain="environment",
    ),
    "get_environment": EndpointDefinition(
        id="69129e340912087c",
        method="GET",
        path="/api/v1/environments/{environment_id}",
        description="获取指定环境详情",
        domain="environment",
        path_params=["environment_id"],
    ),
    "create_environment": EndpointDefinition(
        id="22783b87a3d7106b",
        method="POST",
        path="/api/v1/environments",
        description="创建环境",
        domain="environment",
        required_body_fields=["name", "baseUrls", "variables", "visibility"],
    ),
    "update_environment": EndpointDefinition(
        id="6e2cf67d5fc58418",
        method="PUT",
        path="/api/v1/environments/{environment_id}",
        description="修改指定环境",
        domain="environment",
        path_params=["environment_id"],
    ),
    "delete_environment": EndpointDefinition(
        id="58bd3f47e86c5239",
        method="DELETE",
        path="/api/v1/environments/{environment_id}",
        description="删除指定环境",
        domain="environment",
        path_params=["environment_id"],
    ),

    # ──────────────────────────────────────────────────────
    # 全局参数/变量 (global_param, Layer 2) — 5 个
    # ──────────────────────────────────────────────────────
    "list_global_params": EndpointDefinition(
        id="6320a3a318d93406",
        method="GET",
        path="/api/v1/common-parameters",
        description="获取项目全局参数",
        domain="global_param",
    ),
    "create_global_param": EndpointDefinition(
        id="bfa4124bd752c181",
        method="POST",
        path="/api/v1/common-parameters",
        description="创建项目全局参数",
        domain="global_param",
    ),
    "update_global_param": EndpointDefinition(
        id="e9aea00725c1897b",
        method="PUT",
        path="/api/v1/common-parameters/{common_parameter_id}",
        description="修改指定全局参数",
        domain="global_param",
        path_params=["common_parameter_id"],
    ),
    "get_global_variables": EndpointDefinition(
        id="73898ca06e0188f7",
        method="GET",
        path="/api/v1/global-variables",
        description="获取项目全局变量",
        domain="global_param",
    ),
    "update_global_variables": EndpointDefinition(
        id="4551a1fd2bdb9067",
        method="PUT",
        path="/api/v1/global-variables",
        description="修改项目全局变量",
        domain="global_param",
    ),

    # ──────────────────────────────────────────────────────
    # 测试用例 (test_case, Layer 2) — 11 个
    # ──────────────────────────────────────────────────────
    # --- 分类 ---
    "list_test_case_categories": EndpointDefinition(
        id="7e4ac5408eb1d783",
        method="GET",
        path="/api/v1/projects/{projectId}/test-case-categories",
        description="获取测试用例分类列表",
        domain="test_case",
        path_params=["projectId"],
    ),

    # --- 新接口测试用例 ---
    "list_test_cases": EndpointDefinition(
        id="0d4810077a5cd91d",
        method="GET",
        path="/api/v1/projects/{projectId}/test-cases",
        description="获取接口测试用例列表",
        domain="test_case",
        path_params=["projectId"],
    ),
    "get_test_case_detail": EndpointDefinition(
        id="1acae93bd4357ee8",
        method="GET",
        path="/api/v1/projects/{projectId}/test-cases/{id}",
        description="获取指定测试用例详情",
        domain="test_case",
        path_params=["projectId", "id"],
    ),
    "create_test_case": EndpointDefinition(
        id="2fe3e61690459cbb",
        method="POST",
        path="/api/v1/projects/{projectId}/test-cases",
        description="创建接口测试用例",
        domain="test_case",
        path_params=["projectId"],
    ),
    "update_test_case": EndpointDefinition(
        id="1774b42180bcfdd8",
        method="PUT",
        path="/api/v1/projects/{projectId}/test-cases/{id}",
        description="修改接口测试用例",
        domain="test_case",
        path_params=["projectId", "id"],
    ),
    "delete_test_case": EndpointDefinition(
        id="90a0c71e5e665352",
        method="DELETE",
        path="/api/v1/projects/{projectId}/test-cases/{id}",
        description="删除接口测试用例",
        domain="test_case",
        path_params=["projectId", "id"],
    ),

    # ──────────────────────────────────────────────────────
    # 测试场景 (test_scenario, Layer 2) — 6 个
    # ──────────────────────────────────────────────────────
    "list_test_scenario_tree": EndpointDefinition(
        id="a7e63ad7789e8321",
        method="GET",
        path="/api/v1/projects/{project_id}/test-scenario/tree-list",
        description="获取项目自动化测试目录树",
        domain="test_scenario",
        path_params=["project_id"],
    ),
    "create_test_scenario": EndpointDefinition(
        id="8a44a01bd1275bb2",
        method="POST",
        path="/api/v1/api-test/cases",
        description="新建测试场景",
        domain="test_scenario",
    ),
    "get_test_scenario_detail": EndpointDefinition(
        id="c75b7a10d39d6fdc",
        method="GET",
        path="/api/v1/api-test/cases/{id}",
        description="获取测试场景详情",
        domain="test_scenario",
        path_params=["id"],
    ),
    "update_test_scenario": EndpointDefinition(
        id="6f5f75c6ea949576",
        method="PUT",
        path="/api/v1/api-test/cases/{id}",
        description="修改测试场景",
        domain="test_scenario",
        path_params=["id"],
    ),
    "delete_test_scenario": EndpointDefinition(
        id="e6031e8c578f0ae3",
        method="DELETE",
        path="/api/v1/api-test/cases/{id}",
        description="删除测试场景",
        domain="test_scenario",
        path_params=["id"],
    ),
    "get_test_scenario_steps": EndpointDefinition(
        id="29e2686f5960cdb5",
        method="GET",
        path="/api/v1/api-test/cases/{caseId}/steps",
        description="获取测试场景所有步骤",
        domain="test_scenario",
        path_params=["caseId"],
    ),

    # ──────────────────────────────────────────────────────
    # 测试报告 (test_report, Layer 2) — 3 个
    # ──────────────────────────────────────────────────────
    "list_test_reports": EndpointDefinition(
        id="deed9dbc78829654",
        method="GET",
        path="/api/v1/projects/{project_id}/api-test-reports",
        description="获取项目测试报告列表",
        domain="test_report",
        path_params=["project_id"],
    ),
    "get_test_report_detail": EndpointDefinition(
        id="de32032f97170d41",
        method="GET",
        path="/api/v1/projects/{project_id}/api-test-reports/{test_report_id}",
        description="获取测试报告详情",
        domain="test_report",
        path_params=["project_id", "test_report_id"],
    ),
    "get_test_report_detail_url": EndpointDefinition(
        id="e1f2a3b4c5d6e7f8",
        method="GET",
        path="/api/v1/projects/{project_id}/api-test-report-details/{runner_id}/{runner_id}",
        description="获取测试报告详细数据的签名下载 URL（两步流程第 1 步：返回 CDN 签名 URL）",
        domain="test_report",
        path_params=["project_id", "runner_id"],
    ),

    # ──────────────────────────────────────────────────────
    # 导入/导出 (import_export, Layer 3) — 2 个
    # ──────────────────────────────────────────────────────
    "import_openapi": EndpointDefinition(
        id="df80392779341c6d",
        method="POST",
        path="/api/v1/projects/{projectId}/import-data",
        description="导入 OpenAPI/Swagger 格式数据",
        domain="import_export",
        path_params=["projectId"],
    ),
    "export_openapi": EndpointDefinition(
        id="31fa2dac1a5b385f",
        method="POST",
        path="/api/v1/projects/{projectId}/export-openapi",
        description="导出 OpenAPI 格式数据",
        domain="import_export",
        path_params=["projectId"],
    ),

    # ──────────────────────────────────────────────────────
    # 文档管理 (doc, Layer 2) — 5 个
    # ──────────────────────────────────────────────────────
    "list_docs": EndpointDefinition(
        id="9738c601d6498b0a",
        method="GET",
        path="/api/v1/docs",
        description="获取项目文档列表",
        domain="doc",
    ),
    "get_doc_detail": EndpointDefinition(
        id="2c83ef72f52ed483",
        method="GET",
        path="/api/v1/docs/{docId}",
        description="获取指定文档详情",
        domain="doc",
        path_params=["docId"],
    ),
    "create_doc": EndpointDefinition(
        id="12efa5c42b296c7c",
        method="POST",
        path="/api/v1/doc",
        description="创建文档",
        domain="doc",
    ),
    "update_doc": EndpointDefinition(
        id="fa8695f8e5037106",
        method="PUT",
        path="/api/v1/doc/{doc_id}",
        description="修改指定文档",
        domain="doc",
        path_params=["doc_id"],
    ),
    "delete_doc": EndpointDefinition(
        id="ce4898dd3a28bd6a",
        method="DELETE",
        path="/api/v1/doc/{doc_id}",
        description="删除指定文档",
        domain="doc",
        path_params=["doc_id"],
    ),

    # ──────────────────────────────────────────────────────
    # 通用接口文档 (custom_endpoint, Layer 2) — 5 个
    # ──────────────────────────────────────────────────────
    "list_custom_endpoints": EndpointDefinition(
        id="aa85350f4c6df684",
        method="GET",
        path="/api/v1/projects/{projectId}/custom-endpoints",
        description="获取通用接口文档列表",
        domain="custom_endpoint",
        path_params=["projectId"],
    ),
    "get_custom_endpoint_detail": EndpointDefinition(
        id="d2430159b28e4551",
        method="GET",
        path="/api/v1/projects/{projectId}/custom-endpoints/{id}",
        description="获取通用接口文档详情",
        domain="custom_endpoint",
        path_params=["projectId", "id"],
    ),
    "create_custom_endpoint": EndpointDefinition(
        id="1cbdd18b600ccea1",
        method="POST",
        path="/api/v1/projects/{projectId}/custom-endpoints",
        description="新建通用接口文档",
        domain="custom_endpoint",
        path_params=["projectId"],
    ),
    "update_custom_endpoint": EndpointDefinition(
        id="0a1b56c981b3e8fc",
        method="PUT",
        path="/api/v1/projects/{projectId}/custom-endpoints/{id}",
        description="修改通用接口文档",
        domain="custom_endpoint",
        path_params=["projectId", "id"],
    ),
    "delete_custom_endpoint": EndpointDefinition(
        id="957c84797755270f",
        method="DELETE",
        path="/api/v1/projects/{projectId}/custom-endpoints/{id}",
        description="删除通用接口文档",
        domain="custom_endpoint",
        path_params=["projectId", "id"],
    ),

    # ──────────────────────────────────────────────────────
    # WebSocket 接口 (websocket, Layer 2) — 5 个
    # ──────────────────────────────────────────────────────
    "list_websocket_apis": EndpointDefinition(
        id="c3d46c2268c41c19",
        method="GET",
        path="/api/v1/projects/{project_id}/websocket-apis",
        description="获取项目 WebSocket 接口列表",
        domain="websocket",
        path_params=["project_id"],
    ),
    "get_websocket_api_detail": EndpointDefinition(
        id="072327e3e0892c4a",
        method="GET",
        path="/api/v1/projects/{project_id}/websocket-apis/{websocket_api_id}",
        description="获取指定 WebSocket 接口详情",
        domain="websocket",
        path_params=["project_id", "websocket_api_id"],
    ),
    "create_websocket_api": EndpointDefinition(
        id="5bf6b79e994e7019",
        method="POST",
        path="/api/v1/projects/{project_id}/websocket-apis",
        description="创建 WebSocket 接口",
        domain="websocket",
        path_params=["project_id"],
    ),
    "update_websocket_api": EndpointDefinition(
        id="317d01e442be52ef",
        method="PUT",
        path="/api/v1/projects/{project_id}/websocket-apis/{websocket_api_id}",
        description="修改指定 WebSocket 接口",
        domain="websocket",
        path_params=["project_id", "websocket_api_id"],
    ),
    "delete_websocket_api": EndpointDefinition(
        id="2b14e1f3ac39aae1",
        method="DELETE",
        path="/api/v1/projects/{project_id}/websocket-apis/{websocket_api_id}",
        description="删除指定 WebSocket 接口",
        domain="websocket",
        path_params=["project_id", "websocket_api_id"],
    ),
    # ──────────────────────────────────────────────────────
    # 分支管理 (branch) — 3 个（v2 API, version=2026-05-28）
    # ──────────────────────────────────────────────────────
    "list_sprint_branches": EndpointDefinition(
        id="b1a0c1e2f3a4b5c6",
        method="GET",
        path="/api/v1/projects/{project_id}/sprint-branches",
        description="获取所有分支列表（含 AI 分支和普通 sprint 分支）",
        domain="branch",
        path_params=["project_id"],
        api_version="2026-05-28",
    ),
    "create_sprint_branch": EndpointDefinition(
        id="b2a0c1e2f3a4b5c7",
        method="POST",
        path="/api/v1/projects/{project_id}/sprint-branches",
        description="创建分支（普通 sprint 或 AI 分支，取决于请求体中的 Automation 字段）",
        domain="branch",
        path_params=["project_id"],
        api_version="2026-05-28",
    ),
    "pick_to_branch": EndpointDefinition(
        id="b3a0c1e2f3a4b5c8",
        method="POST",
        path="/api/v1/projects/{project_id}/sprint-branches/{branch_id}/pick-to",
        description="导入资源到指定分支（UPDATE/DELETE 前必须调用）",
        domain="branch",
        path_params=["project_id", "branch_id"],
        api_version="2026-05-28",
    ),
}

# ============================================================
# 域 → 端点索引
# ============================================================

DOMAIN_ENDPOINTS: dict[str, list[str]] = {
    "project": [
        "get_project_settings",
        "get_project_info",
        "get_project_states",
        "get_project_summary",
    ],
    "http_api": [
        "list_api_folders",
        "get_api_folder_detail",
        "create_api_folder",
        "update_api_folder",
        "delete_api_folder",
        "list_http_apis",
        "get_http_api_detail",
        "create_http_api",
        "update_http_api",
        "delete_http_api",
    ],
    "schema": [
        "list_schema_folders",
        "get_schema_folder_detail",
        "create_schema_folder",
        "update_schema_folder",
        "delete_schema_folder",
        "list_schemas",
        "get_schema_detail",
        "create_schema",
        "update_schema",
        "delete_schema",
    ],
    "response": [
        "list_response_folders",
        "get_response_folder_detail",
        "create_response_folder",
        "update_response_folder",
        "delete_response_folder",
        "list_responses",
        "create_response",
        "update_response",
        "delete_response",
    ],
    "environment": [
        "list_environments",
        "get_environment",
        "create_environment",
        "update_environment",
        "delete_environment",
    ],
    "global_param": [
        "list_global_params",
        "create_global_param",
        "update_global_param",
        "get_global_variables",
        "update_global_variables",
    ],
    "test_case": [
        "list_test_case_categories",
        "list_test_cases",
        "get_test_case_detail",
        "create_test_case",
        "update_test_case",
        "delete_test_case",
    ],
    "test_scenario": [
        "list_test_scenario_tree",
        "create_test_scenario",
        "get_test_scenario_detail",
        "update_test_scenario",
        "delete_test_scenario",
        "get_test_scenario_steps",
    ],
    "test_report": [
        "list_test_reports",
        "get_test_report_detail",
        "get_test_report_detail_url",
    ],
    "import_export": [
        "import_openapi",
        "export_openapi",
    ],
    "doc": [
        "list_docs",
        "get_doc_detail",
        "create_doc",
        "update_doc",
        "delete_doc",
    ],
    "custom_endpoint": [
        "list_custom_endpoints",
        "get_custom_endpoint_detail",
        "create_custom_endpoint",
        "update_custom_endpoint",
        "delete_custom_endpoint",
    ],
    "websocket": [
        "list_websocket_apis",
        "get_websocket_api_detail",
        "create_websocket_api",
        "update_websocket_api",
        "delete_websocket_api",
    ],
    "branch": [
        "list_sprint_branches",
        "create_sprint_branch",
        "pick_to_branch",
    ],
    "scaffold": [],
    "analysis": [],
}
