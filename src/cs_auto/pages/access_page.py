from __future__ import annotations

from urllib.parse import urlparse

from playwright.sync_api import Page, expect


class AccessPage:
    GATEWAY_HOST = "access-hsk.oray.com"

    def __init__(self, page: Page, base_url: str, timeout_ms: int = 30_000):
        self.page = page
        self.base_url = base_url
        self.timeout_ms = timeout_ms

    @property
    def password_input(self):
        password = self.page.locator('input[type="password"]')
        return password if password.count() == 1 else self.page.locator("input").first

    @property
    def submit_control(self):
        link = self.page.locator('a[href="javascript:void(0);"]')
        return link if link.count() == 1 else self.page.get_by_role("link")

    def open(self) -> None:
        self.page.goto(self.base_url, wait_until="domcontentloaded", timeout=self.timeout_ms)

    def is_gateway(self) -> bool:
        host = urlparse(self.page.url).hostname or ""
        return host == self.GATEWAY_HOST or self.page.get_by_text("访问密码", exact=True).count() == 1

    def login(self, password: str) -> None:
        if not self.is_gateway():
            return
        self.password_input.fill(password)
        self.submit_control.click()
        self.page.wait_for_url(
            lambda url: (urlparse(url).hostname or "") != self.GATEWAY_HOST,
            timeout=self.timeout_ms,
            wait_until="domcontentloaded",
        )

    def assert_gateway_visible(self) -> None:
        expect(self.page.get_by_text("访问密码", exact=True)).to_be_visible()
        expect(self.password_input).to_be_visible()

    def assert_app_opened(self) -> None:
        expect(self.page.get_by_role("button", name="plus 新建会话", exact=True)).to_be_visible(
            timeout=self.timeout_ms
        )
        expect(self.page.get_by_placeholder("请输入您的问题...", exact=True)).to_be_visible()
