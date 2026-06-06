# cluster/testing 模式

测试工作流：测试用例/场景/报告 CRUD + 接口/模型/环境/响应只读

## Layer 1 核心 (常驻) - 4 tools

| 工具名 | 域 | 权限 | 描述 |
|--------|-----|------|------|
| export_openapi | import_export | [R] | 导出项目为OpenAPI格式 |
| get_project_info | project | [R] | 获取项目综合信息 |
| import_openapi | import_export | [W] | 导入OpenAPI/Swagger数据 |
| search_project | project | [R] | 跨域搜索项目内容 |

> 动态管理工具（`activate_domain` 等 5 个）仅在 dynamic 模式下注册，集群模式不支持动态激活/移除域。

## Layer 2 集群域

### test_case (测试用例) - 6 tools (read/write)

| 工具名 | 域 | 权限 | 描述 |
|--------|-----|------|------|
| create_test_case | test_case | [W] | 创建测试用例 |
| delete_test_case | test_case | [W] | 删除指定测试用例 |
| get_test_case_detail | test_case | [R] | 获取指定测试用例详情 |
| list_test_case_categories | test_case | [R] | 获取测试用例分类列表 |
| list_test_cases | test_case | [R] | 获取测试用例列表 |
| update_test_case | test_case | [W] | 修改测试用例 |

### test_scenario (测试场景) - 6 tools (read/write)

| 工具名 | 域 | 权限 | 描述 |
|--------|-----|------|------|
| create_test_scenario | test_scenario | [W] | 新建测试场景 |
| delete_test_scenario | test_scenario | [W] | 删除指定测试场景 |
| get_test_scenario_detail | test_scenario | [R] | 获取测试场景详细信息 |
| get_test_scenario_steps | test_scenario | [R] | 获取测试场景所有步骤 |
| list_test_scenario_tree | test_scenario | [R] | 获取测试场景目录树 |
| update_test_scenario | test_scenario | [W] | 修改指定测试场景 |

### test_report (测试报告) - 2 tools (read/write)

| 工具名 | 域 | 权限 | 描述 |
|--------|-----|------|------|
| get_test_report_detail | test_report | [R] | 获取测试报告详情 |
| list_test_reports | test_report | [R] | 获取测试报告列表 |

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

### environment (环境管理) - 2 tools (read)

| 工具名 | 域 | 权限 | 描述 |
|--------|-----|------|------|
| get_environment_detail | environment | [R] | 获取指定环境详细信息 |
| list_environments | environment | [R] | 获取项目环境列表 |

### response (响应组件) - 3 tools (read)

| 工具名 | 域 | 权限 | 描述 |
|--------|-----|------|------|
| get_response_folder_detail | response | [R] | 获取响应组件目录详情 |
| list_response_folders | response | [R] | 获取响应组件目录列表 |
| list_responses | response | [R] | 获取响应组件列表 |

### global_param (全局参数) - 2 tools (read)

| 工具名 | 域 | 权限 | 描述 |
|--------|-----|------|------|
| get_global_variables | global_param | [R] | 获取项目全局变量 |
| list_global_params | global_param | [R] | 获取项目全局参数列表 |

> 总计: 4 核心 + 34 集群域 = 38 工具 (25R/9W)
