from __future__ import annotations

import re
from typing import Any


class RuleAssertionError(AssertionError):
    """聚合回答规则失败，便于测试报告一次展示全部问题。"""


def _normalize(text: Any) -> str:
    return " ".join(str(text or "").split())


def evaluate_answer(answer: str, rules: dict[str, Any], response_seconds: float) -> None:
    normalized = _normalize(answer)
    failures: list[str] = []
    allow_empty = bool(rules.get("allow_empty", False))
    if not normalized and not allow_empty:
        failures.append("回答为空")

    contains_all = rules.get("contains_all") or []
    missing = [item for item in contains_all if _normalize(item) not in normalized]
    if missing:
        failures.append(f"缺少必须文本: {missing}")

    contains_any = rules.get("contains_any") or []
    if contains_any and not any(_normalize(item) in normalized for item in contains_any):
        failures.append(f"未命中任一候选文本: {contains_any}")

    forbidden = [item for item in (rules.get("not_contains") or []) if _normalize(item) in normalized]
    if forbidden:
        failures.append(f"包含禁止文本: {forbidden}")

    for pattern in rules.get("regex") or []:
        if not re.search(str(pattern), answer or "", flags=re.MULTILINE | re.DOTALL):
            failures.append(f"正则未匹配: {pattern}")

    exact = rules.get("exact")
    if exact not in (None, "") and normalized != _normalize(exact):
        failures.append(f"全文不相等，期望: {_normalize(exact)!r}，实际: {normalized!r}")

    max_seconds = rules.get("max_response_seconds")
    if max_seconds not in (None, "") and response_seconds > float(max_seconds):
        failures.append(f"响应超时: {response_seconds:.2f}s > {float(max_seconds):.2f}s")

    if failures:
        raise RuleAssertionError("；".join(failures))
