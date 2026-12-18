"""菜单接口"""
from api.base import BaseApi


class MenuApi(BaseApi):
    CREATE_PATH = "/admin-api/system/menu/create"
    UPDATE_PATH = "/admin-api/system/menu/update"
    DELETE_PATH = "/admin-api/system/menu/delete"
    BATCH_DELETE_PATH = "/admin-api/system/menu/delete-list"
    GET_PATH = "/admin-api/system/menu/get"
    LIST_PATH = "/admin-api/system/menu/list"
    LIST_ALL_SIMPLE_PATH = "/admin-api/system/menu/list-all-simple"
    SIMPLE_LIST_PATH = "/admin-api/system/menu/simple-list"

    def create(self, payload):
        return self._send("POST", self.CREATE_PATH, json=payload)

    def update(self, payload):
        return self._send("PUT", self.UPDATE_PATH, json=payload)

    def delete(self, menu_id):
        return self._send("DELETE", self.DELETE_PATH, params={"id": menu_id})

    def batch_delete(self, ids):
        return self._send("DELETE", self.BATCH_DELETE_PATH, params={"ids": ids})

    def get(self, menu_id):
        return self._send("GET", self.GET_PATH, params={"id": menu_id})

    def list(self, name=None, status=None):
        params = {}
        if name is not None:
            params["name"] = name
        if status is not None:
            params["status"] = status
        return self._send("GET", self.LIST_PATH, params=params)

    def list_all_simple(self):
        return self._send("GET", self.LIST_ALL_SIMPLE_PATH)

    def simple_list(self):
        return self._send("GET", self.SIMPLE_LIST_PATH)
