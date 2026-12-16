# 芋道（ruoyi-vue-pro）接口自动化测试

被测系统：`D:\ruoyi\ruoyi-vue-pro-master`，本地启动在 `http://localhost:48080`
接口文档：`http://localhost:48080/doc.html`（Knife4j，后端启动后浏览器打开）

## 目录说明

```
api-test-ruoyi/
├── requirements.txt   依赖清单（requests / pytest / pymysql）
├── pytest.ini         pytest 配置（去哪找用例、怎么打印）
├── conftest.py        全局 fixture：token / user_api / create_user / dept_api / create_dept
├── db.py              数据库工具：query_one 直查 MySQL（DictCursor + 参数化）
├── api/               接口层：一个模块一个类
│   ├── base.py        基础层：BASE_URL、tenant-id、token、超时，请求统一出口 _send
│   ├── auth_api.py    登录接口
│   ├── user_api.py    用户接口
│   └── dept_api.py    部门接口
├── test_login.py      登录接口用例（3 条）
├── test_user.py       用户接口用例（4 条）
├── test_dept.py       部门接口用例（15 条）
└── reports/           测试报告输出目录
```

## 怎么跑

```bash
# 1. 装依赖（只需一次）
pip install -r requirements.txt

# 2. 确认被测系统已启动：Redis + 后端 48080 + MySQL 3306
#    redis-cli ping  ->  PONG
#    浏览器打开 http://localhost:48080/doc.html 能显示，就说明后端 OK

# 3. 跑全部用例
pytest

# 4. 只跑某个文件 / 某条用例
pytest test_dept.py
pytest test_dept.py::test_create_dept_success

# 5. 看详细日志
pytest -s
```

## 切换环境

地址写在 `api/base.py` 里，数据库连接写在 `db.py` 里，通过环境变量覆盖，**不用改用例代码**：

```bash
# Windows CMD
set BASE_URL=http://test.xxx.com && pytest

# PowerShell
$env:BASE_URL="http://test.xxx.com"; pytest
```

其他环境变量：

- 接口：`BASE_URL`、`TENANT_ID`（默认 1）、`ADMIN_USERNAME`、`ADMIN_PASSWORD`
- 数据库：`DB_HOST`（默认 127.0.0.1）、`DB_PORT`（3306）、`DB_USER`、`DB_PASSWORD`、`DB_NAME`（ruoyi-vue-pro-jdk8）

## 设计要点（面试要能讲）

1. **三层分层** —— 用例层（`test_*.py`）只写调接口和断言；接口层（`api/*_api.py`）管 URL 和参数；基础层（`api/base.py`）管地址、请求头、超时。用例里不出现 URL 和 requests 调用
2. **token 只登录一次** —— `token` fixture 用 `scope="session"`，整个会话复用，不重复登录
3. **用例互不依赖** —— 每条用例自己造数据，teardown 自动清理；部门 fixture 倒序删（先删子部门再删父部门）
4. **四层断言** —— HTTP 状态码 → 业务 code → 接口回查字段 → pymysql 直查数据库表（创建/更新/删除 3 条成功用例）
5. **环境无关** —— `BASE_URL` / `TENANT_ID` / `DB_*` 走环境变量，一套用例能跑多个环境
6. **数据不污染** —— 只操作自己造的测试数据，绝不修改 admin 等真实数据
7. **数据库校验** —— `db.py` 的 `query_one()` 用 DictCursor 返回 `dict`、`%s` 占位符 + `args` 参数化防 SQL 注入；芋道为逻辑删除，`deleted` 是 `bit(1)`，用 `CAST(deleted AS UNSIGNED)` 转数字后断言 0（未删）/ 1（已删）

## 用例覆盖（共 22 条）

| 文件 | 模块 | 条数 | 覆盖内容 |
|---|---|---|---|
| test_login.py | 登录 | 3 | 登录成功 / 密码错误 / 用户名为空 |
| test_user.py | 用户 | 4 | 改昵称成功+回查 / 昵称 31 字超长 / 修改不存在用户 / 不带 token |
| test_dept.py | 部门 | 15 | create 6（成功+回查+查库 / 名称为空 / 名称 31 字 / 父部门不存在 / 同级重名 / 不带 token）；update 2（成功+回查+查库 / 不存在）；delete 3（成功+回查+查库 deleted=1 / 有子部门不能删 / 不存在）；delete-list 1（批量删 2 个+回查）；get 2（存在 / 不存在时 data 为 null）；list 1（按名称模糊查） |

## 下一步

- [x] 抽出 `api/` 层，把 URL 拼接和请求封装成类
- [x] 用例扩充到部门模块（15 条）
- [x] 加数据库校验（pymysql 直查 `system_dept` 表）
- [x] 建 git 仓库，按功能分批提交（`22ae386` 初始化 / `dee34d7` 数据库校验）
- [ ] 用例扩充到角色、菜单模块
- [ ] 接入 `pytest-html` 报告、CI 定时跑
