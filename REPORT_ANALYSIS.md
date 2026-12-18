# Отчёт, аналитическая часть

Фактическая часть (полный вывод всех анализаторов) формируется в GitHub Actions
и лежит в artifact `static-analysis-report` (`report.md`).
Выводы «до» исправления лежат в `docs/before/*.txt` (сняты на исходном архиве).

Порядок шагов: black → flake8 → cognitive complexity → pyrefly → vulture → bandit → pytest,
потом ещё раз 1–6 (проверка, что поздние правки ничего не сломали).

## Сводка «до → после»

| Инструмент | До | После |
|---|---|---|
| black | 7 файлов к переформатированию + 1 не парсится (`AccountManager.py`), код 123 | код 0 |
| flake8 | 56 замечаний (в т.ч. E999 в `AccountManager.py`) | 0 |
| cognitive complexity (порог 7) | 4 метода: Account.withdraw 11, deposit 8, get_balance 9, OperationResponse.from_string 8 | 0 |
| pyrefly | 42 ошибки | 0 |
| vulture (src) | 39 находок, из них 100%: недостижимый код, `if False`, неиспользуемые аргументы | 0 (с `vulture_whitelist.py`) |
| bandit (src) | 12 замечаний: 3 High, 6 Medium, 3 Low | 0 |
| pytest | не собирается (IndentationError) | 69 passed + 2 системных теста с Java-сервером (идут в CI) |

## 1. Главная поломка

`AccountManager.py`: метод `call_register` был с неверным отступом (на уровне класса, а не метода),
поэтому весь модуль не парсился. Из-за этого падали pytest, black, vulture, а pyrefly выдавал
каскад ошибок вроде «нет атрибута `register_exception`» (17 штук из 42). Починил отступ — каскад ушёл.

## 2. black

До: одинарные кавычки, нет перевода строки в конце файла, длинные строки, `ApiClient (` с пробелом.
Исправление: просто отформатировал `black src`. Конфиг black не трогал.

## 3. flake8

До (`docs/before/flake8.txt`):

- F401 неиспользуемые импорты (`string`, `Optional`, `Union`, `javaobj`, `JavaInt`, `closing`, `urlencode`) — удалил;
- F821 `random` не импортирован (`Account.py`) и `timeout` не определён (`ApiClient.py`) — см. п. 6;
- E501 (длинные строки), W292, E303, W293, E305, E203 — убрал форматированием.

**Изменение конфига — `.flake8`: `max-line-length = 88`.** Причина: black форматирует по 88 символов,
а flake8 по умолчанию ругается на >79, т.е. два инструмента бы противоречили друг другу
и их нельзя было бы одновременно пройти. Правила не отключаются, только длина строки согласована с black.
`E203` в конфиг не добавлял — просто переписал срезы без пробелов перед `:` (через `partition`).

## 4. Когнитивная сложность

- `Account.withdraw/deposit/get_balance` (11/8/9): цепочки `if/elif` по кодам ответа. Вынес общую часть в
  `_call_storage` + `_convert`, а различия по методам описал словарём «код → готовый ответ».
  Поведение сохранено (тесты `TestServerlessAccountModuleData` проходят).
- `OperationResponse.from_string` (8): разбор вынесен в `_parse` без вложенного try/if-лесенки,
  в `from_string` остался один try/except.

Директив подавления (`# noqa`) для CCR001 нет.

## 5. pyrefly (`pyrefly.toml` не менял)

Типы ошибок до: missing-attribute (17, каскад от п. 1), parse-error (6), missing-import (3),
bad-return (4), unknown-name (2), bad-argument-count (2), unexpected-keyword (2) и по одной остальных.

| Ошибка | Исправление |
|---|---|
| `javaobj` не найден | Не ошибка кода: pyrefly смотрел в чужой интерпретатор (anaconda). В CI запускаю `pyrefly check --python-interpreter-path "$(which python)"`, чтобы он видел установленные зависимости. Для `requests` добавлен stub-пакет `types-requests` (в `requirements-dev.txt`), иначе предупреждение |
| `random` не найден, `_private_key` типа `list[None]` | поле `_private_key` нигде не использовалось, удалил (см. п. 6, bandit B311) |
| `return sb()` (`str` не вызывается) в `OperationResponse.__str__` | реальный баг, убрал вызов — теперь `__str__` возвращает строку |
| `helper_function()` без `self` | мёртвая функция, удалена |
| `OperationException(OperationResponse.INCORRECT_RESPONSE, response)` и `OperationException(code=..., body=...)` — лишние аргументы | реальный баг (TypeError при срабатывании ветки), конструктор принимает один `OperationResponse`; добавил `_incorrect(response)` |
| `bad-override-param-name`: `ApiClient.deposit(amount)` против `IAccountDataSource.deposit(balance)` | переименовал параметр в `balance` (как в интерфейсе и в `withdraw`) |
| `str \| None` в `call_register/call_login` | в `register/login` пароль уже проверен на пустоту, поэтому вызываю `_encode(password)` (возвращает `str`) вместо `get_encoded_password` (возвращает `Optional`) |
| `int \| None` в `logout(...)` | вынес `session = account.get_active_session()` и проверил его на `None` |
| `Collection[...]` не индексируется (`get_exceptions()[size:]`) | тип возврата `get_exceptions` исправлен на `list[OperationException]` — по факту он и возвращал список |
| `active_session` выведен как `None` | аннотация `int \| None` |

`# type: ignore` нигде не использовался.

## 6. bandit (src)

