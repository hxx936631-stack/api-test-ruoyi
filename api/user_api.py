"""用户接口"""
from api.base import BaseApi


class UserApi(BaseApi):
    CREATE_PATH = "/admin-api/system/user/create"
    UPDATE_PATH = "/admin-api/system/user/update"
    GET_PATH = "/admin-api/system/user/get"
    DELETE_PATH = "/admin-api/system/user/delete"

    def create(self, payload):
        return self._send("POST", self.CREATE_PATH, json=payload)

    def update(self, payload):
        return self._send("PUT", self.UPDATE_PATH, json=payload)

    def get(self, user_id):
        return self._send("GET", self.GET_PATH, params={"id": user_id})

    def delete(self, user_id):
        return self._send("DELETE", self.DELETE_PATH, params={"id": user_id})
