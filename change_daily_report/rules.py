"""规则解析模块。

职责：
1. 读取并校验监控快照 JSON 文件；
2. 按筛选配置（changed 标记、必含标签、标题关键词）过滤出命中条目。

本模块只依赖 Python 标准库，可被 CLI、定时任务或其他代码直接 import 使用。
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Union


class RuleError(Exception):
    """规则解析 / 快照读取阶段的可读错误，消息可直接展示给用户。"""


@dataclass
class FilterConfig:
    """筛选配置。

    required_tags: 命中条目必须同时包含的全部标签；为空表示不限制。
    title_keyword: 标题需包含该关键词（大小写不敏感）；为空表示不限制。
    """

    required_tags: List[str] = field(default_factory=list)
    title_keyword: Optional[str] = None


@dataclass
class Snapshot:
    """解析后的快照数据。"""

    generated_at: Optional[str]
    watches: List[Dict[str, Any]]


def load_snapshot(path: Union[str, Path]) -> Snapshot:
    """读取快照 JSON 文件并做基础结构校验。

    可能抛出 RuleError：文件不存在、不是文件、读取失败、JSON 非法、结构不符。
    """
    p = Path(path)
    if not p.exists():
        raise RuleError(f"输入文件不存在：{p}")
    if not p.is_file():
        raise RuleError(f"输入路径不是一个文件：{p}")

    try:
        # utf-8-sig 可同时兼容无 BOM 的 UTF-8 和 Windows 常见的带 BOM 文件
        raw = p.read_text(encoding="utf-8-sig")
    except OSError as exc:
        raise RuleError(f"读取文件失败：{p}（{exc}）") from exc

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise RuleError(
            f"JSON 解析失败：{p}（第 {exc.lineno} 行第 {exc.colno} 列：{exc.msg}）"
        ) from exc

    if not isinstance(data, dict):
        raise RuleError("快照文件根节点必须是 JSON 对象，例如 {\"generated_at\": ..., \"watches\": [...]}")

    watches = data.get("watches")
    if watches is None:
        raise RuleError("快照文件缺少 'watches' 字段")
    if not isinstance(watches, list):
        raise RuleError("'watches' 字段必须是数组")

    generated_at = data.get("generated_at")
    if generated_at is not None and not isinstance(generated_at, str):
        generated_at = str(generated_at)

    return Snapshot(generated_at=generated_at, watches=watches)


def _as_str_list(value: Any) -> List[str]:
    """把 tags 字段安全转为字符串列表；缺省或类型异常时返回空列表。"""
    if not isinstance(value, list):
        return []
    return [str(v) for v in value]


def filter_watches(watches: List[Dict[str, Any]], config: FilterConfig) -> List[Dict[str, Any]]:
    """按配置筛选条目，返回命中列表（保持原始顺序）。

    筛选规则：
    1. changed 必须严格等于 True；
    2. 若配置了 required_tags，条目标签必须包含其中全部标签；
    3. 若配置了 title_keyword，标题需包含该关键词（大小写不敏感）。

    非对象类型的脏数据条目会被跳过，不中断整体流程。
    """
    required = [t for t in (config.required_tags or []) if t]
    keyword = (config.title_keyword or "").strip().lower()

    matched: List[Dict[str, Any]] = []
    for watch in watches:
        if not isinstance(watch, dict):
            continue
        # 规则 1：仅保留当天有变更的条目
        if watch.get("changed") is not True:
            continue
        # 规则 2：必含标签（AND 语义）
        tags = _as_str_list(watch.get("tags"))
        if required and not all(tag in tags for tag in required):
            continue
        # 规则 3：标题关键词（大小写不敏感）
        title = str(watch.get("title") or "")
        if keyword and keyword not in title.lower():
            continue
        matched.append(watch)

    return matched
