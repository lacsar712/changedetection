# Changedetection — 网页变更监控

自托管的网页内容变更检测与通知系统。支持价格/库存监控、视觉选择器、条件触发，以及 Discord / Email / Slack / Telegram / Webhook 等多种通知渠道。

本仓库为私有部署精简版，基于本地 `Dockerfile` 构建，可通过 **Docker Desktop** 一键启动。

---

## ✨ 核心特性

- 🔍 **网页变更检测**：定时抓取页面，对比内容差异并告警
- 🛒 **价格 / 库存监控**：针对商品页的补货与价格变动提醒
- 🎯 **过滤与定位**：CSS / XPath / JSONPath / jq，可精确监控页面片段
- 🔔 **多通道通知**：依托 Apprise，支持邮件、即时通讯与自定义 Webhook
- 💾 **本地持久化**：数据写入 Docker Volume，容器重启不丢配置与历史

---

## 📂 项目结构

```text
changedetection/
├── changedetectionio/     # 应用核心（Flask 后端 + 前端资源）
├── docs/
│   └── api-spec.yaml      # OpenAPI 规范（运行时依赖）
├── changedetection.py     # 启动入口
├── docker-entrypoint.sh   # 容器入口（可选 EXTRA_PACKAGES）
├── requirements.txt       # Python 依赖
├── Dockerfile             # 镜像构建定义
└── docker-compose.yml     # 一键编排配置
```

---

## 🚀 启动指引

请先安装并启动 [Docker Desktop](https://www.docker.com/products/docker-desktop/)。

### 1. 一键编译并拉起服务

```bash
# 1. 切换至项目根目录
cd changedetection

# 2. 一键构建并后台启动
docker-compose up -d --build
```

> 若本机已安装较新 Docker CLI，也可使用：`docker compose up -d --build`

### 2. 访问应用

构建完成后，在浏览器打开：

👉 [http://localhost:5000](http://localhost:5000)

首次访问会提示设置管理员密码，设置后即可登录使用。

### 3. 常用运维命令

```bash
# 查看日志
docker-compose logs -f changedetection

# 停止服务
docker-compose down

# 停止并删除数据卷（会清空监控配置与历史，慎用）
docker-compose down -v
```

---

## 🛠 技术说明

| 组件 | 说明 |
|------|------|
| 后端 | Python / Flask |
| 抓取 | 内置 HTTP 抓取；可选 Playwright / Selenium（需额外浏览器容器） |
| 存储 | `/datastore` 目录（由 Docker Volume `changedetection-data` 挂载） |
| 默认端口 | `5000` |

当前 `docker-compose.yml` 为最小可用配置（纯 HTTP 抓取）。若需完整 Chrome / JavaScript 渲染与 Visual Selector，可自行扩展 Playwright / Sockpuppet 浏览器服务。

---

## 📄 许可

本项目基于上游 [changedetection.io](https://github.com/dgtlmoon/changedetection.io)（Apache-2.0）精简整理，仅供私有部署与演示使用。详见 `LICENSE`。
