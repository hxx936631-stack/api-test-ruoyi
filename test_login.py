"""
认证（登录）模块用例  /admin-api/system/auth
覆盖：login / register / logout / refresh-token / get-permission-info / 扫码登录
"""

import time

import pytest

from api.auth_api import AuthApi
from api.base import BaseApi
from conftest import ADMIN_USERNAME, ADMIN_PASSWORD
from db import query_one

auth_api = AuthApi()


@pytest.fixture
def fresh_login():
    """单独登录一次拿到一对新 token；用例结束自动登出，不影响会话 token"""
    body = AuthApi().login(ADMIN_USERNAME, ADMIN_PASSWORD).json()
    assert body["code"] == 0, f"前置登录失败：{body}"
    data = body["data"]
    yield data
    AuthApi(data["accessToken"]).logout()


@pytest.fixture
def register_account(user_api):
    """走 /auth/register 注册一个临时账号，返回 (userId, username)；用例结束用管理员接口删除"""
    created_ids = []

    def _register(**overrides):
        username = f"reg{int(time.time() * 1000) % 100000000}"
        payload = {
            "username": username,
            "nickname": "自动注册用户",
            "password": "123456",
        }
        payload.update(overrides)

        body = auth_api.register(payload).json()
        assert body["code"] == 0, f"注册失败：{body}"

        user_id = body["data"]["userId"]
        created_ids.append(user_id)
        return user_id, payload["username"]

    yield _register

    for user_id in created_ids:
        user_api.delete(user_id)


# ============ 登录 POST /auth/login ============

def test_login_success(fresh_login):
    """正向：账号密码正确 → code=0，返回 accessToken / refreshToken / userId / expiresTime"""
    data = fresh_login
    assert data["accessToken"], "accessToken 为空"
    assert len(data["accessToken"]) > 20, "accessToken 长度异常，可能不是有效令牌"
    assert data["refreshToken"], "refreshToken 为空"
    assert data["userId"] > 0
    assert data["expiresTime"] > time.time() * 1000, "过期时间应晚于当前时间"


def test_login_token_can_access_protected_api(fresh_login):
    """正向：登录拿到的 accessToken 能调用需要鉴权的接口"""
    body = AuthApi(fresh_login["accessToken"]).get_permission_info().json()
    assert body["code"] == 0, f"用登录拿到的 token 调受保护接口失败：{body}"
    assert body["data"]["user"]["username"] == ADMIN_USERNAME


def test_login_wrong_password():
    """逆向：密码格式合法但错误 → 业务码不为 0，提示账号密码不正确，不返回数据"""
    body = auth_api.login(ADMIN_USERNAME, "wrong123").json()
    assert body["code"] != 0, "密码错误居然登录成功了，这是个严重 bug"
    assert body["data"] is None, "登录失败时不应返回数据"
    assert "账号密码不正确" in body["msg"], f"错误提示不合理：{body['msg']}"


def test_login_user_not_exist():
    """逆向：账号不存在 → 与密码错误返回同样的提示（不暴露账号是否存在）"""
    body = auth_api.login("nosuchuser99", "admin123").json()
    assert body["code"] != 0, "不存在的账号居然登录成功了"
    assert body["data"] is None
    assert "账号密码不正确" in body["msg"], f"错误提示不合理：{body['msg']}"


def test_login_empty_username():
    """边界：用户名为空 → 参数校验拦截"""
    body = auth_api.login("", "admin123").json()
    assert body["code"] != 0, "用户名为空居然登录成功了"
    assert "账号" in body["msg"], f"错误提示不合理：{body['msg']}"


def test_login_empty_password():
    """边界：密码为空 → 参数校验拦截"""
    body = auth_api.login("admin", "").json()
    assert body["code"] != 0, "密码为空居然登录成功了"
    assert "密码" in body["msg"], f"错误提示不合理：{body['msg']}"


def test_login_username_too_long():
    """边界：账号 31 位，超过 4-30 → 参数校验拦截"""
    body = auth_api.login("a" * 31, "admin123").json()
    assert body["code"] != 0, "账号超长居然登录成功了"
    assert "账号" in body["msg"] and ("4-30" in body["msg"] or "格式" in body["msg"]), f"错误提示不合理：{body['msg']}"


def test_login_username_too_short():
    """边界：账号 3 位，少于 4 位 → 参数校验拦截"""
    body = auth_api.login("abc", "admin123").json()
    assert body["code"] != 0, "账号过短居然登录成功了"
    assert "账号" in body["msg"] and ("4-30" in body["msg"] or "格式" in body["msg"]), f"错误提示不合理：{body['msg']}"


