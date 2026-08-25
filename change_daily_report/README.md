# 网页监控变更摘要日报模块

一个轻量、可独立运行的工具：读取本地一组监控快照记录（JSON），按规则筛选“当天有变更”的条目，生成结构化的 Markdown 日报摘要，并可选择通过 Webhook 推送。

可作为 changedetection 类产品的周边能力，供 CLI 或定时任务调用。

## 目录结构

```
change_daily_report/
├── rules.py                  # 规则解析：读取 JSON、应用筛选配置、得到命中列表
├── render.py                 # 摘要渲染：渲染 Markdown、组装 Webhook payload、推送
├── cli.py                    # CLI 入口：调用上面两个模块
├── examples/
│   ├── sample_input.json     # 示例输入
│   └── config.json           # 示例配置
└── README.md
```

## 依赖与安装

- 需要 **Python 3.7+**。
- **仅使用 Python 标准库**（`json`、`argparse`、`urllib`、`dataclasses` 等），无需安装任何第三方依赖。

克隆/拷贝本目录即可运行，无需 `pip install`。

## 快速运行

在 `change_daily_report/` 目录下执行：

```bash
# 1) 生成日报（仅打印到终端）
python cli.py --input examples/sample_input.json

# 2) 按标签筛选（必须同时包含 price 和 urgent）
python cli.py --input examples/sample_input.json --required-tags price,urgent

# 3) 按标题关键词筛选（大小写不敏感）
python cli.py --input examples/sample_input.json --title-keyword 商品

# 4) 使用配置文件
python cli.py --input examples/sample_input.json --config examples/config.json

# 5) 生成日报并推送到 Webhook
python cli.py --input examples/sample_input.json --webhook-url https://example.com/hook
```

> 命令行参数（如 `--required-tags`、`--title-keyword`）优先级高于 `--config` 文件中的同名配置。

## 筛选规则

1. 仅保留 `changed == true` 的条目（可通过配置 `require_changed` 关闭）；
2. 若配置了 `required_tags`，条目的 `tags` 必须**包含其中全部标签**（AND 关系）才入选；
3. 若配置了 `title_keyword`，`title` 需包含该关键词（大小写不敏感）。

配置文件字段示例（`examples/config.json`）：

```json
{
  "required_tags": ["price", "urgent"],
  "title_keyword": "",
  "require_changed": true
}
```

## 输入格式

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

## Webhook 推送

`render.push_to_webhook` 会将如下 payload 以 JSON 形式 `POST` 到指定 URL：

```json
{
  "title": "网页监控变更摘要日报",
  "body": "<Markdown 正文>",
  "count": 2
}
```

网络失败或服务端返回错误状态码时，会抛出 `PushError` 并返回明确的错误信息（不会静默吞掉异常）；CLI 遇到推送失败时以退出码 `3` 结束。

## 退出码

| 退出码 | 含义 |
| ------ | ---- |
| 0 | 成功 |
| 2 | 输入/配置错误（文件不存在、JSON 非法、缺字段等） |
| 3 | Webhook 推送失败 |

## 作为库调用

```python
from rules import FilterConfig, load_snapshot, apply_rules
from render import render_markdown, build_payload, push_to_webhook

snapshot = load_snapshot("examples/sample_input.json")
config = FilterConfig(required_tags=["price"], title_keyword="商品")
hits = apply_rules(snapshot, config)

body = render_markdown(hits, generated_at=snapshot.get("generated_at"))
payload = build_payload(body, hits)
# push_to_webhook("https://example.com/hook", payload)
```
