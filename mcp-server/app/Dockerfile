FROM python:3.15.2-slim-trixie@sha256:65a65fc7b30b06cb6df4930fd4650697cb23f4c2698ab81fc87e4b031bc36928 AS builder

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir --no-deps --require-hashes --target /packages -r requirements.txt

FROM python:3.15.2-slim-trixie@sha256:65a65fc7b30b06cb6df4930fd4650697cb23f4c2698ab81fc87e4b031bc36928

WORKDIR /app
RUN python3 -m pip uninstall --yes pip
COPY --from=builder /packages /usr/local/lib/python3.15/site-packages

COPY . .
RUN python -m compileall -q .
EXPOSE 8000
USER 1000:1000
CMD ["python", "server.py"]
