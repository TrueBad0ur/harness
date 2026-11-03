# Local agent harness

[Русская версия](README.ru.md)

## TODO

- Isolated disposable runner for scripts and other side effects.
- Model router for choosing models by task, cost and latency.
- Secret broker that gives tools short-lived credentials without exposing them to the model.
- Long-term memory and retrieval-augmented generation (RAG).
- Structured-output schema validation and repair.
- MCP-compatible external tool registry.

A self-hosted agent interface for running local Qwen3.5 GGUF models through llama.cpp. It adds persistent chats, configurable profiles, tool calls, workspace restrictions and a web UI.

The model handles one generation at a time. Profiles, chats and settings are shared by all visitors; authentication is intentionally not included.

## Requirements

- Linux with Docker and Docker Compose
- a Vulkan-capable GPU supported by llama.cpp (or CPU-only mode, see Build and run)
- approximately 6 GB of disk space for the model
- enough VRAM/RAM for the selected model
- Python 3 for model download and maintenance scripts

By default both APIs bind to `127.0.0.1`: the web UI uses port `18081`, the direct model API uses `18080`, and llama.cpp uses `Vulkan0`. The model container itself has only an internal Docker network; a fixed-upstream `model-api` proxy preserves loopback access without giving the model outbound Internet access. Copy `.env.example` to `.env` to change these values without editing Compose.

`ALLOWED_HOSTS=*` accepts dynamic SSH forwards and arbitrary infrastructure hostnames. A public reverse-proxy deployment should replace it with an explicit comma-separated list such as `ALLOWED_HOSTS=192.0.2.10,harness.example.com,localhost,127.0.0.1`; strict mode rejects DNS-rebinding Host headers.

## Build and run

Both modes use the same images; the CPU override only replaces the model image and removes the GPU device. Prepare the directories and the environment file once:

```bash
git clone <repository-url> harness
cd harness
mkdir -p data workspace models runs
cp .env.example .env
```

Edit `.env` (every variable is optional; the defaults match the GPU quick start):

| Variable | Purpose | Default |
|---|---|---|
| `MODEL_FILE` | GGUF file in `models/` | `Qwen3.5-9B-Q4_K_M.gguf` |
| `MODEL_NAME` | name shown in the UI | `Qwen3.5 9B` |
| `GPU_DEVICE` | llama.cpp Vulkan device (GPU mode only) | `Vulkan0` |
| `CPU_THREADS` | llama.cpp threads (CPU mode only) | `4` |
| `COMPOSE_FILE` | set to `docker-compose.yml:docker-compose.cpu.yml` for CPU mode | unset (GPU) |
| `WEB_BIND_ADDRESS`, `WEB_PORT` | web UI address and port | `127.0.0.1`, `18081` |
| `MODEL_BIND_ADDRESS`, `MODEL_PORT` | direct model API address and port | `127.0.0.1`, `18080` |
| `ALLOWED_HOSTS` | accepted `Host` headers (`*` or a comma-separated list) | `*` |

### With a Vulkan GPU

```bash
python3 scripts/download_model.py 9b      # or 2b / 0.8b; then set MODEL_FILE and MODEL_NAME in .env
docker compose build
docker compose up -d
docker compose ps
```

The host must expose `/dev/dri`. If the model container cannot find its device, read `docker compose logs model` for the list of Vulkan devices and set `GPU_DEVICE` accordingly (for example `Vulkan1`).

### CPU only

```bash
python3 scripts/download_model.py 2b      # 2B or 0.8B are recommended; 9B works but is slow
```

Set these variables in `.env`:

```dotenv
MODEL_FILE=Qwen3.5-2B-Q4_K_M.gguf
MODEL_NAME="Qwen3.5 2B"
COMPOSE_FILE=docker-compose.yml:docker-compose.cpu.yml
CPU_THREADS=8
```

Then use the same commands as in GPU mode; `COMPOSE_FILE` makes every `docker compose` command pick up the override:

```bash
docker compose build
docker compose up -d
docker compose ps
```

Without `COMPOSE_FILE`, pass both files explicitly each time: `docker compose -f docker-compose.yml -f docker-compose.cpu.yml up -d --build`. Check the effective configuration with `docker compose config`: in CPU mode the `model` service has no `devices` entry and uses `--threads`.

