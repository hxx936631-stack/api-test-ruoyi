"""
全局配置与公共 fixture

请求怎么发交给 api/ 层，这里只负责"准备数据、准备客户端"
- token：整个会话只登录一次
- user_api：带 token 的用户接口客户端
- create_user：造测试用户，用例结束自动删除
"""

import os
import time

import pytest

from api.auth_api import AuthApi
from api.user_api import UserApi
from api.dept_api import DeptApi
from api.role_api import RoleApi
from api.menu_api import MenuApi


ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123")


@pytest.fixture(scope="session")
def token():
    """登录一次，整个会话共用"""
    resp = AuthApi().login(ADMIN_USERNAME, ADMIN_PASSWORD)
    body = resp.json()
    assert body["code"] == 0, f"登录失败，返回：{body}"
    return body["data"]["accessToken"]


@pytest.fixture
def user_api(token):
    """带 token 的用户接口客户端，用例里直接 user_api.update(...)"""
    return UserApi(token)


@pytest.fixture
def create_user(user_api):
    """造一个测试用户，返回 (用户 id, 用户名)；用例结束自动删除"""
    created_ids = []

    def _create(**overrides):
        username = f"at{int(time.time() * 1000) % 100000000}"
        payload = {
            "username": username,
            "password": "123456",
            "nickname": "自动测试用户",
            "sex": 1,
        }
        payload.update(overrides)

        body = user_api.create(payload).json()
        assert body["code"] == 0, f"造数据失败，返回：{body}"

        user_id = body["data"]
        created_ids.append(user_id)
        return user_id, username

    yield _create

    for user_id in created_ids:
        user_api.delete(user_id)
@pytest.fixture
def dept_api(token):
    """带 token 的部门接口客户端"""
    return DeptApi(token)


@pytest.fixture
def create_dept(dept_api):
    """造一个测试部门，返回 (部门 id, 名称)；用例结束自动删除（倒序，先删子部门）"""
    created_ids = []

    def _create(**overrides):
        name = f"测试部门{int(time.time() * 1000) % 100000000}"
        payload = {
            "name": name,
            "parentId": 0,     # 0 = 顶级部门
            "sort": 1,
            "status": 0,       # 0 = 开启
        }
        payload.update(overrides)

        body = dept_api.create(payload).json()
        assert body["code"] == 0, f"造部门失败，返回：{body}"

        dept_id = body["data"]
        created_ids.append(dept_id)
        return dept_id, payload["name"]

    yield _create

    for dept_id in reversed(created_ids):
        dept_api.delete(dept_id)
@pytest.fixture
def role_api(token):
    """带 token 的角色接口客户端"""
    return RoleApi(token)


@pytest.fixture
def create_role(role_api):
    """造一个测试角色，返回 (角色 id, 名称, code)；用例结束自动删除"""
    created_ids = []

    def _create(**overrides):
        suffix = int(time.time() * 1000) % 100000000
        payload = {
            "name": f"测试角色{suffix}",
            "code": f"test_role_{suffix}",
            "sort": 100,
            "status": 0,
            "remark": "自动化测试创建",
        }
        payload.update(overrides)

        body = role_api.create(payload).json()
        assert body["code"] == 0, f"造角色失败，返回：{body}"

        role_id = body["data"]
        created_ids.append(role_id)
        return role_id, payload["name"], payload["code"]

    yield _create

    for role_id in reversed(created_ids):
        role_api.delete(role_id)
@pytest.fixture
def menu_api(token):
    """带 token 的菜单接口客户端"""
    return MenuApi(token)


@pytest.fixture
def create_menu(menu_api):
    """造一个测试菜单，返回 (菜单 id, 名称)；用例结束自动删除（倒序，先删子菜单）"""
    created_ids = []

    def _create(**overrides):
        suffix = int(time.time() * 1000) % 100000000
        payload = {
            "name": f"测试菜单{suffix}",
            "type": 2,             # 2 = 菜单
            "parentId": 0,          # 0 = 顶级菜单
            "sort": 90,
            "status": 0,            # 0 = 开启
            "path": f"test_menu_{suffix}",
            "component": "test/menu/index",
            "permission": f"test:menu:{suffix}",
        }
        payload.update(overrides)

        body = menu_api.create(payload).json()
        assert body["code"] == 0, f"造菜单失败，返回：{body}"

        menu_id = body["data"]
        created_ids.append(menu_id)
        return menu_id, payload["name"]

    yield _create

    for menu_id in reversed(created_ids):
        menu_api.delete(menu_id)
