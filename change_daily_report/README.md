# 网页监控变更摘要日报（change-daily-report）

一个轻量、可独立运行的 Python 模块：读取本地监控快照 JSON，按规则筛选“当天有变更”的条目，
生成结构化 Markdown 日报，并可选择通过 Webhook 推送。可被 CLI 或定时任务（cron / 计划任务）调用。

## 依赖

- Python 3.8+
- **仅使用标准库**（`json`、`argparse`、`urllib`、`dataclasses` 等），无需安装任何第三方依赖。

## 文件结构

| 文件 | 职责 |
| --- | --- |
| `rules.py` | 规则解析：读取/校验快照 JSON（`load_snapshot`）、按配置筛选命中条目（`filter_watches`） |
| `report.py` | 摘要渲染：Markdown 日报渲染（`render_markdown`）、Webhook payload 组装与推送（`build_webhook_payload` / `send_webhook`） |
| `cli.py` | CLI 入口，串联上述两个模块 |
| `examples/sample_watches.json` | 示例输入快照（含变更/未变更/缺字段等多种条目） |
| `examples/sample_config.json` | 示例筛选配置 |

## 快速开始

```bash
# 1) 最基本用法：终端打印 Markdown 日报
python cli.py examples/sample_watches.json

# 2) 只看同时带 price 和 urgent 标签的变更
python cli.py examples/sample_watches.json --required-tags price,urgent

# 3) 标题包含“商品”关键词（大小写不敏感）
python cli.py examples/sample_watches.json --title-keyword 商品

# 4) 使用配置文件（命令行参数优先级高于配置文件）
python cli.py examples/sample_watches.json --config examples/sample_config.json

# 5) 生成日报并推送到 Webhook（POST JSON：{"title", "body", "count"}）
python cli.py examples/sample_watches.json --webhook-url https://your-webhook.example.com/hook

# 6) 日报保存到文件（正文走 stdout，日志/错误走 stderr）
python cli.py examples/sample_watches.json > daily.md
```

## 输入文件格式

```json
{
  "generated_at": "2026-08-25T08:00:00+08:00",
  "watches": [
    {
      "id": "w-001",
      "title": "示例商品页",
      "url": "https://example.com/item/1",
      "changed": true,
      "change_summary": "价格由 199 变为 179",
      "tags": ["price", "urgent"],
      "last_checked": "2026-08-25T07:55:00+08:00"
    }
  ]
}
```

筛选规则（均可通过 `--config` JSON 或命令行参数传入）：

- 仅保留 `changed == true` 的条目；
- `required_tags`：条目标签必须**同时包含**全部指定标签（AND 语义）；
- `title_keyword`：标题需包含该关键词，大小写不敏感。

## 作为库调用

```python
from rules import load_snapshot, filter_watches, FilterConfig
from report import render_markdown, build_webhook_payload, send_webhook

snapshot = load_snapshot("snapshot.json")
matched = filter_watches(snapshot.watches, FilterConfig(required_tags=["price"]))
markdown = render_markdown(matched, generated_at=snapshot.generated_at)

payload = build_webhook_payload(markdown, count=len(matched))
send_webhook("https://your-webhook.example.com/hook", payload)  # 失败抛 WebhookError
```

## 退出码与错误处理

| 退出码 | 含义 |
| --- | --- |
| 0 | 成功（含“命中 0 条”的情况） |
| 2 | 输入 / 配置错误（文件不存在、JSON 非法、结构不符等，错误信息打印到 stderr） |
| 3 | Webhook 推送失败（网络错误、超时、HTTP 4xx/5xx，不静默吞异常） |