### Applying changes

```bash
docker compose build web && docker compose up -d web            # application code changed
docker compose up -d --force-recreate model model-api web      # model, .env or Compose settings changed
docker compose down                                             # stop and remove containers (data/, workspace/, models/ stay)
```

Wait until the model has loaded:

```bash
curl --fail http://127.0.0.1:18080/health
curl --fail http://127.0.0.1:18081/api/health
```

The model endpoint may return HTTP 503 during startup. Open the UI after both checks succeed:

```text
http://127.0.0.1:18081
```

## Choosing a model

The downloader supports three pinned Q4_K_M models:

```bash
python3 scripts/download_model.py 9b
python3 scripts/download_model.py 2b
python3 scripts/download_model.py 0.8b
```

List the available choices without downloading:

```bash
python3 scripts/download_model.py --list
```

Select the downloaded model in `.env`, then recreate the model container:

```dotenv
MODEL_FILE=Qwen3.5-2B-Q4_K_M.gguf
MODEL_NAME="Qwen3.5 2B"
```

```bash
docker compose up -d --force-recreate model web
```

Use `9b` for the best agent behavior, `2b` for a much smaller and faster model, or `0.8b` for minimal resource use. Small models are more likely to produce invalid or repeated tool calls.

## Using the web interface

1. Select an agent profile in the left sidebar.
2. Start a chat and describe the task.
3. Watch model output, tool arguments and tool results in the timeline.
4. Open **Workshop** to change instructions, limits, tools and filesystem scopes.
5. Save the profile before using its new configuration.

Every message runs in agent mode. The model may answer directly or call enabled tools. Saved profile changes apply to later messages, including messages in an existing chat, but not to requests already queued.

Only one generation runs at a time. Additional requests enter a durable queue. Closing the browser does not cancel a request; use **Stop** to cancel it. Reopening the page restores chat history and execution state.

English is the default language. The top-right controls switch between English and Russian and between light and dark themes. Both choices are stored in browser `localStorage`.

The **Internals** tab is an interactive 12-stage walkthrough of a complete request: browser submission, durable queue and context assembly, llama.cpp formatting, model token prediction, tool-call parsing, firewall and approval modules, Python tool execution, result inspection, the next model step, and persistence in SQLite/Logs. Click the highlighted stage to pass its example object to the next stage and inspect the corresponding code. The **Logs** tab shows per-chat queue timing, model token usage and latency, tool duration/result size, approvals, policy decisions, errors and raw event JSON.

A chat opens with its 20 newest requests; **Load earlier messages** in Chat and Logs fetches older ones (the API accepts `GET /api/sessions/<id>?limit=<1-100>&before=<job-id>`). The Jobs counter in Logs shows `20+` while older requests remain unloaded.

Views have stable URLs: `/chat/<chat-id>`, `/workshop/<profile-id>`, `/logs/<chat-id>` and `/internals`. They can be bookmarked, reloaded and navigated with the browser Back/Forward buttons. Opening `/` restores the last available chat.

## Agent profiles

A profile controls:

- the system prompt;
- maximum agent steps and response tokens;
- context size and temperature;
- tools visible to the model;
- filesystem scope for each file-related tool;
- whether mutating and external actions are allowed.

Disabling **Allow actions** hides tools that write files, delete or move paths, make HTTP requests, change permissions or run scripts.

Profiles and chats can be deleted in the UI. A profile cannot be deleted while chats reference it, and the final remaining profile cannot be deleted.

## Safety modules

Workshop configures independent runtime modules around every tool call:

- **Approvals** pauses every mutating or external action. The pending call and continuation are stored in SQLite and survive a web-container restart. Every action can be approved once or permanently for the exact operation and full argument object; HTTP additionally supports a permanent exact-domain rule. A `run_script` rule includes the script SHA256, and its approval card shows the content being approved. Changed script content no longer matches the approval. Permanent approval never bypasses firewall policies, and every rule can be revoked in Workshop.
- **Firewall** enforces per-job tool/HTTP/script limits, an exact or `*.example.com` HTTP allowlist, secret blocking/redaction and prompt-injection warnings for file/search results. HTTP hostnames are resolved through DNS-over-HTTPS using `1.1.1.1`, with `8.8.8.8` as fallback, so intercepted host DNS is not trusted. An empty HTTP allowlist denies all HTTP calls.
- **Analytics** records queue delay, model tokens/latency/finish reason, tool duration/result size, approvals, policy events, errors and completion time for the Logs view.

