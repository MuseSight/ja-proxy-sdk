"""Local validation and formatting of JA Proxy HTTP endpoints. No network I/O."""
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
