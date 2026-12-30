# JA Proxy SDK for Python

Look up 15 JA Proxy API errors offline and validate HTTP proxy settings for Python Requests. The package uses the Python standard library, makes no network requests, and requires Python 3.10 or later.

**Version 0.2.1** provides English diagnostic messages. Error identifiers, categories, function signatures, and command exit codes are unchanged. If your application branches on an error, use `code` or `category` rather than the human-readable message.

## Install or upgrade

```bash
python -m pip install --upgrade ja-proxy-sdk
```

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
