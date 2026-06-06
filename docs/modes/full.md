# full 模式

启动时注册全部 76 个工具，无需动态激活。

## custom_endpoint (通用接口) — 5 tools (2R/3W)

| 工具名 | 域 | 权限 | 描述 |
|--------|-----|------|------|
| create_custom_endpoint | custom_endpoint | [W] | 新建通用接口文档 |
| delete_custom_endpoint | custom_endpoint | [W] | 删除指定通用接口文档 |
| get_custom_endpoint_detail | custom_endpoint | [R] | 获取指定通用接口文档详情 |
| list_custom_endpoints | custom_endpoint | [R] | 获取通用接口文档列表 |
| update_custom_endpoint | custom_endpoint | [W] | 修改通用接口文档 |

## doc (文档管理) — 5 tools (2R/3W)

| 工具名 | 域 | 权限 | 描述 |
|--------|-----|------|------|
| create_doc | doc | [W] | 创建文档 |
| delete_doc | doc | [W] | 删除指定文档 |
| get_doc_detail | doc | [R] | 获取指定文档详细内容 |
| list_docs | doc | [R] | 获取项目文档列表 |
| update_doc | doc | [W] | 修改指定文档 |

## environment (环境管理) — 5 tools (2R/3W)

| 工具名 | 域 | 权限 | 描述 |
|--------|-----|------|------|
| create_environment | environment | [W] | 创建新环境 |
| delete_environment | environment | [W] | 删除指定环境 |
| get_environment_detail | environment | [R] | 获取指定环境详细信息 |
| list_environments | environment | [R] | 获取项目环境列表 |
| update_environment | environment | [W] | 修改环境配置 |

## global_param (全局参数) — 5 tools (2R/3W)

| 工具名 | 域 | 权限 | 描述 |
|--------|-----|------|------|
| create_global_param | global_param | [W] | 创建项目全局参数 |
| get_global_variables | global_param | [R] | 获取项目全局变量 |
| list_global_params | global_param | [R] | 获取项目全局参数列表 |
| update_global_param | global_param | [W] | 修改指定全局参数 |
| update_global_variables | global_param | [W] | 修改项目全局变量（全量覆盖） |

## http_api (HTTP接口) — 10 tools (4R/6W)

| 工具名 | 域 | 权限 | 描述 |
|--------|-----|------|------|
| create_api_folder | http_api | [W] | 创建接口目录 |
| create_http_api | http_api | [W] | 创建 HTTP 接口 |
| delete_api_folder | http_api | [W] | 删除接口目录 |
| delete_http_api | http_api | [W] | 删除 HTTP 接口 |
| get_api_folder_detail | http_api | [R] | 获取指定接口目录详情 |
| get_http_api_detail | http_api | [R] | 获取 HTTP 接口完整定义 |
| list_api_folders | http_api | [R] | 获取项目接口目录列表 |
| list_http_apis | http_api | [R] | 获取 HTTP 接口列表 |
| update_api_folder | http_api | [W] | 修改接口目录 |
| update_http_api | http_api | [W] | 修改 HTTP 接口 |

## import_export (导入导出) — 2 tools (1R/1W)

| 工具名 | 域 | 权限 | 描述 |
|--------|-----|------|------|
| export_openapi | import_export | [R] | 导出项目为OpenAPI格式 |
| import_openapi | import_export | [W] | 导入OpenAPI/Swagger数据 |

## project (项目信息) — 2 tools (2R/0W)

| 工具名 | 域 | 权限 | 描述 |
|--------|-----|------|------|
| get_project_info | project | [R] | 获取项目综合信息 |
| search_project | project | [R] | 跨域搜索项目内容 |

> **动态管理工具** (`activate_domain`, `deactivate_domain`, `get_active_domains`, `get_tool_summary`, `list_tool_domains`) 仅在 dynamic 模式下注册，full 模式无需这些工具。

## response (响应组件) — 9 tools (3R/6W)

| 工具名 | 域 | 权限 | 描述 |
|--------|-----|------|------|
| create_response | response | [W] | 创建响应组件 |
| create_response_folder | response | [W] | 创建响应组件目录 |
| delete_response | response | [W] | 删除指定响应组件 |
| delete_response_folder | response | [W] | 删除响应组件目录 |
| get_response_folder_detail | response | [R] | 获取响应组件目录详情 |
| list_response_folders | response | [R] | 获取响应组件目录列表 |
| list_responses | response | [R] | 获取响应组件列表 |
| update_response | response | [W] | 修改响应组件 |
| update_response_folder | response | [W] | 修改响应组件目录 |

## schema (数据模型) — 10 tools (4R/6W)

| 工具名 | 域 | 权限 | 描述 |
|--------|-----|------|------|
| create_schema | schema | [W] | 创建数据模型 |
| create_schema_folder | schema | [W] | 创建数据模型目录 |
| delete_schema | schema | [W] | 删除指定数据模型 |
| delete_schema_folder | schema | [W] | 删除数据模型目录 |
| get_schema_detail | schema | [R] | 获取数据模型完整定义 |
| get_schema_folder_detail | schema | [R] | 获取模型目录详情 |
| list_schema_folders | schema | [R] | 获取数据模型目录列表 |
| list_schemas | schema | [R] | 获取数据模型列表 |
| update_schema | schema | [W] | 修改数据模型 |
| update_schema_folder | schema | [W] | 修改数据模型目录 |

## test_case (测试用例) — 6 tools (3R/3W)

| 工具名 | 域 | 权限 | 描述 |
|--------|-----|------|------|
| create_test_case | test_case | [W] | 创建测试用例 |
| delete_test_case | test_case | [W] | 删除指定测试用例 |
| get_test_case_detail | test_case | [R] | 获取指定测试用例详情 |
| list_test_case_categories | test_case | [R] | 获取测试用例分类列表 |
| list_test_cases | test_case | [R] | 获取测试用例列表 |
| update_test_case | test_case | [W] | 修改测试用例 |

## test_report (测试报告) — 2 tools (2R/0W)

| 工具名 | 域 | 权限 | 描述 |
|--------|-----|------|------|
| get_test_report_detail | test_report | [R] | 获取测试报告详情 |
| list_test_reports | test_report | [R] | 获取测试报告列表 |

## test_scenario (测试场景) — 6 tools (3R/3W)

| 工具名 | 域 | 权限 | 描述 |
|--------|-----|------|------|
| create_test_scenario | test_scenario | [W] | 新建测试场景 |
| delete_test_scenario | test_scenario | [W] | 删除指定测试场景 |
| get_test_scenario_detail | test_scenario | [R] | 获取测试场景详细信息 |
| get_test_scenario_steps | test_scenario | [R] | 获取测试场景所有步骤 |
| list_test_scenario_tree | test_scenario | [R] | 获取测试场景目录树 |
| update_test_scenario | test_scenario | [W] | 修改指定测试场景 |

## websocket (WebSocket) — 5 tools (2R/3W)

| 工具名 | 域 | 权限 | 描述 |
|--------|-----|------|------|
| create_websocket_api | websocket | [W] | 创建 WebSocket 接口 |
| delete_websocket_api | websocket | [W] | 删除指定 WebSocket 接口 |
| get_websocket_api_detail | websocket | [R] | 获取 WebSocket 接口详细定义 |
| list_websocket_apis | websocket | [R] | 获取 WebSocket 接口列表 |
| update_websocket_api | websocket | [W] | 修改指定 WebSocket 接口 |

> 总计: 76 个工具
