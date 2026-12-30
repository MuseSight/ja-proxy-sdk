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
    'home': ('Products', 'Compare service options with the narrower SDK feature set.'),
    '2788': ('Developer guide', 'Review endpoint types, authentication, and variable names.'),
    '2803': ('Tunnels', 'Review tunnel endpoints and credential examples.'),
    '2789': ('Connection checks', 'Check allowlist timing and troubleshooting steps.'),
    '2776': ('API errors', 'Verify the error lookup table and distinguish HTTP statuses.'),
    '2773': ('FAQ', 'Review extraction formats and usage limits.'),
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
    lines = ['# JA Proxy documentation review', '', 'This check compares public documentation. It does not publish releases.', '']
    for page, (name, suggestion) in PAGES.items():
        label = f'[{name}]({url(page)})'
        try:
            current[page] = fingerprint(page, fetch(page))
        except (OSError, ValueError, StopIteration) as exc:
            lines.append(f'- **Review needed:** {label} could not be fetched or parsed ({type(exc).__name__}).')
            continue
        if prev.get(page) != current[page]:
            lines.append(f'- **Changed:** {label}: {suggestion}')
        else:
            lines.append(f'- Unchanged: {label}')
    complete = len(current) == len(PAGES)
    if args.accept_reviewed and complete:
        BASE.write_text(json.dumps(current, indent=2) + '\n', encoding='utf-8')
        lines.append('\nUpdated the local baseline.')
    print('\n'.join(lines))
    return 0 if complete else 1


if __name__ == '__main__':
    sys.exit(main())
