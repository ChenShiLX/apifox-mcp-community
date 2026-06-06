<p align="center">
  <h1 align="center">🔌 Apifox MCP Community</h1>
  <p align="center">
    <img src="https://img.shields.io/badge/python-3.11+-blue.svg" alt="Python 3.11+">
    <img src="https://img.shields.io/badge/license-MIT-green.svg" alt="MIT License">
    <img src="https://img.shields.io/badge/tools-80+-orange.svg" alt="80+ Tools">
    <img src="https://img.shields.io/badge/domains-13-purple.svg" alt="13 Domains">
  </p>
</p>

---

基于 MCP 协议的 Apifox API 项目管理工具，对 Apifox API 进行二次封装，提供更强大的功能。

- 🧩 **80+ MCP 工具**，覆盖 **13 个功能域**，涉及用户在apifox中的大部分操作情景
- ⚡ **多维工具激活** — 按域 / 按权限 / 按工具名灵活加载
- 🔧 项目 API 信息来源于 Apifox 官方 MCP 工具提供与个人实践总结

> ⚠️ **本项目非 Apifox 官方 MCP，** 官方工具请访问：
> - [Apifox 官方 MCP](https://docs.apifox.com/8395000m0)
> - [Apifox 官方 CLI + Skill](https://apifox.com/apifox-cli/)

---

## 📑 目录

- [📑 目录](#-目录)
- [📦 安装步骤](#-安装步骤)
  - [1. 环境要求](#1-环境要求)
  - [2. 克隆项目](#2-克隆项目)
  - [3. 创建虚拟环境](#3-创建虚拟环境)
  - [4. 安装依赖](#4-安装依赖)
  - [5. 配置环境变量](#5-配置环境变量)
- [⚙️ 配置文件](#️-配置文件)
- [🔑 获取认证 Token](#-获取认证-token)
- [🆔 获取项目 ID](#-获取项目-id)
- [🚀 启动模式](#-启动模式)
  - [Full（默认）](#full默认)
  - [Dynamic](#dynamic)
  - [Cluster](#cluster)
- [📄 License](#-license)

---

## 📦 安装步骤

### 1. 环境要求

- Python **3.11+**
- Git

### 2. 克隆项目

```bash
git clone https://github.com/{your-username}/apifox-mcp-community.git
cd apifox-mcp-community
```

### 3. 创建虚拟环境

```bash
python -m venv .venv
```

### 4. 安装依赖

```bash
# Windows
.venv\Scripts\pip install -e apifox-mcp-3.0

# macOS / Linux
.venv/bin/pip install -e apifox-mcp-3.0
```

### 5. 配置环境变量

在 MCP 客户端配置文件中填入你的 Apifox 认证信息，具体配置参考 [下方配置文件](#-配置文件)。

---

## ⚙️ 配置文件

> - 实际使用时请删除 JSON 中的注释。
> - 实测可在Claude code以及Trae中正常使用，若其他Code Agent中启动失败请让Ai改为兼容的格式。
```jsonc
{
  "mcpServers": {
    "apifox_mcp_community": {
      "command": "{下载位置}/ApiFox_MCP/.venv/Scripts/python.exe",
      "args": ["-m", "apifox_mcp.main"],
      "cwd": "{下载位置}/ApiFox_MCP/apifox-mcp-3.0",
      "env": {
        "APIFOX_TOKEN": "你的token",
        "APIFOX_PROJECT_ID": "你的项目id",
        "APIFOX_API_VERSION": "2026-05-28",
        "APIFOX_MCP_MODE": "full", // mcp启动模式，决定了模型会加载哪些工具
        "APIFOX_MCP_CLUSTER": "design", // 仅在MODE为cluster时有效
        "APIFOX_PUBLIC_API_BASE": "https://api.apifox.com",
        "APIFOX_MCP_TOOL_TIMEOUT": "10.0", // 工具超时时间，防止mcp内部问题无法返回阻塞对话
        "APIFOX_HTTP_TIMEOUT": "30.0",
        "APIFOX_MAX_RETRIES": "2",
        "APIFOX_AI_BRANCH": "" // Ai-branch名称，为空则默认不开启，编辑直接在main分支进行
        // 实际使用时请删除以上注释
      }
    }
  }
}
```

---

## 🔑 获取认证 Token

1. 进入 Apifox，点击右上角头像进入**账号设置**页面

   <img src="docs/images/进入账号设置.png" width="480" alt="进入账号设置">

2. 点击 **API 访问令牌** → **新建**，即可获取访问令牌

   <img src="docs/images/获取令牌.png" width="480" alt="获取令牌">

---

## 🆔 获取项目 ID

1. 点击 Apifox 左侧 **项目设置**
2. 点击 **通用设置**
3. 点击**项目 ID** 即可复制

   <img src="docs/images/进入项目设置.png" width="480" alt="进入项目设置">

---

## 🚀 启动模式

> 📖 各模式具体工具清单详见 **[docs/modes/](docs/modes/)**

项目支持三种启动模式：

### Full（默认）

全量加载全部 80+ 工具。

> ⚠️ 全量加载后 MCP 上下文约 **20k token**，使用前请评估 token 消耗。

### Dynamic

启动时仅加载 9 个 Layer 1 核心工具，AI 按需调用 `activate_domain` 激活后续功能域。

支持 `readonly` 参数：

```python
activate_domain("http_api", readonly=True)  # 仅激活查询工具
```

> ⚠️ MCP 工具列表变更会导致下次请求缓存大范围失效，建议 AI 在会话开始时一次性加载所需工具。

### Cluster

通过 `APIFOX_MCP_CLUSTER` 指定预设工作流环境，工具集在 session 生命周期内不变，零缓存失效。

| 集群 | 包含域 | 用途 |
|:---|:---|:---|
| **design** | http_api(读写) / schema(读写) / response(读写) / doc(读写) / environment(只读) | 搭建完整 API 文档体系 |
| **testing** | test_case(读写) / test_scenario(读写) / test_report(读写) / http_api(只读) / schema(只读) / environment(只读) / response(只读) | 编写测试用例并审查结果 |
| **review** | 全部 13 个域（只读） | 审查项目信息，零写入风险 |
| **platform** | custom_endpoint(读写) / websocket(读写) / environment(读写) / global_param(读写) | 管理项目环境与平台参数 |

---

## 📄 License

MIT © Apifox MCP Community Contributors

本项目基于 MIT 协议开源，详见 [pyproject.toml](apifox-mcp-3.0/pyproject.toml)。
