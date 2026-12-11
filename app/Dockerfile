FROM python:3.15.3-slim-trixie@sha256:3d798c82cc312c95993cb79b1b22b02c838fc5fa6f43beb5cffe75d067cadc4e AS base
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN python3 -m pip uninstall --yes pip

# curl is installed before the code is copied so that code changes do not re-run apt.
FROM base AS web
RUN apt-get update \
    && apt-get install --yes --no-install-recommends curl=8.14.1-2+deb13u7 libcurl4t64=8.14.1-2+deb13u7 \
    && rm -rf /var/lib/apt/lists/*
COPY harness/ ./harness/
RUN python3 -m compileall -q harness
USER 1000:1000
CMD ["python3", "-m", "harness.server"]

# The loopback model proxy needs no curl.
FROM base AS proxy
COPY harness/ ./harness/
RUN python3 -m compileall -q harness
USER 1000:1000
CMD ["python3", "-m", "harness.model_proxy"]

# Workspace scripts run here: no /data mount and no route to model or MCP networks.
FROM base AS runner
COPY harness/ ./harness/
RUN python3 -m compileall -q harness
USER 1000:1000
CMD ["python3", "-m", "harness.runner"]
