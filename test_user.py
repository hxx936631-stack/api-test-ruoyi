"""
用户模块用例  PUT /admin-api/system/user/update（修改用户）
"""

from api.user_api import UserApi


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
