# 客服小精灵自动化框架 Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 新建一套可直接执行客服小精灵访问认证、在线问答与 AI 规则断言的 Python Web 自动化测试框架。

**Architecture:** pytest 负责参数化与报告，Playwright Page Object 负责页面交互，Excel/YAML Loader 负责数据驱动，RuleEvaluator 负责确定性回答断言。浏览器上下文复用认证 Cookie，每条用例使用独立页面与新会话隔离数据。

**Tech Stack:** Python 3.11+、pytest、Playwright、openpyxl（运行时只读 Excel）、PyYAML、pytest-html、可选 allure-pytest。

---

### Task 1: 配置与用例模型

**Files:**
- Create: `customer_service_auto/src/cs_auto/config.py`
- Create: `customer_service_auto/src/cs_auto/models.py`
- Test: `customer_service_auto/unit_tests/test_config.py`

**Steps:**
1. 先写环境变量展开与模型校验失败用例。
2. 运行 `pytest unit_tests/test_config.py -q`，确认失败。
3. 实现 YAML 配置读取、环境变量覆盖和 Case 模型。
4. 重跑并确认通过。

### Task 2: Excel/YAML 数据加载器

**Files:**
- Create: `customer_service_auto/src/cs_auto/case_loader.py`
- Test: `customer_service_auto/unit_tests/test_case_loader.py`

**Steps:**
1. 编写 Excel/YAML 等价解析、启用过滤、ID 唯一性测试。
2. 实现统一 `load_cases()`。
3. 运行 `pytest unit_tests/test_case_loader.py -q`。

### Task 3: 回答规则断言

**Files:**
- Create: `customer_service_auto/src/cs_auto/assertions.py`
- Test: `customer_service_auto/unit_tests/test_assertions.py`

**Steps:**
1. 覆盖 contains_all/any、not_contains、regex、exact、空回答。
2. 实现可读失败信息和响应时间断言。
3. 运行 `pytest unit_tests/test_assertions.py -q`。

### Task 4: 页面对象与 pytest 夹具

**Files:**
- Create: `customer_service_auto/src/cs_auto/pages/access_page.py`
- Create: `customer_service_auto/src/cs_auto/pages/chat_page.py`
- Create: `customer_service_auto/conftest.py`
- Create: `customer_service_auto/tests/test_customer_service.py`

**Steps:**
1. 实现访问认证检测、登录和首页断言。
2. 实现品牌选择、新会话、发送、稳定等待和消息提取。
3. 实现 session 浏览器/上下文、function Page 夹具及参数化测试。
4. 运行 `pytest --collect-only -q` 验证用例收集。

### Task 5: 可执行用例与报告

**Files:**
- Create: `customer_service_auto/cases/automation_cases.yaml`
- Create: `customer_service_auto/cases/automation_cases.xlsx`
- Create: `customer_service_auto/config/settings.yaml`
- Create: `customer_service_auto/run.py`
- Create: `customer_service_auto/run.ps1`

**Steps:**
1. 从原 229 条中筛选 UI 可稳定执行的认证、会话、品牌、回答范围、安全、格式、多轮与移动端用例。
2. 生成 YAML 和 Excel 同源数据，并在运行前校验数量和字段。
3. 运行单元测试和 `pytest --collect-only`。
4. 使用测试环境执行 `smoke` 标记，保存 HTML、截图和结果 JSON。

### Task 6: 文档与最终验证

**Files:**
- Create: `customer_service_auto/README.md`
- Create: `customer_service_auto/pyproject.toml`
- Create: `customer_service_auto/pytest.ini`
- Create: `customer_service_auto/.env.example`
- Create: `customer_service_auto/.gitignore`

**Steps:**
1. 记录安装、首次浏览器安装、运行、筛选和报告命令。
2. 运行 `python -m compileall src tests unit_tests`。
3. 运行 `pytest unit_tests -q`。
4. 运行在线冒烟并记录结果；若环境缺陷导致失败，确保框架正确产出证据。
