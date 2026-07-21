from pathlib import Path

from cs_auto.case_loader import load_cases


def test_production_excel_and_yaml_are_equivalent():
    root = Path(__file__).resolve().parents[1]
    excel_cases = load_cases(root / "cases" / "automation_cases.xlsx")
    yaml_cases = load_cases(root / "cases" / "automation_cases.yaml")

    assert len(excel_cases) == len(yaml_cases) == 42
    for excel_case, yaml_case in zip(excel_cases, yaml_cases, strict=True):
        assert excel_case.case_id == yaml_case.case_id
        assert excel_case.kind == yaml_case.kind
        assert excel_case.question == yaml_case.question
        assert excel_case.expected == yaml_case.expected
