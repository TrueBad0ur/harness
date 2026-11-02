# Security notes

Reviewed on 2026-11-02.

## Dependencies and images

- The application uses only the Python standard library. There is no `requirements.txt` and no third-party Python package. `pip` and its vendored libraries are removed from the runtime image.
- The web image is the official `python:3.15.2-slim-bookworm`, pinned by digest.
- The model image is `ghcr.io/ggml-org/llama.cpp`, pinned by digest. At review time the digest matched the current `server-vulkan` image (build 12033). GitHub release b12034 had already been published, but its Vulkan image was not yet available in the registry.
- The GGUF model is downloaded from a pinned revision and verified by SHA256.

## Verified boundaries

- Every variable SQL value is passed through SQLite `?` placeholders. There are no dynamic table names, column names or SQL fragments. `executescript` contains only the static schema and PRAGMA statements.
- A test with SQL metacharacters confirms that the payload is stored as data; `PRAGMA integrity_check` returns `ok`.
- Python is not subject to classic integer overflow. Memory, disk and time are bounded: 128 KB HTTP bodies, 12 KB prompts/files/tool outputs, 64 KiB events, 4,096-character URLs, 15-second HTTP requests, 20-second scripts, 16 queued requests, 200 chats, 32 profiles, 100 requests per chat and an approximately 512 MiB SQLite limit.
- The HTTP server is limited to 64 threads and a queue of 32. An SSE connection lasts at most five minutes and is then reconnected by the browser.
- Containers use read-only root filesystems, no Linux capabilities, `no-new-privileges` and PID/RAM/CPU limits. Persistent directories use only bind mounts from the project directory; there are no named volumes.
- Responses include CSP, iframe denial, MIME-sniffing protection, a referrer policy and a restrictive browser permissions policy. Mutating API requests validate same-origin when an `Origin` header is present.
- Web jobs have removable approval, firewall and analytics modules. By default, side-effecting tool calls require a durable one-time approval; HTTP requires an allowlisted domain and rejects private/special-use addresses resolved through DNS-over-HTTPS at `1.1.1.1` or fallback `8.8.8.8`; operation counts are bounded; likely secrets are blocked/redacted; and instruction-like file content is flagged before being returned to the model.

## Residual high risk

The application intentionally has no authentication. Anyone who can reach the configured web port can see shared chats and use enabled `run_script` and `http_request` tools.

`scope` protects built-in harness file operations, but it is not a sandbox for executed code. A script runs inside the web container and can access all of `/workspace`, `/data` and the container network. The HTTP firewall reduces SSRF risk but can be disabled per profile and DNS resolution still has a time-of-check/time-of-use boundary. Do not expose this UI to the Internet or an untrusted LAN; restrict it with a firewall or VPN. Supporting untrusted users would require authentication and a separate isolated runner, which the current architecture does not provide.

Images were scanned with an up-to-date Trivy database for HIGH and CRITICAL findings. The initial web scan found five HIGH findings in unused `pip` vendored libraries. After removing `pip`, the repeated scan reported zero HIGH/CRITICAL findings. The pinned llama.cpp image also reported zero HIGH/CRITICAL findings. Repeat the scan whenever either image is updated.
