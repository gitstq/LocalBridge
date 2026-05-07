<p align="center">
  <h1 align="center">🌉 LocalBridge</h1>
  <p align="center"><strong>Lightweight Local Development Domain Intelligent Routing Engine</strong></p>
  <p align="center">轻量级本地开发域名智能路由引擎</p>
</p>

<p align="center">
  <a href="#-项目介绍--project-introduction">简体中文</a> ·
  <a href="#-專案介紹--project-introduction-1">繁體中文</a> ·
  <a href="#-project-introduction-2">English</a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.8+-blue.svg" alt="Python 3.8+">
  <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="MIT License">
  <img src="https://img.shields.io/badge/Dependencies-Zero-success.svg" alt="Zero Dependencies">
  <img src="https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey.svg" alt="Cross Platform">
</p>

---

## 🎉 项目介绍 | Project Introduction

### 简体中文

**LocalBridge** 是一款轻量级本地开发域名智能路由引擎，旨在解决开发者在多服务并行开发时的端口管理混乱问题。

**核心痛点**：当你同时运行前端（3000）、后端API（8080）、数据库管理（5432）、文档服务（4000）等多个本地服务时，记忆端口号既低效又容易出错。

**解决方案**：LocalBridge 将 `localhost:3000` 转换为 `myapp.localhost`，让你用语义化域名替代端口号，告别端口记忆烦恼。

**差异化亮点**：
- 🎯 **零外部依赖** — 纯Python标准库实现，无需安装任何第三方包
- 🖥️ **内置TUI仪表盘** — 实时查看流量、请求日志、服务状态
- 🔍 **智能端口发现** — 自动扫描并识别本地运行的开发服务
- 📊 **流量统计分析** — 请求计数、响应时间、流量统计、错误追踪
- 🎬 **请求录制回放** — 记录HTTP请求用于调试和测试
- 🌐 **Web管理面板** — 浏览器访问即可查看路由状态和请求日志

### 繁體中文

**LocalBridge** 是一款輕量級本地開發域名智慧路由引擎，旨在解決開發者在多服務並行開發時的連接埠管理混亂問題。

**核心痛點**：當你同時運行前端（3000）、後端API（8080）、資料庫管理（5432）、文件服務（4000）等多個本地服務時，記憶連接埠號既低效又容易出錯。

**解決方案**：LocalBridge 將 `localhost:3000` 轉換為 `myapp.localhost`，讓你用語義化域名替代連接埠號，告別連接埠記憶煩惱。

**差異化亮點**：
- 🎯 **零外部依賴** — 純Python標準庫實現，無需安裝任何第三方套件
- 🖥️ **內建TUI儀表盤** — 即時查看流量、請求日誌、服務狀態
- 🔍 **智慧連接埠發現** — 自動掃描並識別本地運行的開發服務
- 📊 **流量統計分析** — 請求計數、回應時間、流量統計、錯誤追蹤
- 🎬 **請求錄製回放** — 記錄HTTP請求用於除錯和測試
- 🌐 **Web管理面板** — 瀏覽器存取即可查看路由狀態和請求日誌

### English

**LocalBridge** is a lightweight local development domain intelligent routing engine designed to solve the chaos of port management when running multiple services concurrently.

**The Problem**: When you're running frontend (3000), backend API (8080), database admin (5432), docs (4000), and other local services simultaneously, remembering port numbers is both inefficient and error-prone.

**The Solution**: LocalBridge maps `localhost:3000` to `myapp.localhost`, replacing port numbers with semantic domain names — never memorize ports again.

**Key Differentiators**:
- 🎯 **Zero External Dependencies** — Pure Python standard library, no third-party packages needed
- 🖥️ **Built-in TUI Dashboard** — Real-time traffic, request logs, and service status monitoring
- 🔍 **Smart Port Discovery** — Automatically scans and identifies running development services
- 📊 **Traffic Analytics** — Request counting, response times, traffic stats, error tracking
- 🎬 **Request Recording & Replay** — Record HTTP requests for debugging and testing
- 🌐 **Web Management Panel** — Browser-based dashboard for route status and request logs

