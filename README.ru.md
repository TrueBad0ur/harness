# Локальный agent harness

[English version](README.md)

## TODO

- Изолированный одноразовый runner для скриптов и других действий с побочными эффектами.
- Model router для выбора модели по задаче, стоимости и задержке.
- Secret broker, выдающий инструментам краткоживущие credentials без передачи модели.
- Долговременная память и retrieval-augmented generation (RAG).
- Проверка и исправление structured output по схеме.
- MCP-совместимый реестр внешних инструментов.

Self-hosted интерфейс для запуска локальных GGUF-моделей Qwen3.5 через llama.cpp. Он добавляет сохраняемые диалоги, настраиваемые профили, вызовы инструментов, ограничения рабочей папки и веб-интерфейс.

Модель обрабатывает только одну генерацию одновременно. Профили, диалоги и настройки общие для всех посетителей; авторизация намеренно не реализована.

## Требования

- Linux с Docker и Docker Compose
- совместимая с Vulkan видеокарта, поддерживаемая llama.cpp (или режим только на CPU, см. «Сборка и запуск»)
- около 6 ГБ на диске для модели
- достаточно VRAM/RAM для выбранной модели
- Python 3 для загрузки модели и служебных скриптов

По умолчанию оба API слушают `127.0.0.1`: веб-интерфейс использует порт `18081`, прямой API модели — `18080`, а llama.cpp — устройство `Vulkan0`. Сам контейнер модели подключён только к внутренней Docker-сети; фиксированный proxy `model-api` сохраняет loopback-доступ, не выдавая модели исходящий доступ в интернет. Скопируйте `.env.example` в `.env`, чтобы менять параметры без редактирования Compose.

`ALLOWED_HOSTS=*` принимает динамические SSH-forward и произвольные имена в разных инфраструктурах. При публикации за reverse proxy замените его явным списком, например `ALLOWED_HOSTS=192.0.2.10,harness.example.com,localhost,127.0.0.1`; строгий режим отклоняет DNS-rebinding Host headers.

## Сборка и запуск

Оба режима используют одни и те же образы; CPU-override лишь заменяет образ модели и убирает GPU-устройство. Один раз подготовьте каталоги и файл окружения:

```bash
git clone <repository-url> harness
cd harness
mkdir -p data workspace models runs
cp .env.example .env
```

Отредактируйте `.env` (все переменные необязательны; значения по умолчанию подходят для запуска на GPU):

| Переменная | Назначение | По умолчанию |
|---|---|---|
| `MODEL_FILE` | GGUF-файл в `models/` | `Qwen3.5-9B-Q4_K_M.gguf` |
| `MODEL_NAME` | имя модели в интерфейсе | `Qwen3.5 9B` |
| `GPU_DEVICE` | Vulkan-устройство llama.cpp (только режим GPU) | `Vulkan0` |
| `CPU_THREADS` | число потоков llama.cpp (только режим CPU) | `4` |
| `COMPOSE_FILE` | для режима CPU: `docker-compose.yml:docker-compose.cpu.yml` | не задана (GPU) |
| `WEB_BIND_ADDRESS`, `WEB_PORT` | адрес и порт веб-интерфейса | `127.0.0.1`, `18081` |
| `MODEL_BIND_ADDRESS`, `MODEL_PORT` | адрес и порт прямого API модели | `127.0.0.1`, `18080` |
| `ALLOWED_HOSTS` | допустимые заголовки `Host` (`*` или список через запятую) | `*` |

### С Vulkan GPU

```bash
python3 scripts/download_model.py 9b      # или 2b / 0.8b; затем задайте MODEL_FILE и MODEL_NAME в .env
docker compose build
docker compose up -d
docker compose ps
```

На хосте должен быть `/dev/dri`. Если контейнер модели не находит устройство, посмотрите список Vulkan-устройств в `docker compose logs model` и задайте `GPU_DEVICE` (например, `Vulkan1`).

### Только CPU

