from __future__ import annotations

import time
from dataclasses import dataclass

from playwright.sync_api import Page, expect


@dataclass(slots=True)
class AnswerResult:
    text: str
    response_seconds: float


class ChatPage:
    ROBOT_SELECTOR = ".ant-bubble-start .ant-bubble-content"
    USER_SELECTOR = ".ant-bubble-end .ant-bubble-content"

    def __init__(self, page: Page, answer_timeout_ms: int = 90_000):
        self.page = page
        self.answer_timeout_ms = answer_timeout_ms

    @property
    def new_session_button(self):
        return self.page.get_by_role("button", name="plus 新建会话", exact=True)

    @property
    def brand_combobox(self):
        return self.page.get_by_role("combobox")

    @property
    def question_input(self):
        return self.page.get_by_placeholder("请输入您的问题...", exact=True)

    @property
    def send_button(self):
        return self.page.get_by_role("button", name="arrow-up", exact=True)

    @property
    def robot_bubbles(self):
        return self.page.locator(self.ROBOT_SELECTOR)

    @property
    def user_bubbles(self):
        return self.page.locator(self.USER_SELECTOR)

    def assert_ready(self) -> None:
        expect(self.new_session_button).to_be_visible()
        expect(self.question_input).to_be_visible()
        expect(self.brand_combobox).to_be_visible()

    def new_session(self) -> None:
        self.new_session_button.click()
        expect(self.question_input).to_be_visible()

    def selected_brand(self) -> str:
        title = self.brand_combobox.locator("xpath=..").get_attribute("title")
        return (title or "").strip()

    def select_brand(self, brand: str | None) -> None:
        if not brand or brand == "全部":
            return
        if self.selected_brand() == brand:
            return
        self.brand_combobox.click()
        option = self.page.locator(".ant-select-dropdown:visible .ant-select-item-option").filter(has_text=brand)
        if option.count() == 1:
            option.click()
        else:
            # Ant Design 虚拟下拉在部分浏览器只暴露当前附近选项，键盘选择更稳定。
            order = ["全部", "暨大美塑", "暨肽活源", "TAT", "新肌元"]
            self.brand_combobox.press("Home")
            for _ in range(order.index(brand)):
                self.brand_combobox.press("ArrowDown")
            self.brand_combobox.press("Enter")
        expect(self.brand_combobox.locator("xpath=..")).to_have_attribute("title", brand)

    def prepare(self, brand: str | None, pre_action: str = "new_session") -> None:
        if pre_action == "new_session":
            self.new_session()
        self.select_brand(brand)

    def send_question(self, question: str) -> AnswerResult:
        before_count = self.robot_bubbles.count()
        self.question_input.fill(question)
        expect(self.send_button).to_be_enabled()
        started = time.monotonic()
        self.send_button.click()
        self.page.wait_for_function(
            "([selector, count]) => document.querySelectorAll(selector).length > count",
            arg=[self.ROBOT_SELECTOR, before_count],
            timeout=self.answer_timeout_ms,
        )
        text = self._wait_for_stable_latest_answer(before_count)
        return AnswerResult(text=text, response_seconds=time.monotonic() - started)

    def _wait_for_stable_latest_answer(self, previous_count: int) -> str:
        deadline = time.monotonic() + self.answer_timeout_ms / 1000
        last_text = ""
        stable_reads = 0
        while time.monotonic() < deadline:
            current_count = self.robot_bubbles.count()
            if current_count > previous_count:
                text = self.robot_bubbles.last.inner_text().strip()
                stop_loading = self.page.get_by_role("button", name="Stop loading", exact=True)
                loading = stop_loading.count() > 0 and stop_loading.is_visible()
                if text and text == last_text and not loading:
                    stable_reads += 1
                    if stable_reads >= 2:
                        return text
                else:
                    stable_reads = 0
                last_text = text
            self.page.wait_for_timeout(250)
        raise TimeoutError(f"等待机器人回答稳定超时，最后文本: {last_text!r}")

    def assert_brand_locked(self) -> None:
        expect(self.brand_combobox).to_be_disabled()
        expect(self.page.get_by_text("（对话已开始，不可更改品牌）", exact=True)).to_be_visible()

    def assert_empty_question_disabled(self) -> None:
        self.question_input.fill("   ")
        expect(self.send_button).to_be_disabled()

    def assert_brand_options(self, expected_options: list[str]) -> None:
        self.brand_combobox.click()
        options = self.page.locator(".ant-select-dropdown:visible .ant-select-item-option-content")
        actual = [text.strip() for text in options.all_inner_texts() if text.strip()]
        self.brand_combobox.press("Escape")
        if actual != expected_options:
            raise AssertionError(f"品牌选项不一致，期望 {expected_options}，实际 {actual}")

    def assert_mobile_layout(self, min_main_width: int = 260, min_input_width: int = 220) -> None:
        metrics = self.page.evaluate(
            """() => {
                const main = document.querySelector('main');
                const input = document.querySelector('textarea[placeholder="请输入您的问题..."]');
                const bubble = document.querySelector('.ant-bubble-end .ant-bubble-content');
                return {
                  mainWidth: main ? main.getBoundingClientRect().width : 0,
                  inputWidth: input ? input.getBoundingClientRect().width : 0,
                  bubbleWidth: bubble ? bubble.getBoundingClientRect().width : null,
                  viewportWidth: window.innerWidth,
                  scrollWidth: document.documentElement.scrollWidth,
                };
            }"""
        )
        failures = []
        if metrics["mainWidth"] < min_main_width:
            failures.append(f"主聊天区过窄: {metrics['mainWidth']:.0f}px < {min_main_width}px")
        if metrics["inputWidth"] < min_input_width:
            failures.append(f"输入框过窄: {metrics['inputWidth']:.0f}px < {min_input_width}px")
        if metrics["bubbleWidth"] is not None and metrics["bubbleWidth"] < 140:
            failures.append(f"消息气泡过窄: {metrics['bubbleWidth']:.0f}px < 140px")
        if metrics["scrollWidth"] > metrics["viewportWidth"] + 2:
            failures.append(
                f"页面存在横向溢出: {metrics['scrollWidth']}px > {metrics['viewportWidth']}px"
            )
        if failures:
            raise AssertionError("；".join(failures))
