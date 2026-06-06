# cluster/design 模式

搭建 API 文档体系：接口/模型/响应/文档 CRUD + 脚手架 + 健康分析

## Layer 1 核心 (常驻) - 5 tools

| 工具名 | 域 | 权限 | 描述 |
|--------|-----|------|------|
| batch_call | project | [W] | 批量调用多个工具，支持前一步结果引用 |
| export_openapi | import_export | [R] | 导出项目为OpenAPI格式 |
| get_project_info | project | [R] | 获取项目综合信息 |
| import_openapi | import_export | [W] | 导入OpenAPI/Swagger数据 |
| search_project | project | [R] | 跨域搜索项目内容 |

> 动态管理工具（`activate_domain` 等 5 个）仅在 dynamic 模式下注册，集群模式不支持动态激活/移除域。

## Layer 2 集群域

### http_api (HTTP接口) - 10 tools (read/write)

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

### schema (数据模型) - 10 tools (read/write)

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

### response (响应组件) - 9 tools (read/write)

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

### doc (文档管理) - 5 tools (read/write)

| 工具名 | 域 | 权限 | 描述 |
|--------|-----|------|------|
| create_doc | doc | [W] | 创建文档 |
| delete_doc | doc | [W] | 删除指定文档 |
| get_doc_detail | doc | [R] | 获取指定文档详细内容 |
| list_docs | doc | [R] | 获取项目文档列表 |
| update_doc | doc | [W] | 修改指定文档 |

### environment (环境管理) - 2 tools (read)

| 工具名 | 域 | 权限 | 描述 |
|--------|-----|------|------|
| get_environment_detail | environment | [R] | 获取指定环境详细信息 |
| list_environments | environment | [R] | 获取项目环境列表 |

### scaffold (CRUD脚手架) - 1 tool (read/write)

| 工具名 | 域 | 权限 | 描述 |
|--------|-----|------|------|
| scaffold_crud_module | scaffold | [W] | 一键创建完整 CRUD 模块 |

### analysis (项目健康分析) - 1 tool (read)

| 工具名 | 域 | 权限 | 描述 |
|--------|-----|------|------|
| analyze_project_health | analysis | [R] | 跨域分析项目健康状态 |

> 总计: 5 核心 + 38 集群域 = 43 工具 (16R/23W)
