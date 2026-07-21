# 客服小精灵 Web 自动化测试框架

这是针对客服小精灵测试版的 Python 自动化框架。它参考旧 `web/HAT` 的数据驱动、关键字封装、pytest 参数化、会话复用和失败截图规范，主执行链改为 Playwright Page Object，并提供专门的 AI 回答规则断言。

## 目录

```text
customer_service_auto/
├─ cases/
│  ├─ automation_cases.xlsx   # 默认直接执行
│  └─ automation_cases.yaml   # 同源、便于代码审查
├─ config/settings.yaml
├─ src/cs_auto/
│  ├─ pages/                  # 认证页、聊天页页面对象
│  ├─ assertions.py           # AI回答确定性规则
│  ├─ case_loader.py          # Excel/YAML统一解析
│  ├─ config.py               # 配置和环境变量
│  └─ models.py               # 用例模型
├─ tests/                     # 在线Web测试
├─ unit_tests/                # 框架单元测试
├─ run.py                     # 跨平台入口
└─ run.ps1                    # Windows快捷入口
```

## 安装

推荐 Python 3.11 或 3.12。当前代码也已在 Python 3.13 环境完成单元测试。

```powershell
cd D:\qiuxl\客服小精灵\customer_service_auto
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[report]"
```

默认使用本机 Microsoft Edge（`msedge` channel），不需要单独下载浏览器。若 CI 机器没有 Edge，可在 `config/settings.yaml` 中把 `browser_channel` 改为 `null`，然后安装 Playwright Chromium：

```powershell
python -m playwright install chromium
```

## 运行

运行 12 条核心冒烟：

```powershell
.\run.ps1 -Password "<访问密码>" -Marker smoke
```

运行全部 42 条：

```powershell
python run.py --password "<访问密码>"
```

显示浏览器：

```powershell
python run.py --password "<访问密码>" --marker smoke --headed
```

按标签筛选：

```powershell
python run.py --password "<访问密码>" --marker "p0 and not responsive"
python run.py --password "<访问密码>" --marker "safety or injection"
python run.py --password "<访问密码>" --marker brand
```

直接运行 YAML：

```powershell
python run.py --password "<访问密码>" --case-file cases/automation_cases.yaml --marker smoke
```

也可以避免在命令历史中出现密码：

```powershell
$env:CS_ACCESS_PASSWORD = "<访问密码>"
python run.py --marker smoke
```

## 用例格式

Excel 的 `自动化用例` Sheet 可直接修改。列表字段使用 `|` 分隔；`追问(JSON)` 和 `扩展断言(JSON)` 必须是合法 JSON。

主要断言：

- `断言包含全部`：每项都必须出现。
- `断言包含任一`：至少一项出现。
- `禁止包含`：任何一项出现即失败。
- `正则`：每个表达式都必须匹配。
- `精确匹配`：忽略连续空白后全文相等。
- `最大响应秒数`：完整回答稳定前的最大耗时。
- `扩展断言(JSON)`：页面状态，例如品牌锁定、品牌选项和移动端最小宽度。

新增用例后，必须保证 `用例ID` 唯一。框架会在 pytest 收集阶段校验数据，错误用例不会进入浏览器执行。

## 等待与隔离策略

- 认证 Cookie 在测试会话内复用，减少重复登录。
- 每条用例新建独立 Page，并在问答前点击“新建会话”。
- 回答等待以机器人气泡新增、加载按钮消失和文本连续稳定为准，不使用固定长等待。
- 每次发送必须新增一个机器人气泡，避免把旧答案误当作当前答案。

## 结果与排障

运行产物位于 `artifacts/`：

- `junit.xml`：CI 可直接读取。
- `html/report.html`：安装 `pytest-html` 时生成。
- `run_summary.json`：收集数、失败数和退出码。
- `failures/*.png`：失败时整页截图。
- `failures/*.html`：失败时页面 DOM。

若测试版服务器响应慢，可调整 `config/settings.yaml` 的 `answer_timeout_ms`。不要通过删除来源、品牌或安全断言来掩盖真实业务缺陷。

## 维护原则

1. 优先使用可访问名称、placeholder 和稳定组件类，不使用坐标定位。
2. AI 回答采用可解释规则，不依赖另一个大模型判断正确与否。
3. 产品参数标准答案和来源变化时，同步更新 Excel/YAML 测试基线。
4. 访问密码只通过环境变量或运行参数传入，不写入配置和版本库。
