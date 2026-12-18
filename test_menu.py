"""
菜单模块用例  /admin-api/system/menu
"""

from api.menu_api import MenuApi
from db import query_one


# ============ 创建菜单 POST /create ============

def test_create_menu_success(menu_api, create_menu):
    """正向：创建成功，接口回查 + 查库字段都对"""
    menu_id, name = create_menu()
    assert menu_id > 0

    detail = menu_api.get(menu_id).json()
    assert detail["code"] == 0, f"查询菜单失败：{detail}"
    data = detail["data"]
    assert data["id"] == menu_id
    assert data["name"] == name
    assert data["type"] == 2
    assert data["parentId"] == 0
    assert data["sort"] == 90
    assert data["status"] == 0
    assert data["path"].startswith("test_menu_")
    assert data["component"] == "test/menu/index"
    assert data["permission"].startswith("test:menu:")

    row = query_one(
        "SELECT name, type, parent_id, sort, status, path, component, permission, "
        "CAST(deleted AS UNSIGNED) AS deleted FROM system_menu WHERE id = %s",
        (menu_id,),
    )
    assert row is not None, f"数据库里查不到菜单 {menu_id}"
    assert row["name"] == name
    assert row["type"] == 2
    assert row["parent_id"] == 0
    assert row["sort"] == 90
    assert row["status"] == 0
    assert row["path"].startswith("test_menu_")
    assert row["component"] == "test/menu/index"
    assert row["permission"].startswith("test:menu:")
    assert row["deleted"] == 0


def test_create_menu_name_empty(menu_api):
    """边界：菜单名称为空 → 参数校验拦截"""
    body = menu_api.create(
        {"name": "", "type": 2, "parentId": 0, "sort": 1, "status": 0}
    ).json()
    assert body["code"] != 0, f"名称为空居然创建成功：{body}"
    assert "菜单名称" in body["msg"] or "不能为空" in body["msg"], f"错误提示不合理：{body['msg']}"


def test_create_menu_parent_not_exist(menu_api, create_menu):
    """异常：父菜单不存在 → 业务校验拦截"""
    _, name = create_menu()
    body = menu_api.create(
        {"name": name + "子", "type": 2, "parentId": 99999999, "sort": 1, "status": 0}
    ).json()
    assert body["code"] != 0, f"父菜单不存在居然创建成功：{body}"
    assert "父菜单不存在" in body["msg"], f"错误提示不合理：{body['msg']}"


def test_create_child_menu_success(menu_api, create_menu):
    """正向：在已存在的父菜单下创建子菜单，parentId 正确"""
    parent_id, _ = create_menu()
    child_id, child_name = create_menu(parentId=parent_id)

    data = menu_api.get(child_id).json()["data"]
    assert data["parentId"] == parent_id
    assert data["name"] == child_name

    row = query_one("SELECT parent_id FROM system_menu WHERE id = %s", (child_id,))
    assert row["parent_id"] == parent_id


def test_create_menu_without_token():
    """权限：不带 token 创建 → 401"""
    body = MenuApi().create(
        {"name": "无权限创建菜单", "type": 2, "parentId": 0, "sort": 1, "status": 0}
    ).json()
    assert body.get("code") == 401, f"未登录居然能创建菜单：{body}"


# ============ 更新菜单 PUT /update ============

def test_update_menu_success(menu_api, create_menu):
    """正向：修改名称/排序/状态/路径，接口回查 + 查库都对"""
    menu_id, name = create_menu()
    new_name = name + "改"

    body = menu_api.update({
        "id": menu_id,
        "name": new_name,
        "type": 2,
        "parentId": 0,
        "sort": 20,
        "status": 1,
        "path": "test_menu_updated",
        "component": "test/menu/updated",
        "permission": "test:menu:updated",
    }).json()
    assert body["code"] == 0, f"更新菜单失败：{body}"

    data = menu_api.get(menu_id).json()["data"]
    assert data["name"] == new_name
    assert data["sort"] == 20
    assert data["status"] == 1
    assert data["path"] == "test_menu_updated"
    assert data["component"] == "test/menu/updated"
    assert data["permission"] == "test:menu:updated"

    row = query_one(
        "SELECT name, sort, status, path, component, permission FROM system_menu WHERE id = %s",
        (menu_id,),
    )
    assert row["name"] == new_name
    assert row["sort"] == 20
    assert row["status"] == 1
    assert row["path"] == "test_menu_updated"
    assert row["component"] == "test/menu/updated"
    assert row["permission"] == "test:menu:updated"


def test_update_menu_not_exist(menu_api):
    """异常：更新不存在的菜单 → 业务校验拦截"""
    body = menu_api.update({
        "id": 99999999,
        "name": "不存在的菜单",
        "type": 2,
        "parentId": 0,
        "sort": 1,
        "status": 0,
    }).json()
    assert body["code"] != 0, f"不存在的菜单居然更新成功：{body}"
    assert "菜单不存在" in body["msg"], f"错误提示不合理：{body['msg']}"


