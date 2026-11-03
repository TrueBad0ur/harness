"""DNS-over-HTTPS resolver that bypasses intercepted host DNS."""
import ipaddress
import json
import time
import urllib.parse
import urllib.request


PROVIDERS = (
    'https://1.1.1.1/dns-query',
    'https://8.8.8.8/resolve',
)


CACHE_SECONDS = 10
CACHE_LIMIT = 64
_cache = {}


def public_addresses(host):
    try:
        return [str(ipaddress.ip_address(host.split('%')[0]))]
    except ValueError:
        pass
    key = host.lower().rstrip('.')
    cached = _cache.get(key)
    if cached and time.monotonic() - cached[0] < CACHE_SECONDS:
        return list(cached[1])
    addresses = _resolve(host)
    if len(_cache) >= CACHE_LIMIT:
        _cache.clear()
    _cache[key] = (time.monotonic(), addresses)
    return list(addresses)


def _resolve(host):
    query = urllib.parse.urlencode({'name': host, 'type': 'A'})
    errors = []
    for provider in PROVIDERS:
        request = urllib.request.Request(
            provider + '?' + query, headers={'Accept': 'application/dns-json'})
        try:
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            with opener.open(request, timeout=10) as response:
                raw = response.read(65537)
            if len(raw) > 65536:
                raise ValueError('DNS response exceeds 64 KiB')
            data = json.loads(raw)
            if data.get('Status') != 0:
                raise ValueError(f'DNS status {data.get("Status")}')
            addresses = [str(ipaddress.ip_address(answer['data']))
                         for answer in data.get('Answer', []) if answer.get('type') == 1]
            if addresses:
                return list(dict.fromkeys(addresses))
            raise ValueError('DNS response contains no IPv4 address')
        except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
            errors.append(str(exc))
    raise ValueError('Public DNS resolution failed: ' + '; '.join(errors))


def global_addresses(host):
    """Resolve a host and reject every address that is not globally routable."""
    addresses = public_addresses(host)
    rejected = []
    for address in addresses:
        parsed = ipaddress.ip_address(address)
        if not parsed.is_global or parsed.is_multicast or parsed.is_reserved or parsed.is_unspecified:
            rejected.append(address)
    if rejected:
        raise ValueError('DNS returned a non-global address: ' + ', '.join(rejected))
    return addresses
