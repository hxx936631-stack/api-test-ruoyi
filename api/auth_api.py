"""登录接口"""
from api.base import BaseApi


class AuthApi(BaseApi):
    LOGIN_PATH = "/admin-api/system/auth/login"

    def login(self, username, password):
        return self._send("POST", self.LOGIN_PATH,
                          json={"username": username, "password": password})
