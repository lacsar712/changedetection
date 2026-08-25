"""
rules.py - 规则解析模块

负责读取监控快照 JSON 文件，并根据配置筛选出当天有变更的条目。
仅依赖 Python 标准库。
"""

import json
import os
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class FilterConfig:
    """筛选规则配置。

    Attributes:
        required_tags: 条目必须包含全部这些标签才入选；为空表示不限制。
        title_keyword: 标题需包含该关键词（大小写不敏感）；为空表示不限制。
        only_changed: 是否仅保留 changed == True 的条目，默认为 True。
    """
    required_tags: List[str] = field(default_factory=list)
    title_keyword: Optional[str] = None
    only_changed: bool = True


def load_watches(filepath: str) -> Dict[str, Any]:
    """从 JSON 文件读取监控快照数据。

    Args:
        filepath: JSON 文件路径。

    Returns:
        解析后的字典，包含 generated_at 和 watches 等字段。

    Raises:
        FileNotFoundError: 文件不存在。
        ValueError: 文件不是合法 JSON，或缺少必要结构。
    """
    if not os.path.isfile(filepath):
        raise FileNotFoundError(f"输入文件不存在: {filepath}")

    try:
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        raise ValueError(f"JSON 解析失败（文件可能不是合法 JSON）: {e}") from e

    if not isinstance(data, dict):
        raise ValueError("JSON 根结构必须是对象（dict）")

    if "watches" not in data:
        raise ValueError("JSON 中缺少 'watches' 字段")

    if not isinstance(data["watches"], list):
        raise ValueError("'watches' 字段必须是数组（list）")

    return data


def _has_required_tags(watch_tags: Any, required_tags: List[str]) -> bool:
    """检查条目标签是否包含全部 required_tags。

    若 watch_tags 缺失或不是列表，则返回 False（只要配置了 required_tags）。
    """
    if not required_tags:
        return True
    if not isinstance(watch_tags, list):
        return False
    tag_set = {str(t).strip() for t in watch_tags}
    return all(rt in tag_set for rt in required_tags)


def _title_contains(title: Any, keyword: Optional[str]) -> bool:
    """检查标题是否包含关键词（大小写不敏感）。"""
    if not keyword:
        return True
    if not isinstance(title, str):
        return False
    return keyword.lower() in title.lower()


def filter_watches(
    watches: List[Dict[str, Any]],
    config: Optional[FilterConfig] = None,
) -> List[Dict[str, Any]]:
    """根据配置筛选监控条目。

    筛选规则：
      1. 若 only_changed 为 True，仅保留 changed == True 的条目；
      2. 若配置了 required_tags，条目的 tags 必须包含全部标签；
      3. 若配置了 title_keyword，title 需包含该关键词（大小写不敏感）。

    Args:
        watches: 监控条目列表。
        config: 筛选配置；为 None 时使用默认配置（仅筛选 changed == True）。

    Returns:
        命中的条目列表。
    """
    if config is None:
        config = FilterConfig()

    result: List[Dict[str, Any]] = []

    for watch in watches:
        if not isinstance(watch, dict):
            continue

        if config.only_changed and watch.get("changed") is not True:
            continue

        if not _has_required_tags(watch.get("tags"), config.required_tags):
            continue

        if not _title_contains(watch.get("title"), config.title_keyword):
            continue

        result.append(watch)

    return result