```bash
python3 scripts/download_model.py 2b      # рекомендуются 2B или 0.8B; 9B работает, но медленно
```

Задайте в `.env`:

```dotenv
MODEL_FILE=Qwen3.5-2B-Q4_K_M.gguf
MODEL_NAME="Qwen3.5 2B"
COMPOSE_FILE=docker-compose.yml:docker-compose.cpu.yml
CPU_THREADS=8
```

Дальше команды те же, что и в режиме GPU; `COMPOSE_FILE` заставляет каждую команду `docker compose` использовать override:

```bash
docker compose build
docker compose up -d
docker compose ps
```

Без `COMPOSE_FILE` указывайте оба файла каждый раз: `docker compose -f docker-compose.yml -f docker-compose.cpu.yml up -d --build`. Итоговую конфигурацию показывает `docker compose config`: в режиме CPU у сервиса `model` нет `devices`, используется `--threads`.

### Применение изменений

```bash
docker compose build web && docker compose up -d web            # изменился код приложения
docker compose up -d --force-recreate model model-api web      # изменились модель, .env или настройки Compose
docker compose down                                             # остановить и удалить контейнеры (data/, workspace/, models/ сохраняются)
```

Дождитесь загрузки модели:

```bash
curl --fail http://127.0.0.1:18080/health
curl --fail http://127.0.0.1:18081/api/health
```

Во время запуска endpoint модели может отвечать HTTP 503. Когда обе проверки проходят, откройте:

```text
http://127.0.0.1:18081
```

## Выбор модели

Downloader поддерживает три закреплённые модели Q4_K_M:

```bash
python3 scripts/download_model.py 9b
python3 scripts/download_model.py 2b
python3 scripts/download_model.py 0.8b
```

Посмотреть варианты без загрузки:

```bash
python3 scripts/download_model.py --list
```

Укажите загруженную модель в `.env`, затем пересоздайте контейнеры модели и web:

```dotenv
MODEL_FILE=Qwen3.5-2B-Q4_K_M.gguf
MODEL_NAME="Qwen3.5 2B"
```

```bash
docker compose up -d --force-recreate model web
```

Используйте `9b` для лучшего поведения агента, `2b` — как значительно более маленький и быстрый вариант, `0.8b` — для минимального потребления ресурсов. Маленькие модели чаще создают некорректные или повторяющиеся tool calls.

## Использование веб-интерфейса

1. Выберите профиль агента в левой панели.
2. Создайте диалог и опишите задачу.
3. Следите за ответом модели, аргументами инструментов и результатами в ленте.
4. Откройте **Мастерскую**, чтобы изменить инструкции, лимиты, инструменты и filesystem scope.
5. Сохраните профиль перед использованием новой конфигурации.

Диалог открывается с 20 новейшими запросами; кнопка **Загрузить более ранние сообщения** в Чате и Логах подгружает старые (API принимает `GET /api/sessions/<id>?limit=<1-100>&before=<job-id>`). Счётчик Jobs в Логах показывает `20+`, пока старые запросы не загружены.

Каждое сообщение запускается в режиме агента. Модель может ответить сразу или вызвать разрешённые инструменты. Изменения профиля применяются к следующим сообщениям, в том числе в существующем диалоге, но не затрагивают уже поставленные в очередь запросы.

Одновременно выполняется одна генерация. Остальные запросы попадают в сохраняемую очередь. Закрытие вкладки не отменяет запрос; для отмены используйте **Остановить**. После повторного открытия страницы история и состояние восстанавливаются.

По умолчанию интерфейс английский. Кнопки справа сверху переключают английский/русский язык и светлую/тёмную тему. Выбор хранится в `localStorage` браузера.

