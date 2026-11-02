# Локальный agent harness

[English version](README.md)

Self-hosted интерфейс для запуска локальных GGUF-моделей Qwen3.5 через llama.cpp. Он добавляет сохраняемые диалоги, настраиваемые профили, вызовы инструментов, ограничения рабочей папки и веб-интерфейс.

Модель обрабатывает только одну генерацию одновременно. Профили, диалоги и настройки общие для всех посетителей; авторизация намеренно не реализована.

## Требования

- Linux с Docker и Docker Compose
- совместимая с Vulkan видеокарта, поддерживаемая llama.cpp
- около 6 ГБ на диске для модели
- достаточно VRAM/RAM для выбранной модели
- Python 3 для загрузки модели и служебных скриптов

По умолчанию оба API слушают `127.0.0.1`: веб-интерфейс использует порт `18081`, API модели — `18080`, а llama.cpp — устройство `Vulkan0`. Скопируйте `.env.example` в `.env`, чтобы менять параметры без редактирования Compose.

## Быстрый запуск

```bash
git clone <repository-url> harness
cd harness
mkdir -p data workspace models runs
cp .env.example .env
python3 scripts/download_model.py
docker compose up -d --build
docker compose ps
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

Каждое сообщение запускается в режиме агента. Модель может ответить сразу или вызвать разрешённые инструменты. Изменения профиля применяются к следующим сообщениям, в том числе в существующем диалоге, но не затрагивают уже поставленные в очередь запросы.

Одновременно выполняется одна генерация. Остальные запросы попадают в сохраняемую очередь. Закрытие вкладки не отменяет запрос; для отмены используйте **Остановить**. После повторного открытия страницы история и состояние восстанавливаются.

По умолчанию интерфейс английский. Кнопки справа сверху переключают английский/русский язык и светлую/тёмную тему. Выбор хранится в `localStorage` браузера.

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

Доступны просмотр и чтение файлов, поиск текста, вычисление хеша, запись и замена текста, создание папок, копирование, перемещение, удаление, `chmod`, HTTP-запросы и запуск скриптов.

`run_script` запускает `.sh` через Bash. Для других файлов сначала нужно установить исполняемый бит через `chmod`. Аргументы разбираются как аргументы, а не как shell-синтаксис. Объединённые stdout/stderr возвращаются модели. Вывод ограничен 12 000 байтами, выполнение — 20 секундами.

Filesystem scope — контроль путей встроенных инструментов, а не изоляция операционной системы. Доверенный скрипт выполняется с правами и сетевым доступом web-контейнера и может обращаться ко всем подключённым данным workspace.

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
docker compose restart web
docker compose stop
docker compose up -d
```

Остановить модель для освобождения GPU и запустить её снова:

```bash
docker compose stop model
docker compose start model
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

Запускайте точечные тесты по одному:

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
```

Проверка всех операций внутри web-контейнера:

```bash
docker exec -i -e PYTHONPATH=/app harness-web-1 \
  python3 - < scripts/check_operations.py
```

## Безопасность

- В веб-интерфейсе нет авторизации. Не публикуйте его напрямую в интернете.
- HTTP-инструменты и скрипты могут обращаться к ресурсам, доступным из web-контейнера.
- Scope снижает риск случайного доступа к файлам, но не изолирует исполняемый код.
- Модель может ошибаться. Важные результаты нужно проверять независимо.
- Перед изменением сетевой доступности или выдачей инструментов недоверенным пользователям прочитайте [SECURITY.md](SECURITY.md).

## Конфигурация модели

Downloader загружает закреплённую ревизию выбранной модели и проверяет SHA256. llama.cpp использует один слот генерации, контекст 8192 токена, четыре CPU-потока и загружает все слои в выбранное Vulkan-устройство.

Файл 9B Q4_K_M занимает около 5,7 ГБ, 2B — около 1,3 ГБ, 0.8B — около 0,5 ГБ. Реальное потребление VRAM и скорость зависят от оборудования, размера контекста и длины промпта.

## Ссылки

- [Карточка модели Qwen3.5-9B](https://huggingface.co/Qwen/Qwen3.5-9B)
- [Qwen3.5-9B GGUF](https://huggingface.co/unsloth/Qwen3.5-9B-GGUF)
- [Qwen3.5-2B GGUF](https://huggingface.co/unsloth/Qwen3.5-2B-GGUF)
- [Qwen3.5-0.8B GGUF](https://huggingface.co/unsloth/Qwen3.5-0.8B-GGUF)
- [Документация Docker для llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/docs/docker.md)
