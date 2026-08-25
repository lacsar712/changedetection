# -*- coding: utf-8 -*-
"""CLI 入口：读取快照 -> 筛选 -> 打印 Markdown 日报 -> 可选 Webhook 推送。"""

import argparse
import json
import sys
import urllib.error
import urllib.request

from rules import FilterConfig, filter_watches
from render import build_webhook_payload, render_markdown


def push_webhook(webhook_url, payload, timeout=10):
    """将 payload 以 JSON POST 到 webhook_url。失败时抛出带明确信息的异常。"""
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        webhook_url,
        data=body,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status
    except urllib.error.HTTPError as e:
        raise RuntimeError("Webhook 推送失败: HTTP %d %s" % (e.code, e.reason))
    except urllib.error.URLError as e:
        raise RuntimeError("Webhook 推送失败: %s" % e.reason)
    except OSError as e:
        raise RuntimeError("Webhook 推送失败: %s" % e)


def main(argv=None):
    parser = argparse.ArgumentParser(description="网页监控变更摘要日报生成工具")
    parser.add_argument("input", help="监控快照 JSON 文件路径")
    parser.add_argument(
        "--required-tags",
        default="",
        help="必须包含的标签，多个用英文逗号分隔，如 price,urgent",
    )
    parser.add_argument("--title-keyword", default="", help="标题关键词（大小写不敏感）")
    parser.add_argument("--webhook-url", default="", help="可选，日报推送的 Webhook URL")
    args = parser.parse_args(argv)

    config = FilterConfig(
        required_tags=[t.strip() for t in args.required_tags.split(",") if t.strip()],
        title_keyword=args.title_keyword.strip(),
    )

    try:
        generated_at, hits = filter_watches(args.input, config)
    except ValueError as e:
        print("[错误] %s" % e, file=sys.stderr)
        return 1

    markdown = render_markdown(hits, generated_at)
    print(markdown)

    if args.webhook_url:
        payload = build_webhook_payload(markdown, len(hits))
        try:
            status = push_webhook(args.webhook_url, payload)
            print("[信息] Webhook 推送成功，HTTP 状态码: %d" % status)
        except RuntimeError as e:
            print("[错误] %s" % e, file=sys.stderr)
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