Вкладка **Изнутри** — интерактивная 12-этапная схема полного запроса: отправка из браузера, сохраняемая очередь и сборка контекста, форматирование в llama.cpp, предсказание токенов моделью, разбор tool call, модули firewall и approvals, выполнение Python-инструмента, проверка результата, следующий шаг модели и сохранение в SQLite/Логах. Нажимайте на подсвеченный этап, чтобы передать пример объекта дальше и увидеть соответствующий фрагмент кода. Вкладка **Логи** показывает для каждого диалога время в очереди, токены и задержку модели, длительность и размер результата tools, подтверждения, policy events, ошибки и полный JSON событий.

У экранов есть постоянные URL: `/chat/<chat-id>`, `/workshop/<profile-id>`, `/logs/<chat-id>` и `/internals`. Их можно сохранять в закладки, перезагружать и переключать кнопками Back/Forward браузера. При открытии `/` восстанавливается последний доступный диалог.

## Профили агентов

Профиль определяет:

- системный промпт;
- максимальное количество шагов и токенов ответа;
- размер контекста и температуру;
- инструменты, видимые модели;
- filesystem scope для каждого файлового инструмента;
- разрешение на изменяющие и внешние действия.

Если выключить **Разрешить действия**, модель не увидит инструменты записи, удаления и перемещения файлов, HTTP-запросов, изменения прав и запуска скриптов.

Профили и диалоги можно удалять в интерфейсе. Нельзя удалить профиль, пока на него ссылаются диалоги, и нельзя удалить последний профиль.

## Модули безопасности

В Мастерской настраиваются независимые runtime-модули, окружающие каждый tool call:

- **Подтверждения** останавливают каждое изменяющее или внешнее действие. Ожидающий вызов и продолжение сохраняются в SQLite и переживают перезапуск web-контейнера. Любое действие можно разрешить один раз или навсегда для точной операции и полного объекта аргументов; для HTTP дополнительно доступно постоянное правило точного домена. Правило `run_script` включает SHA256 скрипта, а карточка подтверждения показывает его содержимое. Изменённый скрипт больше не совпадает с подтверждением. Постоянное разрешение не обходит firewall policy, любое правило можно удалить в Мастерской.
- **Firewall** применяет лимиты tools/HTTP/scripts на job, allowlist точных доменов или `*.example.com`, блокировку/редактирование секретов и предупреждения о prompt injection в результатах чтения/поиска. HTTP-домены разрешаются через DNS-over-HTTPS на `1.1.1.1`, с fallback на `8.8.8.8`, поэтому перехваченный DNS хоста не считается доверенным. Пустой HTTP allowlist запрещает все HTTP-вызовы.
- **Analytics** записывает ожидание в очереди, токены/задержку/finish reason модели, длительность и размер результата tool, подтверждения, policy events, ошибки и общее время для вкладки Логи.

Поиск секретов основан на регулярных выражениях. Оригинальное user message остаётся видимым в UI и job storage, но найденные фрагменты заменяются на `********` при каждой сборке context для модели. Секрет в аргументах tool call блокирует вызов и маскируется до сохранения ответа/event и последующего context; совпадения в результате tool заменяются на `[REDACTED BY FIREWALL]`. Неизвестные фильтру форматы и обычный текст ответа модели не проверяются. Поиск prompt injection тоже эвристический: сейчас он ищет преимущественно англоязычные фразы только в результатах `read_file` и `search_text`. Совпадение добавляет предупреждение для модели и событие `policy_alert`, но не блокирует результат и не гарантирует, что модель проигнорирует инструкцию.

Каждый модуль находится в отдельном файле `app/harness/modules/` и регистрируется в `modules/__init__.py`. Удаление из registry и default configuration убирает его из валидации и runtime pipeline. Эти модули web runtime не оборачивают минимальный CLI-режим.

## Workspace и scope

Локальная папка `workspace/` подключается к web-контейнеру как `/workspace`.

- scope `.` разрешает доступ к корню workspace;
- scope `notes` ограничивает инструмент папкой `workspace/notes`;
- scope должен указывать на существующую папку;
- абсолютные пути, выход через `..` и ссылки за пределы scope отклоняются.

Пример:

