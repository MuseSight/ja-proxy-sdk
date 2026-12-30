"""Classify sample API codes. No real account, request, or credentials needed."""
from ja_proxy_sdk import explain_error

for code in ('REQUEST_LIMIT_EXCEEDED', 'EXTRACT_LIMIT_EXCEEDED', '407'):
    info = explain_error(code)
    if info is None:
        print('Not a recognized JA API code; check the response source.')
    else:
        print(f'{info.code} [{info.category}] {info.advice}')
