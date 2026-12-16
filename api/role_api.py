"""角色接口"""
from api.base import BaseApi


class RoleApi(BaseApi):
    CREATE_PATH = "/admin-api/system/role/create"
    UPDATE_PATH = "/admin-api/system/role/update"
    DELETE_PATH = "/admin-api/system/role/delete"
    BATCH_DELETE_PATH = "/admin-api/system/role/delete-list"
    GET_PATH = "/admin-api/system/role/get"
    PAGE_PATH = "/admin-api/system/role/page"
    SIMPLE_LIST_PATH = "/admin-api/system/role/list-all-simple"

    def create(self, payload):
        return self._send("POST", self.CREATE_PATH, json=payload)

    def update(self, payload):
        return self._send("PUT", self.UPDATE_PATH, json=payload)

    def delete(self, role_id):
        return self._send("DELETE", self.DELETE_PATH, params={"id": role_id})

    def batch_delete(self, ids):
        return self._send("DELETE", self.BATCH_DELETE_PATH, params={"ids": ids})

    def get(self, role_id):
        return self._send("GET", self.GET_PATH, params={"id": role_id})

    def page(self, page_no=1, page_size=10, name=None, code=None, status=None):
        params = {"pageNo": page_no, "pageSize": page_size}
        if name is not None:
            params["name"] = name
        if code is not None:
            params["code"] = code
        if status is not None:
            params["status"] = status
        return self._send("GET", self.PAGE_PATH, params=params)

    def simple_list(self):
        return self._send("GET", self.SIMPLE_LIST_PATH)
