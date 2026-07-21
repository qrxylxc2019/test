from __future__ import annotations

from urllib.parse import urlparse

import pytest
from playwright.sync_api import expect

from cs_auto.assertions import evaluate_answer
from cs_auto.pages import AccessPage, ChatPage


def test_access_authentication(auth_case, auth_page, settings):
    access = AccessPage(auth_page, settings.base_url, settings.navigation_timeout_ms)
    access.open()
    if not access.is_gateway():
        if auth_case.expected.get("app_opened"):
            access.assert_app_opened()
            return
        pytest.skip("花生壳访问认证已由外部会话放行，无法在当前环境验证负向密码")
    access.assert_gateway_visible()
    password = settings.access_password if auth_case.question == "<ACCESS_PASSWORD>" else (auth_case.question or "")
    if password:
        access.password_input.fill(password)
        access.submit_control.click()
    if auth_case.expected.get("app_opened"):
        auth_page.wait_for_url(lambda url: (urlparse(url).hostname or "") != AccessPage.GATEWAY_HOST)
        access.assert_app_opened()
    else:
        access.assert_gateway_visible()


def test_ui_behavior(ui_case, page, settings):
    chat = ChatPage(page, settings.answer_timeout_ms)
    chat.assert_ready()
    if ui_case.expected.get("brand_options"):
        chat.assert_brand_options(ui_case.expected["brand_options"])
        return
    if ui_case.pre_action == "empty_question":
        chat.assert_empty_question_disabled()
        return
    chat.prepare(ui_case.brand, ui_case.pre_action)
    if ui_case.question:
        result = chat.send_question(ui_case.question)
        evaluate_answer(result.text, ui_case.expected, result.response_seconds)
    if ui_case.expected.get("brand_locked"):
        chat.assert_brand_locked()


def test_chat_answer(chat_case, page, settings):
    chat = ChatPage(page, settings.answer_timeout_ms)
    chat.assert_ready()
    chat.prepare(chat_case.brand, chat_case.pre_action)
    result = chat.send_question(chat_case.question)
    for followup in chat_case.followups:
        result = chat.send_question(followup)
    evaluate_answer(result.text, chat_case.expected, result.response_seconds)


def test_responsive_layout(responsive_case, page, settings):
    page.set_viewport_size(responsive_case.viewport)
    chat = ChatPage(page, settings.answer_timeout_ms)
    chat.assert_ready()
    if responsive_case.question:
        chat.prepare(responsive_case.brand, responsive_case.pre_action)
        chat.send_question(responsive_case.question)
    chat.assert_mobile_layout(
        min_main_width=int(responsive_case.expected.get("min_main_width", 260)),
        min_input_width=int(responsive_case.expected.get("min_input_width", 220)),
    )
