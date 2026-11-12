"""Validation and discovery for a trusted OpenAI-compatible model endpoint."""
import json
import time
import urllib.error
import urllib.request
from urllib.parse import urlsplit


def validate_connection(value):
    if not isinstance(value, dict) or set(value) != {'name', 'endpoint', 'model'}:
        raise ValueError('Model connection requires name, endpoint and model')
    result = {}
    for key, maximum in [('name', 80), ('endpoint', 2048), ('model', 200)]:
        text = value.get(key)
        if not isinstance(text, str) or not 1 <= len(text.strip()) <= maximum:
            raise ValueError(f'Model {key} must contain 1–{maximum} characters')
        result[key] = text.strip()
    endpoint = result['endpoint'].rstrip('/')
    try:
        parsed = urlsplit(endpoint)
        _ = parsed.port
    except ValueError as exc:
        raise ValueError('Model endpoint is not a valid URL') from exc
    if (parsed.scheme not in {'http', 'https'} or not parsed.hostname or parsed.username or parsed.password
            or parsed.query or parsed.fragment or any(ord(char) < 33 or ord(char) > 126 for char in endpoint)):
        raise ValueError('Model endpoint must be a plain HTTP(S) URL without credentials, query or fragment')
    if parsed.path.rstrip('/').endswith('/chat/completions'):
        raise ValueError('Use the API base URL, for example http://host:8080/v1')
    result['endpoint'] = endpoint
    return result


def inspect_connection(connection, api_key=None, timeout=3):
    """Return bounded model discovery data; connection errors are data, not exceptions."""
    started = time.monotonic()
    try:
        headers = {'Accept': 'application/json'}
        if api_key:
            headers['Authorization'] = 'Bearer ' + api_key
        request = urllib.request.Request(connection['endpoint'] + '/models', headers=headers)
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read(65537)
        if len(raw) > 65536:
            raise ValueError('Model list exceeds 64 KiB')
        payload = json.loads(raw)
        entries = payload.get('data', []) if isinstance(payload, dict) else []
        models = [item.get('id') for item in entries if isinstance(item, dict) and isinstance(item.get('id'), str)]
        selected = next((item for item in entries if item.get('id') == connection['model']), None)
        details = {}
        if selected:
            for key in ['owned_by', 'created']:
                if key in selected and isinstance(selected[key], (str, int, float)):
                    details[key] = selected[key]
            meta = selected.get('meta')
            if isinstance(meta, dict):
                for key in ['n_ctx_train', 'n_params', 'size', 'n_embd', 'vocab_type']:
                    if key in meta and isinstance(meta[key], (str, int, float)):
                        details[key] = meta[key]
        if connection['model'] not in models:
            return dict(ready=False, latency_ms=round((time.monotonic() - started) * 1000),
                        available_models=models[:100], details=details,
                        error='Configured model ID is not present in /v1/models')
        return dict(ready=True, latency_ms=round((time.monotonic() - started) * 1000),
                    available_models=models[:100], details=details, error='')
    except (OSError, ValueError, json.JSONDecodeError, urllib.error.HTTPError) as exc:
        return dict(ready=False, latency_ms=round((time.monotonic() - started) * 1000),
                    available_models=[], details={}, error=str(exc)[:500])
