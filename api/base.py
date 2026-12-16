"""接口基类：统一管 base_url、请求头、超时，所有接口类都继承它"""
import os

import requests

BASE_URL = os.getenv("BASE_URL", "http://localhost:48080")
TENANT_ID = os.getenv("TENANT_ID", "1")


class BaseApi:
    def __init__(self, token=None):
        self.headers = {"tenant-id": TENANT_ID}
        if token:
            self.headers["Authorization"] = f"Bearer {token}"

    def _send(self, method, path, **kwargs):
        """所有请求的唯一出口：拼地址、带请求头、加超时"""
        return requests.request(
            method,
            BASE_URL + path,
            headers=self.headers,
            timeout=10,
            **kwargs,
        )
