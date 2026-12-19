"""Combine publisher-owned entries with the current CAS list."""
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
URL = 'https://cas.ai/app-ads.txt'
MIRROR = 'https://raw.githubusercontent.com/cleveradssolutions/App-ads.txt/main/app-ads.txt'


def download(url):
    request = Request(url, headers={'User-Agent': 'GoldmanCo-AppAdsSync/1.0'})
    with urlopen(request, timeout=60) as response:
        return response.read().decode('utf-8-sig')


def get_cas(custom, target):
    try:
        return download(URL)
    except HTTPError as error:
        if error.code != 403:
            raise
    print('CAS returned 403. Checking the official CAS GitHub mirror.')
    mirror = download(MIRROR)
    # The mirror can omit partner lines from the same dated dashboard export.
    publisher = custom.splitlines()[0]
    previous, marker, _ = target.read_text().partition('\n' + publisher + '\n')
    if marker and mirror and set(mirror.splitlines()) <= set(previous.splitlines()):
        return previous
    return mirror


def merge(custom, cas):
    if not cas.startswith('# CAS.ai Updated') or 'OwnerDomain=cas.ai' not in cas:
        raise ValueError('Unexpected CAS response; leaving app-ads.txt unchanged')
    records = [line for line in cas.splitlines() if ',' in line and not line.startswith('#')]
    if len(records) < 1000:
        raise ValueError('CAS list looks truncated; leaving app-ads.txt unchanged')
    # Keep the CAS dashboard file intact, followed by our CAS ID and other ad networks.
    def record_key(line):
        parts = [part.strip() for part in line.split('#', 1)[0].split(',')]
        return (parts[0].lower(), *parts[1:])

    seen = {record_key(line) for line in cas.splitlines()}
    output = [cas.rstrip()]
    for line in custom.splitlines():
        key = record_key(line)
        if not key[0] or key in seen:
            continue
        seen.add(key)
        output.append(line)
    return '\n'.join(output) + '\n'


if __name__ == '__main__':
    target = ROOT / 'app-ads.txt'
    custom = (ROOT / 'app-ads-custom.txt').read_text()
    result = merge(custom, get_cas(custom, target))
    temporary = target.with_suffix('.tmp')
    temporary.write_bytes(result.encode('utf-8'))
    temporary.replace(target)