def test_login_username_invalid_chars():
    """边界：账号含下划线（只允许数字、字母）→ 参数校验拦截"""
    body = auth_api.login("bad_user", "admin123").json()
    assert body["code"] != 0, "非法账号格式居然登录成功了"
    assert "账号格式" in body["msg"] or "数字以及字母" in body["msg"], f"错误提示不合理：{body['msg']}"


def test_login_password_too_long():
    """边界：密码 17 位，超过 4-16 → 参数校验拦截"""
    body = auth_api.login("admin", "p" * 17).json()
    assert body["code"] != 0, "密码超长居然登录成功了"
    assert "4-16" in body["msg"] or "密码长度" in body["msg"], f"错误提示不合理：{body['msg']}"


def test_created_user_can_login(create_user):
    """正向：通过用户管理新建的用户，能用设置的密码登录成功"""
    user_id, username = create_user()

    body = auth_api.login(username, "123456").json()
    assert body["code"] == 0, f"新建用户登录失败：{body}"
    assert body["data"]["userId"] == user_id, f"登录返回的 userId 不对：{body['data']}"


def test_created_user_wrong_password(create_user):
    """逆向：新建用户用错误密码登录 → 失败"""
    _, username = create_user()

    body = auth_api.login(username, "wrong123").json()
    assert body["code"] != 0, "新建用户用错密码居然登录成功了"
    assert "账号密码不正确" in body["msg"], f"错误提示不合理：{body['msg']}"


# ============ 注册 POST /auth/register ============

def test_register_success(register_account):
    """正向：注册成功返回 userId/token，接口可用且库里落库 deleted=0"""
    user_id, username = register_account()
    assert user_id > 0

    row = query_one(
        "SELECT username, CAST(deleted AS UNSIGNED) AS deleted "
        "FROM system_users WHERE id = %s",
        (user_id,),
    )
    assert row is not None, f"数据库里查不到注册用户 {user_id}"
    assert row["username"] == username
    assert row["deleted"] == 0


def test_register_duplicate_username(register_account):
    """业务规则：同一账号重复注册 → 拦截"""
    _, username = register_account()

    body = auth_api.register({
        "username": username,
        "nickname": "重复注册",
        "password": "123456",
    }).json()
    assert body["code"] != 0, f"重复账号居然注册成功：{body}"
    assert "已经存在" in body["msg"] or "账号" in body["msg"], f"错误提示不合理：{body['msg']}"


def test_register_empty_nickname():
    """边界：昵称为空 → 参数校验拦截"""
    body = auth_api.register({
        "username": f"reg{int(time.time() * 1000) % 100000000}",
        "nickname": "",
        "password": "123456",
    }).json()
    assert body["code"] != 0, "昵称为空居然注册成功"
    assert "昵称" in body["msg"] or "不能为空" in body["msg"], f"错误提示不合理：{body['msg']}"


def test_register_password_too_short():
    """边界：密码 3 位，少于 4 位 → 参数校验拦截"""
    body = auth_api.register({
        "username": f"reg{int(time.time() * 1000) % 100000000}",
        "nickname": "密码过短",
        "password": "123",
    }).json()
    assert body["code"] != 0, "密码过短居然注册成功"
    assert "4-16" in body["msg"] or "密码长度" in body["msg"], f"错误提示不合理：{body['msg']}"


def test_register_username_invalid_chars():
    """边界：账号含下划线（只允许数字、字母）→ 参数校验拦截"""
    body = auth_api.register({
        "username": "bad_reg_user",
        "nickname": "非法账号",
        "password": "123456",
    }).json()
    assert body["code"] != 0, "非法账号格式居然注册成功"
    assert "数字、字母" in body["msg"] or "账号" in body["msg"], f"错误提示不合理：{body['msg']}"


def test_registered_user_can_login(register_account):
    """闭环：注册的账号可以用同一套账号密码登录成功"""
    user_id, username = register_account()

    body = auth_api.login(username, "123456").json()
    assert body["code"] == 0, f"注册的账号登录失败：{body}"
    assert body["data"]["userId"] == user_id


# ============ 登出 POST /auth/logout ============

def test_logout_success(fresh_login):
    """正向：带 token 登出 → code=0，data=True"""
    body = AuthApi(fresh_login["accessToken"]).logout().json()
    assert body["code"] == 0, f"登出失败：{body}"
    assert body["data"] is True