def test_update_menu_parent_self(menu_api, create_menu):
    """异常：把自己设为父菜单 → 业务校验拦截"""
    menu_id, name = create_menu()
    body = menu_api.update({
        "id": menu_id,
        "name": name,
        "type": 2,
        "parentId": menu_id,
        "sort": 1,
        "status": 0,
    }).json()
    assert body["code"] != 0, f"自己当父菜单居然更新成功：{body}"
    assert "父菜单" in body["msg"], f"错误提示不合理：{body['msg']}"


# ============ 删除菜单 DELETE /delete、/delete-list ============

def test_delete_menu_success(menu_api, create_menu):
    """正向：删除成功，回查查不到，库里逻辑删除 deleted=1"""
    menu_id, _ = create_menu()

    body = menu_api.delete(menu_id).json()
    assert body["code"] == 0, f"删除菜单失败：{body}"

    detail = menu_api.get(menu_id).json()
    assert detail["data"] is None, f"删除后居然还能查到：{detail}"

    row = query_one(
        "SELECT CAST(deleted AS UNSIGNED) AS deleted FROM system_menu WHERE id = %s",
        (menu_id,),
    )
    assert row is not None, "逻辑删除后数据库里那行应该还在"
    assert row["deleted"] == 1, f"数据库里没有被逻辑删除：{row}"


def test_delete_menu_not_exist(menu_api):
    """异常：删除不存在的菜单 → 业务校验拦截"""
    body = menu_api.delete(99999999).json()
    assert body["code"] != 0, f"不存在的菜单居然删除成功：{body}"
    assert "菜单不存在" in body["msg"], f"错误提示不合理：{body['msg']}"


def test_delete_menu_has_children(menu_api, create_menu):
    """业务规则：有子菜单的父菜单不能直接删；先删子菜单再删父菜单才能成功"""
    parent_id, _ = create_menu()
    child_id, _ = create_menu(parentId=parent_id)

    body = menu_api.delete(parent_id).json()
    assert body["code"] != 0, f"有子菜单的父菜单居然能删除：{body}"
    assert "子菜单" in body["msg"], f"错误提示不合理：{body['msg']}"

    assert menu_api.delete(child_id).json()["code"] == 0
    assert menu_api.delete(parent_id).json()["code"] == 0
    assert menu_api.get(parent_id).json()["data"] is None


def test_batch_delete_menu(menu_api, create_menu):
    """正向：批量删 2 个菜单，回查都查不到"""
    id1, _ = create_menu()
    id2, _ = create_menu()

    body = menu_api.batch_delete([id1, id2]).json()
    assert body["code"] == 0, f"批量删除失败：{body}"

    assert menu_api.get(id1).json()["data"] is None
    assert menu_api.get(id2).json()["data"] is None


# ============ 查询菜单 GET /get、/list、/list-all-simple、/simple-list ============

def test_get_menu_success(menu_api, create_menu):
    """正向：查已存在的菜单，字段一致"""
    menu_id, name = create_menu()

    body = menu_api.get(menu_id).json()
    assert body["code"] == 0, f"查询菜单失败：{body}"

    data = body["data"]
    assert data["id"] == menu_id
    assert data["name"] == name
    assert data["type"] == 2
    assert data["status"] == 0


def test_get_menu_not_exist(menu_api):
    """边界：查不存在的菜单 → code=0 但 data 为 None（接口设计如此）"""
    body = menu_api.get(99999999).json()
    assert body["code"] == 0
    assert body["data"] is None


def test_list_menu_by_name_and_status(menu_api, create_menu):
    """正向：按名称查能查到刚造的菜单；按状态过滤不含停用前的它"""
    menu_id, name = create_menu()

    body = menu_api.list(name=name).json()
    assert body["code"] == 0, f"查询菜单列表失败：{body}"
    ids = [m["id"] for m in body["data"]]
    assert menu_id in ids, f"按名称查不到刚造的菜单：{body['data']}"

    body = menu_api.list(name=name, status=1).json()
    ids = [m["id"] for m in body["data"]]
    assert menu_id not in ids, f"启动中的菜单不应出现在停用筛选结果里：{body['data']}"


def test_menu_simple_lists(menu_api, create_menu):
    """正向：精简列表包含刚造的启用菜单"""
    menu_id, _ = create_menu()

    for label, resp in (
        ("list-all-simple", menu_api.list_all_simple()),
        ("simple-list", menu_api.simple_list()),
    ):
        body = resp.json()
        assert body["code"] == 0, f"{label} 查询失败：{body}"
        assert isinstance(body["data"], list)
        ids = [m["id"] for m in body["data"]]
        assert menu_id in ids, f"{label} 里查不到刚造的菜单：{menu_id}"
