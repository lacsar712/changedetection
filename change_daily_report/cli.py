"""CLI 入口。

用法示例：
    python cli.py --input examples/sample_input.json
    python cli.py --input examples/sample_input.json --required-tags price,urgent
    python cli.py --input examples/sample_input.json --title-keyword 商品
    python cli.py --input examples/sample_input.json --config examples/config.json
    python cli.py --input examples/sample_input.json --webhook-url https://example.com/hook

命令行参数优先级高于 --config 文件中的同名配置。
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any, Dict

from render import DEFAULT_TITLE, build_payload, push_to_webhook, render_markdown, PushError
from rules import FilterConfig, RuleError, apply_rules, load_snapshot


def _load_config_file(path: str) -> Dict[str, Any]:
    """读取可选的 JSON 配置文件。"""
    if not os.path.exists(path):
        raise RuleError(f"配置文件不存在：{path}")
    try:
        with open(path, "r", encoding="utf-8") as fp:
            data = json.load(fp)
    except json.JSONDecodeError as exc:
        raise RuleError(f"配置文件不是合法 JSON：{path}（{exc}）") from exc
    if not isinstance(data, dict):
        raise RuleError("配置文件顶层结构必须是对象")
    return data


def _build_config(args: argparse.Namespace) -> FilterConfig:
    """合并配置文件与命令行参数，命令行优先。"""
    raw: Dict[str, Any] = {}
    if args.config:
        raw.update(_load_config_file(args.config))

    if args.required_tags is not None:
        raw["required_tags"] = [t.strip() for t in args.required_tags.split(",") if t.strip()]
    if args.title_keyword is not None:
        raw["title_keyword"] = args.title_keyword

    return FilterConfig.from_dict(raw)


def _parse_args(argv) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="网页监控变更摘要日报生成器",
    )
    parser.add_argument("--input", "-i", required=True, help="输入快照 JSON 文件路径")
    parser.add_argument("--config", "-c", help="可选 JSON 配置文件路径")
    parser.add_argument("--required-tags", help="必需标签，逗号分隔（AND 关系）")
    parser.add_argument("--title-keyword", help="标题关键词（大小写不敏感）")
    parser.add_argument("--webhook-url", help="可选 Webhook 推送地址")
    parser.add_argument("--title", default=DEFAULT_TITLE, help="日报标题")
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = _parse_args(argv if argv is not None else sys.argv[1:])

    try:
        config = _build_config(args)
        snapshot = load_snapshot(args.input)
        hits = apply_rules(snapshot, config)
    except RuleError as exc:
        print(f"[错误] {exc}", file=sys.stderr)
        return 2

    generated_at = snapshot.get("generated_at")
    body = render_markdown(hits, generated_at=generated_at, title=args.title)

    # 在终端打印 Markdown 日报
    print(body)

    # 若提供了 webhook_url 则尝试推送
    if args.webhook_url:
        payload = build_payload(body, hits, title=args.title)
        try:
            status = push_to_webhook(args.webhook_url, payload)
            print(f"\n[推送成功] Webhook 返回 HTTP {status}", file=sys.stderr)
        except PushError as exc:
            print(f"\n[推送失败] {exc}", file=sys.stderr)
            return 3

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
