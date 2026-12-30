"""Run locally after installing the package. No credentials or network needed."""
from ja_proxy_sdk import ProxyConfig

config = ProxyConfig("proxy.example:8080")
proxies = config.as_requests()
assert proxies == {"http": "http://proxy.example:8080", "https": "http://proxy.example:8080"}
print("OK: local format only")
