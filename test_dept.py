"""
部门模块用例  /admin-api/system/dept
"""

from api.dept_api import DeptApi
from db import query_one



# ============ 创建部门 POST /create ============

def test_create_dept_success(dept_api, create_dept):
    """正向：创建成功，并用 get 回查字段"""
    dept_id, name = create_dept()
    assert dept_id > 0

    detail = dept_api.get(dept_id).json()
    assert detail["code"] == 0, f"查询部门失败：{detail}"
    assert detail["data"]["name"] == name
    assert detail["data"]["parentId"] == 0
    assert detail["data"]["sort"] == 1
    assert detail["data"]["status"] == 0
    # 第 4 层：直查数据库，确认真的落库
    row = query_one(
        "SELECT name, sort, status, CAST(deleted AS UNSIGNED) AS deleted "
        "FROM system_dept WHERE id = %s",
        (dept_id,),
    )
    assert row is not None, f"数据库里查不到部门 {dept_id}"
    assert row["name"] == name
    assert row["sort"] == 1
    assert row["status"] == 0
    assert row["deleted"] == 0, f"新部门 deleted 应为 0：{row}"


def test_create_dept_name_empty(dept_api):
    """边界：部门名称为空 → 参数校验拦截"""
    body = dept_api.create(
        {"name": "", "parentId": 0, "sort": 1, "status": 0}
    ).json()
    assert body["code"] != 0, f"名称为空居然创建成功：{body}"


def test_create_dept_name_too_long(dept_api):
    """边界：名称 31 个字符，超过 30 → 参数校验拦截"""
    body = dept_api.create(
        {"name": "部" * 31, "parentId": 0, "sort": 1, "status": 0}
    ).json()
    assert body["code"] != 0, f"名称超长居然创建成功：{body}"
    assert "30" in body["msg"] or "部门名称" in body["msg"], f"错误提示不合理：{body['msg']}"


def test_create_dept_parent_not_exist(dept_api):
    """异常：父部门不存在 → 业务校验拦截"""
    body = dept_api.create(
        {"name": "父部门不存在的部门", "parentId": 99999999, "sort": 1, "status": 0}
    ).json()
    assert body["code"] != 0, f"父部门不存在居然创建成功：{body}"


def test_create_dept_name_duplicate(dept_api, create_dept):
    """业务规则：同一个父部门下，部门名不能重复"""
    _, name = create_dept()
    body = dept_api.create(
        {"name": name, "parentId": 0, "sort": 1, "status": 0}
    ).json()
    assert body["code"] != 0, f"同级重名居然创建成功：{body}"
    assert "已经存在" in body["msg"] or "部门" in body["msg"], f"错误提示不合理：{body['msg']}"


def test_create_dept_without_token():
    """权限：不带 token 创建 → 401"""
    body = DeptApi().create(
        {"name": "无权限创建部门", "parentId": 0, "sort": 1, "status": 0}
    ).json()
    assert body.get("code") == 401, f"未登录居然能创建部门：{body}"
# ============ 更新部门 PUT /update ============

def test_update_dept_success(dept_api, create_dept):
    """正向：修改名称和排序成功，并回查确认"""
    dept_id, name = create_dept()
    new_name = name + "改"

    body = dept_api.update({
        "id": dept_id,
        "name": new_name,
        "parentId": 0,
        "sort": 2,
        "status": 0,
    }).json()
    assert body["code"] == 0, f"更新部门失败：{body}"

    detail = dept_api.get(dept_id).json()
    assert detail["data"]["name"] == new_name
    assert detail["data"]["sort"] == 2
    row = query_one("SELECT name, sort FROM system_dept WHERE id = %s", (dept_id,))
    assert row is not None
    assert row["name"] == new_name
    assert row["sort"] == 2



def test_update_dept_not_exist(dept_api):
    """异常：更新一个不存在的部门 → 业务校验拦截"""
    body = dept_api.update({
        "id": 99999999,
        "name": "不存在的部门",
        "parentId": 0,
        "sort": 1,
        "status": 0,
    }).json()
    assert body["code"] != 0, f"不存在的部门居然更新成功：{body}"


# ============ 删除部门 DELETE /delete ============

def test_delete_dept_success(dept_api, create_dept):
    """正向：删除成功，回查已查不到"""
    dept_id, _ = create_dept()

    body = dept_api.delete(dept_id).json()
    assert body["code"] == 0, f"删除部门失败：{body}"

    detail = dept_api.get(dept_id).json()
    assert detail["data"] is None, f"删除后居然还能查到：{detail}"
    # 逻辑删除：这行记录还在，deleted 变成 1
    row = query_one(
        "SELECT CAST(deleted AS UNSIGNED) AS deleted FROM system_dept WHERE id = %s",
        (dept_id,),
    )
    assert row is not None, f"逻辑删除后数据库里那行应该还在：{dept_id}"
    assert row["deleted"] == 1, f"数据库里没有被逻辑删除：{row}"



def test_delete_dept_with_children(dept_api, create_dept):
    """异常：部门下有子部门 → 不允许删除"""
    parent_id, _ = create_dept()
    create_dept(parentId=parent_id)        # 造一个子部门，teardown 会倒序删掉

    body = dept_api.delete(parent_id).json()
    assert body["code"] != 0, f"有子部门居然删成功了：{body}"
    assert "子部门" in body["msg"] or "无法删除" in body["msg"], f"错误提示不合理：{body['msg']}"


def test_delete_dept_not_exist(dept_api):
    """异常：删除不存在的部门 → 业务校验拦截"""
    body = dept_api.delete(99999999).json()
    assert body["code"] != 0, f"不存在的部门居然删除成功：{body}"


# ============ 批量删除部门 DELETE /delete-list ============

def test_batch_delete_dept(dept_api, create_dept):
    """正向：一次删两个，回查都查不到"""
    id1, _ = create_dept()
    id2, _ = create_dept()

    body = dept_api.batch_delete([id1, id2]).json()
    assert body["code"] == 0, f"批量删除失败：{body}"

    assert dept_api.get(id1).json()["data"] is None
    assert dept_api.get(id2).json()["data"] is None


# ============ 获得部门信息 GET /get ============

def test_get_dept_success(dept_api, create_dept):
    """正向：查已存在的部门，字段对得上"""
    dept_id, name = create_dept()

    body = dept_api.get(dept_id).json()
    assert body["code"] == 0, f"查询部门失败：{body}"

    data = body["data"]
    assert data["id"] == dept_id
    assert data["name"] == name
    assert data["parentId"] == 0
    assert data["status"] == 0


def test_get_dept_not_exist(dept_api):
    """边界：查不存在的部门 → code=0 但 data 为 None（接口设计如此）"""
    body = dept_api.get(99999999).json()
    assert body["code"] == 0
    assert body["data"] is None


# ============ 获取部门列表 GET /list ============

def test_list_dept_by_name(dept_api, create_dept):
    """正向：按名称模糊查，能查到刚造的部门"""
    dept_id, name = create_dept()

    body = dept_api.list(name=name).json()
    assert body["code"] == 0, f"查询部门列表失败：{body}"

    ids = [d["id"] for d in body["data"]]
    assert dept_id in ids, f"列表里查不到刚造的部门：{body['data']}"
