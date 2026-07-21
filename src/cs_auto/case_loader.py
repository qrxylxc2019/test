from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml
from openpyxl import load_workbook

from .models import AutomationCase


def _enabled(value: Any) -> bool:
    if value in (None, ""):
        return True
    return str(value).strip().lower() in {"1", "true", "yes", "on", "是", "启用"}


def _split(value: Any) -> list[str]:
    if value in (None, ""):
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    return [item.strip() for item in str(value).replace("；", "|").split("|") if item.strip()]


def _number(value: Any) -> float | None:
    if value in (None, ""):
        return None
    return float(value)


def _from_mapping(data: dict[str, Any]) -> AutomationCase:
    expected = dict(data.get("expected") or {})
    viewport = data.get("viewport")
    return AutomationCase(
        case_id=data.get("id") or data.get("case_id") or "",
        enabled=_enabled(data.get("enabled", True)),
        tags=_split(data.get("tags")),
        module=data.get("module") or "默认模块",
        feature=data.get("feature") or "默认功能",
        title=data.get("title") or "",
        priority=data.get("priority") or "P1",
        kind=data.get("kind") or "chat",
        brand=data.get("brand") or None,
        question=data.get("question") or None,
        followups=list(data.get("followups") or []),
        pre_action=data.get("pre_action") or "new_session",
        expected=expected,
        viewport=viewport,
        source_case_id=data.get("source_case_id") or None,
        notes=data.get("notes") or "",
    )


def _load_yaml(path: Path) -> list[AutomationCase]:
    with path.open("r", encoding="utf-8") as stream:
        payload = yaml.safe_load(stream) or {}
    rows = payload.get("cases", payload if isinstance(payload, list) else [])
    return [_from_mapping(row) for row in rows]


def _load_excel(path: Path) -> list[AutomationCase]:
    workbook = load_workbook(path, read_only=True, data_only=True)
    worksheet = workbook["自动化用例"] if "自动化用例" in workbook.sheetnames else workbook.active
    rows = worksheet.iter_rows(values_only=True)
    headers = None
    for index, values in enumerate(rows, start=1):
        candidate = [str(item or "").strip() for item in values]
        if "用例ID" in candidate:
            headers = candidate
            break
        if index >= 20:
            break
    if headers is None:
        workbook.close()
        raise ValueError(f"Excel 未找到包含“用例ID”的表头: {path}")
    cases: list[AutomationCase] = []
    for values in rows:
        row = dict(zip(headers, values))
        if not str(row.get("用例ID") or "").strip():
            continue
        followups_raw = row.get("追问(JSON)")
        followups = json.loads(followups_raw) if followups_raw else []
        expected: dict[str, Any] = {}
        for key, header in (
            ("contains_all", "断言包含全部"),
            ("contains_any", "断言包含任一"),
            ("not_contains", "禁止包含"),
            ("regex", "正则"),
        ):
            parsed = _split(row.get(header))
            if parsed:
                expected[key] = parsed
        if row.get("精确匹配") not in (None, ""):
            expected["exact"] = str(row["精确匹配"])
        extra_assertions = row.get("扩展断言(JSON)")
        if extra_assertions:
            parsed_extra = json.loads(str(extra_assertions))
            if not isinstance(parsed_extra, dict):
                raise ValueError(f"用例 {row.get('用例ID')} 的扩展断言必须是 JSON 对象")
            expected.update(parsed_extra)
        max_seconds = _number(row.get("最大响应秒数"))
        if max_seconds is not None:
            expected["max_response_seconds"] = max_seconds
        width = row.get("视口宽")
        height = row.get("视口高")
        viewport = {"width": int(width), "height": int(height)} if width and height else None
        cases.append(
            AutomationCase(
                case_id=row.get("用例ID") or "",
                enabled=_enabled(row.get("启用")),
                tags=_split(row.get("标签")),
                module=row.get("一级模块") or "默认模块",
                feature=row.get("二级模块") or "默认功能",
                title=row.get("用例标题") or "",
                priority=row.get("优先级") or "P1",
                kind=row.get("用例类型") or "chat",
                brand=row.get("品牌") or None,
                question=row.get("问题") or None,
                followups=followups,
                pre_action=row.get("前置动作") or "new_session",
                expected=expected,
                viewport=viewport,
                source_case_id=row.get("来源用例ID") or None,
                notes=row.get("备注") or "",
            )
        )
    workbook.close()
    return cases


def load_cases(path: str | Path) -> list[AutomationCase]:
    case_path = Path(path)
    suffix = case_path.suffix.lower()
    if suffix in {".yaml", ".yml"}:
        cases = _load_yaml(case_path)
    elif suffix == ".xlsx":
        cases = _load_excel(case_path)
    else:
        raise ValueError(f"不支持的用例文件格式: {suffix}")

    enabled_cases = [case for case in cases if case.enabled]
    seen: set[str] = set()
    duplicates: set[str] = set()
    for case in enabled_cases:
        if case.case_id in seen:
            duplicates.add(case.case_id)
        seen.add(case.case_id)
    if duplicates:
        raise ValueError(f"重复用例ID: {sorted(duplicates)}")
    return enabled_cases
