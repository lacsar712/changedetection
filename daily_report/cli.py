"""
cli.py - 命令行入口

用法示例：
    python cli.py --input examples/sample_watches.json
    python cli.py -i data.json --required-tags price,urgent --title-keyword 商品
    python cli.py -i data.json --webhook-url https://hooks.example.com/xxx
"""

import argparse
import sys
from typing import List, Optional

from rules import FilterConfig, filter_watches, load_watches
from renderer import push_to_webhook, render_markdown


def _parse_tags(tag_str: Optional[str]) -> List[str]:
    """将逗号分隔的标签字符串解析为列表。"""
    if not tag_str:
        return []
    return [t.strip() for t in tag_str.split(",") if t.strip()]


def build_parser() -> argparse.ArgumentParser:
    """构建命令行参数解析器。"""
    parser = argparse.ArgumentParser(
        prog="daily_report",
        description="网页监控变更摘要日报生成工具",
    )
    parser.add_argument(
        "-i", "--input",
        required=True,
        help="输入的监控快照 JSON 文件路径",
    )
    parser.add_argument(
        "--required-tags",
        default=None,
        help="必填标签，多个标签用逗号分隔，例如: price,urgent",
    )
    parser.add_argument(
        "--title-keyword",
        default=None,
        help="标题关键词过滤（大小写不敏感）",
    )
    parser.add_argument(
        "--webhook-url",
        default=None,
        help="可选：Webhook 推送地址，提供后会尝试 POST 日报",
    )
    parser.add_argument(
        "--title",
        default="网页监控变更日报",
        help="日报标题（默认：网页监控变更日报）",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=10,
        help="Webhook 请求超时秒数（默认：10）",
    )
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    """CLI 主函数，返回进程退出码。"""
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        data = load_watches(args.input)
    except (FileNotFoundError, ValueError) as e:
        print(f"[错误] 读取输入文件失败: {e}", file=sys.stderr)
        return 1

    watches = data.get("watches", [])
    generated_at = data.get("generated_at")

    config = FilterConfig(
        required_tags=_parse_tags(args.required_tags),
        title_keyword=args.title_keyword,
        only_changed=True,
    )

    hits = filter_watches(watches, config)
    markdown = render_markdown(hits, generated_at=generated_at, title=args.title)

    print(markdown)

    if args.webhook_url:
        print("---", file=sys.stderr)
        print(f"正在推送到 Webhook: {args.webhook_url}", file=sys.stderr)
        result = push_to_webhook(
            args.webhook_url,
            hits,
            generated_at=generated_at,
            title=args.title,
            timeout=args.timeout,
        )
        if result["ok"]:
            print(
                f"[成功] Webhook 推送完成，状态码: {result['status_code']}",
                file=sys.stderr,
            )
            return 0
        else:
            print(
                f"[失败] Webhook 推送失败: {result.get('error')} "
                f"(状态码: {result.get('status_code')})",
                file=sys.stderr,
            )
            if result.get("response"):
                print(f"响应内容: {result['response'][:500]}", file=sys.stderr)
            return 2

    return 0


if __name__ == "__main__":
    sys.exit(main())
