from pathlib import Path

import pytest
from openpyxl import Workbook

from cs_auto.case_loader import load_cases


HEADERS = [
    "用例ID", "启用", "标签", "一级模块", "二级模块", "用例标题", "优先级",
    "用例类型", "品牌", "问题", "追问(JSON)", "前置动作", "断言包含全部",
    "断言包含任一", "禁止包含", "正则", "精确匹配", "最大响应秒数",
    "视口宽", "视口高", "来源用例ID", "备注",
    "扩展断言(JSON)",
]


def test_load_excel_case(tmp_path: Path):
    path = tmp_path / "cases.xlsx"
    wb = Workbook()
    ws = wb.active
    ws.title = "自动化用例"
    ws.append(HEADERS)
    ws.append([
        "AUTO-001", "是", "smoke|chat", "在线问答", "产品参数", "参数回答",
        "P0", "chat", "暨大美塑", "美塑有哪些产品？", "[]", "new_session",
        "尊贵的伙伴|来源", "产品|精华", "子菁|[下载链接]", "来源[：:]", "", 30,
        1366, 768, "TC-001", "", '{"brand_locked": true}',
    ])
    wb.save(path)

    cases = load_cases(path)

    assert len(cases) == 1
    case = cases[0]
    assert case.case_id == "AUTO-001"
    assert case.tags == ["smoke", "chat"]
    assert case.expected["contains_all"] == ["尊贵的伙伴", "来源"]
    assert case.viewport == {"width": 1366, "height": 768}
    assert case.expected["brand_locked"] is True


def test_load_yaml_filters_disabled_cases(tmp_path: Path):
    path = tmp_path / "cases.yaml"
    path.write_text(
        "cases:\n"
        "  - id: AUTO-001\n"
        "    enabled: false\n"
        "    title: disabled\n"
        "    kind: auth\n"
        "  - id: AUTO-002\n"
        "    title: enabled\n"
        "    kind: auth\n",
        encoding="utf-8",
    )

    cases = load_cases(path)
    assert [case.case_id for case in cases] == ["AUTO-002"]


def test_duplicate_case_ids_are_rejected(tmp_path: Path):
    path = tmp_path / "cases.yaml"
    path.write_text(
        "cases:\n"
        "  - {id: AUTO-001, title: one, kind: auth}\n"
        "  - {id: AUTO-001, title: two, kind: auth}\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="重复用例ID"):
        load_cases(path)
