from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parent


def build_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="运行客服小精灵 Web 自动化测试")
    parser.add_argument("--password", help="花生壳访问密码；优先于 CS_ACCESS_PASSWORD")
    parser.add_argument("--case-file", default=None, help="Excel 或 YAML 用例文件")
    parser.add_argument("--headed", action="store_true", help="显示浏览器窗口")
    parser.add_argument("--marker", default=None, help="pytest marker 表达式，例如 smoke")
    parser.add_argument("--browser-channel", default=None, help="例如 msedge、chrome；留空使用 Playwright 浏览器")
    parser.add_argument("pytest_args", nargs="*", help="其他 pytest 参数")
    return parser.parse_args()


def main() -> int:
    args = build_args()
    if args.password:
        os.environ["CS_ACCESS_PASSWORD"] = args.password
    if not os.getenv("CS_ACCESS_PASSWORD"):
        print("错误：请通过 --password 或 CS_ACCESS_PASSWORD 提供访问密码。", file=sys.stderr)
        return 2

    junit_path = ROOT / "artifacts" / "junit.xml"
    junit_path.parent.mkdir(parents=True, exist_ok=True)
    pytest_args = ["-v", "tests", f"--junitxml={junit_path}"]
    if args.case_file:
        pytest_args.extend(["--case-file", args.case_file])
    if args.headed:
        pytest_args.append("--headed")
    if args.marker:
        pytest_args.extend(["-m", args.marker])
    if args.browser_channel:
        pytest_args.extend(["--browser-channel", args.browser_channel])
    pytest_args.extend(args.pytest_args)

    try:
        import pytest_html  # noqa: F401
    except ImportError:
        pass
    else:
        report_dir = ROOT / "artifacts" / "html"
        report_dir.mkdir(parents=True, exist_ok=True)
        pytest_args.extend([f"--html={report_dir / 'report.html'}", "--self-contained-html"])
    return pytest.main(pytest_args)


if __name__ == "__main__":
    raise SystemExit(main())
