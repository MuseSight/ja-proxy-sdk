# Configure JA Proxy for Python Requests

An extraction URL asks the API for addresses. A proxy endpoint is the address your application connects to. Substituting one for the other can expose a key in an error message, so keep the full API URL out of your proxy settings.

## Choose the right endpoint

| Service | What goes in `JA_PROXY_ENDPOINT` | Example only |
| --- | --- | --- |
| Short-lived IPs | One address from the API response, not the full JSON or text response | `192.0.2.10:8080` |
| Tunnel | The host and port shown in the dashboard, without an extraction call | `proxy.example:8080` |

Neither example is a live endpoint. The SDK accepts HTTP proxy endpoints and does not request new addresses.

## Run a local check

Install the package in a fresh Python 3.10+ environment. In PowerShell, run:

```powershell
python -m pip install --upgrade ja-proxy-sdk
$env:JA_PROXY_ENDPOINT = 'proxy.example:8080'
ja-proxy-check
```

On macOS or Linux, use `export JA_PROXY_ENDPOINT='proxy.example:8080'` instead of the PowerShell assignment. With no credential variables set, the result is:

```text
OK: HTTP proxy format (no credentials). No network request made.
```

## Choose an authentication method

- **IP allowlist:** Register the public outbound IP of the machine running the application. For short-lived IPs, configure the allowlist before requesting an address. Leave both credential variables unset, not empty.
- **Username and password:** Store the service's `AuthKey` in `JA_PROXY_USERNAME` and the matching `AuthPwd` in `JA_PROXY_PASSWORD` through a secret manager. Do not use your website login, GitHub credentials, or PyPI token.

## Build the mapping

```python
from ja_proxy_sdk import ProxyConfig

config = ProxyConfig.from_env()
proxies = config.as_requests()
assert set(proxies) == {"http", "https"}
```

The two keys refer to destination schemes. Both use an HTTP proxy. Pass unencoded credentials so the SDK can encode special characters once. Never log the mapping. If you get `407` despite a successful check, see [proxy authentication troubleshooting](http-407.md).

[JA Proxy developer guide](https://www.ja.cn/doc/2788.html) · [Tunnel setup](https://www.ja.cn/doc/2803.html) · [Connection checks](https://www.ja.cn/doc/2789.html)
