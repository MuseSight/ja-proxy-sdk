"""JA Proxy configuration, diagnostics, and offline trial metrics. No network I/O."""
import argparse
import os
import re
import sys
from dataclasses import dataclass, field
from decimal import Decimal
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


@dataclass(frozen=True, slots=True)
class TrialSummary:
    """Aggregate results for a trial with at most one accepted result per task."""
    completion_rate: Decimal
    attempts_per_valid: Decimal | None
    cost_per_valid: Decimal | None


def summarize_trial(*, planned: int, attempts: int, valid: int,
                    cost: str | Decimal | int) -> TrialSummary:
    """Use counts from one trial window. Count retries, but deduplicate valid tasks.

    `cost` is the total in a single unit; use decimal text instead of a float.
    Completion is a fraction. Per-result metrics are undefined when valid is zero.
    """
    if any(type(n) is not int for n in (planned, attempts, valid)):
        raise ValueError('Task counts must be integers.')
    if planned <= 0 or attempts < 0 or not 0 <= valid <= min(planned, attempts):
        raise ValueError('Require planned > 0, attempts >= 0 and 0 <= valid <= min(planned, attempts).')
    if type(cost) is int:
        total = Decimal(cost)
    elif isinstance(cost, Decimal):
        total = cost
    elif isinstance(cost, str) and re.fullmatch(r'[0-9]+(?:[.][0-9]+)?', cost):
        total = Decimal(cost)
    else:
        raise ValueError('Use a non-negative decimal amount, such as 12.50, without a currency symbol.')
    if not total.is_finite() or total < 0:
        raise ValueError('Cost must be finite and non-negative.')
    return TrialSummary(
        completion_rate=Decimal(valid) / planned,
        attempts_per_valid=Decimal(attempts) / valid if valid else None,
        cost_per_valid=total / valid if valid else None,
    )


def trial_main(argv=None):
    parser = argparse.ArgumentParser(prog='ja-proxy-trial', description='Summarize one trial offline.')
    parser.add_argument('--planned', type=int, required=True, help='Number of distinct tasks planned')
    parser.add_argument('--attempts', type=int, required=True, help='All attempts, including retries')
    parser.add_argument('--valid', type=int, required=True, help='Distinct tasks with validated results')
    parser.add_argument('--cost', required=True, help='Total trial cost in a single currency, e.g. 12.50')
    args = parser.parse_args(argv)
    try:
        result = summarize_trial(**vars(args))
    except ValueError as exc:
        parser.error(str(exc))
    print(f'Completion: {result.completion_rate:.2%} ({args.valid}/{args.planned})')
    if result.cost_per_valid is None:
        print('Attempts per valid result: N/A')
        print('Cost per valid result: N/A (no valid results)')
    else:
        print(f'Attempts per valid result: {result.attempts_per_valid:.3f}')
        print(f'Cost per valid result: {result.cost_per_valid.normalize()}')
    return 0


@dataclass(frozen=True, slots=True)
class TimeWindow:
    """Local estimate, not a live availability check."""
    remaining_s: int
    margin_s: int

    @property
    def fits(self) -> bool:
        return self.margin_s > 0


def check_window(*, lifetime_s: int, elapsed_s: int, task_s: int, reserve_s: int = 0) -> TimeWindow:
    """Budget whole seconds from extraction; require a strictly positive margin."""
    if any(type(x) is not int for x in (lifetime_s, elapsed_s, task_s, reserve_s)):
        raise ValueError('Time inputs must be whole seconds.')
    if lifetime_s <= 0 or task_s <= 0 or elapsed_s < 0 or reserve_s < 0:
        raise ValueError('Lifetime and task duration must be positive; elapsed and reserve cannot be negative.')
    remaining = max(0, lifetime_s - elapsed_s)
    return TimeWindow(remaining, remaining - task_s - reserve_s)


def window_main(argv=None):
    parser = argparse.ArgumentParser(prog='ja-proxy-window', description='Budget a task before IP expiry, offline.')
    parser.add_argument('--lifetime-s', type=int, required=True, help='Lifetime in seconds from extraction')
    parser.add_argument('--elapsed-s', type=int, required=True, help='Seconds since extraction, including queue time')
    parser.add_argument('--task-s', type=int, required=True, help='Expected task duration in seconds')
    parser.add_argument('--reserve-s', type=int, default=0, help='Additional time to reserve in seconds')
    try:
        window = check_window(**vars(parser.parse_args(argv)))
    except ValueError as exc:
        parser.error(str(exc))
    print(f'Remaining: {window.remaining_s}s')
    print(f'Margin: {window.margin_s}s')
    print('Fits: yes' if window.fits else 'Fits: no')
    return 0 if window.fits else 1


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
