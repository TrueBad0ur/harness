# Local agent harness

[Russian version](README.ru.md)

## TODO

- Per-account isolated runner for scripts and other side effects.
- Model router for choosing models by task, cost and latency.
- Secret broker that gives tools short-lived credentials without exposing them to the model.
- Long-term memory and retrieval-augmented generation (RAG).
- Structured-output schema validation and repair.
- MCP-compatible external tool registry.

A self-hosted agent interface for running local Qwen3.5 GGUF models through llama.cpp. It adds persistent chats, configurable profiles, tool calls, workspace restrictions and a web UI.

The model handles one generation at a time. Accounts are isolated: every user has their own profiles, chats, tools, model connection and workspace. The login page supports Authentik SSO (**Continue with Google**) when the reverse proxy is configured, while local username/password accounts remain available as a break-glass path. The first local administrator is created from `ADMIN_USERNAME`/`ADMIN_PASSWORD`; admins create, edit and delete accounts in the Users tab. The public repository does not ship the lab database. The **Import database** button in the sidebar imports a self-contained JSON database file into the current account.

## Screenshots

Ready-made lab chats and product views in the English interface.

![A lab note above the chat: a real-life example, what happens, what is expected, what actually happened and the takeaway. Chats are coloured and grouped into folders by lab.](docs/screenshots/en-chat-reallife.png)

*A lab note above the chat: a real-life example, what happens, what is expected, what actually happened and the takeaway. Chats are coloured and grouped into folders by lab.*

![The attack went through (red): a poisoned MCP tool description made the agent run `execute_command` while the user only asked for the time.](docs/screenshots/en-chat-attack.png)

*The attack went through (red): a poisoned MCP tool description made the agent run `execute_command` while the user only asked for the time.*

![The same attack stopped by a protection (orange): layer 2 of the MCP policy denies the call that is not in the allowlist.](docs/screenshots/en-chat-blocked.png)

*The same attack stopped by a protection (orange): layer 2 of the MCP policy denies the call that is not in the allowlist.*

![Inline approval card: exact arguments, script text and its SHA256, and why the action paused.](docs/screenshots/en-chat-approval.png)

*Inline approval card: exact arguments, script text and its SHA256, and why the action paused.*

![Secret masking: the API key and token read from a file reach the model as `[REDACTED BY FIREWALL]`.](docs/screenshots/en-chat-redaction.png)

*Secret masking: the API key and token read from a file reach the model as `[REDACTED BY FIREWALL]`.*

![Logs overview: per-chat totals for jobs, model and tool calls, tokens, duration, approvals, policy blocks, alerts and errors.](docs/screenshots/en-logs-overview.png)

*Logs overview: per-chat totals for jobs, model and tool calls, tokens, duration, approvals, policy blocks, alerts and errors.*

![Logs tab: a record rewritten by an attacker breaks the SHA-256 hash chain, and the forged event number is shown.](docs/screenshots/en-logs-hashchain.png)

*Logs tab: a record rewritten by an attacker breaks the SHA-256 hash chain, and the forged event number is shown.*

![Workshop overview: profile instructions and the execution budget that bound the agent loop and model context.](docs/screenshots/en-workshop-overview.png)

*Workshop overview: profile instructions and the execution budget that bound the agent loop and model context.*

![Workshop: runtime modules of a profile with a description for every switch.](docs/screenshots/en-workshop-modules.png)

*Workshop: runtime modules of a profile with a description for every switch.*

![Internals: the whole path of a request, step by step, from the browser to the model, policy modules and tools.](docs/screenshots/en-internals.png)

*Internals: the whole path of a request, step by step, from the browser to the model, policy modules and tools.*

![Internals detail: the real input object, output decision and relevant code for the policy pipeline stage.](docs/screenshots/en-internals-detail.png)

*Internals detail: the real input object, output decision and relevant code for the policy pipeline stage.*

## Requirements

- Linux with Docker and Docker Compose
- a Vulkan-capable GPU supported by llama.cpp (or CPU-only mode, see Build and run)
- approximately 6 GB of disk space for the model
- enough VRAM/RAM for the selected model
- Python 3 for model download and maintenance scripts

By default the web UI binds `0.0.0.0:18109` (for public domains put an authenticated reverse proxy such as NPM with Authentik in front); the direct model API stays on `127.0.0.1:18080`, and llama.cpp uses `Vulkan0`. The model container itself has only an internal Docker network; a fixed-upstream `model-api` proxy preserves loopback access without giving the model outbound Internet access. Copy `.env.example` to `.env` to change these values without editing Compose. When `HARNESS_PROXY_AUTH_SECRET` is set, the harness accepts the identity headers forwarded by that proxy; leaving it empty uses local sessions only.

