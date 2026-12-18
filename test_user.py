"""
用户模块用例  /admin-api/system/user
覆盖：create / update / update-status / update-password / delete / delete-list /
      get / get-simple / page / list / simple-list / list-all-simple / list-by-nickname /
      profile / export-excel / get-import-template
"""

from api.auth_api import AuthApi
from api.user_api import UserApi
from db import query_one


# ============ 创建用户 POST /create ============

def test_create_user_success(user_api, create_user):
    """正向：创建成功，接口回查 + 查库字段都对"""
    user_id, username = create_user(
        nickname="自动测试用户",
        sex=1,
        mobile="13800138000",
        email="autotest@example.com",
        remark="自动化测试创建",
    )
    assert user_id > 0

    detail = user_api.get(user_id).json()
    assert detail["code"] == 0, f"查询用户失败：{detail}"
    data = detail["data"]
    assert data["id"] == user_id
    assert data["username"] == username
    assert data["nickname"] == "自动测试用户"
    assert data["sex"] == 1
    assert data["mobile"] == "13800138000"
    assert data["email"] == "autotest@example.com"
    assert data["remark"] == "自动化测试创建"
    assert data["status"] == 0

    row = query_one(
        "SELECT username, nickname, sex, status, CAST(deleted AS UNSIGNED) AS deleted "
        "FROM system_users WHERE id = %s",
        (user_id,),
    )
    assert row is not None, f"数据库里查不到用户 {user_id}"
    assert row["username"] == username
    assert row["nickname"] == "自动测试用户"
    assert row["sex"] == 1
    assert row["status"] == 0
    assert row["deleted"] == 0


def test_create_user_with_dept(user_api, create_dept, create_user):
    """正向：带部门创建用户，详情和库里 dept_id 都指向该部门"""
    dept_id, dept_name = create_dept()
    user_id, _ = create_user(deptId=dept_id)

    data = user_api.get(user_id).json()["data"]
    assert data["deptId"] == dept_id
    assert data["deptName"] == dept_name

    row = query_one("SELECT dept_id FROM system_users WHERE id = %s", (user_id,))
    assert row["dept_id"] == dept_id


def test_create_user_duplicate_username(user_api, create_user):
    """业务规则：用户名重复 → 拦截"""
    _, username = create_user()
    body = user_api.create({
        "username": username,
        "password": "123456",
        "nickname": "重复用户",
        "sex": 1,
    }).json()
    assert body["code"] != 0, f"重复用户名居然创建成功：{body}"
    assert "账号已经存在" in body["msg"] or "用户账号" in body["msg"], f"错误提示不合理：{body['msg']}"


def test_create_user_invalid_username(user_api):
    """边界：用户名含下划线（只允许数字、字母）→ 参数校验拦截"""
    body = user_api.create({
        "username": "bad_user_1",
        "password": "123456",
        "nickname": "非法账号",
        "sex": 1,
    }).json()
    assert body["code"] != 0, f"非法用户名居然创建成功：{body}"
    assert "数字、字母" in body["msg"] or "账号" in body["msg"], f"错误提示不合理：{body['msg']}"


def test_create_user_password_too_short(user_api):
    """边界：密码 3 位，少于 4 位 → 参数校验拦截"""
    body = user_api.create({
        "username": "atshortpwd01",
        "password": "123",
        "nickname": "密码过短",
        "sex": 1,
    }).json()
    assert body["code"] != 0, f"密码过短居然创建成功：{body}"
    assert "4-16" in body["msg"] or "密码长度" in body["msg"], f"错误提示不合理：{body['msg']}"


def test_create_user_invalid_mobile(user_api):
    """边界：手机号格式不对 → 参数校验拦截"""
    body = user_api.create({
        "username": "atbadmobile01",
        "password": "123456",
        "nickname": "手机号不对",
        "sex": 1,
        "mobile": "123",
    }).json()
    assert body["code"] != 0, f"非法手机号居然创建成功：{body}"
    assert "手机号" in body["msg"], f"错误提示不合理：{body['msg']}"