| Правило | Где | Что сделал |
|---|---|---|
| B501 (High) `verify=False` | `ApiClient.deposit` | убрал, проверка сертификата включена |
| B602 (High) `shell=True` ×2 | `ping`, `ping_server` | `ping_server` удалён (не используется, к тому же с неверным флагом `-1`); в `ping` — `subprocess.run([...])` без shell, путь через `shutil.which`, хост с `-` в начале отвергается (чтобы не стал опцией) |
| B113 (Medium) ×6 | `requests.post` без timeout | `timeout=10` (константа `REQUEST_TIMEOUT`); все запросы собраны в `_post` |
| B311 (Low) `random` | `Account.__init__` | «приватный ключ» из 256 строк нигде не читался — удалён целиком |
| B403 (Low) `pickle` | `OperationResponse` | `pickle.dumps` заменён на `json.dumps` (числа/строки сериализуются так же корректно, а читается ответ всё равно через `javaobj`) |
| B404 (Low) `import subprocess` | `ApiClient` | **исключение**, `# nosec B404` |
| B603 (Low) вызов subprocess | `ApiClient.ping` | **исключение**, `# nosec B603` |
| B101 (Low) `assert` — появился после моих правок | `Account`, `AccountManager` | заменил assert’ы на явные проверки (`_auth()`, ранние return) |
| B107 (Low) `password=""` | `get_encoded_password` | дефолт заменён на `None` |

**Задокументированные исключения (всего 2 `nosec`, оба с конкретным кодом правила):**
B404/B603 — для ping нужна системная утилита, без `subprocess` её не вызвать. Риск закрыт: нет shell,
аргументы списком, хост не может стать опцией. Альтернатива (ICMP через raw socket) требует root, поэтому не подходит.
Глобальных отключений правил в конфиге bandit нет.

## 7. vulture (src)

Реальный мёртвый код (удалён):

- `return 42` после `return` в `Account.deposit`; `print(...)` после `return` в `helper_function`;
- `elif False: return 42` в `OperationResponse.from_string`;
- `helper_function`, `ping_server`, блок `if timeout == -999: time.sleep("5")` (к тому же с `NameError`);
- неиспользуемые импорты (см. п. 3), поле `_private_key`;
- неиспользуемый аргумент `retry_count` — теперь реально используется в `ping` (цикл повторов).

Ложные срабатывания → `vulture_whitelist.py` (каждая строка с комментарием):

- `Client`, `get_account_manager`, `get_encoded_password` — используются только в `tests/` (а проверка идёт по `src`);
- `ping` — метод интерфейса `IAuthorizationSource` и его реализация, публичный API;
- `*_RESPONSE`, `NULL_ARGUMENT_EXCEPTION` — предопределённые константы публичного API (зеркало Java-версии).

## 8. Анализ tests/ (vulture и bandit)

Запускается в CI отдельным **информационным** шагом: код возврата записывается в отчёт честно,
но сборку не валит (это не часть цепочки из 6 шагов; исходные тесты я не переписывал).

**vulture tests — 117 находок:**

| Что | Кол-во | Вердикт |
|---|---|---|
| `return_value` / `side_effect` | 78 + 5 | ложное: присваивание настроек моков (`mock.create_autospec(...).login.return_value = ...`), vulture не знает, что их читает `unittest.mock` |
| `server_for_tests` | 1 | ложное: pytest-фикстура с `autouse=True`, вызывается фреймворком |
| `encoded_password` (28), `encodedIncorrect` (3), `manager` (1), `activeSession` (1) | 33 | **реальный мёртвый код** — локальные переменные, которые присвоены и не используются (остатки портирования с Java); безвредны, оставлены как есть, чтобы не менять исходные тесты |

**bandit tests — 182 замечания, все Low, все ложные для тестов:**

- B101 (142) — `assert` — это и есть способ писать проверки в pytest;
- B105 (33) — «захардкоженный пароль» `"somePassword"`/`"wrongPassword"` — тестовые данные, не секреты;
- B311 (2) — `randint` для генерации уникальных логинов, не криптография;
- B110 (2) — `try/except/pass` при остановке тестового сервера в фикстуре: ошибки на завершении не должны ломать тест;
- B404/B603/B607 (по 1) — `Popen(["java", "-jar", ...])` запускает локальный сервер для системного теста, аргументы константные.

## 9. Прочее

- Системные тесты `TestServerClientSystem` по умолчанию сами запускают `server/HomeTask04Java.jar` на порту 7000.
  Этот порт оказался занят и локально (macOS, AirPlay, ответ 403), и на раннере GitHub (ответ 404 на `/register`).
  Поэтому в CI сервер запускается отдельным шагом на порту 7100, а тесты берут его адрес из `SERVER_URL`
  (это штатная возможность самих тестов, код тестов не менялся). С таким сервером проходят все 71 тест.
- Версии анализаторов зафиксированы в `requirements-dev.txt`, чтобы результаты были воспроизводимы.
- Мелкая правка поведения, о которой стоит знать: `OperationResponse.__str__` раньше падал при непустом body
  (`sb()`), теперь работает; `pickle` в `_response_to_string` заменён на `json` (в тестах не используется).
- Найденный в CI баг, который анализаторы не видят: сервер выдаёт session id начиная с 0, а клиент считал 0 «невалидной
  сессией» (`if answer and isinstance(...)` в `call_register`, `if not session` в `call_logout`). На чистой БД сервера
  первая же регистрация падала с `INCORRECT RESPONCE[SUCCEED[0]]`. Исправил на `isinstance(answer, int)` и `session is None`.
  Из-за того же в `TestServerClientSystem` две проверки `assert account.active_session` заменены на
  `assert account.active_session is not None` (0 - корректная сессия; больше в тестах ничего не менял).