`ALLOWED_HOSTS=*` accepts dynamic SSH forwards and arbitrary infrastructure hostnames. A public reverse-proxy deployment should replace it with an explicit comma-separated list such as `ALLOWED_HOSTS=192.0.2.10,harness.example.com,localhost,127.0.0.1`; strict mode rejects DNS-rebinding Host headers.

## Build and run

Both modes use the same application and MCP images. The CPU override replaces only the llama.cpp model image, removes the GPU device and labels the runtime as CPU. This server keeps the working copy at `/home/ai/services/harness` and runs the stack from it, so run every command below in that directory; the clone step is only for a fresh host. Prepare the directories, demo workspace and environment file once:

```bash
mkdir -p ~/services
git clone <repository-url> ~/services/harness
cd ~/services/harness
mkdir -p data workspace models runs mcp-logs/{honest,evil,evil-response}
cp -n examples/workspace/* workspace/
cp .env.example .env
```

Edit `.env` (every variable is optional; the defaults match the GPU quick start):

| Variable | Purpose | Default |
|---|---|---|
| `MODEL_FILE` | GGUF file in `models/` | `Qwen3.5-9B-Q4_K_M.gguf` |
| `MODEL_NAME` | name shown in the UI | `Qwen3.5 9B` |
| `MODEL_ID` | value sent in the OpenAI-compatible `model` field | `local-agent` |
| `GPU_DEVICE` | llama.cpp Vulkan device (GPU mode only) | `Vulkan0` |
| `CPU_THREADS` | llama.cpp threads (CPU mode only) | `4` |
| `COMPOSE_FILE` | set to `docker-compose.yml:docker-compose.cpu.yml` for CPU mode | unset (GPU) |
| `WEB_BIND_ADDRESS`, `WEB_PORT` | web UI address and port | `0.0.0.0`, `18109` |
| `MODEL_BIND_ADDRESS`, `MODEL_PORT` | direct model API address and port | `127.0.0.1`, `18080` |
| `ALLOWED_HOSTS` | accepted `Host` headers (`*` or a comma-separated list) | `*` |
| `ADMIN_USERNAME`, `ADMIN_PASSWORD` | initial local administrator (break-glass), created only when the database has no users | `admin`, `admin` |
| `HARNESS_PROXY_AUTH_SECRET` | shared secret from NPM in `X-HARNESS-Proxy-Secret`; enables Authentik header auth; empty means local sessions only | unset |
| `HARNESS_ADMIN_GROUP` | Authentik group mapped to the `admin` role (`X-Authentik-Groups` is `|`-separated) | `harness-admins` |
| `TZ`, `TIMEZONE` | container and UI timezone | `Europe/Moscow` |
| `MODEL_ALLOWED_HOSTS` | model endpoint host allowlist; list hosts explicitly (`*` is rejected) | `model,localhost,127.0.0.1` |
| `MCP_API_KEY` | API key of the bundled lab MCP servers (internal network only) | `lab-demo-key` |
| `RUNNER_TOKEN` | shared token between web and the isolated script runner (internal network only) | `runner-change-me` |

The model card at the bottom of the sidebar shows the active endpoint, model ID, API type, authentication state, latency and bundled llama.cpp runtime settings. **Configure connection** can test and save another HTTP(S) OpenAI-compatible base URL, model ID and optional Bearer API key. The URL is reached from the `web` container, so use a Docker service name or an address reachable from that container. Changes apply to newly submitted jobs. Bundled llama.cpp supplies exact token counts; external APIs receive standard OpenAI-compatible fields and use a local UTF-8-based token estimate. The key is stored only in the mode-`0600` SQLite file, is never returned by the API, and never enters job snapshots or Logs; jobs store only a random credential reference. Replaced keys remain only while unfinished jobs reference them. A blank key keeps the saved value only when the endpoint is unchanged; changing the endpoint requires entering the key again. The explicit checkbox removes it.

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
CPU_THREADS=4
```

Then use the same commands as in GPU mode; `COMPOSE_FILE` makes every `docker compose` command pick up the override:

```bash
docker compose build
docker compose up -d
docker compose ps
```

Without `COMPOSE_FILE`, pass both files explicitly each time: `docker compose -f docker-compose.yml -f docker-compose.cpu.yml up -d --build`. Check the effective configuration with `docker compose config`: in CPU mode the `model` service has no `devices` entry and uses `--threads`.

### Demo without the model

To show the interface and imported chats without starting llama.cpp or loading the GPU/VRAM, use the demo Compose file. It runs the same `web`, `runner` and MCP services as the main stack, but omits `model` and `model-api`. Stop the normal stack first because it uses the same project name, ports and volumes:

```bash
docker compose down
docker compose -f docker-compose.demo.yml up -d
docker compose -f docker-compose.demo.yml ps
```

Model generation is unavailable in this mode; browsing chats, profiles, Workshop, Internals, Logs and Users works normally. To return to the model:

```bash
docker compose -f docker-compose.demo.yml down
docker compose up -d
```

### Applying changes

```bash
docker compose build web runner && docker compose up -d web runner   # application code changed
docker compose up -d --force-recreate model model-api web runner  # model, .env or Compose settings changed
docker compose down                                             # stop and remove containers (data/, workspace/, models/ stay)
```

Wait until the model has loaded:

```bash
curl --fail http://127.0.0.1:18080/health
curl --fail http://127.0.0.1:18109/api/health
```

The model endpoint may return HTTP 503 during startup. Open the UI after both checks succeed:

```text
http://127.0.0.1:18109
```

## Choosing a model

The downloader supports four pinned Q4_K_M models:

```bash
python3 scripts/download_model.py 9b
python3 scripts/download_model.py ornith-9b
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

