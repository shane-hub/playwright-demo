# Python + Pytest + Playwright 分层自动化框架（含接口用例生成）

## 项目简介
- 分层架构：页面对象（Page Object）与测试用例分离，提升可维护性与复用性
- 请求拦截：UI 测试运行时自动拦截所有接口请求与响应并落库
- 用例生成：基于采集到的真实流量自动生成并运行接口测试
- 报告分离：UI 与接口测试分别生成独立测试报告

## 目录结构
- `pytest.ini`：测试标记（`ui`、`api`）
- `requirements.txt`：依赖列表
- `conftest.py`：网络拦截与采集，写入 `generated/network_log.json`（`/Users/jiahua/code/python-playwright-auto/conftest.py:83`）
- `ui/pages/base_page.py`：基础页面对象封装（`/Users/jiahua/code/python-playwright-auto/ui/pages/base_page.py:4`）
- `ui/pages/example_page.py`：示例页面对象（`/Users/jiahua/code/python-playwright-auto/ui/pages/example_page.py:5`）
- `tests/ui/test_ui_flow.py`：UI 用例示例（`/Users/jiahua/code/python-playwright-auto/tests/ui/test_ui_flow.py:5`）
- `tests/api/test_generated_api.py`：接口用例动态参数化（`/Users/jiahua/code/python-playwright-auto/tests/api/test_generated_api.py:25`）
- `scripts/run_all.py`：一键运行脚本（`/Users/jiahua/code/python-playwright-auto/scripts/run_all.py:11`）

## 安装依赖
- 使用系统 Python3：
  - `python3 -m pip install -r requirements.txt`
- 安装 Playwright 浏览器（至少 Chromium）：
  - `python3 -m playwright install chromium`

## 运行测试
- 仅运行 UI 并生成报告：
  - `pytest tests/ui --html reports/ui.html -q`
- 仅运行接口并生成报告：
  - `pytest tests/api --html reports/api.html -q`
- 一键运行（先 UI 后接口，分别生成报告）：
  - `python3 scripts/run_all.py`
- 通过标记运行：
  - `pytest -m ui --html reports/ui.html -q`
  - `pytest -m api --html reports/api.html -q`

## 报告查看
- UI 报告：`reports/ui.html`
- 接口报告：`reports/api.html`

## 拦截与生成逻辑
- 绑定事件：在 `page` 上监听 `request/response`（`/Users/jiahua/code/python-playwright-auto/conftest.py:19`、`:38`）
- 采集字段（请求）：`method/url/headers/params/post_data/resource_type`（`:27-36`）
- 采集字段（响应）：`status/url/headers/body/json_keys`（`:57-66`）
- 落库文件：`generated/network_log.json`（`:88-89`）
- 接口用例生成：读取落库 JSON 动态参数化并断言：
  - 状态码一致（`/Users/jiahua/code/python-playwright-auto/tests/api/test_generated_api.py:37`）
  - 若为 JSON：顶层键存在性一致（`:38-44`）

## 分层设计要点
- 页面层只封装元素与动作，示例：
  - `ExamplePage.open_httpbin_get()`（`/Users/jiahua/code/python-playwright-auto/ui/pages/example_page.py:9-10`）
- 测试层只调用页面方法与断言：
  - `test_example_httpbin`（`/Users/jiahua/code/python-playwright-auto/tests/ui/test_ui_flow.py:6-10`）

## 定制与扩展
- 过滤采集：可在 `conftest.py` 中按 `resource_type` 过滤 XHR/Fetch
- 断言增强：支持比对响应体片段、Schema 校验等
- 登录流程：将登录封装为页面方法并在 UI 用例前执行；采集的登录后请求可用于接口用例
- 报表升级：可替换或同时输出 `allure-pytest` 等更丰富的报告

## 常见问题
- 网络安装超时：若 `pip` 下载超时，可切换镜像或重试；Playwright 浏览器安装也需网络访问
