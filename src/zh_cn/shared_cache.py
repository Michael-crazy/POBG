"""
shared_cache.py — route POBG's poe2db.tw requests through the PoE2 Build Assistant's shared page cache.

Set POBG_POE2DB_CACHE to that cache folder (e.g. ~/.local/state/poe2-assistant/poe2db-cache). Then every
poe2db.tw / cdn.poe2db.tw request of fetch_html, and the offline reads of cached_fetch, go through
poe2db_fetch.Fetcher: a page already in the cache (or a recorded 404) is never fetched again, new pages
are stored there with the manifest, and requests from every process using the cache are at least 4 s
apart. POBG's own parsers and its own output/cache files are unchanged. Without the variable nothing
changes. Other hosts (GitHub, poe.ninja) always use POBG's own requests.
"""

from __future__ import annotations

import os
import urllib.parse

import requests

from src.zh_cn import poe2db_fetch

ENV = "POBG_POE2DB_CACHE"
_FETCHERS: dict[str, poe2db_fetch.Fetcher] = {}


def handles(url: str) -> bool:
    """True when the shared cache is configured and url is a poe2db.tw page."""
    if not os.environ.get(ENV):
        return False
    host = urllib.parse.urlsplit(url).hostname or ""
    return host == poe2db_fetch.HOST or host.endswith("." + poe2db_fetch.HOST)


def fetcher(offline: bool = False) -> poe2db_fetch.Fetcher:
    key = f"{os.environ[ENV]}|{offline}"
    if key not in _FETCHERS:
        _FETCHERS[key] = poe2db_fetch.Fetcher(os.path.expanduser(os.environ[ENV]), offline=offline or None)
    return _FETCHERS[key]


def fetch(url: str) -> str:
    """Page text through the shared cache; a 404 raises requests.HTTPError like fetch_html does."""
    try:
        text = fetcher().get(url)
    except poe2db_fetch.FetchError as exc:
        raise requests.ConnectionError(str(exc)) from exc
    if text is None:
        response = requests.Response()
        response.status_code, response.url = 404, url
        raise requests.HTTPError(f"404 for {url} (recorded in the shared PoE2DB cache)", response=response)
    return text


def cached(url: str) -> str | None:
    """Page text if the shared cache already has it (never fetches)."""
    return fetcher(offline=True).get(url)
