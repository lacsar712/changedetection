# -*- coding: utf-8 -*-
"""规则解析：读取监控快照 JSON，应用筛选配置，得到命中列表。"""

import json
from dataclasses import dataclass, field


@dataclass
class FilterConfig:
    """筛选配置。required_tags 为空表示不过滤标签；title_keyword 为空表示不过滤标题。"""

    required_tags: list = field(default_factory=list)
    title_keyword: str = ""


@dataclass
class WatchEntry:
    """一条监控快照记录。"""

    id: str
    title: str
    url: str
    changed: bool
    change_summary: str
    tags: list
    last_checked: str


def load_snapshot(file_path):
    """读取快照 JSON 文件，返回解析后的 dict。文件不存在或格式非法时抛出可读错误。"""
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        raise ValueError("输入文件不存在: %s" % file_path)
    except json.JSONDecodeError as e:
        raise ValueError("输入文件不是合法的 JSON: %s (%s)" % (file_path, e))
    if not isinstance(data, dict):
        raise ValueError("输入 JSON 顶层必须是对象")
    return data


def parse_watches(data):
    """从快照 dict 中解析出 WatchEntry 列表，跳过缺关键字段的条目并给出提示。"""
    raw = data.get("watches")
    if raw is None:
        raise ValueError("输入 JSON 缺少 'watches' 字段")
    if not isinstance(raw, list):
        raise ValueError("'watches' 字段必须是数组")

    entries = []
    for i, item in enumerate(raw):
        if not isinstance(item, dict):
            print("[警告] 第 %d 条记录不是对象，已跳过" % (i + 1))
            continue
        # 缺字段时给默认值，保证后续渲染不崩溃
        entries.append(
            WatchEntry(
                id=str(item.get("id", "")),
                title=str(item.get("title", "(无标题)")),
                url=str(item.get("url", "")),
                changed=bool(item.get("changed", False)),
                change_summary=str(item.get("change_summary", "")),
                tags=[str(t) for t in item.get("tags", []) if t is not None],
                last_checked=str(item.get("last_checked", "")),
            )
        )
    return entries


def match_entry(entry, config):
    """判断单条记录是否命中筛选规则。"""
    if not entry.changed:
        return False
    # required_tags 要求全部包含
    if config.required_tags and not set(config.required_tags).issubset(set(entry.tags)):
        return False
    # title_keyword 大小写不敏感
    if config.title_keyword and config.title_keyword.lower() not in entry.title.lower():
        return False
    return True


def filter_watches(file_path, config=None):
    """主入口：读取文件并应用筛选，返回 (generated_at, 命中列表)。"""
    if config is None:
        config = FilterConfig()
    data = load_snapshot(file_path)
    entries = parse_watches(data)
    hits = [e for e in entries if match_entry(e, config)]
    return data.get("generated_at", ""), hits
