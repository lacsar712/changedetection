"""摘要渲染模块。

职责：
1. 把命中的监控条目列表渲染为 Markdown 日报文本；
2. 组装用于 Webhook 推送的 JSON payload；
3. 提供实际的 Webhook 推送函数（仅用标准库 urllib）。

本模块仅使用 Python 标准库，可独立引用。
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from datetime import datetime
from typing import Any, Dict, List, Optional


DEFAULT_TITLE = "网页监控变更摘要日报"


class PushError(Exception):
    """Webhook 推送阶段的可读错误。"""


def render_markdown(
    hits: List[Dict[str, Any]],
    generated_at: Optional[str] = None,
    title: str = DEFAULT_TITLE,
) -> str:
    """把命中列表渲染为 Markdown 文本。

    生成内容包含：标题、生成时间、命中条数，以及每条记录的
    标题 / URL / 变更摘要 / 标签。空列表时给出友好提示。
    """
    if not generated_at:
        generated_at = datetime.now().astimezone().isoformat()

    lines: List[str] = []
    lines.append(f"# {title}")
    lines.append("")
    lines.append(f"- 生成时间：{generated_at}")
    lines.append(f"- 命中条数：{len(hits)}")
    lines.append("")

    if not hits:
        lines.append("> 今日没有符合条件的变更记录。")
        lines.append("")
        return "\n".join(lines)

    for idx, w in enumerate(hits, start=1):
        title_text = w.get("title") or "(无标题)"
        url = w.get("url") or ""
        summary = w.get("change_summary") or "(无变更摘要)"
        tags = w.get("tags") or []
        tags_text = "、".join(tags) if tags else "(无标签)"

        lines.append(f"## {idx}. {title_text}")
        if url:
            lines.append(f"- 链接：[{url}]({url})")
        else:
            lines.append("- 链接：(无)")
        lines.append(f"- 变更摘要：{summary}")
        lines.append(f"- 标签：{tags_text}")
        if w.get("last_checked"):
            lines.append(f"- 最后检查时间：{w['last_checked']}")
        lines.append("")

    return "\n".join(lines)


def build_payload(
    body: str,
    hits: List[Dict[str, Any]],
    title: str = DEFAULT_TITLE,
) -> Dict[str, Any]:
    """组装 Webhook payload，至少包含 title / body / count 字段。"""
    return {
        "title": title,
        "body": body,
        "count": len(hits),
    }


def push_to_webhook(webhook_url: str, payload: Dict[str, Any], timeout: int = 10) -> int:
    """将 payload 以 JSON 形式 POST 到 Webhook URL。

    成功返回 HTTP 状态码；网络 / HTTP 失败时抛出 PushError，
    绝不静默吞掉异常。
    """
    if not webhook_url:
        raise PushError("未提供 webhook_url")

    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        webhook_url,
        data=data,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=timeout) as resp:
            status = getattr(resp, "status", None) or resp.getcode()
            return int(status)
    except urllib.error.HTTPError as exc:
        # 服务端返回了错误状态码
        raise PushError(f"Webhook 推送失败：HTTP {exc.code} {exc.reason}") from exc
    except urllib.error.URLError as exc:
        # 网络层错误（DNS / 连接 / 超时等）
        raise PushError(f"Webhook 推送失败：无法连接（{exc.reason}）") from exc
    except OSError as exc:
        raise PushError(f"Webhook 推送失败：{exc}") from exc
