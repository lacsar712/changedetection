"""摘要渲染模块。

职责：
1. 把命中条目列表渲染为 Markdown 日报文本；
2. 组装 Webhook 请求 payload（title / body / count）；
3. 通过 HTTP POST 把日报推送到指定 Webhook URL。

只依赖 Python 标准库（urllib），网络失败抛出 WebhookError，不静默吞掉异常。
"""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any, Dict, List, Optional
from urllib import error as urllib_error
from urllib import request as urllib_request


DEFAULT_TITLE = "网页监控变更日报"


class WebhookError(Exception):
    """Webhook 推送失败，消息可读、包含失败原因。"""


def _now_string() -> str:
    """当前本地时间字符串，作为快照缺少 generated_at 时的兜底。"""
    return datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S%z")


def render_markdown(
    matched: List[Dict[str, Any]],
    generated_at: Optional[str] = None,
    title: str = DEFAULT_TITLE,
) -> str:
    """把命中列表渲染为 Markdown 日报。

    包含：标题、生成时间、命中条数、每条记录的标题/URL/变更摘要/标签（及最后检查时间）。
    空列表时输出“无命中”提示，而不是报错。
    """
    lines: List[str] = [f"# {title}", ""]
    lines.append(f"- 生成时间：{generated_at or _now_string()}")
    lines.append(f"- 命中条数：{len(matched)}")
    lines.append("")

    if not matched:
        lines.append("> 今日没有符合筛选条件的变更记录。")
        lines.append("")
        return "\n".join(lines)

    for index, watch in enumerate(matched, start=1):
        watch_title = str(watch.get("title") or "(无标题)")
        lines.append(f"## {index}. {watch_title}")
        lines.append("")
        lines.append(f"- URL：{watch.get('url') or '(未提供)'}")

        summary = watch.get("change_summary")
        lines.append(f"- 变更摘要：{summary if summary else '(无摘要)'}")

        tags = watch.get("tags")
        if isinstance(tags, list) and tags:
            lines.append(f"- 标签：{', '.join(str(t) for t in tags)}")
        else:
            lines.append("- 标签：(无)")

        last_checked = watch.get("last_checked")
        if last_checked:
            lines.append(f"- 最后检查：{last_checked}")
        lines.append("")

    return "\n".join(lines)


def build_webhook_payload(
    markdown: str,
    count: int,
    title: str = DEFAULT_TITLE,
) -> Dict[str, Any]:
    """组装 Webhook 请求体：至少包含 title、body、count 三个字段。"""
    return {
        "title": title,
        "body": markdown,
        "count": count,
    }


def send_webhook(
    webhook_url: str,
    payload: Dict[str, Any],
    timeout: float = 10.0,
) -> Dict[str, Any]:
    """把 payload 以 JSON 形式 POST 到 Webhook URL。

    成功返回 {"status": ..., "reason": ..., "body": ...}；
    HTTP 错误 / 网络错误 / 超时统一抛出 WebhookError，错误信息可读，不静默吞异常。
    """
    if not webhook_url or not isinstance(webhook_url, str):
        raise WebhookError("Webhook URL 为空或非法")

    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib_request.Request(
        webhook_url,
        data=body,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )

    try:
        with urllib_request.urlopen(req, timeout=timeout) as resp:
            resp_body = resp.read().decode("utf-8", errors="replace")
            return {
                "status": resp.status,
                "reason": resp.reason,
                "body": resp_body[:500],
            }
    except urllib_error.HTTPError as exc:
        # 服务器可达但返回 4xx/5xx
        raise WebhookError(f"Webhook 服务器返回错误：HTTP {exc.code} {exc.reason}") from exc
    except urllib_error.URLError as exc:
        # DNS 失败、连接被拒、超时等
        raise WebhookError(f"Webhook 网络请求失败：{exc.reason}") from exc
    except OSError as exc:
        raise WebhookError(f"Webhook 请求发生网络错误：{exc}") from exc