def test_create_user_without_token():
    """权限：不带 token 创建 → 401"""
    body = UserApi().create({
        "username": "atnotoken01",
        "password": "123456",
        "nickname": "无权限创建",
        "sex": 1,
    }).json()
    assert body.get("code") == 401, f"未登录居然能创建用户：{body}"


# ============ 修改用户 PUT /update ============

def test_update_user_success(user_api, create_user):
    """正向：修改昵称成功，且回查确认数据真的落库了"""
    user_id, username = create_user()
    new_nickname = "改过的昵称"

    resp = user_api.update({
        "id": user_id,
        "username": username,
        "nickname": new_nickname,
        "password": "123456",
        "sex": 1,
    })
    body = resp.json()
    assert resp.status_code == 200
    assert body["code"] == 0, f"修改失败：{body}"

    detail = user_api.get(user_id).json()
    assert detail["code"] == 0, f"查询详情失败：{detail}"
    assert detail["data"]["nickname"] == new_nickname, (
        f"昵称未更新：期望 {new_nickname}，实际 {detail['data']['nickname']}"
    )


def test_update_nickname_too_long(user_api, create_user):
    """边界：昵称 31 个字符，超过 @Size(max=30) → 应该被拦截"""
    user_id, username = create_user()
    too_long_nickname = "测" * 31

    resp = user_api.update({
        "id": user_id,
        "username": username,
        "nickname": too_long_nickname,
        "password": "123456",
        "sex": 1,
    })
    body = resp.json()

    assert body["code"] != 0, f"昵称超长居然修改成功，这是个 bug：{body}"
    assert "昵称" in body["msg"] or "30" in body["msg"], f"错误提示不合理：{body['msg']}"


def test_update_user_not_exist(user_api):
    """异常：修改一个不存在的用户 id → 应该报错"""
    resp = user_api.update({
        "id": 99999999,
        "username": "not_exist_user",
        "nickname": "不存在的用户",
        "password": "123456",
        "sex": 1,
    })
    body = resp.json()

    assert body["code"] != 0, f"不存在的用户居然修改成功，这是个 bug：{body}"


def test_update_without_token():
    """权限：不带 token 请求 → 应该返回 401"""
    resp = UserApi().update({          # 不传 token，只有 tenant-id
        "id": 1,
        "username": "admin",
        "nickname": "无权限",
        "password": "123456",
    })
    body = resp.json()

    assert body.get("code") == 401, f"未登录居然能修改用户，这是越权漏洞：{body}"


# ============ 修改用户状态 PUT /update-status ============

def test_update_status_disable_and_login_blocked(user_api, create_user):
    """正向：停用用户 → 回查/库里 status=1，且该用户无法登录"""
    user_id, username = create_user()

    body = user_api.update_status(user_id, 1).json()
    assert body["code"] == 0, f"停用用户失败：{body}"

    assert user_api.get(user_id).json()["data"]["status"] == 1
    row = query_one("SELECT status FROM system_users WHERE id = %s", (user_id,))
    assert row["status"] == 1

    login = AuthApi().login(username, "123456").json()
    assert login["code"] != 0, f"被停用的用户居然还能登录：{login}"
    assert "禁用" in login["msg"], f"错误提示不合理：{login['msg']}"


def test_update_status_enable_back(user_api, create_user):
    """正向：停用后再启用 → status 回到 0，可以正常登录"""
    user_id, username = create_user()
    assert user_api.update_status(user_id, 1).json()["code"] == 0
    assert user_api.update_status(user_id, 0).json()["code"] == 0

    assert user_api.get(user_id).json()["data"]["status"] == 0
    login = AuthApi().login(username, "123456").json()
    assert login["code"] == 0, f"重新启用后登录失败：{login}"


