import json
import sys
import time

from .config import BASE_URL, DEFAULT_RETRIES, DEFAULT_TIMEOUT

TIMEOUT = DEFAULT_TIMEOUT
RETRIES = DEFAULT_RETRIES

try:
    import requests
    from requests.exceptions import RequestException

    USE_REQUESTS = True
except ImportError:
    import urllib.error
    import urllib.parse
    import urllib.request

    USE_REQUESTS = False


def configure_http(timeout, retries):
    global TIMEOUT, RETRIES
    TIMEOUT = timeout
    RETRIES = retries


def fetch_json(path, params=None, retries=None, timeout=None, delay=1):
    url = f"{BASE_URL}{path}"
    retries = RETRIES if retries is None else retries
    timeout = TIMEOUT if timeout is None else timeout

    if USE_REQUESTS:
        for attempt in range(1, retries + 1):
            try:
                response = requests.get(url, params=params, timeout=timeout)
                response.raise_for_status()
                return response.json()
            except RequestException as exc:
                if attempt == retries:
                    raise
                print(f"  request gagal ({exc}); mencoba ulang {attempt}/{retries} setelah {delay}s...", file=sys.stderr)
                time.sleep(delay)
                delay *= 2
        raise RuntimeError("Gagal mengambil JSON setelah retry")

    query = urllib.parse.urlencode(params or {})
    if query:
        url = f"{url}?{query}"

    for attempt in range(1, retries + 1):
        try:
            with urllib.request.urlopen(url, timeout=timeout) as response:
                raw = response.read().decode("utf-8")
            return json.loads(raw)
        except urllib.error.URLError as exc:
            if attempt == retries:
                raise
            print(f"  request gagal ({exc}); mencoba ulang {attempt}/{retries} setelah {delay}s...", file=sys.stderr)
            time.sleep(delay)
            delay *= 2

    raise RuntimeError("Gagal mengambil JSON setelah retry")
