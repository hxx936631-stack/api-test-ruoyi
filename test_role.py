"""
角色模块用例  /admin-api/system/role
"""

from api.role_api import RoleApi
from db import query_one


# ============ 创建角色 POST /create ============

def test_create_role_success(role_api, create_role):
    """正向：创建成功，接口回查 + 查库字段都对"""
    role_id, name, code = create_role()
    assert role_id > 0

    detail = role_api.get(role_id).json()
    assert detail["code"] == 0, f"查询角色失败：{detail}"
    data = detail["data"]
    assert data["name"] == name
    assert data["code"] == code
    assert data["sort"] == 100
    assert data["status"] == 0
    assert data["remark"] == "自动化测试创建"

    row = query_one(
        "SELECT name, code, sort, status, type, CAST(deleted AS UNSIGNED) AS deleted "
        "FROM system_role WHERE id = %s",
        (role_id,),
    )
    assert row is not None, f"数据库里查不到角色 {role_id}"
    assert row["name"] == name
    assert row["code"] == code
    assert row["sort"] == 100
    assert row["status"] == 0
    assert row["type"] == 2, f"新建角色应为自定义类型(2)：{row}"
    assert row["deleted"] == 0


def test_create_role_name_empty(role_api):
    """边界：角色名称为空 → 参数校验拦截"""
    body = role_api.create(
        {"name": "", "code": "test_empty_name", "sort": 1, "status": 0}
    ).json()
    assert body["code"] != 0, f"名称为空居然创建成功：{body}"


def test_create_role_name_too_long(role_api):
    """边界：名称 31 个字，超过 30 → 参数校验拦截"""
    body = role_api.create(
        {"name": "角" * 31, "code": "test_long_name", "sort": 1, "status": 0}
    ).json()
    assert body["code"] != 0, f"名称超长居然创建成功：{body}"
    assert "30" in body["msg"] or "角色名称" in body["msg"], f"错误提示不合理：{body['msg']}"


def test_create_role_code_super_admin(role_api):
    """业务规则：code 不能填 super_admin"""
    body = role_api.create(
        {"name": "冒充超级管理员", "code": "super_admin", "sort": 1, "status": 0}
    ).json()
    assert body["code"] != 0, f"super_admin 居然能创建：{body}"
    assert "标识" in body["msg"] or "super_admin" in body["msg"], f"错误提示不合理：{body['msg']}"


def test_create_role_name_duplicate(role_api, create_role):
    """业务规则：角色名称不能重复"""
    _, name, _ = create_role()
    body = role_api.create(
        {"name": name, "code": "test_dup_name_code", "sort": 1, "status": 0}
    ).json()
    assert body["code"] != 0, f"同名角色居然创建成功：{body}"
    assert "已经存在" in body["msg"] or "角色" in body["msg"], f"错误提示不合理：{body['msg']}"


def test_create_role_code_duplicate(role_api, create_role):
    """业务规则：角色标识 code 不能重复"""
    _, _, code = create_role()
    body = role_api.create(
        {"name": "标识重复的角色", "code": code, "sort": 1, "status": 0}
    ).json()
    assert body["code"] != 0, f"同 code 角色居然创建成功：{body}"
    assert "已经存在" in body["msg"] or "标识" in body["msg"], f"错误提示不合理：{body['msg']}"


def test_create_role_without_token():
    """权限：不带 token 创建 → 401"""
    body = RoleApi().create(
        {"name": "无权限创建角色", "code": "no_token_role", "sort": 1, "status": 0}
    ).json()
    assert body.get("code") == 401, f"未登录居然能创建角色：{body}"


# ============ 更新角色 PUT /update ============

def test_update_role_success(role_api, create_role):
    """正向：修改名称/标识/排序，接口回查 + 查库都对"""
    role_id, name, code = create_role()
    new_name = name + "改"
    new_code = code + "_upd"

    body = role_api.update({
        "id": role_id,
        "name": new_name,
        "code": new_code,
        "sort": 200,
        "status": 0,
        "remark": "更新后的备注",
    }).json()
    assert body["code"] == 0, f"更新角色失败：{body}"

    detail = role_api.get(role_id).json()
    assert detail["data"]["name"] == new_name
    assert detail["data"]["code"] == new_code
    assert detail["data"]["sort"] == 200

    row = query_one("SELECT name, code, sort FROM system_role WHERE id = %s", (role_id,))
    assert row["name"] == new_name
    assert row["code"] == new_code
    assert row["sort"] == 200


