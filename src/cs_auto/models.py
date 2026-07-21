from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


SUPPORTED_KINDS = {"auth", "ui", "chat", "multi_turn", "responsive"}


@dataclass(slots=True)
class AutomationCase:
    case_id: str
    title: str
    kind: str
    enabled: bool = True
    tags: list[str] = field(default_factory=list)
    module: str = "默认模块"
    feature: str = "默认功能"
    priority: str = "P1"
    brand: str | None = None
    question: str | None = None
    followups: list[str] = field(default_factory=list)
    pre_action: str = "new_session"
    expected: dict[str, Any] = field(default_factory=dict)
    viewport: dict[str, int] | None = None
    source_case_id: str | None = None
    notes: str = ""

    def __post_init__(self) -> None:
        self.case_id = str(self.case_id).strip()
        self.title = str(self.title).strip()
        self.kind = str(self.kind).strip().lower()
        self.priority = str(self.priority).strip().upper() or "P1"
        if not self.case_id:
            raise ValueError("case_id 不能为空")
        if not self.title:
            raise ValueError(f"用例 {self.case_id} 的 title 不能为空")
        if self.kind not in SUPPORTED_KINDS:
            raise ValueError(f"用例 {self.case_id} 的 kind 不受支持: {self.kind}")
        if self.kind in {"chat", "multi_turn"} and not str(self.question or "").strip():
            raise ValueError(f"用例 {self.case_id} 的 question 不能为空")
        if self.viewport:
            width = int(self.viewport.get("width", 0))
            height = int(self.viewport.get("height", 0))
            if width <= 0 or height <= 0:
                raise ValueError(f"用例 {self.case_id} 的 viewport 无效")
            self.viewport = {"width": width, "height": height}

    @property
    def pytest_marks(self) -> list[str]:
        marks = list(dict.fromkeys([*self.tags, self.priority.lower(), self.kind]))
        return [mark.replace("-", "_") for mark in marks if mark]
