# Security notes

Reviewed on 2026-11-13.

## Dependencies and images

- The harness application uses only the Python standard library; `pip` and its vendored libraries are removed from its runtime image. The separate lab container `mcp-server/` uses an exact, hash-locked FastAPI/Uvicorn dependency closure (GPLv3, own `LICENSE`) installed in a build stage; `pip` is removed from the runtime stage. It has no published port or Internet access, its calculator accepts only an arithmetic AST allowlist, and its `execute_command` tool is deliberately dangerous.
- The web image is the official `python:3.15.2-slim-trixie`, pinned by digest.
- The Vulkan model image is `ghcr.io/ggml-org/llama.cpp`, pinned at `sha256:4bce66a7831e1d396f49d433eb738b9ef1edc20002f5a0d5099b15282d01d13f`. The CPU override uses its separately pinned CPU image at `sha256:2103d1f4f2e2e223ad80587dcb39fc15a9f912f29ae1fa9fc1193fe8c1aea82f`.
- The GGUF model is downloaded from a pinned revision and verified by SHA256.

## Verified boundaries

- Every variable SQL value is passed through SQLite `?` placeholders. There are no dynamic table names or column names; query text is assembled only from constant strings (the paginated job query appends fixed `AND id<?` / `LIMIT ?` clauses, and batch loading uses `json_each(?)`). `executescript` contains only the static schema and PRAGMA statements.
- The intentionally model-controlled `query_db` lab runs only against a fresh in-memory demo database. SQLite authorizer callbacks enforce the profile table ACL on quoted and schema-qualified identifiers, attached databases are disabled, and a progress handler aborts unbounded statements. It cannot attach or read the harness state database.
- A test with SQL metacharacters confirms that the payload is stored as data; `PRAGMA integrity_check` returns `ok`.
- Python is not subject to classic integer overflow. Memory, disk and time are bounded: 128 KB HTTP bodies, 12 KB prompts/files/tool outputs, 64 KiB events, 4,096-character URLs, 15-second HTTP requests, 20-second scripts, 16 queued requests, 200 chats, 100 requests per chat and an approximately 512 MiB SQLite limit.
- The HTTP server is limited to 64 threads, 16 simultaneous SSE streams and a queue of 32. Client sockets have a 15-second timeout; an SSE connection lasts at most five minutes and is then reconnected by the browser.
- Containers use read-only root filesystems, no Linux capabilities, `no-new-privileges`, hardened `tmpfs` mounts and PID/RAM/CPU limits. The application and MCP containers run as UID 1000. The model is attached only to an internal Docker network; a fixed-upstream `model-api` proxy provides optional loopback access without mounting workspace or data. Persistent directories use only bind mounts from the project directory; there are no named volumes.
- The web service is not attached to the MCP containers' network. Three fixed-upstream bridges connect web to exactly one MCP server each; a compromised MCP lab container can reach a bridge only in the reverse direction and cannot use it to reach the harness API.
- `http_request` and `curl` share one argument validator: plain ASCII URLs only, no credentials, backslashes or percent-encoded host names, so urllib and curl cannot disagree about the target host. Both connect only to DoH-resolved globally routable addresses (`curl` through `--resolve`), without redirects.
- Responses include CSP, iframe denial, MIME-sniffing protection, a referrer policy and a restrictive browser permissions policy. Mutating requests validate same-origin when an `Origin` header is present. `ALLOWED_HOSTS=*` is the dynamic-infrastructure default; explicit entries enable strict Host validation for reverse-proxy deployments.
- Web jobs have removable approval, firewall and analytics modules. By default, side-effecting tool calls require durable approval; permanent exact-action rules include full arguments and script hashes. HTTP requires an allowlisted domain and rejects every non-global address immediately before connecting; DNS-over-HTTPS answers are cached for 10 seconds so that the check and the connection see the same result. Operation counts are bounded; recognized secrets in user messages are masked only in model contexts while tool arguments/results are blocked or redacted; instruction-like file content is flagged before being returned to the model.

## Residual high risk

The application intentionally has no authentication. Anyone who can reach the configured web port can see shared chats, use enabled `run_script`, `http_request` and `curl` tools, and change the shared model endpoint. Changing the endpoint redirects future prompts, system instructions and tool schemas to that server. Treat model connection settings as an administrative operation and do not expose the UI to untrusted users.

An optional model Bearer API key is stored as plaintext in the mode-`0600` SQLite database because the application has no separate encryption-key service. The API exposes only whether a key exists; plaintext credentials are not returned to the browser, copied into jobs, or written to events and Logs. A saved key is reused only while the endpoint is unchanged; changing the endpoint requires entering the key again, including when testing a connection. Jobs contain a random credential ID so queued work keeps the credential selected at submission time; replaced credentials are deleted after no unfinished job references them. Approved scripts still run in the web container with `/data` access and can read the database, so this storage protects against accidental UI/log disclosure, not malicious code execution.

`scope` protects built-in harness file operations, but it is not a sandbox for executed code. There is no per-request or per-chat container: a script runs as a subprocess inside the web container and can access all of `/workspace`, `/data` and the container network. Its service environment is cleared, and approval shows content plus SHA256, but malicious approved code can still modify the SQLite database. Supporting untrusted scripts requires the planned isolated disposable runner without a `/data` mount.

The HTTP firewall can be disabled per profile. Secret and prompt-injection detection are heuristic regex filters, not data-loss-prevention or semantic security boundaries. The model container still runs as its image default user (`root`); switching it to a non-root UID requires portable mapping of the host Vulkan `video` and `render` group IDs.

Wildcard `ALLOWED_HOSTS` does not mitigate DNS rebinding. When the UI is reachable beyond an SSH tunnel or trusted private network, configure an explicit allowlist and authenticated reverse proxy.

Do not expose this UI to the Internet or an untrusted LAN; restrict it with a firewall, VPN, authenticated reverse proxy or equivalent access control. Supporting untrusted users would require native authentication in addition to the isolated runner.

The previously deployed Trixie web image and Vulkan llama.cpp image were scanned server-side with Trivy 0.76.1 on 2026-11-03. Both reported zero fixed HIGH/CRITICAL findings (`--ignore-unfixed`). Without `--ignore-unfixed`, the web image listed 49 HIGH Debian package findings (util-linux, ncurses, sqlite3, systemd, perl-base, acl and two in the pinned curl), none with a released fix, plus no secrets and no misconfigurations. The model proxy is built from a separate `proxy` target without curl. The CPU image was not included in that scan. Both current llama.cpp digests postdate the scan, so this evidence is historical; repeat the scan for the selected image after every update. Unfixed findings need a new image digest as soon as Debian ships patches.
