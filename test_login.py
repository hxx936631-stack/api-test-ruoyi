"""
登录接口用例  POST /admin-api/system/auth/login
"""

from api.auth_api import AuthApi

auth_api = AuthApi()


def test_login_success():
    """正向：账号密码正确 → code=0 且能拿到 accessToken"""
    resp = auth_api.login("admin", "admin123")

    assert resp.status_code == 200

    body = resp.json()
    assert body["code"] == 0, f"登录失败：{body}"

    data = body["data"]
    assert data["accessToken"], "accessToken 为空"
    assert len(data["accessToken"]) > 20, "accessToken 长度异常，可能不是有效令牌"
    assert data["userId"] > 0


def test_login_wrong_password():
    """逆向：密码错误 → 业务码不为 0"""
    resp = auth_api.login("admin", "wrong_password_123")

    body = resp.json()
    assert body["code"] != 0, "密码错误居然登录成功了，这是个严重 bug"
    assert body["data"] is None, "登录失败时不应返回数据"


def test_login_empty_username():
    """边界：用户名为空 → 参数校验拦截"""
    resp = auth_api.login("", "admin123")

    body = resp.json()
    assert body["code"] != 0, "用户名为空居然登录成功了"
