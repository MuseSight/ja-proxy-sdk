# JA Proxy SDK · 极安代理 Python 配置工具

在本地检查 HTTP 代理配置，把主机、端口和可选的认证信息转换成 Python Requests 所需的 `proxies` 字典。检查过程不联网，不向任何服务发送凭据。

**开发者教程 · 2026 年 12 月 30 日**  
[提取成功，本地检查也通过，Python 为什么还报 407？](docs/http-407.md)  
从一段虚构的部署日志入手，区分短效提取、代理认证和目标服务登录。文末附可直接复制的脱敏反馈模板。

## 第一次使用

需要 Python 3.10 或更高版本。在仓库根目录安装：

```bash
python -m pip install .
python examples/check_config.py
```

示例使用保留域名 `proxy.example`，即使没有极安账号也能运行。看到 `OK: local format only` 说明示例配置已转换为字典，不表示代理在线。

| 你想做什么 | 从这里开始 |
| --- | --- |
| 分清短效提取链接与隧道地址 | [配置指南](docs/setup.md) |
| 核对 Python 运行环境是否读到了认证字段 | [407 排查步骤](docs/http-407.md) |
| 不联网试用配置转换 | [最小示例](examples/check_config.py) |
| 查看 0.1.0 的接口和限制 | [软件包说明](README_PYPI.md) |

## 验证修改

```bash
python -m unittest discover -s tests -v
```

请勿在公开 Issue 中上传密钥、提取链接、完整环境变量或含认证信息的代理地址。

[极安代理官网](https://www.ja.cn/) · [开发接入指南](https://www.ja.cn/doc/2788.html) · [接口错误码](https://www.ja.cn/doc/2776.html)