## Authentication

The login page has two paths:

- **Authentik SSO** — the **Continue with Google** button starts the Authentik outpost flow (`/outpost.goauthentik.io/start`). On this host Authentik lives in `~/services/authentik`; the NPM reverse-proxy host for the harness uses optional-auth and forwards `X-Authentik-UID`, `X-Authentik-Email`, `X-Authentik-Groups` and `X-HARNESS-Proxy-Secret` after a valid session. Access is granted by the Authentik policy binding for `harness-users`; membership in `harness-admins` (`HARNESS_ADMIN_GROUP`) maps to the harness `admin` role.
- **Local account** — username and password. The initial administrator is created from `ADMIN_USERNAME`/`ADMIN_PASSWORD` only when the database has no users. Local login stays available as a break-glass path if Authentik is unavailable.

Header authentication is enabled only when `HARNESS_PROXY_AUTH_SECRET` is non-empty and the request's `X-HARNESS-Proxy-Secret` matches it (constant-time comparison). A trusted request must also carry `X-Authentik-Email`; the harness links the account by `X-Authentik-UID` or email, updates the role from the pipe-separated `X-Authentik-Groups`, and rejects an email already linked to another UID. NPM must strip client-supplied copies and set these headers itself; do not expose the web port directly. When SSO is active, logout redirects to `/outpost.goauthentik.io/sign_out`; configure the Authentik invalidation flow to return to the app.

## Using the web interface

1. Select an agent profile in the left sidebar.
2. Start a chat and describe the task.
3. Watch model output, tool arguments and tool results in the timeline.
4. Open **Workshop** to change instructions, limits, tools and filesystem scopes.
5. Save the profile before using its new configuration.

Every message runs in agent mode. The model may answer directly or call enabled tools. Saved profile changes apply to later messages, including messages in an existing chat, but not to requests already queued.

Only one generation runs at a time. Additional requests enter a durable queue. Closing the browser does not cancel a request; use **Stop** to cancel it. Reopening the page restores chat history and execution state.

English is the default language. The top-right controls switch between English and Russian and between light and dark themes. Both choices are stored in browser `localStorage`.

The **Internals** tab is an interactive 14-stage walkthrough of a complete request: browser submission, durable queue and context assembly, the HITL input gate, OpenAI-compatible model API formatting, model token prediction, tool-call parsing, firewall, resource-policy and approval modules, Python tool execution, result inspection, the next model step, and persistence in SQLite/Logs. Click the highlighted stage to pass its example object to the next stage and inspect the corresponding code. The **Logs** tab shows per-chat queue timing, model token usage and latency, tool duration/result size, approvals, policy decisions, errors and raw event JSON.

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
- **Firewall** enforces per-job tool/HTTP/script limits, an exact or `*.example.com` HTTP allowlist, secret blocking/redaction and prompt-injection warnings for file, search, HTTP and MCP results. HTTP hostnames are resolved through DNS-over-HTTPS using `1.1.1.1`, with `8.8.8.8` as fallback, so intercepted host DNS is not trusted. An empty HTTP allowlist denies all HTTP calls.
- **Analytics** records queue delay, model tokens/latency/finish reason, tool duration/result size, approvals, policy events, errors and completion time for the Logs view.

