"""JA Proxy configuration and offline API error lookup. No network I/O."""
import os
import re
import sys
from dataclasses import dataclass, field
from ipaddress import IPv4Address
from urllib.parse import quote


@dataclass(frozen=True, slots=True)
class ProxyConfig:
    endpoint: str = field(repr=False)
    username: str | None = field(default=None, repr=False)
    password: str | None = field(default=None, repr=False)

    def __post_init__(self):
        if not isinstance(self.endpoint, str):
            raise ValueError('Expected a host:port endpoint.')
        host, _, port = self.endpoint.rpartition(':')
        if not host or len(host) > 253 or any(
            not re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?', label)
            for label in host.split('.')
        ):
            raise ValueError('JA_PROXY_ENDPOINT: use host:port, not an API URL or credentials.')
        if re.fullmatch(r'[0-9.]+', host):
            try:
                IPv4Address(host)
            except ValueError:
                raise ValueError('JA_PROXY_ENDPOINT: invalid IPv4 address.') from None
        if not re.fullmatch(r'[1-9][0-9]{0,4}', port) or int(port) > 65535:
            raise ValueError('JA_PROXY_ENDPOINT: port must be 1-65535 without leading zeros.')
        if self.username is None and self.password is None:
            return
        if any(not isinstance(s, str) or not s.strip() or not s.isascii() or not s.isprintable()
               for s in (self.username, self.password)):
            raise ValueError('Set both JA_PROXY_USERNAME and JA_PROXY_PASSWORD to printable ASCII or omit both.')
        if ':' in self.username:
            raise ValueError('JA_PROXY_USERNAME cannot contain a colon.')

    @classmethod
    def from_env(cls):
        return cls(os.getenv('JA_PROXY_ENDPOINT', ''), os.getenv('JA_PROXY_USERNAME'),
                   os.getenv('JA_PROXY_PASSWORD'))

    def as_requests(self) -> dict[str, str]:
        """Return a secret-bearing mapping. Never log the result."""
        auth = ''
        if self.username is not None:
            auth = f"{quote(self.username, safe='')}:{quote(self.password, safe='')}@"
        proxy = f'http://{auth}{self.endpoint}'
        return {'http': proxy, 'https': proxy}


@dataclass(frozen=True, slots=True)
class ErrorAdvice:
    """Public error identifier, category and a local troubleshooting suggestion."""
    code: str
    category: str
    advice: str


# Public codes: https://www.ja.cn/doc/2776.html . Advice is local, not a server response.
_ADVICE = {
    'INTERNAL_ERROR': ('service',
        'The service reported an internal error. Keep the timestamp and request ID for support.'),
    'INVALID_PARAMETER': ('input',
        'Check required parameters, value types, and formatting against the API reference.'),
    'INVALID_KEY': ('auth',
        'The key is missing or expired. Check the selected service and key expiration date.'),
    'UNAVAILABLE_KEY': ('auth',
        'The key is unavailable. Check its status and expiration date in the dashboard.'),
    'ACCESS_DENY': ('auth',
        'This key lacks permission for the endpoint. Ask your administrator to review access.'),
    'API_AUTH_DENY': ('auth',
        'API authorization failed. Check the API settings rather than the proxy password.'),
    'KEY_BLOCK': ('auth',
        'The key is blocked. Stop requests and contact support.'),
    'REQUEST_LIMIT_EXCEEDED': ('rate',
        'Request rate exceeded. Reduce the call rate and check for overlapping jobs.'),
    'BALANCE_INSUFFICIENT': ('balance',
        'The key has insufficient balance. Pause the job and review usage and billing.'),
    'NO_AVAILABLE_CHANNEL': ('capacity',
        'No channel is free. Check how many channels are in use.'),
    'NO_RESOURCE_FOUND': ('capacity',
        'Not enough resources are available. Review your selection criteria and availability.'),
    'FAILED_OPERATION': ('operation',
        'Extraction failed. Review the parameters and retain the request ID for support.'),
    'EXTRACT_LIMIT_EXCEEDED': ('quota',
        'Extraction quota exceeded. Pause extraction and check the remaining allowance and accounting period.'),
    'DELETE_LIMIT_EXCEEDED': ('rate',
        'Release rate exceeded. Check for duplicate release calls and reduce their frequency.'),
    'IP_WHITELIST_LIMIT_EXCEEDED': ('quota',
        'The IP allowlist is full. Ask the administrator to review the entries and limit.'),
}


def explain_error(code: str) -> ErrorAdvice | None:
    """Look up a JA API error code, not a raw response or HTTP status."""
    if not isinstance(code, str) or not code.isascii():
        return None
    key = code.strip().upper()
    entry = _ADVICE.get(key)
    return ErrorAdvice(key, *entry) if entry else None


def error_main(argv=None):
    """Accept one public code only. Never echo unrecognized input."""
    args = sys.argv[1:] if argv is None else argv
    usage = 'Usage: ja-proxy-error CODE   (example: ja-proxy-error REQUEST_LIMIT_EXCEEDED)'
    if len(args) != 1:
        print(usage, file=sys.stderr)
        return 2
    if args[0] in ('--help', '-h'):
        print(usage)
        return 0
    item = explain_error(args[0])
    if item is None:
        print('Unknown JA API error code. See https://www.ja.cn/doc/2776.html', file=sys.stderr)
        return 1
    print(f'{item.code} [{item.category}] {item.advice}')
    return 0


def main():
    try:
        config = ProxyConfig.from_env()
    except ValueError as exc:
        print(f'Invalid configuration: {exc}', file=sys.stderr)
        return 1
    mode = 'credentials' if config.username else 'no credentials'
    print(f'OK: HTTP proxy format ({mode}). No network request made.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
