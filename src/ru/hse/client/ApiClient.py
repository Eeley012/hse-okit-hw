import shutil

# subprocess нужен только для системной утилиты ping
import subprocess  # nosec B404
from typing import Any

import requests

from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationResponse import OperationResponse

REQUEST_TIMEOUT = 10


class ApiClient(IAccountDataSource, IAuthorizationSource):
    def __init__(self, url):
        self.connection_uri = url

    def _post(self, path: str, body: dict[str, Any]) -> OperationResponse:
        headers = {"Content-Type": "application/json"}
        try:
            response = requests.post(
                f"{self.connection_uri}{path}",
                json=body,
                headers=headers,
                timeout=REQUEST_TIMEOUT,
            )
            response.raise_for_status()
            return OperationResponse.from_string(response.text)
        except requests.ConnectionError as ce:
            return OperationResponse(OperationResponse.CONNECTION_ERROR, str(ce))
        except Exception as e:
            return OperationResponse(OperationResponse.UNDEFINED_ERROR, str(e))

    def withdraw(self, login: str, session: int, balance: float) -> OperationResponse:
        body = {"login": login, "session": session, "amount": balance}
        return self._post("/account/withdraw", body)

    def deposit(self, login: str, session: int, balance: float) -> OperationResponse:
        body = {"login": login, "session": session, "amount": balance}
        return self._post("/account/deposit", body)

    def get_balance(self, login: str, session: int) -> OperationResponse:
        body = {"login": login, "session": session}
        return self._post("/account/balance", body)

    def register(self, login: str, password: str) -> OperationResponse:
        return self._post("/register", {"login": login, "password": password})

    def login(self, login: str, password: str) -> OperationResponse:
        return self._post("/login", {"login": login, "password": password})

    def logout(self, login: str, active_session: int) -> OperationResponse:
        body = {"login": login, "session": active_session}
        return self._post("/account/logout", body)

    def ping(self, host: str, retry_count: int) -> bool:
        ping_path = shutil.which("ping")
        if ping_path is None or host.startswith("-"):
            return False
        for _ in range(max(retry_count, 1)):
            # аргументы списком, без shell; путь из which, host проверен выше
            proc = subprocess.run(  # nosec B603
                [ping_path, "-c", "1", host], check=False
            )
            if proc.returncode == 0:
                return True
        return False