def test_logout_makes_token_invalid(fresh_login):
    """安全：登出后原 accessToken 失效，再访问受保护接口返回 401"""
    token = fresh_login["accessToken"]
    assert AuthApi(token).logout().json()["code"] == 0

    body = AuthApi(token).get_permission_info().json()
    assert body.get("code") == 401, f"登出后旧 token 居然还能用：{body}"


def test_logout_without_token():
    """边界：未登录调用登出 → 不报错（接口设计为幂等）"""
    body = AuthApi().logout().json()
    assert body["code"] == 0, f"未登录调用登出报错了：{body}"
    assert body["data"] is True


# ============ 刷新令牌 POST /auth/refresh-token ============

def test_refresh_token_success(fresh_login):
    """正向：用 refreshToken 换到新的 accessToken / refreshToken"""
    body = auth_api.refresh_token(fresh_login["refreshToken"]).json()
    assert body["code"] == 0, f"刷新令牌失败：{body}"

    data = body["data"]
    assert data["userId"] == fresh_login["userId"]
    assert data["accessToken"], "刷新后 accessToken 为空"
    assert data["refreshToken"], "刷新后 refreshToken 为空"
    assert data["expiresTime"] > time.time() * 1000


def test_refresh_token_new_access_token_works(fresh_login):
    """正向：刷新得到的新 accessToken 可以正常访问受保护接口"""
    body = auth_api.refresh_token(fresh_login["refreshToken"]).json()
    new_token = body["data"]["accessToken"]

    info = AuthApi(new_token).get_permission_info().json()
    assert info["code"] == 0, f"新 accessToken 调用受保护接口失败：{info}"


def test_refresh_token_invalid():
    """异常：refreshToken 无效 → 业务校验拦截"""
    body = auth_api.refresh_token("bad_refresh_token").json()
    assert body["code"] != 0, f"无效的 refreshToken 居然刷新成功：{body}"
    assert "无效" in body["msg"] or "refreshToken" in body["msg"], f"错误提示不合理：{body['msg']}"


def test_refresh_token_missing():
    """边界：不传 refreshToken → 参数缺失拦截"""
    resp = BaseApi()._send("POST", AuthApi.REFRESH_TOKEN_PATH)
    body = resp.json()
    assert body["code"] != 0, f"不传 refreshToken 居然刷新成功：{body}"
    assert "refreshToken" in body["msg"] or "缺失" in body["msg"], f"错误提示不合理：{body['msg']}"


# ============ 获取登录用户权限 GET /auth/get-permission-info ============

def test_get_permission_info_success(token):
    """正向：管理员 token 返回用户信息 / 角色 / 权限列表"""
    body = AuthApi(token).get_permission_info().json()
    assert body["code"] == 0, f"获取权限信息失败：{body}"

    data = body["data"]
    assert data["user"]["username"] == ADMIN_USERNAME
    assert data["user"]["id"] > 0
    assert "super_admin" in data["roles"], f"管理员应包含 super_admin 角色：{data['roles']}"
    assert isinstance(data["permissions"], list) and len(data["permissions"]) > 0


def test_get_permission_info_without_token():
    """权限：不带 token → 401"""
    body = AuthApi().get_permission_info().json()
    assert body.get("code") == 401, f"未登录居然能拿到权限信息：{body}"


def test_get_permission_info_invalid_token():
    """权限：伪造 token → 401"""
    body = AuthApi("invalid_token_123").get_permission_info().json()
    assert body.get("code") == 401, f"伪造 token 居然能拿到权限信息：{body}"


# ============ 扫码登录 ============

def test_create_qrcode_success(token):
    """正向：生成扫码登录二维码，返回 qrcodeId / secret / qrContent / 有效期"""
    body = AuthApi(token).create_qrcode().json()
    assert body["code"] == 0, f"生成二维码失败：{body}"

    data = body["data"]
    assert data["qrcodeId"], "qrcodeId 为空"
    assert data["secret"], "secret 为空"
    assert data["qrContent"].startswith("YuDaoLogin:"), f"二维码内容格式不对：{data['qrContent']}"
    assert data["expiresIn"] > 0


def test_qrcode_poll_waiting(token):
    """状态：生成后还没人扫码 → 轮询返回 status=0（等待扫码）、login 为空"""
    qrcode = AuthApi(token).create_qrcode().json()["data"]

    body = auth_api.qrcode_poll({
        "qrcodeId": qrcode["qrcodeId"],
        "secret": qrcode["secret"],
    }).json()
    assert body["code"] == 0, f"轮询二维码状态失败：{body}"
    assert body["data"]["status"] == 0, f"未扫码时 status 应为 0：{body['data']}"
    assert body["data"]["login"] is None
