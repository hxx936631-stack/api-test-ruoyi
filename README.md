# 芋道（ruoyi-vue-pro）接口自动化测试

被测系统：`D:\ruoyi\ruoyi-vue-pro-master`，本地启动在 `http://localhost:48080`
接口文档：`http://localhost:48080/doc.html`（Knife4j，后端启动后浏览器打开）

## 目录说明

```
api-test-ruoyi/
├── requirements.txt   依赖清单（requests / pytest / pymysql）
├── pytest.ini         pytest 配置（去哪找用例、怎么打印）
├── conftest.py        全局 fixture：token / user_api / create_user / dept_api / create_dept / role_api / create_role / menu_api / create_menu
├── db.py              数据库工具：query_one 直查 MySQL（DictCursor + 参数化）
├── api/               接口层：一个模块一个类
│   ├── base.py        基础层：BASE_URL、tenant-id、token、超时，请求统一出口 _send
│   ├── auth_api.py    登录接口
│   ├── user_api.py    用户接口
│   ├── dept_api.py    部门接口
│   ├── role_api.py    角色接口
│   └── menu_api.py    菜单接口
├── test_login.py      认证（登录）接口用例（30 条）
├── test_user.py       用户接口用例（39 条）
├── test_dept.py       部门接口用例（15 条）
├── test_role.py       角色接口用例（18 条）
├── test_menu.py       菜单接口用例（16 条）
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
3. **用例互不依赖** —— 每条用例自己造数据，teardown 自动清理；部门/菜单 fixture 倒序删（先删子级再删父级）
4. **四层断言** —— HTTP 状态码 → 业务 code → 接口回查字段 → pymysql 直查数据库表（部门/角色创建、更新、删除成功用例）
5. **环境无关** —— `BASE_URL` / `TENANT_ID` / `DB_*` 走环境变量，一套用例能跑多个环境
6. **数据不污染** —— 只操作自己造的测试数据，绝不修改 admin 等真实数据；「系统内置角色不可改删」用例打 id=1，后端会先拦下，不会真的动到数据
7. **数据库校验** —— `db.py` 的 `query_one()` 用 DictCursor 返回 `dict`、`%s` 占位符 + `args` 参数化防 SQL 注入；芋道为逻辑删除，`deleted` 是 `bit(1)`，用 `CAST(deleted AS UNSIGNED)` 转数字后断言 0（未删）/ 1（已删）
8. **业务规则校验** —— 除参数校验（非空、长度）外，用例还覆盖了业务层规则：部门同父级重名、父部门不存在、有子部门不能删；角色名称/标识重复、标识不能为 `super_admin`、系统内置角色（type=1）不可改删
9. **鉴权判断** —— 是否免登录看有没有 `@PermitAll` 或是否在 `permit-all_urls` 白名单（如角色精简列表并不免登录，不带 token 返回 401）

## 用例覆盖（共 118 条）

| 文件 | 模块 | 条数 | 覆盖内容 |
|---|---|---|---|
| test_login.py | 认证 | 30 | login 12（成功+返回 token 字段 / token 可访问受保护接口 / 密码错误 / 账号不存在 / 空账号 / 空密码 / 账号 31 位 / 账号 3 位 / 非法字符 / 密码 17 位 / 新建用户登录成功 / 新建用户错密码）；register 6（成功+查库 / 重复账号 / 昵称空 / 密码过短 / 非法账号 / 注册后可登录）；logout 3（登出成功 / 登出后旧 token 返回 401 / 未登录调用不报错）；refresh-token 4（刷新成功 / 新 token 可用 / 无效 refreshToken / 缺失参数）；get-permission-info 3（管理员信息与角色权限 / 无 token 401 / 伪造 token 401）；扫码 2（生成二维码 / 未扫码轮询 status=0）。注：sms-login、send-sms-code、reset-password、social-login、social-auth-redirect、confirm-qrcode 依赖短信/社交/扫码 App 配置，本地未覆盖 |
| test_user.py | 用户 | 39 | create 7（成功+回查+查库 / 带部门创建 / 用户名重复 / 用户名非法字符 / 密码过短 / 手机号格式 / 不带 token）；update 4（改昵称成功+回查 / 昵称 31 字 / 不存在 / 不带 token）；update-status 4（停用后接口+查库 status=1 且登录提示禁用 / 停用后再启用可登录 / 不存在 / 管理员 id=1 不能禁用）；update-password 3（重置后旧密码失效新密码可登录 / 密码过短 / 不存在）；delete 5（成功+回查+查库 deleted=1+无法登录 / 不存在 / 管理员 id=1 不能删 / 批量删 2 个 / 不带 token 401）；查询 8（get 成功 / get 不存在 data 为 null / get-simple 精简字段 / page 按用户名 / page 按状态过滤 / page 不带 token 401 / list 按 ids / simple-list+list-all-simple+list-by-nickname）；profile 6（admin 个人信息 / 无 token 401 / 改昵称性别成功+回查+查库 / 无 token 401 / 旧密码错误 / 改密成功新旧密码验证）；导出 2（export-excel 与 get-import-template 返回合法 xlsx 文件流）。注：import 导入接口依赖上传文件未覆盖 |
| test_dept.py | 部门 | 15 | create 6（成功+回查+查库 / 名称为空 / 名称 31 字 / 父部门不存在 / 同级重名 / 不带 token）；update 2（成功+回查+查库 / 不存在）；delete 3（成功+回查+查库 deleted=1 / 有子部门不能删 / 不存在）；delete-list 1（批量删 2 个+回查）；get 2（存在 / 不存在时 data 为 null）；list 1（按名称模糊查） |
| test_role.py | 角色 | 18 | create 7（成功+回查+查库 type=2 / 名称为空 / 名称 31 字 / code 为 super_admin / 名称重复 / code 重复 / 不带 token）；update 3（成功+回查+查库 / 不存在 / 系统内置角色 id=1 不可改）；delete 4（成功+回查+查库 deleted=1 / 不存在 / 系统内置角色 id=1 不可删 / 批量删 2 个+回查）；get 2（存在 / 不存在 data 为 null）；page 1（按名称查）；simple-list 1（只含开启状态角色） |
| test_menu.py | 菜单 | 16 | create 5（成功+回查+查库 / 名称为空 / 父菜单不存在 / 子菜单创建 parentId 正确 / 不带 token）；update 3（成功+回查+查库 / 不存在 / 把自己设为父菜单）；delete 4（成功+回查+查库 deleted=1 / 不存在 / 有子菜单不能删 / 批量删 2 个+回查）；get 2（存在 / 不存在 data 为 null）；list 1（按名称查 + 按状态过滤）；simple-list 1（list-all-simple 与 simple-list 都包含新建启用菜单） |

## 下一步

- [x] 抽出 `api/` 层，把 URL 拼接和请求封装成类
- [x] 用例扩充到部门模块（15 条）
- [x] 加数据库校验（pymysql 直查 `system_dept` / `system_role` 表）
- [x] 用例扩充到角色模块（18 条）
- [x] 建 git 仓库，按功能分批提交（`22ae386` 初始化 / `dee34d7` 数据库校验 / `27a0d30` README / `f723202` 角色模块）
- [x] 用例扩充到菜单模块（16 条）
- [x] 接入 `pytest-html` 报告、推 GitHub 远端
- [x] 补用户模块 create / delete / get / page 用例（39 条）
- [ ] 接入 GitHub Actions CI（push 自动跑 pytest）
