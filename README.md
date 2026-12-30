# JA Proxy SDK for Python

Check HTTP proxy settings before deploying a Python job, or look up a JA Proxy API error without sending your logs anywhere. This package runs locally, requires Python 3.10 or later, and has no runtime dependencies.

## Start with the problem you have

| Question | Where to start |
| --- | --- |
| Do I need to manage a pool of addresses? | [Three advantages of JA Proxy: tunnels, authentication, and error codes](https://musesight.github.io/technical-tutorials/ja-proxy-integration-benefits.html) |
| Which address and credentials belong in my application? | [Configuration guide](docs/setup.md) |
| Why did a deployment start returning HTTP 407? | [Troubleshooting proxy authentication](docs/http-407.md) |
| Am I sending requests too quickly or running out of quota? | [Offline error lookup example](examples/check_errors.py) |

## Try it without an account

```bash
python -m pip install --upgrade ja-proxy-sdk
ja-proxy-error REQUEST_LIMIT_EXCEEDED
ja-proxy-error EXTRACT_LIMIT_EXCEEDED
```

The first command reports a request rate limit. The second points to an extraction quota. The lookup covers 15 [JA Proxy API codes](https://www.ja.cn/doc/2776.html) and does not contact your account. Pass a code only, not an API URL or a log file.

## Use one configuration interface for two connection options

JA Proxy offers short-lived IPs for jobs that assign individual addresses and a tunnel endpoint for jobs that leave outbound IP changes to the service. Once you have an HTTP endpoint, the same Python interface works for either option:

```python
from ja_proxy_sdk import ProxyConfig

config = ProxyConfig("proxy.example:8080")
proxies = config.as_requests()
assert proxies["https"] == "http://proxy.example:8080"
```

The example uses a placeholder host and makes no network request. For deployment, load the settings with `ProxyConfig.from_env()`. Do not log the resulting dictionary: it may contain credentials. The SDK does not fetch IP addresses, change your allowlist, or test live connectivity.

## Run the examples and tests from source

```bash
python -m pip install .
python examples/check_config.py
python examples/check_errors.py
python -m unittest discover -s tests -v
```

When reporting a problem, include the SDK version and a redacted error code. Omit credentials, request headers, and full URLs.

[JA Proxy](https://www.ja.cn/) · [PyPI](https://pypi.org/project/ja-proxy-sdk/) · [API and CLI reference](README_PYPI.md) · [Release notes](https://github.com/MuseSight/ja-proxy-sdk/releases)
