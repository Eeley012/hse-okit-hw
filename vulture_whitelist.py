# Белый список для vulture: имена, которые используются снаружи src
# (тесты, потребители API) или являются частью публичного интерфейса.
# Подробности в отчёте (analysis.md).
Client  # точка входа клиента, используется в tests/
_.get_account_manager  # помечен "для тестов", вызывается из tests/
_.ping  # метод интерфейса IAuthorizationSource и его реализация в ApiClient
# Предопределённые ответы - публичные константы API (аналог Java-версии)
_.ACCOUNT_MANAGER_RESPONSE
_.NO_USER_INCORRECT_PASSWORD_RESPONSE
_.UNDEFINED_ERROR_RESPONSE
_.SUCCEED_RESPONSE
_.NO_MONEY_RESPONSE
_.ENCODING_ERROR_RESPONSE
_.ALREADY_INITIATED_RESPONSE
_.NULL_ARGUMENT_EXCEPTION
_.get_encoded_password  # используется в tests/ (AccountManager.get_encoded_password)
