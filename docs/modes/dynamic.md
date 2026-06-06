# dynamic 模式

启动时仅注册 Layer 1，AI 通过 activate_domain 按需加载 Layer 2。

## Layer 1 (常驻) - 9 tools

| 工具名 | 域 | 权限 | 描述 |
|--------|-----|------|------|
| activate_domain | project | [W] | 激活指定功能域，动态注册其所有工具 |
| deactivate_domain | project | [W] | 移除指定功能域，注销其所有工具 |
| export_openapi | import_export | [R] | 导出项目为OpenAPI格式 |
| get_active_domains | project | [R] | 查看当前已激活的功能域 |
| get_project_info | project | [R] | 获取项目综合信息 |
| get_tool_summary | project | [R] | 列出所有工具的概要说明 |
| import_openapi | import_export | [W] | 导入OpenAPI/Swagger数据 |
| list_tool_domains | project | [R] | 列出所有可用功能域及工具数量 |
| search_project | project | [R] | 跨域搜索项目内容 |

## Layer 2 (按需激活) - 68 tools

> `activate_domain("xxx", readonly=True)` 可仅注册读工具，适用于审查/审计场景（无需写权限）。

| 域 | 工具数 | 激活命令 | 只读激活 |
|-----|--------|----------|----------|
| custom_endpoint (通用接口) | 5 | `activate_domain("custom_endpoint")` | `activate_domain("custom_endpoint", readonly=True)` |
| doc (文档管理) | 5 | `activate_domain("doc")` | `activate_domain("doc", readonly=True)` |
| environment (环境管理) | 5 | `activate_domain("environment")` | `activate_domain("environment", readonly=True)` |
| global_param (全局参数) | 5 | `activate_domain("global_param")` | `activate_domain("global_param", readonly=True)` |
| http_api (HTTP接口) | 10 | `activate_domain("http_api")` | `activate_domain("http_api", readonly=True)` |
| response (响应组件) | 9 | `activate_domain("response")` | `activate_domain("response", readonly=True)` |
| schema (数据模型) | 10 | `activate_domain("schema")` | `activate_domain("schema", readonly=True)` |
| test_case (测试用例) | 6 | `activate_domain("test_case")` | `activate_domain("test_case", readonly=True)` |
| test_report (测试报告) | 2 | `activate_domain("test_report")` | `activate_domain("test_report", readonly=True)` |
| test_scenario (测试场景) | 6 | `activate_domain("test_scenario")` | `activate_domain("test_scenario", readonly=True)` |
| websocket (WebSocket) | 5 | `activate_domain("websocket")` | `activate_domain("websocket", readonly=True)` |

> 总计: 9 常驻 + 68 按需 = 77 可达到