def test_update_role_not_exist(role_api):
    """异常：更新不存在的角色 → 业务校验拦截"""
    body = role_api.update({
        "id": 99999999,
        "name": "不存在的角色",
        "code": "not_exist_role",
        "sort": 1,
        "status": 0,
    }).json()
    assert body["code"] != 0, f"不存在的角色居然更新成功：{body}"


def test_update_role_system_type(role_api):
    """权限：系统内置角色（超级管理员 id=1）不能修改"""
    body = role_api.update({
        "id": 1,
        "name": "超级管理员",
        "code": "super_admin",
        "sort": 1,
        "status": 0,
    }).json()
    assert body["code"] != 0, f"系统内置角色居然能修改：{body}"
    assert "系统内置" in body["msg"] or "不能操作" in body["msg"], f"错误提示不合理：{body['msg']}"


# ============ 删除角色 DELETE /delete、/delete-list ============

def test_delete_role_success(role_api, create_role):
    """正向：删除成功，回查查不到，库里逻辑删除 deleted=1"""
    role_id, _, _ = create_role()

    body = role_api.delete(role_id).json()
    assert body["code"] == 0, f"删除角色失败：{body}"

    detail = role_api.get(role_id).json()
    assert detail["data"] is None, f"删除后居然还能查到：{detail}"

    row = query_one(
        "SELECT CAST(deleted AS UNSIGNED) AS deleted FROM system_role WHERE id = %s",
        (role_id,),
    )
    assert row is not None, "逻辑删除后数据库里那行应该还在"
    assert row["deleted"] == 1, f"数据库里没有被逻辑删除：{row}"


def test_delete_role_not_exist(role_api):
    """异常：删除不存在的角色 → 业务校验拦截"""
    body = role_api.delete(99999999).json()
    assert body["code"] != 0, f"不存在的角色居然删除成功：{body}"


def test_delete_role_system_type(role_api):
    """权限：系统内置角色（超级管理员 id=1）不能删除"""
    body = role_api.delete(1).json()
    assert body["code"] != 0, f"系统内置角色居然能删除：{body}"
    assert "系统内置" in body["msg"] or "不能操作" in body["msg"], f"错误提示不合理：{body['msg']}"


def test_batch_delete_role(role_api, create_role):
    """正向：批量删 2 个角色，回查都查不到"""
    id1, _, _ = create_role()
    id2, _, _ = create_role()

    body = role_api.batch_delete([id1, id2]).json()
    assert body["code"] == 0, f"批量删除失败：{body}"

    assert role_api.get(id1).json()["data"] is None
    assert role_api.get(id2).json()["data"] is None


# ============ 查询角色 GET /get、/page、/list-all-simple ============

def test_get_role_success(role_api, create_role):
    """正向：查已存在的角色，字段一致"""
    role_id, name, code = create_role()

    body = role_api.get(role_id).json()
    assert body["code"] == 0, f"查询角色失败：{body}"

    data = body["data"]
    assert data["id"] == role_id
    assert data["name"] == name
    assert data["code"] == code
    assert data["status"] == 0


def test_get_role_not_exist(role_api):
    """边界：查不存在的角色 → code=0 但 data 为 None（接口设计如此）"""
    body = role_api.get(99999999).json()
    assert body["code"] == 0
    assert body["data"] is None


def test_page_role_by_name(role_api, create_role):
    """正向：分页按名称查，能查到刚造的角色"""
    role_id, name, _ = create_role()

    body = role_api.page(name=name).json()
    assert body["code"] == 0, f"分页查询角色失败：{body}"

    data = body["data"]
    ids = [r["id"] for r in data["list"]]
    assert role_id in ids, f"分页结果里查不到刚造的角色：{data}"
    assert data["total"] >= 1


def test_role_simple_list(role_api, create_role):
    """正向：精简列表返回启用中的角色，刚造的开启角色在其中"""
    role_id, _, _ = create_role()

    body = role_api.simple_list().json()
    assert body["code"] == 0, f"精简列表查询失败：{body}"
    assert isinstance(body["data"], list)

    ids = [r["id"] for r in body["data"]]
    assert role_id in ids, f"启用中的角色应出现在精简列表里：{role_id}"
    assert all(r["status"] == 0 for r in body["data"]), "精简列表只能包含开启状态的角色"