def test_update_status_not_exist(user_api):
    """异常：停用不存在的用户 → 业务校验拦截"""
    body = user_api.update_status(99999999, 1).json()
    assert body["code"] != 0, f"不存在的用户居然能改状态：{body}"
    assert "用户不存在" in body["msg"], f"错误提示不合理：{body['msg']}"


def test_update_status_admin_blocked(user_api):
    """权限：超级管理员（id=1）不能禁用"""
    body = user_api.update_status(1, 1).json()
    assert body["code"] != 0, f"超级管理员居然能被禁用：{body}"
    assert "不能禁用" in body["msg"], f"错误提示不合理：{body['msg']}"


# ============ 重置用户密码 PUT /update-password ============

def test_update_password_success(user_api, create_user):
    """正向：重置密码后旧密码登录失败，新密码登录成功"""
    user_id, username = create_user()

    body = user_api.update_password(user_id, "654321").json()
    assert body["code"] == 0, f"重置密码失败：{body}"

    old_login = AuthApi().login(username, "123456").json()
    assert old_login["code"] != 0, f"旧密码居然还能登录：{old_login}"

    new_login = AuthApi().login(username, "654321").json()
    assert new_login["code"] == 0, f"新密码登录失败：{new_login}"
    assert new_login["data"]["userId"] == user_id


def test_update_password_too_short(user_api, create_user):
    """边界：新密码 3 位，少于 4 位 → 参数校验拦截"""
    user_id, _ = create_user()
    body = user_api.update_password(user_id, "123").json()
    assert body["code"] != 0, f"密码过短居然重置成功：{body}"
    assert "密码" in body["msg"], f"错误提示不合理：{body['msg']}"


def test_update_password_not_exist(user_api):
    """异常：重置不存在用户的密码 → 业务校验拦截"""
    body = user_api.update_password(99999999, "654321").json()
    assert body["code"] != 0, f"不存在的用户居然能重置密码：{body}"
    assert "用户不存在" in body["msg"], f"错误提示不合理：{body['msg']}"


# ============ 删除用户 DELETE /delete、/delete-list ============

def test_delete_user_success(user_api, create_user):
    """正向：删除成功，回查查不到，库里逻辑删除 deleted=1，且无法再登录"""
    user_id, username = create_user()

    body = user_api.delete(user_id).json()
    assert body["code"] == 0, f"删除用户失败：{body}"

    detail = user_api.get(user_id).json()
    assert detail["data"] is None, f"删除后居然还能查到：{detail}"

    row = query_one(
        "SELECT CAST(deleted AS UNSIGNED) AS deleted FROM system_users WHERE id = %s",
        (user_id,),
    )
    assert row is not None, "逻辑删除后数据库里那行应该还在"
    assert row["deleted"] == 1, f"数据库里没有被逻辑删除：{row}"

    login = AuthApi().login(username, "123456").json()
    assert login["code"] != 0, f"已删除的用户居然还能登录：{login}"


def test_delete_user_not_exist(user_api):
    """异常：删除不存在的用户 → 业务校验拦截"""
    body = user_api.delete(99999999).json()
    assert body["code"] != 0, f"不存在的用户居然删除成功：{body}"
    assert "用户不存在" in body["msg"], f"错误提示不合理：{body['msg']}"


def test_delete_admin_blocked(user_api):
    """权限：超级管理员（id=1）不能删除"""
    body = user_api.delete(1).json()
    assert body["code"] != 0, f"超级管理员居然能被删除：{body}"
    assert "不能删除" in body["msg"], f"错误提示不合理：{body['msg']}"


def test_batch_delete_users(user_api, create_user):
    """正向：批量删 2 个用户，回查都查不到"""
    id1, _ = create_user()
    id2, _ = create_user()

    body = user_api.batch_delete([id1, id2]).json()
    assert body["code"] == 0, f"批量删除失败：{body}"

    assert user_api.get(id1).json()["data"] is None
    assert user_api.get(id2).json()["data"] is None


