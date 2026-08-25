"""规则解析模块。

职责：
1. 读取监控快照 JSON 文件；
2. 根据筛选配置（changed / required_tags / title_keyword）应用规则；
3. 返回命中的监控条目列表。

本模块仅使用 Python 标准库，可独立引用。
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


class RuleError(Exception):
    """规则解析阶段的可读错误（文件不存在、JSON 非法、结构缺失等）。"""


@dataclass
class FilterConfig:
    """筛选配置。

    - required_tags: 条目 tags 必须“全部包含”这些标签才入选（AND 关系）；
    - title_keyword: 标题需包含该关键词（大小写不敏感）；
    - require_changed: 是否仅保留 changed == True 的条目（默认开启）。
    """

    required_tags: List[str] = field(default_factory=list)
    title_keyword: Optional[str] = None
    require_changed: bool = True

    @classmethod
    def from_dict(cls, data: Optional[Dict[str, Any]]) -> "FilterConfig":
        """从字典构造配置，容忍字段缺失。"""
        data = data or {}
        tags = data.get("required_tags") or []
        if isinstance(tags, str):
            # 允许用逗号分隔的字符串
            tags = [t.strip() for t in tags.split(",") if t.strip()]
        if not isinstance(tags, list):
            raise RuleError("配置项 required_tags 必须是列表或逗号分隔字符串")

        keyword = data.get("title_keyword")
        if keyword is not None and not isinstance(keyword, str):
            raise RuleError("配置项 title_keyword 必须是字符串")

        return cls(
            required_tags=[str(t) for t in tags],
            title_keyword=keyword.strip() if isinstance(keyword, str) and keyword.strip() else None,
            require_changed=bool(data.get("require_changed", True)),
        )


def load_snapshot(path: str) -> Dict[str, Any]:
    """读取快照 JSON 文件，返回解析后的字典。

    对文件不存在 / 非法 JSON / 顶层结构错误给出可读提示。
    """
    if not os.path.exists(path):
        raise RuleError(f"输入文件不存在：{path}")
    if not os.path.isfile(path):
        raise RuleError(f"输入路径不是文件：{path}")

    try:
        with open(path, "r", encoding="utf-8") as fp:
            data = json.load(fp)
    except json.JSONDecodeError as exc:
        raise RuleError(f"输入文件不是合法 JSON：{path}（{exc}）") from exc
    except OSError as exc:
        raise RuleError(f"读取输入文件失败：{path}（{exc}）") from exc

    if not isinstance(data, dict):
        raise RuleError("输入 JSON 顶层结构必须是对象（包含 watches 字段）")
    if "watches" not in data:
        raise RuleError("输入 JSON 缺少必需字段：watches")
    if not isinstance(data["watches"], list):
        raise RuleError("字段 watches 必须是数组")

    return data


def _normalize_watch(raw: Any) -> Dict[str, Any]:
    """把单条 watch 规范化为统一结构，容忍字段缺失。"""
    if not isinstance(raw, dict):
        # 跳过非法条目，交给上层过滤
        return {}
    tags = raw.get("tags") or []
    if not isinstance(tags, list):
        tags = [str(tags)]
    return {
        "id": str(raw.get("id", "")),
        "title": str(raw.get("title", "") or "(无标题)"),
        "url": str(raw.get("url", "") or ""),
        "changed": bool(raw.get("changed", False)),
        "change_summary": str(raw.get("change_summary", "") or ""),
        "tags": [str(t) for t in tags],
        "last_checked": str(raw.get("last_checked", "") or ""),
    }


def _match(watch: Dict[str, Any], config: FilterConfig) -> bool:
    """判断单条 watch 是否满足筛选配置。"""
    if not watch:
        return False
    if config.require_changed and not watch.get("changed"):
        return False

    if config.required_tags:
        watch_tags = set(watch.get("tags", []))
        # 必须包含全部所需标签
        if not set(config.required_tags).issubset(watch_tags):
            return False

    if config.title_keyword:
        if config.title_keyword.lower() not in watch.get("title", "").lower():
            return False

    return True


def apply_rules(snapshot: Dict[str, Any], config: FilterConfig) -> List[Dict[str, Any]]:
    """对快照应用筛选规则，返回命中的条目列表。"""
    watches = snapshot.get("watches", [])
    result: List[Dict[str, Any]] = []
    for raw in watches:
        watch = _normalize_watch(raw)
        if _match(watch, config):
            result.append(watch)
    return result
