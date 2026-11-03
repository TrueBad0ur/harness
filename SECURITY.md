# Security notes

Reviewed on 2026-11-03.

## Dependencies and images

- The application uses only the Python standard library. There is no `requirements.txt` and no third-party Python package. `pip` and its vendored libraries are removed from the runtime image.
- The web image is the official `python:3.15.2-slim-trixie`, pinned by digest.
- The model image is `ghcr.io/ggml-org/llama.cpp`, pinned by digest. At review time its digest matched the current `server-vulkan` image.
- The GGUF model is downloaded from a pinned revision and verified by SHA256.

## Verified boundaries

- Every variable SQL value is passed through SQLite `?` placeholders. There are no dynamic table names, column names or SQL fragments. `executescript` contains only the static schema and PRAGMA statements.
- A test with SQL metacharacters confirms that the payload is stored as data; `PRAGMA integrity_check` returns `ok`.
- Python is not subject to classic integer overflow. Memory, disk and time are bounded: 128 KB HTTP bodies, 12 KB prompts/files/tool outputs, 64 KiB events, 4,096-character URLs, 15-second HTTP requests, 20-second scripts, 16 queued requests, 200 chats, 32 profiles, 100 requests per chat and an approximately 512 MiB SQLite limit.
- The HTTP server is limited to 64 threads, 16 simultaneous SSE streams and a queue of 32. Client sockets have a 15-second timeout; an SSE connection lasts at most five minutes and is then reconnected by the browser.
- Containers use read-only root filesystems, no Linux capabilities, `no-new-privileges`, hardened `tmpfs` mounts and PID/RAM/CPU limits. The model is attached only to an internal Docker network; a fixed-upstream `model-api` proxy provides optional loopback access without mounting workspace or data. Persistent directories use only bind mounts from the project directory; there are no named volumes.
- Responses include CSP, iframe denial, MIME-sniffing protection, a referrer policy and a restrictive browser permissions policy. Mutating requests validate same-origin when an `Origin` header is present. `ALLOWED_HOSTS=*` is the dynamic-infrastructure default; explicit entries enable strict Host validation for reverse-proxy deployments.
- Web jobs have removable approval, firewall and analytics modules. By default, side-effecting tool calls require durable approval; permanent exact-action rules include full arguments and script hashes. HTTP requires an allowlisted domain and rejects every non-global address both at policy time and immediately before connecting. Operation counts are bounded; recognized secrets in user messages are masked only in model contexts while tool arguments/results are blocked or redacted; instruction-like file content is flagged before being returned to the model.

## Residual high risk

The application intentionally has no authentication. Anyone who can reach the configured web port can see shared chats and use enabled `run_script`, `http_request` and `curl` tools.

`scope` protects built-in harness file operations, but it is not a sandbox for executed code. There is no per-request or per-chat container: a script runs as a subprocess inside the web container and can access all of `/workspace`, `/data` and the container network. Its service environment is cleared, and approval shows content plus SHA256, but malicious approved code can still modify the SQLite database. Supporting untrusted scripts requires the planned isolated disposable runner without a `/data` mount.

The HTTP firewall can be disabled per profile. Secret and prompt-injection detection are heuristic regex filters, not data-loss-prevention or semantic security boundaries. The model container still runs as its image default user (`root`); switching it to a non-root UID requires portable mapping of the host Vulkan `video` and `render` group IDs.

Wildcard `ALLOWED_HOSTS` does not mitigate DNS rebinding. When the UI is reachable beyond an SSH tunnel or trusted private network, configure an explicit allowlist and authenticated reverse proxy.

Do not expose this UI to the Internet or an untrusted LAN; restrict it with a firewall, VPN, authenticated reverse proxy or equivalent access control. Supporting untrusted users would require native authentication in addition to the isolated runner.

The deployed Trixie web image and pinned llama.cpp image were scanned server-side with Trivy 0.76.1 on 2026-11-03. Both reported zero fixed HIGH/CRITICAL findings (`--ignore-unfixed`). Repeat the scan whenever either image is updated.