---

## ✨ 核心特性 | Core Features

| Feature | Description |
|---------|-------------|
| 🌐 **DNS Proxy** | 本地DNS代理，拦截.localhost域名解析请求 |
| 🔗 **HTTP Reverse Proxy** | HTTP反向代理，基于域名路由到目标服务 |
| 🔍 **Auto Discovery** | 智能端口扫描，自动发现运行中的开发服务 |
| 📊 **Traffic Analytics** | 实时流量统计、响应时间分析、错误追踪 |
| 🖥️ **TUI Dashboard** | 终端交互式仪表盘，实时监控所有服务状态 |
| 🌐 **Web Dashboard** | 浏览器管理面板，可视化路由和请求日志 |
| 🎬 **Request Recording** | HTTP请求录制与回放，调试利器 |
| 📝 **Config Management** | YAML/JSON配置文件，项目级路由管理 |
| 📤 **Log Export** | 请求日志导出为JSON格式 |
| 🚀 **Zero Dependencies** | 纯Python标准库，开箱即用 |

---

## 🚀 快速开始 | Quick Start

### 环境要求 | Requirements

- **Python 3.8+** （无需任何第三方依赖）
- **操作系统**：Windows / macOS / Linux
- **（可选）管理员权限**：DNS代理需要绑定53端口（可使用其他端口替代）

### 安装 | Installation

```bash
# 方式一：pip安装（推荐）
pip install git+https://github.com/gitstq/LocalBridge.git

# 方式二：从源码安装
git clone https://github.com/gitstq/LocalBridge.git
cd LocalBridge
pip install -e .

# 方式三：直接运行（无需安装）
git clone https://github.com/gitstq/LocalBridge.git
cd LocalBridge
python -m localbridge --help
```

### 基本使用 | Basic Usage

```bash
# 1. 添加路由规则
localbridge add myapp 3000              # myapp.localhost -> localhost:3000
localbridge add api 8080 --protocol https  # api.localhost -> https://localhost:8080
localbridge add admin 5432 --description "Database Admin"  # 带描述

# 2. 查看所有路由
localbridge list

# 3. 启动 LocalBridge（DNS + HTTP代理 + Web仪表盘）
localbridge start

# 4. 启动并自动发现服务
localbridge start --discover

# 5. 仅启动HTTP代理（无需管理员权限）
localbridge start --no-dns --http-port 8080

# 6. 扫描本地开发服务
localbridge discover

# 7. 查看流量统计
localbridge stats

# 8. 启动TUI交互式仪表盘
localbridge dashboard

# 9. 导出请求日志
localbridge export -o logs.json

# 10. 保存当前配置
localbridge save
```

### 配置文件 | Configuration

在项目根目录创建 `.localbridge.json`：

```json
{
  "port": 53,
  "http_port": 80,
  "tld": "localhost",
  "auto_discover": true,
  "discover_ports": [3000, 3001, 4000, 5000, 5173, 5174, 8000, 8080, 8443, 9000, 9090],
  "log_requests": true,
  "stats_enabled": true,
  "routes": [
    {
      "subdomain": "myapp",
      "port": 3000,
      "host": "127.0.0.1",
      "protocol": "http",
      "description": "My React Application"
    },
    {
      "subdomain": "api",
      "port": 8080,
      "protocol": "https",
      "description": "Backend API Server"
    }
  ]
}
```

---

## 📖 详细使用指南 | Detailed Guide

### 场景一：前端开发 | Frontend Development

```bash
# 启动Vite开发服务器（默认5173端口）
npm run dev

# 在另一个终端，添加路由并启动LocalBridge
localbridge add vite-app 5173
localbridge start --no-dns --http-port 8080

# 现在可以通过 http://vite-app.localhost:8080 访问
```

### 场景二：全栈开发 | Full-Stack Development

