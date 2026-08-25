# -*- coding: utf-8 -*-
"""摘要渲染：把命中列表渲染为 Markdown 日报，并组装 Webhook payload。"""

from datetime import datetime, timezone, timedelta

# 东八区，示例数据使用 +08:00
_TZ_CN = timezone(timedelta(hours=8))


def render_markdown(hits, generated_at="", now=None):
    """把命中列表渲染为 Markdown 日报文本。空列表也会输出说明，避免空白。"""
    if now is None:
        now = datetime.now(_TZ_CN)
    lines = ["# 网页监控变更摘要日报", ""]
    lines.append("- 生成时间: %s" % now.strftime("%Y-%m-%d %H:%M:%S %z"))
    if generated_at:
        lines.append("- 快照时间: %s" % generated_at)
    lines.append("- 命中条数: %d" % len(hits))
    lines.append("")

    if not hits:
        lines.append("今日无命中变更。")
        return "\n".join(lines)

    lines.append("## 变更明细")
    lines.append("")
    for idx, e in enumerate(hits, 1):
        lines.append("### %d. %s" % (idx, e.title))
        lines.append("")
        lines.append("- URL: %s" % e.url)
        lines.append("- 变更摘要: %s" % (e.change_summary or "(无)"))
        tags = ", ".join(e.tags) if e.tags else "(无)"
        lines.append("- 标签: %s" % tags)
        if e.last_checked:
            lines.append("- 最近检查: %s" % e.last_checked)
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def build_webhook_payload(markdown_body, count, title=None, now=None):
    """组装 Webhook 请求体 dict，字段含 title、body、count。"""
    if now is None:
        now = datetime.now(_TZ_CN)
    if title is None:
        title = "网页监控变更摘要日报 %s" % now.strftime("%Y-%m-%d")
    return {
        "title": title,
        "body": markdown_body,
        "count": count,
    }