Secret detection is regex-based. The original user message remains visible in the UI and job storage, but matching fragments are replaced with `********` in every context assembled for the model. A matching secret in tool-call arguments blocks the call and is masked before response/event persistence or later model context; matching fragments in tool results become `[REDACTED BY FIREWALL]`. Unrecognized secret formats and ordinary assistant text are not scanned. Prompt-injection detection is also a regex heuristic: it currently checks mostly English instruction-like phrases only in `read_file` and `search_text` results. A match adds a warning for the model and a `policy_alert` event, but does not block the result or guarantee that the model will ignore it.

Each module is a separate file under `app/harness/modules/` and is registered in `modules/__init__.py`. Removing it from the registry and default configuration removes it from validation and the runtime pipeline. These web-runtime modules do not wrap the minimal CLI mode.

## Workspace and scopes

The local `workspace/` directory is mounted into the web container as `/workspace`.

- scope `.` grants access to the workspace root;
- scope `notes` restricts a tool to `workspace/notes`;
- scopes must refer to existing directories;
- absolute paths, `..` escapes and links outside the selected scope are rejected.

Example:

```bash
mkdir -p workspace/notes
printf '%s\n' 'Project code: LANTERN-42' > workspace/notes/fact.txt
```

Create a profile in Workshop, leave only `read_file`, set its scope to `notes`, and ask:

```text
Read fact.txt and report the project code.
```

A request for `../project.txt` will be rejected.

Available operations are `list_files`, `read_file`, `search_text`, `file_info`, `tree`, `sha256`, `write_file`, `append_file`, `replace_text`, `make_directory`, `copy_path`, `move_path`, `delete_path`, `chmod`, `http_request`, `curl` and `run_script`.

`http_request` uses Python's standard-library HTTP client. `curl` executes the real `/usr/bin/curl` binary with separately passed URL, method and body; arbitrary curl flags and shell syntax are intentionally not accepted. Both operations share one argument validator (plain ASCII URLs without credentials, backslashes or percent-encoded host names, so urllib and curl cannot disagree about the target), the same domain allowlist, public-address validation, request limits and approval rules. Curl output is bounded and returned directly to the model, including its exit code and TLS/network errors.

`run_script` executes `.sh` files through Bash. Other files must first be made executable with `chmod`. Script arguments are parsed as arguments, not shell syntax. Combined stdout/stderr is returned to the model. Scripts are limited to 1 MiB, output to 12,000 bytes and execution to 20 seconds. Service environment variables are not inherited by the child process.

Filesystem scope is a path control for built-in tools, not an operating-system sandbox. `run_script` currently starts a subprocess inside the long-lived web container; it does not create a container per request or chat. The script can access both mounted `/workspace` and `/data` and the web-container network. Treat it as trusted code until the planned disposable runner is implemented.

## Command-line mode

Run the agent without the web interface:

```bash
PYTHONPATH=app python3 -m harness.agent \
  'Read project.txt and deployment.txt. Create an English summary in report.md, then read it back.'
```

The CLI exposes `list_files`, `read_file` and `write_file` by default. It prints calls and results and saves the full trace to `runs/latest.jsonl`.

Use a custom trace file:

```bash
PYTHONPATH=app python3 -m harness.agent \
  --trace runs/experiment.jsonl \
  'Inspect the workspace and summarize its contents.'
```

Run the included end-to-end example:

```bash
bash scripts/demo.sh
cat workspace/report.md
```

## Data and persistence

All persistent paths are local bind mounts; Docker named volumes are not used.

- `workspace/` contains files available to tools;
- `data/harness.sqlite3` contains profiles, chats, messages, jobs and events;
- `models/` contains the GGUF model;
- `runs/` contains CLI traces and browser-check artifacts.

Do not remove `data/` if chat history and profiles must survive. Deleting a chat removes its database history but does not delete files created in `workspace/`.