```bash
mkdir -p workspace/notes
printf '%s\n' 'Project code: LANTERN-42' > workspace/notes/fact.txt
```

Создайте профиль в Мастерской, оставьте только `read_file`, задайте scope `notes` и попросите:

```text
Read fact.txt and report the project code.
```

Запрос к `../project.txt` будет отклонён.

Доступны операции `list_files`, `read_file`, `search_text`, `file_info`, `tree`, `sha256`, `write_file`, `append_file`, `replace_text`, `make_directory`, `copy_path`, `move_path`, `delete_path`, `chmod`, `http_request`, `curl` и `run_script`.

`http_request` использует HTTP client стандартной библиотеки Python. `curl` запускает настоящий `/usr/bin/curl`, передавая URL, method и body отдельными аргументами; произвольные curl flags и shell syntax намеренно не принимаются. Обе операции используют общий валидатор аргументов (только простые ASCII URL без учётных данных, обратных слэшей и percent-encoded имён хоста, чтобы urllib и curl не расходились в понимании цели), общий domain allowlist, проверку публичных адресов, лимиты запросов и approval rules. Ограниченный вывод curl вместе с exit code и TLS/network errors возвращается модели напрямую.

`run_script` запускает `.sh` через Bash. Для других файлов сначала нужно установить исполняемый бит через `chmod`. Аргументы разбираются как аргументы, а не как shell-синтаксис. Объединённые stdout/stderr возвращаются модели. Размер скрипта ограничен 1 МиБ, вывод — 12 000 байтами, выполнение — 20 секундами. Дочерний процесс не наследует переменные окружения сервисов.

Filesystem scope — контроль путей встроенных инструментов, а не изоляция операционной системы. Сейчас `run_script` запускает subprocess внутри постоянного web-контейнера, а не создаёт контейнер на запрос или диалог. Скрипт видит подключённые `/workspace`, `/data` и сеть web-контейнера. До реализации запланированного disposable runner это должен быть только доверенный код.

## Запуск из командной строки

Агента можно использовать без веб-интерфейса:

```bash
PYTHONPATH=app python3 -m harness.agent \
  'Read project.txt and deployment.txt. Create an English summary in report.md, then read it back.'
```

В CLI по умолчанию доступны `list_files`, `read_file` и `write_file`. В консоли отображаются вызовы и результаты, полная трассировка сохраняется в `runs/latest.jsonl`.

Отдельный файл трассировки:

```bash
PYTHONPATH=app python3 -m harness.agent \
  --trace runs/experiment.jsonl \
  'Inspect the workspace and summarize its contents.'
```

Готовый сквозной пример:

```bash
bash scripts/demo.sh
cat workspace/report.md
```

## Данные и хранение

Все постоянные данные подключаются из локальных папок; именованные Docker volumes не используются.

- `workspace/` содержит файлы, доступные инструментам;
- `data/harness.sqlite3` содержит профили, диалоги, сообщения, задания и события;
- `models/` содержит GGUF-модель;
- `runs/` содержит трассировки CLI и результаты браузерных проверок.

Не удаляйте `data/`, если нужно сохранить профили и историю. Удаление диалога стирает его историю из базы, но не удаляет созданные файлы из `workspace/`.

Когда контекст заполнен, из следующего запроса к модели исключаются самые старые полные ходы диалога. Полная история остаётся в SQLite.

## Управление сервисами

```bash
docker compose ps
docker compose logs -f --tail 50 web
docker compose logs -f --tail 50 model
docker compose logs -f --tail 50 model-api
docker compose restart web
docker compose stop
docker compose up -d
```

Остановить модель для освобождения GPU и запустить её снова:

```bash
docker compose stop model-api model
docker compose start model model-api
```

Другие процессы на той же видеокарте будут конкурировать с генерацией за VRAM и вычислительные ресурсы.

## Развёртывание на настроенном сервере

Из локального репозитория:

```bash
HARNESS_REMOTE=user@example.com \
HARNESS_REMOTE_DIR=apps/harness \
HARNESS_SSH_KEY=~/.ssh/id_ed25519 \
bash scripts/sync.sh
```

