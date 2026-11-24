"""Cheap, standard-library-only queue preflight for GitHub Actions.
Never outputs tokens or document data. Fails closed on API errors.
"""
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen


def needs_worker(url: str, key: str) -> bool:
    if not url.startswith('https://') or not key:
        raise RuntimeError('Missing SUPABASE_URL or SUPABASE_SECRET_KEY')
    url = url.rstrip('/') + '/rest/v1/kb_index_jobs?select=id&status=in.(pending,processing)&limit=1'
    headers = {'apikey': key, 'Accept': 'application/json'}
    # Legacy service_role keys are JWTs. New sb_secret keys are NOT JWTs, so do
    # not send them as Authorization: Bearer.
    if key.startswith('eyJ') and key.count('.') == 2:
        headers['Authorization'] = 'Bearer ' + key
    request = Request(url, headers=headers, method='GET')
    with urlopen(request, timeout=20) as reply:
        rows = json.load(reply)
    if not isinstance(rows, list):
        raise RuntimeError('Unexpected queue preflight response')
    return bool(rows)


if __name__ == '__main__':
    pending = needs_worker(
        os.environ.get('SUPABASE_URL', ''),
        os.environ.get('SUPABASE_SECRET_KEY', ''),
    )
    print('Pending/stale work found' if pending else 'No queued work; costly Docling setup skipped')
    out = os.environ.get('GITHUB_OUTPUT')
    if out:
        with Path(out).open('a', encoding='utf-8') as f:
            f.write('needs_worker=' + str(pending).lower() + '\n')
