# JA Proxy SDK for Python

## Short-Lived IPs: Will the Next Task Finish Before Expiry?

A five-minute proxy IP can have only 80 seconds left when a worker starts. If the job needs 55 seconds and you reserve 30 more for variability, the address is still within its nominal lifetime but the job is five seconds short of its budget.

**New in 0.4.0:** `check_window()` and `ja-proxy-window` estimate the time left after queueing. They work offline, require no account, and never fetch or change an IP. Python 3.10+; no runtime dependencies.

### Measure from extraction, not from the first request

The [JA Proxy short-lived IP guide](https://www.ja.cn/doc/2784.html) lists five standard lifetimes: 1, 3, 5, 10, and 15 minutes. The clock starts at extraction. Include any time spent waiting for the worker to start. Use the actual expiry supplied by your service when available. This estimate is not a guarantee of connectivity and does not model a tunnel endpoint.

```bash
python -m pip install --upgrade ja-proxy-sdk
ja-proxy-window --lifetime-s 300 --elapsed-s 220 --task-s 55 --reserve-s 30
```

```text
Remaining: 80s
Margin: -5s
Fits: no
```

The command intentionally returns status `1` here. With 20 seconds elapsed instead, the same job has a positive margin of 195 seconds. Try both values before deciding whether you need a longer lifetime or simply a shorter wait in the queue.

```python
from ja_proxy_sdk import check_window

late = check_window(lifetime_s=300, elapsed_s=220, task_s=55, reserve_s=30)
early = check_window(lifetime_s=300, elapsed_s=20, task_s=55, reserve_s=30)
assert (late.remaining_s, late.margin_s, late.fits) == (80, -5, False)
assert early.margin_s == 195 and early.fits
```

Use integer seconds. Lifetime and task duration must be positive. Elapsed time and the optional reserve must be nonnegative. Remaining time is floored at zero. Subtract the task duration and reserve from that remainder to get the margin. A zero margin is treated as too close to expiry. CLI exit codes: `0` for a positive margin, `1` for no margin, `2` for invalid input. The Python function raises `ValueError` for invalid arguments.

All timings here are illustrative, not service benchmarks.

## Short-Lived IPs vs. Tunnels: Compare Cost per Valid Result

Trial A costs 8.00. Trial B costs 8.55. Which one is cheaper? If A delivers 80 usable results and B delivers 95, **B costs less per valid result: 0.09 instead of 0.10**. Counting only the invoice, or counting every HTTP 200 as a success, can lead to the wrong decision.

**Trial cost comparison:** `ja-proxy-trial` and `summarize_trial()` calculate completion, attempts per valid result, and cost per valid result from four aggregate values. No account, request logs, proxy URLs, or network access are needed. The SDK requires Python 3.10+ and has no third-party runtime dependencies.

## Run the example

```bash
python -m pip install --upgrade ja-proxy-sdk
ja-proxy-trial --planned 100 --attempts 120 --valid 80 --cost 8.00
ja-proxy-trial --planned 100 --attempts 105 --valid 95 --cost 8.55
```

| Illustrative trial | Total cost | Completion | Attempts per valid result | Cost per valid result |
| --- | ---: | ---: | ---: | ---: |
| A | 8.00 | 80% | 1.500 | 0.10 |
| B | 8.55 | 95% | 1.105 | 0.09 |

These numbers are fictional. They are neither JA Proxy prices nor a benchmark of either service. The calculator does not predict which option will win.

## Compare two JA Proxy setups fairly

The [JA Proxy short-lived IP guide](https://www.ja.cn/doc/2780.html) describes requesting addresses before use. A [JA Proxy tunnel](https://www.ja.cn/doc/2803.html) instead provides an entry point managed by the service. The former lets a team assign individual addresses; the latter can remove the need to maintain an address pool. To compare them, use the same authorized workload, time window, validation rules, and cost basis.

1. **Planned:** Count distinct tasks in the trial, including work that never completed. Each task can contribute at most one accepted result.
2. **Attempts:** Count each task attempt, including failures and retries. Do not mix address extraction calls into one trial's attempt count but not the other's.
3. **Valid:** Count a task once after its output passes your own checks. An empty page, stale record, or duplicate should not inflate this figure. The SDK does not inspect or deduplicate your records.
4. **Cost:** Allocate the full cost of that window in the same currency for both trials. If you include engineering time, apply the same rule to both. Do not compare a full monthly plan against a single hour of usage.

## Python API

```python
from decimal import Decimal
from ja_proxy_sdk import summarize_trial

trial = summarize_trial(planned=100, attempts=105, valid=95, cost="8.55")
assert trial.completion_rate == Decimal("0.95")
assert trial.cost_per_valid == Decimal("0.09")
```

`completion_rate` is `valid / planned`. `attempts_per_valid` and `cost_per_valid` divide attempts and cost by `valid`. Zero valid results produce `None` for both ratios (`N/A` in the CLI), not a misleading zero cost. Use decimal text, a `Decimal`, or an integer for cost. Invalid counts or amounts raise `ValueError`; the CLI exits with status 2.

A low unit cost is useful only if completion meets your requirements. Track latency and regional coverage separately. [Download the example](https://github.com/MuseSight/ja-proxy-sdk/blob/v0.3.0/examples/compare_trials.py).

## Distinguish a rate limit from an exhausted quota

```bash
ja-proxy-error REQUEST_LIMIT_EXCEEDED
ja-proxy-error EXTRACT_LIMIT_EXCEEDED
```

`[rate]` means you should check how often jobs call the API. `[quota]` means you should check the remaining allowance for the operation. The command explains a public code without reading your credentials or consuming extraction quota. It does not query live usage.

```python
from ja_proxy_sdk import explain_error

issue = explain_error("EXTRACT_LIMIT_EXCEEDED")
assert issue is not None and issue.category == "quota"
print(issue.advice)
assert explain_error("407") is None  # HTTP status, not a JA API code
```

`explain_error(code)` returns `ErrorAdvice(code, category, advice)` or `None`. The `ja-proxy-error` command exits with `0` for a match or help, `1` for an unknown code, and `2` for an incorrect argument count. Pass only the code, never a raw response or a secret.

## Build a Requests proxy mapping

For a short-lived IP, supply one address returned by the extraction API. For a tunnel, use the host and port shown in the JA Proxy dashboard. Both options use the same local interface.

```python
from ja_proxy_sdk import ProxyConfig

config = ProxyConfig("proxy.example:8080")
proxies = config.as_requests()
assert proxies["https"] == "http://proxy.example:8080"
```

`proxy.example` is a placeholder. Both destination schemes use an HTTP proxy. The example does not connect to a server.

## Validate a deployment

`ProxyConfig.from_env()` reads these variables. Run `ja-proxy-check` in the same environment to check their format.

| Variable | Expected value |
| --- | --- |
| `JA_PROXY_ENDPOINT` | Required. DNS hostname or IPv4 address and port, such as `proxy.example:8080`. No scheme or path. |
| `JA_PROXY_USERNAME` | Proxy AuthKey. Printable ASCII, without a colon. |
| `JA_PROXY_PASSWORD` | Proxy AuthPwd. Printable ASCII. |

Set both credential variables or omit both for IP allowlisting. Pass raw values. `ProxyConfig` raises `ValueError` for invalid input. `ja-proxy-check` exits with `0` for valid syntax and `1` for invalid settings. A successful check does not prove that the proxy will accept a connection.

**Security:** The mapping may contain credentials. Never log it. URL encoding is not encryption. This version does not support SOCKS, IPv6, or TLS to the proxy itself.

[Source and examples](https://github.com/MuseSight/ja-proxy-sdk) · [JA Proxy](https://www.ja.cn/) · [API error reference](https://www.ja.cn/doc/2776.html) · [Report an issue](https://github.com/MuseSight/ja-proxy-sdk/issues)