Скрипт копирует исходники, конфигурацию и документацию на указанный SSH-сервер, проверяет SHA256 и не перезаписывает существующие файлы workspace. `HARNESS_REMOTE_DIR` по умолчанию равен `harness` в домашней папке удалённого пользователя. SSH-ключ указывать необязательно. Модели, базы, сгенерированные файлы и логи не передаются.

Если изменились приложение или контейнерные файлы, выполните сборку на сервере:

```bash
ssh user@example.com
cd apps/harness
docker compose up -d --build
docker compose ps
```

## Тесты и проверки

Запускайте точечные тесты по одному (`tests/test_hardening.py` покрывает проверку URL, curl, пагинацию, model proxy, DoH-кеш и сценарии worker с фейковой моделью без настоящей модели):

```bash
PYTHONPATH=app python3 -m unittest tests.test_agent.ToolsTest.test_workspace_boundary
PYTHONPATH=app python3 -m unittest tests.test_agent.ToolsTest.test_file_roundtrip
PYTHONPATH=app python3 -m unittest tests.test_agent.LoopTest.test_tool_result_returns_to_model
PYTHONPATH=app python3 -m unittest tests.test_web.PolicyTest.test_alias_scope_and_readonly
```

Проверки работающего API:

```bash
python3 scripts/check_web.py history
python3 scripts/check_web.py tools
python3 scripts/check_web.py queue
python3 scripts/check_web.py cancel
python3 scripts/check_web.py http
python3 scripts/check_web.py resume   # после перезапуска web-контейнера, когда уже выполнен `history`
```

Проверка всех операций внутри web-контейнера:

```bash
docker exec -i -e PYTHONPATH=/app harness-web-1 \
  python3 - < scripts/check_operations.py
```

Для необязательной сквозной проверки интерфейса на рабочей машине нужны Playwright и его браузер Chromium:

```bash
python3 -m pip install playwright
python3 -m playwright install chromium
HARNESS_URL=http://127.0.0.1:18081 python3 scripts/check_browser.py
```

Проверка охватывает локализацию, темы, постоянные URL, реальные tool calls, подтверждения, Логи, ограничения удаления и адаптивную вёрстку. Скриншоты сохраняются в `runs/`.

## Безопасность

- В веб-интерфейсе нет авторизации. Не публикуйте его напрямую в интернете.
- HTTP-инструменты и скрипты могут обращаться к ресурсам, доступным из web-контейнера.
- Scope снижает риск случайного доступа к файлам, но не изолирует исполняемый код.
- Модель может ошибаться. Важные результаты нужно проверять независимо.
- Перед изменением сетевой доступности или выдачей инструментов недоверенным пользователям прочитайте [SECURITY.md](SECURITY.md).

## Конфигурация модели

Downloader загружает закреплённую ревизию выбранной модели и проверяет SHA256. llama.cpp использует один слот генерации, контекст 8192 токена, четыре CPU-потока и загружает все слои в выбранное Vulkan-устройство (CPU-override убирает устройство и выгрузку слоёв и использует `CPU_THREADS`).

Файл 9B Q4_K_M занимает около 5,7 ГБ, 2B — около 1,3 ГБ, 0.8B — около 0,5 ГБ. Реальное потребление VRAM и скорость зависят от оборудования, размера контекста и длины промпта.

## Ссылки

- [Карточка модели Qwen3.5-9B](https://huggingface.co/Qwen/Qwen3.5-9B)
- [Qwen3.5-9B GGUF](https://huggingface.co/unsloth/Qwen3.5-9B-GGUF)
- [Qwen3.5-2B GGUF](https://huggingface.co/unsloth/Qwen3.5-2B-GGUF)
- [Qwen3.5-0.8B GGUF](https://huggingface.co/unsloth/Qwen3.5-0.8B-GGUF)
- [Документация Docker для llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/docs/docker.md)
