from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

import pytest
from playwright.sync_api import Browser, BrowserContext, Page, Playwright, sync_playwright

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from cs_auto.case_loader import load_cases
from cs_auto.config import Settings, load_settings
from cs_auto.models import AutomationCase
from cs_auto.pages import AccessPage


def pytest_addoption(parser):
    group = parser.getgroup("客服小精灵自动化")
    group.addoption("--config", default=str(ROOT / "config" / "settings.yaml"))
    group.addoption("--case-file", default=None)
    group.addoption("--headed", action="store_true", default=False)
    group.addoption("--browser-channel", default=None)


def _load_collection_cases(config) -> list[AutomationCase]:
    settings = load_settings(config.getoption("--config"), require_password=False)
    case_file = config.getoption("--case-file") or settings.case_file
    path = Path(case_file)
    if not path.is_absolute():
        path = ROOT / path
    return load_cases(path)


def _param(case: AutomationCase):
    marks = [getattr(pytest.mark, name) for name in case.pytest_marks]
    return pytest.param(case, id=f"{case.case_id}-{case.title}", marks=marks)


def pytest_generate_tests(metafunc):
    fixture_filters = {
        "auth_case": {"auth"},
        "ui_case": {"ui"},
        "chat_case": {"chat", "multi_turn"},
        "responsive_case": {"responsive"},
    }
    for fixture_name, kinds in fixture_filters.items():
        if fixture_name in metafunc.fixturenames:
            cases = [case for case in _load_collection_cases(metafunc.config) if case.kind in kinds]
            metafunc.parametrize(fixture_name, [_param(case) for case in cases])
            break


@pytest.fixture(scope="session")
def settings(pytestconfig) -> Settings:
    loaded = load_settings(pytestconfig.getoption("--config"))
    if pytestconfig.getoption("--headed"):
        loaded.headless = False
    if pytestconfig.getoption("--browser-channel"):
        loaded.browser_channel = pytestconfig.getoption("--browser-channel")
    return loaded


@pytest.fixture(scope="session")
def playwright_instance() -> Playwright:
    instance = sync_playwright().start()
    yield instance
    instance.stop()


@pytest.fixture(scope="session")
def browser(playwright_instance: Playwright, settings: Settings) -> Browser:
    browser_type = getattr(playwright_instance, settings.browser)
    launch_args = {"headless": settings.headless, "slow_mo": settings.slow_mo_ms}
    if settings.browser == "chromium" and settings.browser_channel:
        launch_args["channel"] = settings.browser_channel
    launched = browser_type.launch(**launch_args)
    yield launched
    launched.close()


@pytest.fixture(scope="session")
def authenticated_context(browser: Browser, settings: Settings) -> BrowserContext:
    context = browser.new_context(viewport={"width": 1366, "height": 768}, locale="zh-CN")
    context.set_default_timeout(settings.navigation_timeout_ms)
    page = context.new_page()
    access = AccessPage(page, settings.base_url, settings.navigation_timeout_ms)
    access.open()
    access.login(settings.access_password)
    access.assert_app_opened()
    page.close()
    yield context
    context.close()


@pytest.fixture
def page(authenticated_context: BrowserContext, settings: Settings) -> Page:
    page = authenticated_context.new_page()
    page.set_default_timeout(settings.navigation_timeout_ms)
    page.goto(settings.base_url, wait_until="domcontentloaded")
    yield page
    page.close()


@pytest.fixture
def auth_page(browser: Browser, settings: Settings) -> Page:
    context = browser.new_context(viewport={"width": 1366, "height": 768}, locale="zh-CN")
    page = context.new_page()
    page.set_default_timeout(settings.navigation_timeout_ms)
    yield page
    context.close()


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    if report.when != "call" or report.passed:
        return
    page = item.funcargs.get("page") or item.funcargs.get("auth_page")
    settings = item.funcargs.get("settings")
    if not page or not settings:
        return
    artifacts = ROOT / settings.artifacts_dir / "failures"
    artifacts.mkdir(parents=True, exist_ok=True)
    safe_name = re.sub(r"[^0-9A-Za-z._-]+", "_", item.nodeid)[-160:]
    try:
        page.screenshot(path=str(artifacts / f"{safe_name}.png"), full_page=True)
        (artifacts / f"{safe_name}.html").write_text(page.content(), encoding="utf-8")
    except Exception:
        pass


def pytest_sessionfinish(session, exitstatus):
    config = session.config
    try:
        settings = load_settings(config.getoption("--config"))
    except Exception:
        return
    artifacts = ROOT / settings.artifacts_dir
    artifacts.mkdir(parents=True, exist_ok=True)
    summary = {
        "exit_status": exitstatus,
        "collected": session.testscollected,
        "failed": session.testsfailed,
    }
    (artifacts / "run_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
