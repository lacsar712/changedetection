# 网页监控变更摘要日报

读取本地监控快照 JSON，按规则筛选当天有变更的条目，生成 Markdown 日报，可选推送到 Webhook。

## 环境要求

- Python 3.6+
- 仅使用标准库，无需安装第三方依赖

## 文件说明

- `rules.py` — 规则解析：读取 JSON、应用筛选配置、得到命中列表
- `render.py` — 摘要渲染：命中列表渲染为 Markdown / 组装 Webhook payload
- `cli.py` — CLI 入口
- `example_input.json` — 示例输入

## 运行示例

```bash
# 基础用法：打印全部变更日报
python cli.py example_input.json

# 带筛选条件：标签须同时含 price 和 urgent，标题含“商品”
python cli.py example_input.json --required-tags price,urgent --title-keyword 商品

# 推送到 Webhook
python cli.py example_input.json --webhook-url https://example.com/webhook
```

## 筛选规则

- 仅保留 `changed == true` 的条目；
- 配置了 `--required-tags` 时，条目的 `tags` 必须包含其中全部标签；
- 配置了 `--title-keyword` 时，`title` 需包含该关键词（大小写不敏感）。

## Webhook 推送

以 JSON POST，字段：`title`、`body`（Markdown 正文）、`count`（命中条数）。网络失败会输出明确错误信息，退出码为 2；输入文件错误退出码为 1。
