# JA Proxy SDK · 极安代理 Python 工具

极安提供两种接入选择：需要自己安排地址使用时，可以通过 API 提取短效代理；希望少维护一个 IP 池时，可以直接使用隧道入口。两种方式拿到 HTTP 入口后，都可以复用 `ProxyConfig`。本工具在本地检查配置、解释错误码，不代理流量，不读取线上账户状态。

## 0.5.0 · P95 更低，为什么达标的请求反而更少？

`ja-proxy-latency` 计算有效响应的 P50、P95 和 P99，并用全部尝试次数计算超时率及限时有效率。示例有 3 个有效响应、1 次超时和 1 次其他失败。在 200 毫秒内拿到有效结果的有 2 次，占全部尝试的 40%。不需要上传日志。

```bash
ja-proxy-latency --valid-ms 100 200 900 --timeouts 1 --other-failures 1 --deadline-ms 200
```

同一次尝试只能归入一类。没有有效响应时百分位显示 `N/A`，不会误报成零延迟。

[P95 降了，超时却多了？用极安代理做一次可复核的延迟对照](https://musesight.github.io/technical-tutorials/ja-proxy-p95-timeouts.html) · [英文版本说明](https://pypi.org/project/ja-proxy-sdk/0.5.0/)

## 0.4.0 · 提取后排了 220 秒，剩下的时间够用吗？

极安短效 IP 的有效期从提取时算起。示例中，5 分钟有效期还剩 80 秒，任务预计需要 55 秒，另留 30 秒余量，差额是 −5 秒。工具只做本地估算，不会提取或更换地址。

```bash
ja-proxy-window --lifetime-s 300 --elapsed-s 220 --task-s 55 --reserve-s 30
```

返回码 `1` 表示预算不足，`0` 表示仍有余量，`2` 表示输入有误。

[极安短效代理的 5 分钟从哪一刻算？用排队时间选对 IP 有效期](https://musesight.github.io/technical-tutorials/ja-proxy-short-lived-ip-time-budget.html) · [英文版本说明](https://pypi.org/project/ja-proxy-sdk/0.4.0/)

## 0.3.0 · 短效和隧道，哪种方案每条有效结果更便宜？

假设两组试用各计划完成 100 项任务。A 花了 8.00，得到 80 条有效结果；B 花了 8.55，得到 95 条。B 的总支出更高，但每条有效结果只花 0.09，低于 A 的 0.10。这里使用虚构数据，不代表极安报价或两类产品的实测性能。

```bash
python -m pip install --upgrade ja-proxy-sdk
ja-proxy-trial --planned 100 --attempts 120 --valid 80 --cost 8.00
ja-proxy-trial --planned 100 --attempts 105 --valid 95 --cost 8.55
```

`planned` 是计划任务数，`attempts` 包含失败和重试，`valid` 是通过校验并按任务去重后的有效结果数，`cost` 是同一时间段的总成本。每个任务最多计一条有效结果。没有有效结果时，单位成本和每条有效结果所需尝试次数均显示 `N/A`。工具只在本地计算，不访问代理、日志或账单。

[中文选型指南](https://musesight.github.io/technical-tutorials/dynamic-proxy-ip-short-lived-tunnel-and-pool-isolation.html) · [Python 示例](examples/compare_trials.py) · [PyPI 英文说明](https://pypi.org/project/ja-proxy-sdk/0.3.0/)

## 同样是超限，先查哪一项？

极安把请求频率和提取配额分为两个错误码。`ja-proxy-error` 可以离线查询[官方表格](https://www.ja.cn/doc/2776.html)中的 15 项，不需要把业务日志上传到第三方平台。命令行和 Python 接口输出英文提示，下面用中文解释如何处理。

```bash
python -m pip install --upgrade ja-proxy-sdk
ja-proxy-error REQUEST_LIMIT_EXCEEDED
ja-proxy-error EXTRACT_LIMIT_EXCEEDED
```

第一条返回 `rate`，先检查并发任务的调用频率；第二条返回 `quota`，先核对提取额度。查不到的代码不会被误判为成功。查看[Python 示例](examples/check_errors.py)和[PyPI 英文安装说明](https://pypi.org/project/ja-proxy-sdk/)。

## 开发者教程

[极安代理的三个接入优势：少管一个 IP 池，少改一套配置，少猜一次故障](https://musesight.github.io/technical-tutorials/ja-proxy-integration-benefits.html)  
用测试团队从本机到云端的迁移场景，说明隧道、授权和接口错误码分别能省下哪些工作。

[提取成功，本地检查也通过，Python 为什么还报 407？](docs/http-407.md)  
从一段虚构的部署日志入手，区分短效提取、代理认证和目标服务登录。文末附可直接复制的脱敏反馈模板。

## 从源码运行示例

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
| 查看 0.5.0 的接口和限制 | [软件包说明](README_PYPI.md) |

## 验证修改

```bash
python -m unittest discover -s tests -v
```

请勿在公开 Issue 中上传密钥、提取链接、完整环境变量或含认证信息的代理地址。

[极安代理官网](https://www.ja.cn/) · [开发接入指南](https://www.ja.cn/doc/2788.html) · [接口错误码](https://www.ja.cn/doc/2776.html)
