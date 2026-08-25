"""CLI 入口。

用法示例：
    python cli.py examples/sample_watches.json
    python cli.py examples/sample_watches.json --required-tags price,urgent
    python cli.py examples/sample_watches.json --title-keyword 商品
    python cli.py examples/sample_watches.json --webhook-url https://example.com/hook
    python cli.py examples/sample_watches.json --config examples/sample_config.json

也支持作为模块运行：python -m cli（在模块目录内）。
退出码：0 成功；2 输入/配置错误；3 Webhook 推送失败。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# 同时支持“直接运行脚本”和“作为包导入”两种方式
try:
    from rules import FilterConfig, RuleError, filter_watches, load_snapshot
    from report import (
        DEFAULT_TITLE,
        WebhookError,
        build_webhook_payload,
        render_markdown,
        send_webhook,
    )
except ImportError:  # pragma: no cover - 作为包被导入时的兜底
    from .rules import FilterConfig, RuleError, filter_watches, load_snapshot
    from .report import (
        DEFAULT_TITLE,
        WebhookError,
        build_webhook_payload,
        render_markdown,
        send_webhook,
    )


def _parse_tags(raw: str) -> List[str]:
    """把逗号分隔的标签字符串解析为列表，自动去空白与空项。"""
    return [tag.strip() for tag in raw.split(",") if tag.strip()]


def build_parser() -> argparse.ArgumentParser:
    """构造命令行参数解析器。"""
    parser = argparse.ArgumentParser(
        prog="change-daily-report",
        description="网页监控变更摘要日报：读取监控快照 JSON，筛选当天变更并生成 Markdown 日报。",
    )
    parser.add_argument("input", help="监控快照 JSON 文件路径")
    parser.add_argument(
        "--required-tags",
        default=None,
        help="必须同时包含的标签，逗号分隔，例如 'price,urgent'；不填表示不限制",
    )
    parser.add_argument(
        "--title-keyword",
        default=None,
        help="标题关键词（大小写不敏感）；不填表示不限制",
    )
    parser.add_argument(
        "--webhook-url",
        default=None,
        help="可选：日报 Markdown 推送的 Webhook 地址（POST JSON）",
    )
    parser.add_argument(
        "--config",
        default=None,
        help="可选：JSON 配置文件，可含 required_tags / title_keyword / webhook_url；"
        "命令行参数优先级高于配置文件",
    )
    return parser


def _load_config_file(path: str) -> Dict[str, Any]:
    """读取并校验 JSON 配置文件。"""
    p = Path(path)
    if not p.exists():
        raise RuleError(f"配置文件不存在：{p}")
    try:
        data = json.loads(p.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        raise RuleError(f"配置文件 JSON 解析失败：{p}（{exc.msg}）") from exc
    if not isinstance(data, dict):
        raise RuleError("配置文件根节点必须是 JSON 对象")
    return data


def resolve_config(args: argparse.Namespace) -> Tuple[FilterConfig, Optional[str]]:
    """合并配置文件与命令行参数（命令行优先），返回筛选配置与 Webhook 地址。"""
    file_cfg: Dict[str, Any] = {}
    if args.config:
        file_cfg = _load_config_file(args.config)

    # required_tags：命令行字符串 > 配置文件（数组或逗号分隔字符串）
    if args.required_tags is not None:
        required_tags = _parse_tags(args.required_tags)
    else:
        raw_tags = file_cfg.get("required_tags") or []
        if isinstance(raw_tags, str):
            required_tags = _parse_tags(raw_tags)
        elif isinstance(raw_tags, list):
            required_tags = [str(t).strip() for t in raw_tags if str(t).strip()]
        else:
            raise RuleError("配置项 required_tags 必须是数组或逗号分隔字符串")

    title_keyword = (
        args.title_keyword
        if args.title_keyword is not None
        else file_cfg.get("title_keyword")
    )
    webhook_url = args.webhook_url or file_cfg.get("webhook_url")

    config = FilterConfig(required_tags=required_tags, title_keyword=title_keyword)
    return config, webhook_url


def main(argv: Optional[List[str]] = None) -> int:
    """CLI 主流程：读取快照 -> 筛选 -> 打印 Markdown -> 可选推送。"""
    args = build_parser().parse_args(argv)

    try:
        config, webhook_url = resolve_config(args)
        snapshot = load_snapshot(args.input)
        matched = filter_watches(snapshot.watches, config)
        markdown = render_markdown(matched, generated_at=snapshot.generated_at)
    except RuleError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2

    # 日报正文打印到标准输出，便于管道/重定向；日志信息走标准错误
    print(markdown)

    if webhook_url:
        payload = build_webhook_payload(markdown, count=len(matched), title=DEFAULT_TITLE)
        try:
            result = send_webhook(webhook_url, payload)
        except WebhookError as exc:
            print(f"推送失败：{exc}", file=sys.stderr)
            return 3
        print(
            f"[webhook] 推送成功：HTTP {result['status']} {result['reason']}",
            file=sys.stderr,
        )

    return 0


if __name__ == "__main__":
    sys.exit(main())