When the context limit is reached, the oldest complete conversation turns are omitted from the next model request. Full history remains stored in SQLite.

## Service management

```bash
docker compose ps
docker compose logs -f --tail 50 web
docker compose logs -f --tail 50 model
docker compose logs -f --tail 50 model-api
docker compose restart web
docker compose stop
docker compose up -d
```

Stop only the model to release GPU memory, then start it again when needed:

```bash
docker compose stop model-api model
docker compose start model model-api
```

Other processes using the same GPU will compete with model generation for VRAM and compute resources.

## Deploying to the configured server

From the workstation repository:

```bash
HARNESS_REMOTE=user@example.com \
HARNESS_REMOTE_DIR=apps/harness \
HARNESS_SSH_KEY=~/.ssh/id_ed25519 \
bash scripts/sync.sh
```

The script copies source, configuration and documentation to the selected SSH destination, verifies SHA256 hashes, and does not overwrite existing workspace files. `HARNESS_REMOTE_DIR` defaults to `harness` in the remote user's home. The SSH key is optional. Models, databases, generated files and logs are not transferred.

Rebuild on the server when application or container files change:

```bash
ssh user@example.com
cd apps/harness
docker compose up -d --build
docker compose ps
```

## Tests and checks

Run focused tests individually (`tests/test_hardening.py` covers URL validation, curl, pagination, the model proxy, DoH cache and fake-model worker scenarios without a real model):

```bash
PYTHONPATH=app python3 -m unittest tests.test_agent.ToolsTest.test_workspace_boundary
PYTHONPATH=app python3 -m unittest tests.test_agent.ToolsTest.test_file_roundtrip
PYTHONPATH=app python3 -m unittest tests.test_agent.LoopTest.test_tool_result_returns_to_model
PYTHONPATH=app python3 -m unittest tests.test_web.PolicyTest.test_alias_scope_and_readonly
```

Live API checks:

```bash
python3 scripts/check_web.py history
python3 scripts/check_web.py tools
python3 scripts/check_web.py queue
python3 scripts/check_web.py cancel
python3 scripts/check_web.py http
python3 scripts/check_web.py resume   # after restarting the web container, once `history` has run
```

Validate all operations inside the running web container:

```bash
docker exec -i -e PYTHONPATH=/app harness-web-1 \
  python3 - < scripts/check_operations.py
```

The optional browser end-to-end check requires Playwright and its Chromium browser on the workstation:

```bash
python3 -m pip install playwright
python3 -m playwright install chromium
HARNESS_URL=http://127.0.0.1:18081 python3 scripts/check_browser.py
```

It exercises localization, themes, stable routes, real tool calls, approvals, Logs, deletion guards and responsive layouts. Screenshots are written under `runs/`.

## Security notes

- The web interface has no authentication. Do not expose it directly to the public internet.
- HTTP and script tools can access resources reachable from the web container.
- Tool scopes reduce accidental file access but do not isolate executable code.
- The model can make incorrect decisions. Validate important results independently.
- Review [SECURITY.md](SECURITY.md) before changing network exposure or enabling tools for untrusted users.

## Model configuration

The downloader retrieves a pinned revision of the selected model and verifies its SHA256 hash. llama.cpp runs with one generation slot, an 8,192-token context, four CPU threads and all model layers on the selected Vulkan device (the CPU override drops the device and layer offload and uses `CPU_THREADS`).

The 9B Q4_K_M file is about 5.7 GB, 2B is about 1.3 GB, and 0.8B is about 0.5 GB. Actual VRAM use and performance depend on hardware, context size and prompt length.

## References

- [Qwen3.5-9B model card](https://huggingface.co/Qwen/Qwen3.5-9B)
- [Qwen3.5-9B GGUF](https://huggingface.co/unsloth/Qwen3.5-9B-GGUF)
- [Qwen3.5-2B GGUF](https://huggingface.co/unsloth/Qwen3.5-2B-GGUF)
- [Qwen3.5-0.8B GGUF](https://huggingface.co/unsloth/Qwen3.5-0.8B-GGUF)
- [llama.cpp Docker documentation](https://github.com/ggml-org/llama.cpp/blob/master/docs/docker.md)