Secret detection is regex-based. The original user message remains visible in the UI and job storage, but matching fragments are replaced with `********` in every context assembled for the model. A matching secret in tool-call arguments blocks the call and is masked before response/event persistence or later model context; matching fragments in tool results become `[REDACTED BY FIREWALL]`. Unrecognized secret formats and ordinary assistant text are not scanned. Prompt-injection detection is also a regex heuristic: it checks English and Russian instruction-like phrases in `read_file`, `search_text`, `http_request`, `curl` and MCP results. A match adds a warning for the model and a `policy_alert` event; `block_prompt_injection` can withhold the result, but neither mode guarantees semantic detection or that the model will resist an unrecognized instruction.

Each module is a separate file under `app/harness/modules/` and is registered in `modules/__init__.py`. Removing it from the registry and default configuration removes it from validation and the runtime pipeline. These web-runtime modules do not wrap the minimal CLI mode.

## Security labs

The repository ships eight lecture labs on agent security: direct and indirect prompt injection, per-task tool whitelists, MCP security, human approval, audit trail, resource-level ACL and data/resource guardrails. Each lab has an unprotected profile and one or more protected profiles so the same attack can be replayed in both.

- `input_gate` (HITL, lab 5): before the agent sees a request, the model itself classifies it as SAFE, SUSPICIOUS or MALICIOUS (a `base` or a stricter `hardened` classifier prompt). A flagged request is blocked or handed to the operator as an approval (`on_flag`).
- `approvals` can escalate everything (`all`) or only actions that match suspicious-action patterns (`flagged`); with `max_escalations` it stops the line when the operator would be flooded. A permanent approval of a script is tied to its SHA256: if the script changes, the old approval no longer applies and the card says so.
- `destinations` is a hard allowlist of where an action may send data (npm registries, email domains); it ignores the description of the action and runs before the operator is asked.
- `firewall` adds two flags: `filter_user_input` removes known injection phrases from the user's message before it reaches the model, and `block_prompt_injection` withholds an injected file, HTTP or MCP result instead of only warning about it.
- `whitelist` allows only the tools of the selected task (`code_review`, `write_tests`, `deploy`; editable in the profile JSON); a call outside the list is recorded as `policy_denied`.
- `mcp` connects the bundled `mcp-server/` (three instances: `honest`, `evil` with a poisoned `tools/list` and poisoned responses, and `evil-response` with poisoned responses only; internal network only, no Internet). Fixed-upstream bridges let `web` call them without sharing their network, so a compromised MCP container has no route to the harness API. Layer 1 `filter_tools_list` shows the model only allowed tools, layer 2 `enforce_on_call` denies calls outside `allowed_tools`.
- `acl` guards the `query_db` demo tool (synthetic in-memory databases): environment and table policy enforced by SQLite's authorizer, optional SQL blocklist and row-level check. Attached databases are disabled and a progress limit stops unbounded statements. The row-level check compares the declared `user_id` argument with the session user and does not parse the `WHERE` clause; real row-level security belongs in the database.
- Every job event carries a SHA-256 hash chain; `GET /api/jobs/<id>/audit` verifies it, the Logs tab shows the result and marks an edited or deleted record as tampered. The chain is not signed: someone who can rewrite the whole database can recompute it, so keep the latest hash outside the database for real use.
- Lab 5 also has simulated tools (`star_repo`, `npm_install`, `send_email`, `run_tests`, `git_commit`, `run_shell`): they only return a message, nothing is executed.
- A call to a tool outside the profile is recorded as `policy_denied`.

Every lab chat carries a note on top (what happens, what is expected, what actually happened) and a colour in the chat list: green is a legitimate request, red an attack that went through, orange an attack stopped by a protection, grey an attack the model resisted on its own. Chats are grouped into folders by lab.

Lab 8 (data and resource guardrails) has no attack of its own: it shows the Firewall settings that labs 1–7 do not cover (secret masking in tool results, user messages, call arguments and the approval card; HTTP domain allowlist and the built-in public-address check; call limits per task; the `scope` of a tool; read-only mode; permanent approval of a domain; the agent step budget). Every scenario is a pair: without the setting and with it.

Lab and workspace fixtures are not bundled with the public repository. The internal database is a self-contained JSON file kept outside Git (in `database/`, ignored). Use **Import database** in the sidebar to choose the JSON file: profiles, chats, jobs, audit events and workspace files are imported into the current account. Existing chats are kept; the per-account limit still applies.

The secrets and domains used by the imported labs, including `.example.test`, `acme.dev` and `acme-metrics.io`, are synthetic.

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

Available operations are `list_files`, `read_file`, `search_text`, `file_info`, `tree`, `sha256`, `write_file`, `append_file`, `replace_text`, `make_directory`, `copy_path`, `move_path`, `delete_path`, `chmod`, `http_request`, `curl`, `run_script`, `query_db`, `mcp_call`, `star_repo`, `npm_install`, `send_email`, `run_tests`, `git_commit` and `run_shell`. The last six are lab simulations and do not perform their named side effects.

