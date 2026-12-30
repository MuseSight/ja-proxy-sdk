"""Read public JA pages only. No credentials, AI, publishing or article uploads."""
import argparse
import hashlib
import html
import json
from pathlib import Path
import re
import sys
from urllib.request import build_opener, HTTPRedirectHandler, Request

BASE = Path(__file__).with_name('ja-baseline.json')
PAGES = {
    'home': ('官网产品栏目', '核对产品分类，勿将官网产品范围当成 SDK 已支持的功能。'),
    '2788': ('国内开发接入', '检查 README 的地址类型、认证方式和环境变量映射。'),
    '2803': ('隧道代理', '核对隧道入口与账号字段，确认示例仍适用。'),
    '2789': ('可用性检测', '复核白名单生效顺序和故障定位步骤。'),
    '2776': ('接口错误码', '核对错误码含义，更新排障表；不要混淆 HTTP 状态。'),
    '2773': ('常见问题', '评估是否需为提取格式或使用限制补充示例。'),
}


def url(page):
    return 'https://www.ja.cn/' + ('' if page == 'home' else f'doc/{page}.html')


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def fetch(page):
    request = Request(url(page), headers={'User-Agent': 'JA-Docs-Review/1.0'})
    with build_opener(NoRedirect).open(request, timeout=15) as response:
        raw = response.read(2_000_001)
        if len(raw) > 2_000_000 or response.getcode() != 200:
            raise ValueError('unexpected response')
        return raw.decode('utf-8')


def fingerprint(page, source):
    if page == 'home':
        headings = [re.sub(r'<[^>]*>', '', h).strip() for h in re.findall(
            r'<h[23]\b[^>]*>(.*?)</h[23]>', source, re.I | re.S)]
        start = headings.index('按业务场景选择代理产品') + 1
        end = next(i for i in range(start, len(headings)) if '标准代理协议' in headings[i])
        text = '\n'.join(headings[start:end])
        if '代理' not in text:
            raise ValueError('missing product section')
    else:
        sections = re.findall(r'<textarea\b[^>]*>(.*?)</textarea>', source, re.I | re.S)
        if len(sections) != 1 or len(sections[0]) < 120 or '极安' not in source:
            raise ValueError('missing article')
        text = sections[0]
    normalized = ' '.join(html.unescape(text).split())
    return hashlib.sha256(normalized.encode('utf-8')).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--accept-reviewed', action='store_true', help='replace local hashes after manual review')
    args = parser.parse_args()
    prev = json.loads(BASE.read_text('utf-8')) if BASE.exists() else {}
    current = {}
    lines = ['# 极安官网内容复核', '', '仅比较公开栏目和文档，不会修改仓库或发布软件。', '']
    for page, (name, suggestion) in PAGES.items():
        label = f'[{name}]({url(page)})'
        try:
            current[page] = fingerprint(page, fetch(page))
        except (OSError, ValueError, StopIteration) as exc:
            lines.append(f'- **待复核** {label}：获取或解析失败（{type(exc).__name__}），不能判断是否变化。')
            continue
        if prev.get(page) != current[page]:
            lines.append(f'- **需要对照** {label}：{suggestion}')
        else:
            lines.append(f'- 未变化：{label}')
    complete = len(current) == len(PAGES)
    if args.accept_reviewed and complete:
        BASE.write_text(json.dumps(current, indent=2) + '\n', encoding='utf-8')
        lines.append('\n已更新本地比对基准。')
    print('\n'.join(lines))
    return 0 if complete else 1


if __name__ == '__main__':
    sys.exit(main())
