"""认证（登录）相关接口"""
from api.base import BaseApi


class AuthApi(BaseApi):
    LOGIN_PATH = "/admin-api/system/auth/login"
    LOGOUT_PATH = "/admin-api/system/auth/logout"
    REFRESH_TOKEN_PATH = "/admin-api/system/auth/refresh-token"
    PERMISSION_INFO_PATH = "/admin-api/system/auth/get-permission-info"
    REGISTER_PATH = "/admin-api/system/auth/register"
    CREATE_QRCODE_PATH = "/admin-api/system/auth/create-qrcode"
    QRCODE_POLL_PATH = "/admin-api/system/auth/qrcode-login"

    def login(self, username, password):
        return self._send("POST", self.LOGIN_PATH,
                          json={"username": username, "password": password})

    def logout(self):
        return self._send("POST", self.LOGOUT_PATH)

    def refresh_token(self, refresh_token):
        return self._send("POST", self.REFRESH_TOKEN_PATH,
                          params={"refreshToken": refresh_token})

    def get_permission_info(self):
        return self._send("GET", self.PERMISSION_INFO_PATH)

    def register(self, payload):
        return self._send("POST", self.REGISTER_PATH, json=payload)

    def create_qrcode(self):
        return self._send("POST", self.CREATE_QRCODE_PATH)

    def qrcode_poll(self, payload):
        return self._send("POST", self.QRCODE_POLL_PATH, json=payload)