def test_delete_without_token():
    """权限：不带 token 删除 → 401"""
    body = UserApi().delete(99999999).json()
    assert body.get("code") == 401, f"未登录居然能调删除接口：{body}"


# ============ 查询用户 GET /get、/get-simple、/page、/list、精简列表 ============

def test_get_user_success(user_api, create_user):
    """正向：查已存在的用户，字段一致"""
    user_id, username = create_user(nickname="查询测试昵称", sex=2, mobile="13900139000")

    body = user_api.get(user_id).json()
    assert body["code"] == 0, f"查询用户失败：{body}"

    data = body["data"]
    assert data["id"] == user_id
    assert data["username"] == username
    assert data["nickname"] == "查询测试昵称"
    assert data["sex"] == 2
    assert data["mobile"] == "13900139000"
    assert data["status"] == 0


def test_get_user_not_exist(user_api):
    """边界：查不存在的用户 → code=0 但 data 为 None（接口设计如此）"""
    body = user_api.get(99999999).json()
    assert body["code"] == 0
    assert body["data"] is None


def test_get_simple_user(user_api, create_user):
    """正向：精简信息只返回 id/nickname/avatar/sex/deptId 等核心字段"""
    user_id, _ = create_user(nickname="精简昵称", sex=2)

    body = user_api.get_simple(user_id).json()
    assert body["code"] == 0, f"查询用户精简信息失败：{body}"
    data = body["data"]
    assert data["id"] == user_id
    assert data["nickname"] == "精简昵称"
    assert data["sex"] == 2
    assert "username" not in data, f"精简信息不该带 username：{data}"


def test_page_users_by_username(user_api, create_user):
    """正向：分页按用户名查，只返回刚造的那条，分页参数生效"""
    user_id, username = create_user()

    body = user_api.page(page_no=1, page_size=1, username=username).json()
    assert body["code"] == 0, f"分页查询用户失败：{body}"

    data = body["data"]
    assert data["total"] == 1, f"按唯一用户名查应只有 1 条：{data}"
    assert len(data["list"]) == 1
    assert data["list"][0]["id"] == user_id


def test_page_users_by_status(user_api, create_user):
    """正向：按状态过滤 → 停用的用户出现在 status=1，不出现在 status=0"""
    user_id, username = create_user()
    assert user_api.update_status(user_id, 1).json()["code"] == 0

    disabled = user_api.page(username=username, status=1).json()["data"]
    ids = [u["id"] for u in disabled["list"]]
    assert user_id in ids, f"按停用状态应能查到：{disabled}"

    enabled = user_api.page(username=username, status=0).json()["data"]
    ids = [u["id"] for u in enabled["list"]]
    assert user_id not in ids, f"停用用户不该出现在启用列表：{enabled}"


def test_page_users_without_token(user_api):
    """权限：不带 token 分页查用户 → 401"""
    body = UserApi().page().json()
    assert body.get("code") == 401, f"未登录居然能分页查用户：{body}"


def test_list_users_by_ids(user_api, create_user):
    """正向：按 ids 批量查用户详情"""
    id1, _ = create_user(nickname="批量查1")
    id2, _ = create_user(nickname="批量查2")

    body = user_api.list([id1, id2]).json()
    assert body["code"] == 0, f"按 ids 查用户失败：{body}"
    ids = [u["id"] for u in body["data"]]
    assert id1 in ids and id2 in ids, f"按 ids 查不到刚造的用户：{ids}"


def test_simple_lists_and_nickname_search(user_api, create_user):
    """正向：simple-list / list-all-simple / list-by-nickname 都能找到刚造的用户"""
    user_id, _ = create_user(nickname="昵称搜索专用")

    for label, resp in (
        ("simple-list", user_api.simple_list()),
        ("list-all-simple", user_api.list_all_simple()),
    ):
        body = resp.json()
        assert body["code"] == 0, f"{label} 查询失败：{body}"
        ids = [u["id"] for u in body["data"]]
        assert user_id in ids, f"{label} 里查不到刚造的用户：{user_id}"

    body = user_api.list_by_nickname("昵称搜索").json()
    assert body["code"] == 0, f"按昵称搜索失败：{body}"
    ids = [u["id"] for u in body["data"]]
    assert user_id in ids, f"按昵称模糊搜索查不到刚造的用户：{ids}"


