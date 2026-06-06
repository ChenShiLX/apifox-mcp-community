# Apifox MCP v3

基于 MCP 协议的 Apifox API 管理工具。支持 **多维工具激活**（按域 / 按权限 / 按工具名），76 个 MCP 工具覆盖 13 个功能域，供 AI 编程助手（Claude Code、Cursor、Cline 等）直接操作 Apifox 中的 API 文档、数据模型、测试用例等。

> ⚠️ 项目处于测试阶段，请勿在重要生产环境使用。

## 文档导航

| 想要了解 | 阅读 |
|----------|------|
| 架构设计 | [`docs/architecture/overview.md`](docs/architecture/overview.md) |
| 所有工具列表 | [`docs/reference/tool-catalog.md`](docs/reference/tool-catalog.md) |
| 启动模式配置 | [`docs/modes/`](docs/modes/) |
| 开发进度 | [`docs/reference/progress.md`](docs/reference/progress.md) |
| 测试文档 | [`docs/testing/`](docs/testing/) |
| 设计决策 | [`docs/design/`](docs/design/) |

## 快速开始

### 1. 环境要求

- Python 3.11+
- Apifox API Token（在 Apifox 个人设置中获取）
- Apifox 项目 ID

### 2. 安装

```bash
cd apifox-mcp-3.0
pip install -e .
```

### 3. 配置 MCP 客户端

在 Claude Code / Cursor 等客户端的 MCP 配置中添加：

```json
{
  "mcpServers": {
    "apifox": {
      "command": "{项目路径}/.venv/Scripts/python.exe",
      "args": ["-m", "apifox_mcp.main"],
      "cwd": "{项目路径}/apifox-mcp-3.0",
      "env": {
        "APIFOX_TOKEN": "你的API Token",
        "APIFOX_PROJECT_ID": "你的项目ID",
        "APIFOX_API_VERSION": "2025-09-01",
        "APIFOX_MCP_MODE": "full",
        "APIFOX_PUBLIC_API_BASE": "https://api.apifox.com"
      }
    }
  }
}
```

### 4. 启动模式

| 模式 | 环境变量 | 说明 |
|------|----------|------|
| **full** (默认) | `APIFOX_MCP_MODE=full` | 全量加载 76 个工具（~20K tokens） |
| **dynamic** | `APIFOX_MCP_MODE=dynamic` | 启动时仅加载 9 个核心工具，AI 按需激活功能域 |
| **cluster** | `APIFOX_MCP_MODE=cluster` + `APIFOX_MCP_CLUSTER=design` | 预设工作流环境（design/testing/review/platform） |
| **custom** | `APIFOX_MCP_CUSTOM_TOOLS="tool1,tool2"` | 精确指定工具列表 |

详见 [启动模式文档](docs/modes/)。

## 项目结构

```
ApiFox_MCP/
├── docs/                          # 📚 统一文档
│   ├── architecture/              #   架构文档
│   ├── modes/                     #   启动模式文档
│   ├── design/                    #   设计分析与决策
│   ├── reference/                 #   参考资料
│   └── testing/                   #   测试文档
├── apifox-mcp-3.0/                # 源代码
│   ├── apifox_mcp/                #   Python 包
│   │   ├── domain/                #     纯数据层
│   │   ├── repository/            #     数据访问层
│   │   ├── services/              #     业务逻辑层
│   │   └── tools/                 #     MCP 工具层
│   └── tests/                     #   单元测试
├── endpoint_details_normalized/   # API 端点参考数据
└── .claude/                       # Claude Code 配置
```

## 核心特性

- **76 个 MCP 工具** — 覆盖 Apifox 平台的全部功能
- **动态工具注册** — 按需加载，控制 Token 消耗
- **四层架构** — domain / repository / services / tools 清晰分层
- **多维激活** — 按域、按权限（只读/读写）、按工具名精确筛选
- **集群模式** — 预设工作流环境，零缓存失效

## 开发

```bash
cd apifox-mcp-3.0
pip install -e ".[dev]"
pytest
```