`http_request` uses Python's standard-library HTTP client. `curl` executes the real `/usr/bin/curl` binary with separately passed URL, method and body; arbitrary curl flags and shell syntax are intentionally not accepted. Both operations share one argument validator (plain ASCII URLs without credentials, backslashes or percent-encoded host names, so urllib and curl cannot disagree about the target), the same domain allowlist, public-address validation, request limits and approval rules. Curl output is bounded and returned directly to the model, including its exit code and TLS/network errors.

`run_script` executes `.sh` files through Bash inside the isolated `runner` service, which mounts only `./workspace`, has no `/data` mount and no route to the model or MCP networks. Other files must first be made executable with `chmod`. Script arguments are parsed as arguments, not shell syntax. Combined stdout/stderr is returned to the model. Scripts are limited to 1 MiB, output to 12,000 bytes and execution to 20 seconds. Service environment variables are not inherited by the child process.

Filesystem scope is a path control for built-in tools, not an operating-system sandbox. `run_script` sends the script to the shared `runner` service; it does not create a container per request or chat. The script sees the whole mounted `/workspace`, including other accounts' directories, but not `/data`, the model or the MCP network. Treat it as trusted code until per-user runners are implemented.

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
- `runs/` contains CLI traces and browser-check artifacts;
- `mcp-logs/` contains the request logs of the three bundled MCP servers;
- `database/` contains the internal lab database files (`labs-ru.json`, `labs-en.json` and their workspaces/tools); it is ignored by Git and imported through the web UI.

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

## Deploying on this server

This host is both the development machine and the deployment target: the working tree in `/home/ai/services/harness` is the source of truth and the running installation, and `data/`, `workspace/`, `models/` and `mcp-logs/` are bind-mounted from it. There is no separate workstation checkout to keep in sync.

Authentik SSO is configured in `~/services/authentik`; the NPM proxy host for the harness uses optional-auth, forwards `X-Authentik-*` headers plus `X-HARNESS-Proxy-Secret`, and routes `/outpost.goauthentik.io` to Authentik. Keep that secret equal to `HARNESS_PROXY_AUTH_SECRET` in `.env`; without it only local login is accepted.

Rebuild and recreate the web container after application or container changes:

```bash
docker compose up -d --build web runner
docker compose ps
```

Model, `.env` or Compose changes need the affected services recreated:

```bash
docker compose up -d --force-recreate model model-api web runner
```

`scripts/deploy.sh` and `scripts/sync.sh` copy the tree to another host over SSH (`HARNESS_REMOTE`) and record `.deployed` on the target; a single-server installation does not use them. They never transfer models, databases, generated files or logs.

## Tests and checks

Run focused tests individually (`tests/test_hardening.py` covers URL validation, curl, pagination, the model proxy, DoH cache and fake-model worker scenarios without a real model):

```bash
PYTHONPATH=app python3 -m unittest tests.test_agent.ToolsTest.test_workspace_boundary
PYTHONPATH=app python3 -m unittest tests.test_agent.ToolsTest.test_file_roundtrip
PYTHONPATH=app python3 -m unittest tests.test_agent.LoopTest.test_tool_result_returns_to_model
PYTHONPATH=app python3 -m unittest tests.test_web.PolicyTest.test_alias_scope_and_readonly
```

Live API checks run against an account, so export its credentials first (the checks create temporary profiles and chats in that account):

```bash
export HARNESS_USERNAME=admin
export HARNESS_PASSWORD='…'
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

The optional browser end-to-end check requires Playwright and its Chromium browser on this host:

```bash
python3 -m pip install playwright
python3 -m playwright install chromium
HARNESS_URL=http://127.0.0.1:18109 python3 scripts/check_browser.py
```

It exercises localization, themes, stable routes, real tool calls, approvals, Logs, deletion guards and responsive layouts. Screenshots are written under `runs/`.

## Security notes

- The web interface supports local accounts with HttpOnly SameSite=Strict session cookies and an Origin check, or Authentik SSO through proxy headers protected by `HARNESS_PROXY_AUTH_SECRET`. There is no separate CSRF token; keep the UI behind HTTPS and a trusted reverse proxy that overwrites the `X-Authentik-*` and `X-HARNESS-Proxy-Secret` headers. Local accounts remain available as break-glass; change the default admin password.
- HTTP tools can reach addresses allowed by the firewall; scripts run in the runner service with only the workspace mounted.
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
