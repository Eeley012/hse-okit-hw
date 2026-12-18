from typing import Callable

from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.OperationResponse import OperationResponse


class Account:
    def __init__(self, login):
        self.storage: IAccountDataSource | None = None
        self.login = login
        self.active_session: int | None = None

    def get_login(self) -> str:
        return self.login

    def get_active_session(self):
        return self.active_session

    @staticmethod
    def _convert(
        response: OperationResponse,
        fixed: dict[int, OperationResponse],
        float_codes: tuple[int, ...],
    ) -> OperationResponse:
        # коды, на которые отвечаем заранее заготовленным ответом
        if response.code in fixed:
            return fixed[response.code]
        if response.code == OperationResponse.UNDEFINED_ERROR:
            return response
        if response.code in float_codes and isinstance(response.body, float):
            return OperationResponse(response.code, response.body)
        return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)

    def _call_storage(
        self,
        method: Callable[[IAccountDataSource, int], OperationResponse],
        fixed: dict[int, OperationResponse],
        float_codes: tuple[int, ...],
    ) -> OperationResponse:
        storage, session = self.storage, self.active_session
        if storage is None:
            return OperationResponse.CONNECTION_ERROR_RESPONSE
        if session is None:
            return OperationResponse.NOT_LOGGED_RESPONSE
        return self._convert(method(storage, session), fixed, float_codes)

    def withdraw(self, amount):
        fixed = {
            OperationResponse.CONNECTION_ERROR: (
                OperationResponse.CONNECTION_ERROR_RESPONSE
            ),
            OperationResponse.INCORRECT_SESSION: (
                OperationResponse.INCORRECT_SESSION_RESPONSE
            ),
            OperationResponse.NOT_LOGGED: OperationResponse.NOT_LOGGED_RESPONSE,
        }
        return self._call_storage(
            lambda s, sid: s.withdraw(self.login, sid, amount),
            fixed,
            (OperationResponse.NO_MONEY, OperationResponse.SUCCEED),
        )

    def deposit(self, amount):
        fixed = {
            OperationResponse.CONNECTION_ERROR: (
                OperationResponse.CONNECTION_ERROR_RESPONSE
            ),
            OperationResponse.NOT_LOGGED: OperationResponse.NOT_LOGGED_RESPONSE,
        }
        return self._call_storage(
            lambda s, sid: s.deposit(self.login, sid, amount),
            fixed,
            (OperationResponse.SUCCEED,),
        )

    def get_balance(self):
        fixed = {
            OperationResponse.CONNECTION_ERROR: (
                OperationResponse.CONNECTION_ERROR_RESPONSE
            ),
            OperationResponse.NOT_LOGGED: OperationResponse.NOT_LOGGED_RESPONSE,
            OperationResponse.INCORRECT_SESSION: OperationResponse(
                OperationResponse.INCORRECT_SESSION
            ),
        }
        return self._call_storage(
            lambda s, sid: s.get_balance(self.login, sid),
            fixed,
            (OperationResponse.SUCCEED,),
        )

    def init_data_storage(self, accounts_data):
        self.storage = accounts_data
