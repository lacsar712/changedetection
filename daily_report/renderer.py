"""
renderer.py - 摘要渲染模块

负责将命中的监控条目列表渲染为 Markdown 日报，
以及组装 Webhook 推送所需的 JSON payload 并执行 POST 请求。
仅依赖 Python 标准库（urllib 用于 HTTP 请求）。
"""

import json
from datetime import datetime
from typing import Any, Dict, List, Optional
from urllib import error as urllib_error
from urllib import request as urllib_request


def _format_tags(tags: Any) -> str:
    """将标签列表格式化为 Markdown 行内代码片段。"""
    if not isinstance(tags, list) or not tags:
        return "_（无标签）_"
    return " ".join(f"`{str(t)}`" for t in tags)


def render_markdown(
    hits: List[Dict[str, Any]],
    generated_at: Optional[str] = None,
    title: str = "网页监控变更日报",
) -> str:
    """将命中条目渲染为 Markdown 日报文本。

    Args:
        hits: 命中筛选规则的监控条目列表。
        generated_at: 日报生成时间（ISO 8601 字符串）；为 None 时使用当前时间。
        title: 日报标题。

    Returns:
        完整的 Markdown 字符串。
    """
    if generated_at is None:
        generated_at = datetime.now().astimezone().isoformat(timespec="seconds")

    lines: List[str] = []
    lines.append(f"# {title}")
    lines.append("")
    lines.append(f"**生成时间：** {generated_at}")
    lines.append("")
    lines.append(f"**命中条数：** {len(hits)}")
    lines.append("")

    if not hits:
        lines.append("> 今天没有命中筛选规则的变更记录。")
        lines.append("")
        return "\n".join(lines)

    lines.append("---")
    lines.append("")

    for idx, watch in enumerate(hits, start=1):
        watch_title = watch.get("title", "（无标题）")
        url = watch.get("url", "")
        change_summary = watch.get("change_summary", "（无变更摘要）")
        tags = watch.get("tags")
        watch_id = watch.get("id", "")

        lines.append(f"## {idx}. {watch_title}")
        lines.append("")
        if watch_id:
            lines.append(f"- **ID：** `{watch_id}`")
        if url:
            lines.append(f"- **URL：** <{url}>")
        lines.append(f"- **变更摘要：** {change_summary}")
        lines.append(f"- **标签：** {_format_tags(tags)}")
        lines.append("")

    return "\n".join(lines)


def build_webhook_payload(
    hits: List[Dict[str, Any]],
    generated_at: Optional[str] = None,
    title: str = "网页监控变更日报",
) -> Dict[str, Any]:
    """组装 Webhook 推送所需的 JSON payload。

    Args:
        hits: 命中条目列表。
        generated_at: 生成时间。
        title: 日报标题。

    Returns:
        可被序列化为 JSON 的字典，至少包含 title、body、count 字段。
    """
    body = render_markdown(hits, generated_at=generated_at, title=title)
    return {
        "title": title,
        "body": body,
        "count": len(hits),
        "generated_at": generated_at or datetime.now().astimezone().isoformat(timespec="seconds"),
    }


def push_to_webhook(
    webhook_url: str,
    hits: List[Dict[str, Any]],
    generated_at: Optional[str] = None,
    title: str = "网页监控变更日报",
    timeout: int = 10,
) -> Dict[str, Any]:
    """将日报以 JSON 形式 POST 到指定 Webhook URL。

    Args:
        webhook_url: 目标 Webhook 地址。
        hits: 命中条目列表。
        generated_at: 生成时间。
        title: 日报标题。
        timeout: HTTP 请求超时秒数。

    Returns:
        包含推送结果信息的字典：
          { "ok": bool, "status_code": int|None, "response": str, "error": str|None }

    Raises:
        ValueError: webhook_url 为空。
        网络相关异常会被捕获并以返回值形式给出，不会静默吞掉。
    """
    if not webhook_url or not isinstance(webhook_url, str):
        raise ValueError("webhook_url 不能为空")

    payload = build_webhook_payload(hits, generated_at=generated_at, title=title)
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")

    req = urllib_request.Request(
        webhook_url,
        data=data,
        method="POST",
        headers={
            "Content-Type": "application/json; charset=utf-8",
            "User-Agent": "changedetection-daily-report/1.0",
        },
    )

    result: Dict[str, Any] = {
        "ok": False,
        "status_code": None,
        "response": "",
        "error": None,
    }

    try:
        with urllib_request.urlopen(req, timeout=timeout) as resp:
            status = resp.getcode()
            body_text = resp.read().decode("utf-8", errors="replace")
            result["status_code"] = status
            result["response"] = body_text
            result["ok"] = 200 <= status < 300
            if not result["ok"]:
                result["error"] = f"Webhook 返回非成功状态码: {status}"
    except urllib_error.HTTPError as e:
        result["status_code"] = e.code
        try:
            result["response"] = e.read().decode("utf-8", errors="replace")
        except Exception:
            result["response"] = ""
        result["error"] = f"HTTP 错误: {e.code} {e.reason}"
    except urllib_error.URLError as e:
        result["error"] = f"网络错误: {e.reason}"
    except Exception as e:
        result["error"] = f"未知错误: {type(e).__name__}: {e}"

    return result