# ============ 个人中心 /profile ============

def test_profile_get_admin(token):
    """正向：当前登录（admin）的个人信息"""
    body = UserApi(token).profile_get().json()
    assert body["code"] == 0, f"获取个人信息失败：{body}"

    data = body["data"]
    assert data["id"] == 1
    assert data["username"] == "admin"
    assert data["nickname"], "昵称为空"


def test_profile_get_without_token():
    """权限：不带 token 获取个人信息 → 401"""
    body = UserApi().profile_get().json()
    assert body.get("code") == 401, f"未登录居然能拿到个人信息：{body}"


def test_profile_update_success(user_api, create_user):
    """正向：普通用户修改自己的昵称/性别 → 管理员接口回查 + 查库都对"""
    user_id, username = create_user()
    user_token = AuthApi().login(username, "123456").json()["data"]["accessToken"]

    body = UserApi(user_token).profile_update({
        "nickname": "个人改的昵称",
        "sex": 2,
    }).json()
    assert body["code"] == 0, f"修改个人信息失败：{body}"

    data = user_api.get(user_id).json()["data"]
    assert data["nickname"] == "个人改的昵称"
    assert data["sex"] == 2

    row = query_one("SELECT nickname, sex FROM system_users WHERE id = %s", (user_id,))
    assert row["nickname"] == "个人改的昵称"
    assert row["sex"] == 2


def test_profile_update_without_token():
    """权限：不带 token 修改个人信息 → 401"""
    body = UserApi().profile_update({"nickname": "无权限"}).json()
    assert body.get("code") == 401, f"未登录居然能改个人信息：{body}"


def test_profile_update_password_wrong_old(user_api, create_user):
    """异常：旧密码填错 → 业务校验拦截"""
    _, username = create_user()
    user_token = AuthApi().login(username, "123456").json()["data"]["accessToken"]

    body = UserApi(user_token).profile_update_password("000000", "111111").json()
    assert body["code"] != 0, f"旧密码错误居然改密成功：{body}"
    assert "密码校验失败" in body["msg"], f"错误提示不合理：{body['msg']}"


def test_profile_update_password_success(user_api, create_user):
    """正向：旧密码正确改密成功，旧密码登录失败、新密码登录成功"""
    user_id, username = create_user()
    user_token = AuthApi().login(username, "123456").json()["data"]["accessToken"]

    body = UserApi(user_token).profile_update_password("123456", "111111").json()
    assert body["code"] == 0, f"修改个人密码失败：{body}"

    assert AuthApi().login(username, "123456").json()["code"] != 0, "旧密码居然还能登录"
    new_login = AuthApi().login(username, "111111").json()
    assert new_login["code"] == 0, f"新密码登录失败：{new_login}"
    assert new_login["data"]["userId"] == user_id


# ============ 导入导出 ============

def test_export_excel(user_api):
    """正向：导出用户 Excel 返回文件流（xlsx 以 PK 开头且内容非空）"""
    resp = user_api.export_excel()
    assert resp.status_code == 200
    assert resp.content[:2] == b"PK", f"导出的不是 xlsx 文件：前 10 字节 {resp.content[:10]!r}"
    assert len(resp.content) > 1000, "导出的 Excel 内容过小"


def test_get_import_template(user_api):
    """正向：下载用户导入模板返回 xlsx 文件流"""
    resp = user_api.import_template()
    assert resp.status_code == 200
    assert resp.content[:2] == b"PK", f"模板不是 xlsx 文件：前 10 字节 {resp.content[:10]!r}"
    assert len(resp.content) > 1000, "模板内容过小"
