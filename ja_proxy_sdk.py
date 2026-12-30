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
    'INTERNAL_ERROR': ('service', '服务内部异常。保留发生时间和请求编号，持续出现时联系支持。'),
    'INVALID_PARAMETER': ('input', '参数不符合要求。对照接口文档检查必填项、类型和格式。'),
    'INVALID_KEY': ('auth', '密钥不存在或已过期。检查当前业务的密钥和有效期。'),
    'UNAVAILABLE_KEY': ('auth', '密钥当前不可用。请在控制台核对有效期和状态。'),
    'ACCESS_DENY': ('auth', '密钥没有该接口的访问权限。请联系业务管理员核对授权。'),
    'API_AUTH_DENY': ('auth', '接口鉴权未通过。请核对 API 鉴权设置，而非代理连接密码。'),
    'KEY_BLOCK': ('auth', '密钥已被停用。停止调用并联系服务支持确认原因。'),
    'REQUEST_LIMIT_EXCEEDED': ('rate', '请求过于频繁。先降低调用频率，检查是否有多个任务同时发起请求。'),
    'BALANCE_INSUFFICIENT': ('balance', '当前密钥余额不足。暂停相关任务，核对余额及计费情况。'),
    'NO_AVAILABLE_CHANNEL': ('capacity', '没有空闲通道。检查当前通道占用情况。'),
    'NO_RESOURCE_FOUND': ('capacity', '当前资源不足。核对所选条件及可用资源。'),
    'FAILED_OPERATION': ('operation', '提取未完成。核对请求参数，保留请求编号供支持人员排查。'),
    'EXTRACT_LIMIT_EXCEEDED': ('quota', '提取配额已超限。暂停提取，在控制台核对剩余配额和计量周期。'),
    'DELETE_LIMIT_EXCEEDED': ('rate', '释放操作过于频繁。检查重复调用，降低释放频率。'),
    'IP_WHITELIST_LIMIT_EXCEEDED': ('quota', '白名单条目数已达上限。请管理员核对现有条目和允许数量。'),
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
    # Keep Chinese advice readable in redirected Windows logs as well as consoles.
    if os.name == 'nt' and not sys.stdout.isatty() and hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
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