```bash
# 启动多个服务
localbridge add frontend 3000    # React前端
localbridge add backend 8000     # FastAPI后端
localbridge add db-admin 5432    # pgAdmin
localbridge add docs 4000        # 文档服务

# 一键启动
localbridge start --discover

# 访问：
# http://frontend.localhost  → React前端
# http://backend.localhost   → FastAPI后端
# http://db-admin.localhost  → pgAdmin
# http://docs.localhost      → 文档服务
```

### 场景三：自动发现 | Auto Discovery

```bash
# 自动扫描常见开发端口并添加路由
localbridge discover

# 启动时自动发现
localbridge start --discover
```

### 场景四：流量分析 | Traffic Analysis

```bash
# 查看统计信息
localbridge stats

# 启动TUI仪表盘实时监控
localbridge dashboard

# 导出日志用于分析
localbridge export -o traffic-logs.json
```

---

## 💡 设计思路与迭代规划 | Design & Roadmap

### 设计理念 | Design Philosophy

1. **零依赖原则**：使用纯Python标准库实现，确保在任何Python 3.8+环境中开箱即用
2. **约定优于配置**：智能识别常见开发服务，减少手动配置
3. **渐进式功能**：DNS代理为可选功能，HTTP代理可独立运行
4. **开发者友好**：清晰的CLI输出、丰富的文档、直观的仪表盘

### 技术选型 | Tech Stack

| Component | Technology | Reason |
|-----------|-----------|--------|
| DNS Proxy | `socket` + `threading` | 标准库，轻量高效 |
| HTTP Proxy | `http.server` + `urllib` | 标准库，零依赖 |
| TUI Dashboard | `curses` | 标准库，跨平台终端UI |
| Config | JSON/YAML | 人类可读，易于版本控制 |
| Port Scanner | `socket` | 标准库，快速可靠 |

### 迭代规划 | Roadmap

- [ ] **v1.1** — HTTPS代理支持、WebSocket代理
- [ ] **v1.2** — Docker/K8s服务发现集成
- [ ] **v1.3** — 团队协作配置共享
- [ ] **v1.4** — 插件系统（自定义中间件）
- [ ] **v2.0** — GUI桌面应用（基于Web技术）

---

## 📦 打包与部署 | Packaging & Deployment

### 作为Python包安装

```bash
pip install git+https://github.com/gitstq/LocalBridge.git
```

### 从源码运行

```bash
git clone https://github.com/gitstq/LocalBridge.git
cd LocalBridge
python -m localbridge start
```

### 系统服务（Linux systemd）

```ini
# /etc/systemd/system/localbridge.service
[Unit]
Description=LocalBridge Domain Router
After=network.target

[Service]
Type=simple
User=developer
ExecStart=/usr/bin/localbridge start --no-dns --http-port 80
Restart=on-failure

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable localbridge
sudo systemctl start localbridge
```

---

## 🤝 贡献指南 | Contributing

我们欢迎所有形式的贡献！请遵循以下步骤：

1. **Fork** 本仓库
2. 创建功能分支：`git checkout -b feat/amazing-feature`
3. 提交更改：`git commit -m 'feat: add amazing feature'`
4. 推送分支：`git push origin feat/amazing-feature`
5. 提交 **Pull Request**

### 提交规范 | Commit Convention

遵循 [Conventional Commits](https://www.conventionalcommits.org/) 规范：

- `feat:` 新增功能
- `fix:` 修复问题
- `docs:` 文档更新
- `refactor:` 代码重构
- `test:` 测试相关
- `chore:` 构建/工具变更

### Issue反馈 | Bug Reports

请使用 [GitHub Issues](https://github.com/gitstq/LocalBridge/issues) 提交Bug报告或功能建议，包含以下信息：

- 操作系统及版本
- Python版本
- 复现步骤
- 期望行为与实际行为

---

## 📄 开源协议 | License

本项目基于 [MIT License](https://opensource.org/licenses/MIT) 开源。

```
MIT License

Copyright (c) 2025 LobsterDev

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction...
```

---

<p align="center">
  Built with ❤️ by <a href="https://github.com/gitstq">LobsterDev</a>
</p>
