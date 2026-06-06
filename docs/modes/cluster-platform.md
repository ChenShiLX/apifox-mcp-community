# cluster/platform 模式

平台管理：自定义端点/WebSocket/环境/全局参数 CRUD

## Layer 1 核心 (常驻) - 4 tools

| 工具名 | 域 | 权限 | 描述 |
|--------|-----|------|------|
| export_openapi | import_export | [R] | 导出项目为OpenAPI格式 |
| get_project_info | project | [R] | 获取项目综合信息 |
| import_openapi | import_export | [W] | 导入OpenAPI/Swagger数据 |
| search_project | project | [R] | 跨域搜索项目内容 |

> 动态管理工具（`activate_domain` 等 5 个）仅在 dynamic 模式下注册，集群模式不支持动态激活/移除域。

## Layer 2 集群域

### custom_endpoint (通用接口) - 5 tools (read/write)

| 工具名 | 域 | 权限 | 描述 |
|--------|-----|------|------|
| create_custom_endpoint | custom_endpoint | [W] | 新建通用接口文档 |
| delete_custom_endpoint | custom_endpoint | [W] | 删除指定通用接口文档 |
| get_custom_endpoint_detail | custom_endpoint | [R] | 获取指定通用接口文档详情 |
| list_custom_endpoints | custom_endpoint | [R] | 获取通用接口文档列表 |
| update_custom_endpoint | custom_endpoint | [W] | 修改通用接口文档 |

### websocket (WebSocket) - 5 tools (read/write)

| 工具名 | 域 | 权限 | 描述 |
|--------|-----|------|------|
| create_websocket_api | websocket | [W] | 创建 WebSocket 接口 |
| delete_websocket_api | websocket | [W] | 删除指定 WebSocket 接口 |
| get_websocket_api_detail | websocket | [R] | 获取 WebSocket 接口详细定义 |
| list_websocket_apis | websocket | [R] | 获取 WebSocket 接口列表 |
| update_websocket_api | websocket | [W] | 修改指定 WebSocket 接口 |

### environment (环境管理) - 5 tools (read/write)

| 工具名 | 域 | 权限 | 描述 |
|--------|-----|------|------|
| create_environment | environment | [W] | 创建新环境 |
| delete_environment | environment | [W] | 删除指定环境 |
| get_environment_detail | environment | [R] | 获取指定环境详细信息 |
| list_environments | environment | [R] | 获取项目环境列表 |
| update_environment | environment | [W] | 修改环境配置 |

### global_param (全局参数) - 5 tools (read/write)

| 工具名 | 域 | 权限 | 描述 |
|--------|-----|------|------|
| create_global_param | global_param | [W] | 创建项目全局参数 |
| get_global_variables | global_param | [R] | 获取项目全局变量 |
| list_global_params | global_param | [R] | 获取项目全局参数列表 |
| update_global_param | global_param | [W] | 修改指定全局参数 |
| update_global_variables | global_param | [W] | 修改项目全局变量（全量覆盖） |

### http_api (HTTP接口) - 4 tools (read)

| 工具名 | 域 | 权限 | 描述 |
|--------|-----|------|------|
| get_api_folder_detail | http_api | [R] | 获取指定接口目录详情 |
| get_http_api_detail | http_api | [R] | 获取 HTTP 接口完整定义 |
| list_api_folders | http_api | [R] | 获取项目接口目录列表 |
| list_http_apis | http_api | [R] | 获取 HTTP 接口列表 |

> 总计: 4 核心 + 24 集群域 = 28 工具 (12R/12W)
