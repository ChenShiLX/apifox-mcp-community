# cluster/review 模式

审查审计：全部 12 个域只读，零写入风险

## Layer 1 核心 (常驻) - 4 tools

| 工具名 | 域 | 权限 | 描述 |
|--------|-----|------|------|
| batch_call | project | [W] | 批量调用多个工具 |
| export_openapi | import_export | [R] | 导出项目为OpenAPI格式 |
| get_project_info | project | [R] | 获取项目综合信息 |
| search_project | project | [R] | 跨域搜索项目内容 |

> **`import_openapi` 被有意排除** —— review 模式定位为审查审计，不允许任何写入操作。
> 如需导入 OpenAPI 数据，请切换到 `full` / `dynamic` / `cluster/design` 模式。

> 动态管理工具（`activate_domain` 等 5 个）仅在 dynamic 模式下注册，集群模式不支持动态激活/移除域。

## Layer 2 集群域

### http_api (HTTP接口) - 4 tools (read)

| 工具名 | 域 | 权限 | 描述 |
|--------|-----|------|------|
| get_api_folder_detail | http_api | [R] | 获取指定接口目录详情 |
| get_http_api_detail | http_api | [R] | 获取 HTTP 接口完整定义 |
| list_api_folders | http_api | [R] | 获取项目接口目录列表 |
| list_http_apis | http_api | [R] | 获取 HTTP 接口列表 |

### schema (数据模型) - 4 tools (read)

| 工具名 | 域 | 权限 | 描述 |
|--------|-----|------|------|
| get_schema_detail | schema | [R] | 获取数据模型完整定义 |
| get_schema_folder_detail | schema | [R] | 获取模型目录详情 |
| list_schema_folders | schema | [R] | 获取数据模型目录列表 |
| list_schemas | schema | [R] | 获取数据模型列表 |

### response (响应组件) - 3 tools (read)

| 工具名 | 域 | 权限 | 描述 |
|--------|-----|------|------|
| get_response_folder_detail | response | [R] | 获取响应组件目录详情 |
| list_response_folders | response | [R] | 获取响应组件目录列表 |
| list_responses | response | [R] | 获取响应组件列表 |

### environment (环境管理) - 2 tools (read)

| 工具名 | 域 | 权限 | 描述 |
|--------|-----|------|------|
| get_environment_detail | environment | [R] | 获取指定环境详细信息 |
| list_environments | environment | [R] | 获取项目环境列表 |

### global_param (全局参数) - 2 tools (read)

| 工具名 | 域 | 权限 | 描述 |
|--------|-----|------|------|
| get_global_variables | global_param | [R] | 获取项目全局变量 |
| list_global_params | global_param | [R] | 获取项目全局参数列表 |

### test_case (测试用例) - 3 tools (read)

| 工具名 | 域 | 权限 | 描述 |
|--------|-----|------|------|
| get_test_case_detail | test_case | [R] | 获取指定测试用例详情 |
| list_test_case_categories | test_case | [R] | 获取测试用例分类列表 |
| list_test_cases | test_case | [R] | 获取测试用例列表 |

### test_scenario (测试场景) - 3 tools (read)

| 工具名 | 域 | 权限 | 描述 |
|--------|-----|------|------|
| get_test_scenario_detail | test_scenario | [R] | 获取测试场景详细信息 |
| get_test_scenario_steps | test_scenario | [R] | 获取测试场景所有步骤 |
| list_test_scenario_tree | test_scenario | [R] | 获取测试场景目录树 |

### test_report (测试报告) - 2 tools (read)

| 工具名 | 域 | 权限 | 描述 |
|--------|-----|------|------|
| get_test_report_detail | test_report | [R] | 获取测试报告详情 |
| list_test_reports | test_report | [R] | 获取测试报告列表 |

### doc (文档管理) - 2 tools (read)

| 工具名 | 域 | 权限 | 描述 |
|--------|-----|------|------|
| get_doc_detail | doc | [R] | 获取指定文档详细内容 |
| list_docs | doc | [R] | 获取项目文档列表 |

### custom_endpoint (通用接口) - 2 tools (read)

| 工具名 | 域 | 权限 | 描述 |
|--------|-----|------|------|
| get_custom_endpoint_detail | custom_endpoint | [R] | 获取指定通用接口文档详情 |
| list_custom_endpoints | custom_endpoint | [R] | 获取通用接口文档列表 |

### websocket (WebSocket) - 2 tools (read)

| 工具名 | 域 | 权限 | 描述 |
|--------|-----|------|------|
| get_websocket_api_detail | websocket | [R] | 获取 WebSocket 接口详细定义 |
| list_websocket_apis | websocket | [R] | 获取 WebSocket 接口列表 |

### analysis (项目健康分析) - 1 tool (read)

| 工具名 | 域 | 权限 | 描述 |
|--------|-----|------|------|
| analyze_project_health | analysis | [R] | 跨域分析项目健康状态 |

> 总计: 4 核心 + 31 集群域 = 35 工具 (34R/1W)，review 集群从根本上杜绝写入。
