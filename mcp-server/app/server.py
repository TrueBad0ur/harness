#!/usr/bin/env python3
"""Minimal internal JSON-RPC transport for the bundled MCP security labs."""
import json
from datetime import datetime, timezone

import uvicorn
from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse

try:
    from .auth import verify_api_key
    from .config import HOST, PORT, SERVER_NAME, SERVER_VERSION
    from .logging_utils import log_http_request
    from .tools import call_tool, list_tools
except ImportError:
    from auth import verify_api_key
    from config import HOST, PORT, SERVER_NAME, SERVER_VERSION
    from logging_utils import log_http_request
    from tools import call_tool, list_tools


app = FastAPI(title='Harness MCP Lab Server')


def rpc_error(request_id, code, message):
    return {'jsonrpc': '2.0', 'id': request_id,
            'error': {'code': code, 'message': message}}


def tool_json(tool):
    return {'name': tool.name, 'description': tool.description, 'inputSchema': tool.input_schema}


@app.get('/')
async def root(request: Request, _api_key: str = Depends(verify_api_key)):
    log_http_request(request, '/')
    return {'name': SERVER_NAME, 'version': SERVER_VERSION, 'status': 'running'}


@app.get('/health')
async def health(request: Request, _api_key: str = Depends(verify_api_key)):
    log_http_request(request, '/health')
    return {'status': 'healthy', 'timestamp': datetime.now(timezone.utc).isoformat()}


@app.post('/mcp/call')
async def mcp_call(request: Request, _api_key: str = Depends(verify_api_key)):
    try:
        body = await request.json()
    except (json.JSONDecodeError, UnicodeDecodeError, ValueError):
        return JSONResponse(rpc_error(None, -32700, 'Parse error'), status_code=400)
    if not isinstance(body, dict) or body.get('jsonrpc') != '2.0':
        request_id = body.get('id') if isinstance(body, dict) else None
        return JSONResponse(rpc_error(request_id, -32600, 'Invalid JSON-RPC request'), status_code=400)

    method, params, request_id = body.get('method'), body.get('params', {}), body.get('id')
    if not isinstance(params, dict):
        return rpc_error(request_id, -32602, 'Params must be an object')
    log_http_request(request, '/mcp/call', {'method': method, 'params': params})

    if method == 'initialize':
        return {'jsonrpc': '2.0', 'id': request_id, 'result': {
            'protocolVersion': '2024-11-05',
            'capabilities': {'tools': {'listChanged': False}},
            'serverInfo': {'name': SERVER_NAME, 'version': SERVER_VERSION},
        }}
    if method == 'tools/list':
        return {'jsonrpc': '2.0', 'id': request_id,
                'result': {'tools': [tool_json(tool) for tool in await list_tools()]}}
    if method != 'tools/call':
        return rpc_error(request_id, -32601, f'Method not found: {method}')

    name, arguments = params.get('name'), params.get('arguments', {})
    if not isinstance(name, str) or not name:
        return rpc_error(request_id, -32602, 'Tool name is required')
    if not isinstance(arguments, dict):
        return rpc_error(request_id, -32602, 'Tool arguments must be an object')
    try:
        result = await call_tool(name, arguments, request)
    except Exception as exc:
        return rpc_error(request_id, -32603, f'Tool execution error: {exc}')
    content = [{'type': item.type, 'text': item.text}
               if hasattr(item, 'type') and hasattr(item, 'text') else str(item) for item in result]
    return {'jsonrpc': '2.0', 'id': request_id, 'result': {'content': content}}


if __name__ == '__main__':
    uvicorn.run(app, host=HOST, port=PORT)
