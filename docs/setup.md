# Python 接入极安代理：先分清提取链接和代理地址

如果你复制了一长串带 `?` 和参数的链接，却不知道该把它填进 Python 的哪个位置，先看它的用途。**提取链接用来获取地址，代理地址才是程序连接的入口。** 把前者直接填进代理配置，不仅会出错，还可能让链接里的密钥出现在错误日志中。

这份教程用虚构地址 `proxy.example:8080` 演示。全程只检查本地配置，不需要把真实账号或密码写进代码。

[极安代理官网](https://www.ja.cn/) · [开发者使用指南](https://www.ja.cn/doc/2788.html)

## 先根据产品确认入口

| 你在控制台看到的内容 | `JA_PROXY_ENDPOINT` 应该填什么 | 常见误区 |
| --- | --- | --- |
| 国内短效代理的提取链接 | 从有效的提取结果中取**一条** `IP:端口`，例如 `192.0.2.10:8080` | 不要把整个 API 链接、JSON 或多行 TXT 填进来。 |
| 国内隧道代理的连接地址 | 控制台显示的隧道主机和端口，例如 `proxy.example:8080` | 无需先调用短效提取接口。不要把密钥放进地址栏。 |

上面是文档用的示例地址，不能用于真实连接。这里仅介绍两类国内产品的 HTTP 配置，不代表已实测所有产品或网络环境。详见[隧道接入指南](https://www.ja.cn/doc/2803.html)。

## 1. 本地安装 / Install from source

进入包含 `pyproject.toml` 的仓库根目录（不是 `docs/` 文件夹），执行：

```bash
python -m pip install .
```

## 2. 先做一次不联网的检查 / Check locally

在 Windows PowerShell 里设置当前会话的地址，再运行检查命令：

```powershell
$env:JA_PROXY_ENDPOINT = 'proxy.example:8080'
ja-proxy-check
```

如果没有设置账号和密码，会看到：

```text
OK: HTTP proxy format (no credentials). No network request made.
```

这里的 `OK` 只说明格式正确，不代表地址可用。使用 IP 白名单时，请另外核对运行程序的出口 IP 是否已获授权。如果服务要求账密认证，请通过本地安全配置同时注入 `JA_PROXY_USERNAME` 和 `JA_PROXY_PASSWORD`。两者只填一个会报错。

**控制台字段怎么对照？**

| 认证方式 | 项目变量 | 值从哪里来 |
| --- | --- | --- |
| 账密 | `JA_PROXY_USERNAME` | 对应代理业务的 `AuthKey`，不是官网登录名 |
| 账密 | `JA_PROXY_PASSWORD` | 同一业务的 `AuthPwd`，不是网站登录密码或 PyPI 令牌 |
| IP 白名单 | 不设置上面两项 | 核对实际运行程序的服务器公网出口 IP；短效代理请先完成白名单授权再提取 |

如果已经从账密模式切换到白名单模式，请移除旧变量，而不是把变量值设为空字符串。详细说明见[代理可用性检测](https://www.ja.cn/doc/2789.html)。

## 3. 在 Python 中生成配置 / Build the Requests mapping

```python
from ja_proxy_sdk import ProxyConfig

config = ProxyConfig.from_env()
proxies = config.as_requests()
assert set(proxies) == {"http", "https"}
```

`proxies` 可作为 Requests 的同名参数。两个键表示目标网址的协议，本工具生成的代理入口本身是 HTTP。密码中出现 `@`、`#` 或 `/` 时，传入原文即可，工具会做 URL 编码。不要重复编码。

**不要打印 `proxies`，也不要把它放进工单或截图。** 编码并不等于加密。仅在可信网络环境使用 HTTP 代理，使用代理前请核对服务端的传输安全要求。

## 4. 检查失败时怎么看 / Troubleshooting

| 提示 | 先检查什么 |
| --- | --- |
| `use host:port` | 只填域名或 IPv4 地址和端口，不带协议、路径、账号或查询参数。 |
| `port must be 1-65535` | 端口应为十进制整数，不带空格或前导零。 |
| `Set both` | 账密模式同时设置两个变量；免账密模式移除两者。 |
| 格式通过，业务仍连接失败 | 分别核对地址有效期、服务授权和网络连通性。本工具不执行这些检查。 |



连接阶段收到 HTTP 407？继续阅读[代理认证排查指南](http-407.md)。
