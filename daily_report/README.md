# 网页监控变更摘要日报（daily_report）

一个轻量、可独立运行的 Python 模块，用于读取 changedetection 类工具导出的监控快照 JSON，按规则筛选「当天有变更」的条目，生成结构化的 Markdown 日报，并可选择性地通过 Webhook 推送。

## 特性

- 零第三方依赖，仅使用 Python 3 标准库
- 规则解析与摘要渲染分离，便于被 CLI、定时任务或其他模块复用
- 支持按「变更状态」「必填标签」「标题关键词」组合筛选
- 输出结构化 Markdown 日报
- 内置 Webhook POST 推送，网络失败时返回明确错误信息

## 目录结构

```
daily_report/
├── rules.py                       # 规则解析：读取 JSON、应用筛选配置
├── renderer.py                    # 摘要渲染：Markdown 生成与 Webhook 推送
├── cli.py                         # 命令行入口
├── examples/
│   └── sample_watches.json        # 示例输入
└── README.md
```

## 环境要求

- Python 3.7+
- 无需安装任何第三方依赖

## 快速开始

进入本模块目录：

```bash
cd daily_report
```

### 1. 生成日报（仅打印到终端）

```bash
python cli.py --input examples/sample_watches.json
```

### 2. 按标签和关键词筛选

只保留同时包含 `price` 和 `urgent` 标签、且标题中包含「商品」的变更：

```bash
python cli.py -i examples/sample_watches.json \
  --required-tags price,urgent \
  --title-keyword 商品
```

### 3. 生成并推送到 Webhook

```bash
python cli.py -i examples/sample_watches.json \
  --webhook-url https://your-webhook.example.com/endpoint
```

Webhook 会收到如下 JSON payload：

```json
{
  "title": "网页监控变更日报",
  "body": "# 网页监控变更日报\n...（完整 Markdown 正文）...",
  "count": 4,
  "generated_at": "2026-08-25T08:00:00+08:00"
}
```

## 命令行参数

| 参数 | 说明 | 是否必填 |
| --- | --- | --- |
| `-i`, `--input` | 输入的监控快照 JSON 文件路径 | 是 |
| `--required-tags` | 必填标签，多个用逗号分隔，如 `price,urgent` | 否 |
| `--title-keyword` | 标题关键词过滤（大小写不敏感） | 否 |
| `--webhook-url` | Webhook 推送地址，提供后会尝试 POST | 否 |
| `--title` | 日报标题，默认「网页监控变更日报」 | 否 |
| `--timeout` | Webhook 请求超时秒数，默认 10 | 否 |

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

## 作为库使用

```python
from rules import load_watches, filter_watches, FilterConfig
from renderer import render_markdown, push_to_webhook

data = load_watches("examples/sample_watches.json")
config = FilterConfig(required_tags=["price"], title_keyword="商品")
hits = filter_watches(data["watches"], config)

md = render_markdown(hits, generated_at=data.get("generated_at"))
print(md)

result = push_to_webhook("https://hooks.example.com/xxx", hits)
print(result["ok"], result["error"])
```

## 错误处理

- 输入文件不存在：打印明确错误并以退出码 `1` 退出
- JSON 格式非法或缺少 `watches` 字段：打印错误并以退出码 `1` 退出
- Webhook 推送失败：打印 HTTP 状态码与响应片段，以退出码 `2` 退出
