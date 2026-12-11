FROM python:3.15.3-slim-trixie@sha256:3d798c82cc312c95993cb79b1b22b02c838fc5fa6f43beb5cffe75d067cadc4e AS builder

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir --no-deps --require-hashes --target /packages -r requirements.txt

FROM python:3.15.3-slim-trixie@sha256:3d798c82cc312c95993cb79b1b22b02c838fc5fa6f43beb5cffe75d067cadc4e

WORKDIR /app
RUN python3 -m pip uninstall --yes pip
COPY --from=builder /packages /usr/local/lib/python3.15/site-packages

COPY . .
RUN python -m compileall -q .
EXPOSE 8000
USER 1000:1000
CMD ["python", "server.py"]
