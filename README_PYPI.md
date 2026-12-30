# ja-proxy-sdk 0.1.0 · 极安代理

Validate a single HTTP proxy endpoint offline and build a `proxies` mapping for Python Requests. Python 3.10+ · Standard library only · No network requests.

这是一个本地配置工具。首版支持检查主机、端口和可选的账密字段，并将它们转换为 Requests 可用的字典。它不调用提取接口，也不检测代理在线状态。

## Install from PyPI / 发布后安装

```bash
python -m pip install ja-proxy-sdk==0.1.0
```

## Example / 最小示例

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

Provide both credentials or omit both. Pass raw values; the SDK URL-encodes them. `ProxyConfig` raises `ValueError` for invalid input. The CLI exits with `0` for valid format and `1` for invalid configuration.

**安全提示：** 使用白名单时不要设置账密变量。`as_requests()` 的返回值可能包含完整凭据，请勿记录或分享。URL 编码不是加密。当前版本不支持 SOCKS、IPv6 或到代理入口的 TLS 连接。

[极安代理官网](https://www.ja.cn/) · [开发接入指南](https://www.ja.cn/doc/2788.html) · [Source code](https://github.com/MuseSight/ja-proxy-sdk)
