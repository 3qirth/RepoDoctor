import json
import re
from typing import Any
from urllib.parse import quote

import httpx
from packaging.version import Version

from .manifests import Pin


def fetch(client: httpx.Client, url: str, body: dict | None = None) -> dict[str, Any]:
    with client.stream("GET" if body is None else "POST", url, json=body) as response:
        response.raise_for_status()
        data = bytearray()
        for chunk in response.iter_bytes():
            data.extend(chunk)
            if len(data) > 8_388_608:
                raise ValueError
    value = json.loads(data)
    if not isinstance(value, dict):
        raise ValueError
    return value


def latest(client: httpx.Client, pin: Pin) -> str | None:
    name = quote(pin.name, safe="")
    try:
        if pin.ecosystem == "PyPI":
            version = fetch(client, f"https://pypi.org/pypi/{name}/json")["info"]["version"]
        else:
            version = fetch(client, f"https://registry.npmjs.org/{name}/latest")["version"]
            if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
                return None
        return str(Version(version))
    except (httpx.HTTPError, ValueError, TypeError, KeyError, RecursionError):
        return None


def advisory_ids(row: dict) -> list[str]:
    if not isinstance(row, dict) or row.get("next_page_token"):
        raise ValueError
    ids = [item["id"] for item in row.get("vulns", [])]
    if not all(re.fullmatch(r"[a-zA-Z0-9_.-]{1,100}", key) for key in ids):
        raise ValueError
    return sorted(set(ids))


def advisories(client: httpx.Client, pins: list[Pin]) -> list[list[str]] | None:
    queries = [
        {"package": {"ecosystem": pin.ecosystem, "name": pin.name}, "version": pin.version}
        for pin in pins
    ]
    try:
        rows = fetch(client, "https://api.osv.dev/v1/querybatch", {"queries": queries})[
            "results"
        ]
        if not isinstance(rows, list) or len(rows) != len(pins):
            return None
        matches = []
        for row in rows:
            matches.append(advisory_ids(row))
        return matches
    except (httpx.HTTPError, ValueError, TypeError, KeyError, RecursionError):
        return None
