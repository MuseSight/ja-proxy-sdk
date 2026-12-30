# ja-proxy-sdk 0.2.0 · 极安代理

**离线查错，先分清该降频还是该查配额。** 极安代理的提取接口把这两类限制分成不同的错误码。现在只需输入公开的错误码，就能看到中文解释和下一步检查建议。无需配置极安账号，不发送请求，也不会消耗提取配额。

Offline lookup for 15 JA Proxy API error codes, plus local HTTP proxy configuration for Requests. Python 3.10+ · Standard library only.

## Install / 安装或升级

```bash
python -m pip install --upgrade ja-proxy-sdk==0.2.0
```

## New in 0.2.0 / 离线查询极安接口错误码

```bash
ja-proxy-error REQUEST_LIMIT_EXCEEDED
ja-proxy-error EXTRACT_LIMIT_EXCEEDED
```

`rate` 表示频率受限，先检查是否有任务集中调用；`quota` 表示数量受限，先核对对应额度。只传入错误码，不要粘贴完整响应、提取链接或密钥。

```python
from ja_proxy_sdk import explain_error

issue = explain_error("EXTRACT_LIMIT_EXCEEDED")
assert issue is not None and issue.category == "quota"
print(issue.advice)
assert explain_error("407") is None  # HTTP status, not a JA API code
```

`explain_error(code)` returns `ErrorAdvice(code, category, advice)` or `None`. Advice is in Chinese. The CLI returns `0` for a match or help, `1` for an unknown code, and `2` for incorrect argument count. Lookup is based on the [JA API error reference](https://www.ja.cn/doc/2776.html); it does not inspect your account or automatically retry requests.

## HTTP proxy settings / 本地配置

极安提供短效代理 API 提取和隧道直连两种接入方式。对于 HTTP 入口，拿到短效地址或隧道主机与端口后，都可以复用下面的配置。IP 白名单模式不填账密，账密模式同时传入两个凭据。SDK 不负责提取、授权或切换 IP。

```python
from ja_proxy_sdk import ProxyConfig

config = ProxyConfig("proxy.example:8080")
proxies = config.as_requests()
assert proxies["https"] == "http://proxy.example:8080"
```

`proxy.example` is a placeholder. Both destination schemes use an HTTP proxy. The example does not connect to any server.

## Configuration / 配置

`ProxyConfig.from_env()` reads the variables below. Run `ja-proxy-check` in the same environment to validate their format.

| Variable | Expected value |
| --- | --- |
| `JA_PROXY_ENDPOINT` | Required. DNS hostname or IPv4 address and port, e.g. `proxy.example:8080`. No scheme or path. |
| `JA_PROXY_USERNAME` | Optional. Proxy AuthKey. Printable ASCII; no colon. |
| `JA_PROXY_PASSWORD` | Optional. Proxy AuthPwd. Printable ASCII. |

Provide both credentials or omit both. Pass raw values; the SDK URL-encodes them. `ProxyConfig` raises `ValueError` for invalid input. `ja-proxy-check` exits with `0` for valid format and `1` for invalid configuration.

**安全提示：** 使用白名单时不要设置账密变量。`as_requests()` 的返回值可能包含完整凭据，请勿记录或分享。URL 编码不是加密。当前版本不支持 SOCKS、IPv6 或到代理入口的 TLS 连接。

[极安代理官网](https://www.ja.cn/) · [开发接入指南](https://www.ja.cn/doc/2788.html) · [Source code](https://github.com/MuseSight/ja-proxy-sdk)
