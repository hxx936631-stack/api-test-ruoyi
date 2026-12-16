"""部门接口"""
from api.base import BaseApi


class DeptApi(BaseApi):
    CREATE_PATH = "/admin-api/system/dept/create"
    UPDATE_PATH = "/admin-api/system/dept/update"
    DELETE_PATH = "/admin-api/system/dept/delete"
    BATCH_DELETE_PATH = "/admin-api/system/dept/delete-list"
    GET_PATH = "/admin-api/system/dept/get"
    LIST_PATH = "/admin-api/system/dept/list"

    def create(self, payload):
        return self._send("POST", self.CREATE_PATH, json=payload)

    def update(self, payload):
        return self._send("PUT", self.UPDATE_PATH, json=payload)

    def delete(self, dept_id):
        return self._send("DELETE", self.DELETE_PATH, params={"id": dept_id})

    def batch_delete(self, ids):
        return self._send("DELETE", self.BATCH_DELETE_PATH, params={"ids": ids})

    def get(self, dept_id):
        return self._send("GET", self.GET_PATH, params={"id": dept_id})

    def list(self, name=None, status=None):
        params = {}
        if name is not None:
            params["name"] = name
        if status is not None:
            params["status"] = status
        return self._send("GET", self.LIST_PATH, params=params)
