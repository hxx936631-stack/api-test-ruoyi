"""用户接口"""
from api.base import BaseApi


class UserApi(BaseApi):
    CREATE_PATH = "/admin-api/system/user/create"
    UPDATE_PATH = "/admin-api/system/user/update"
    DELETE_PATH = "/admin-api/system/user/delete"
    BATCH_DELETE_PATH = "/admin-api/system/user/delete-list"
    UPDATE_STATUS_PATH = "/admin-api/system/user/update-status"
    UPDATE_PASSWORD_PATH = "/admin-api/system/user/update-password"
    GET_PATH = "/admin-api/system/user/get"
    GET_SIMPLE_PATH = "/admin-api/system/user/get-simple"
    PAGE_PATH = "/admin-api/system/user/page"
    LIST_PATH = "/admin-api/system/user/list"
    SIMPLE_LIST_PATH = "/admin-api/system/user/simple-list"
    LIST_ALL_SIMPLE_PATH = "/admin-api/system/user/list-all-simple"
    LIST_BY_NICKNAME_PATH = "/admin-api/system/user/list-by-nickname"
    PROFILE_GET_PATH = "/admin-api/system/user/profile/get"
    PROFILE_UPDATE_PATH = "/admin-api/system/user/profile/update"
    PROFILE_UPDATE_PASSWORD_PATH = "/admin-api/system/user/profile/update-password"
    EXPORT_EXCEL_PATH = "/admin-api/system/user/export-excel"
    IMPORT_TEMPLATE_PATH = "/admin-api/system/user/get-import-template"

    def create(self, payload):
        return self._send("POST", self.CREATE_PATH, json=payload)

    def update(self, payload):
        return self._send("PUT", self.UPDATE_PATH, json=payload)

    def delete(self, user_id):
        return self._send("DELETE", self.DELETE_PATH, params={"id": user_id})

    def batch_delete(self, ids):
        return self._send("DELETE", self.BATCH_DELETE_PATH, params={"ids": ids})

    def update_status(self, user_id, status):
        return self._send("PUT", self.UPDATE_STATUS_PATH,
                          json={"id": user_id, "status": status})

    def update_password(self, user_id, password):
        return self._send("PUT", self.UPDATE_PASSWORD_PATH,
                          json={"id": user_id, "password": password})

    def get(self, user_id):
        return self._send("GET", self.GET_PATH, params={"id": user_id})

    def get_simple(self, user_id):
        return self._send("GET", self.GET_SIMPLE_PATH, params={"id": user_id})

    def page(self, page_no=1, page_size=10, username=None, mobile=None,
             status=None, dept_id=None):
        params = {"pageNo": page_no, "pageSize": page_size}
        if username is not None:
            params["username"] = username
        if mobile is not None:
            params["mobile"] = mobile
        if status is not None:
            params["status"] = status
        if dept_id is not None:
            params["deptId"] = dept_id
        return self._send("GET", self.PAGE_PATH, params=params)

    def list(self, ids):
        return self._send("GET", self.LIST_PATH, params={"ids": ids})

    def simple_list(self, dept_id=None):
        params = {"deptId": dept_id} if dept_id is not None else {}
        return self._send("GET", self.SIMPLE_LIST_PATH, params=params)

    def list_all_simple(self, dept_id=None):
        params = {"deptId": dept_id} if dept_id is not None else {}
        return self._send("GET", self.LIST_ALL_SIMPLE_PATH, params=params)

    def list_by_nickname(self, nickname):
        return self._send("GET", self.LIST_BY_NICKNAME_PATH,
                          params={"nickname": nickname})

    def profile_get(self):
        return self._send("GET", self.PROFILE_GET_PATH)

    def profile_update(self, payload):
        return self._send("PUT", self.PROFILE_UPDATE_PATH, json=payload)

    def profile_update_password(self, old_password, new_password):
        return self._send("PUT", self.PROFILE_UPDATE_PASSWORD_PATH,
                          json={"oldPassword": old_password, "newPassword": new_password})

    def export_excel(self, page_no=1, page_size=10):
        return self._send("GET", self.EXPORT_EXCEL_PATH,
                          params={"pageNo": page_no, "pageSize": page_size})

    def import_template(self):
        return self._send("GET", self.IMPORT_TEMPLATE_PATH)
