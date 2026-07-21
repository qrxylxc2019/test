"""将 YAML 用例规范化为 Excel 构建器使用的 JSON 中间数据。"""

from __future__ import annotations

import json
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "cases" / "automation_cases.yaml"
TARGET = ROOT / ".work_spreadsheet" / "cases.json"


def main() -> None:
    payload = yaml.safe_load(SOURCE.read_text(encoding="utf-8")) or {}
    cases = payload.get("cases", [])
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    TARGET.write_text(json.dumps(cases, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"case_count": len(cases), "target": str(TARGET)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
