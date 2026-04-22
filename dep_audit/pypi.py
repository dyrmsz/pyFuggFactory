"""PyPI JSON API client — fetches package metadata and release statistics."""

import json
import re
import sys
import time
import datetime

try:
    import requests as _requests

    _HAS_REQUESTS = True
except ImportError:
    _HAS_REQUESTS = False

try:
    import urllib.request as _urllib_req
    import urllib.error as _urllib_err

    _HAS_URLLIB = True
except ImportError:
    _HAS_URLLIB = False

PYPI_BASE = "https://pypi.org/pypi"
_CALL_DELAY = 0.15  # seconds between outbound calls to stay polite
_TIMEOUT = 12


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def fetch_package_metadata(name: str, verbose: bool = False) -> dict | None:
    """
    Fetch PyPI JSON for *name* and return a normalised metadata dict.

    Returns None if the package is not found or the network call fails.

    Returned keys
    -------------
    name, pypi_url, summary, description, license, author, home_page,
    project_urls, requires_python, requires_dist, classifiers,
    latest_version, last_release_date, last_version, releases_last_12mo,
    avg_days_between_releases, estimated_next_release, maintenance_status
    """
    if verbose:
        print(f"  [pypi] {name}", file=sys.stderr, flush=True)

    time.sleep(_CALL_DELAY)
    data = _get(f"{PYPI_BASE}/{name}/json")
    if data is None:
        return None

    info = data.get("info", {})
    releases = data.get("releases", {})

    return {
        "name": info.get("name", name),
        "pypi_url": f"https://pypi.org/project/{info.get('name', name)}/",
        "summary": (info.get("summary") or "").strip(),
        "description": _trim_description(info.get("description") or ""),
        "license": _clean_license(info.get("license") or ""),
        "author": (info.get("author") or info.get("author_email") or "Unknown").strip(),
        "home_page": (info.get("home_page") or "").strip(),
        "project_urls": info.get("project_urls") or {},
        "requires_python": (info.get("requires_python") or "").strip(),
        "requires_dist": info.get("requires_dist") or [],
        "classifiers": info.get("classifiers") or [],
        "latest_version": (info.get("version") or "Unknown").strip(),
        **_calculate_release_stats(releases),
    }


def resolve_requires_dist(requires_dist: list[str]) -> list[str]:
    """
    Parse PEP 508 dependency strings and return a list of normalised package
    names, stripping extras, version specs, and environment markers.
    """
    _name_re = re.compile(r"^([A-Za-z0-9]([A-Za-z0-9._-]*[A-Za-z0-9])?)")
    names = []
    seen = set()
    for req in requires_dist or []:
        if not req:
            continue
        m = _name_re.match(req.strip())
        if m:
            norm = re.sub(r"[-_.]+", "-", m.group(1)).lower()
            if norm not in seen:
                seen.add(norm)
                names.append(norm)
    return names


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _get(url: str) -> dict | None:
    """HTTP GET returning parsed JSON, or None on any failure."""
    headers = {"User-Agent": "dep-audit/1.0 (compliance-tool)"}
    if _HAS_REQUESTS:
        try:
            r = _requests.get(url, timeout=_TIMEOUT, headers=headers)
            return r.json() if r.status_code == 200 else None
        except Exception:
            return None
    if _HAS_URLLIB:
        try:
            req = _urllib_req.Request(url, headers=headers)
            with _urllib_req.urlopen(req, timeout=_TIMEOUT) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception:
            return None
    return None


def _trim_description(desc: str) -> str:
    """Return the first substantive paragraph of the description, max 700 chars."""
    if not desc:
        return ""
    # Strip common RST / Markdown formatting noise
    desc = re.sub(r"={3,}|-{3,}|\*{3,}", "", desc)
    desc = re.sub(r"\.\. \w+::[^\n]*\n", "", desc)
    desc = re.sub(r"::\n\n\s+", " ", desc)
    desc = re.sub(r"`+", "`", desc)
    desc = re.sub(r"\n{3,}", "\n\n", desc)
    desc = desc.strip()
    if len(desc) > 700:
        # Cut at sentence boundary
        cut = desc[:700].rfind(".")
        desc = desc[: cut + 1] if cut > 400 else desc[:700] + "…"
    return desc.strip()


def _clean_license(lic: str) -> str:
    """Normalise overly long SPDX licence texts to a short identifier."""
    if not lic or lic.lower() in ("unknown", ""):
        return "Unknown"
    # Truncate if it looks like full licence text pasted into the field
    if len(lic) > 60:
        lic = lic[:60].rstrip() + "…"
    return lic


def _calculate_release_stats(releases: dict) -> dict:
    """
    Derive timing statistics from the PyPI releases dict.

    Returns keys: last_release_date, last_version, releases_last_12mo,
    avg_days_between_releases, estimated_next_release, maintenance_status.
    """
    _pre_re = re.compile(r"(a|b|rc|dev|alpha|beta|post)\d*", re.IGNORECASE)
    dated: list[tuple[str, datetime.datetime]] = []

    for version, files in releases.items():
        if _pre_re.search(version):
            continue
        for f in files:
            upload = f.get("upload_time", "")
            if upload and not f.get("yanked"):
                try:
                    dt = datetime.datetime.fromisoformat(upload)
                    dated.append((version, dt))
                    break
                except ValueError:
                    pass

    if not dated:
        return {
            "last_release_date": "Unknown",
            "last_version": "Unknown",
            "releases_last_12mo": 0,
            "avg_days_between_releases": None,
            "estimated_next_release": "Unknown",
            "maintenance_status": "unknown",
        }

    dated.sort(key=lambda x: x[1])
    last_version, last_dt = dated[-1]

    now = datetime.datetime.utcnow()
    cutoff = now - datetime.timedelta(days=365)
    recent_dts = [dt for _, dt in dated if dt >= cutoff]
    releases_12mo = len(recent_dts)

    avg_days = None
    estimated_next = "Unknown"
    pool = recent_dts if len(recent_dts) >= 2 else [dt for _, dt in dated]
    if len(pool) >= 2:
        intervals = [(pool[i + 1] - pool[i]).days for i in range(len(pool) - 1)]
        avg_days = round(sum(intervals) / len(intervals), 1)
        estimated_next = (last_dt + datetime.timedelta(days=avg_days)).date().isoformat()

    days_since = (now - last_dt).days
    if days_since < 180:
        status = "active"
    elif days_since < 365:
        status = "maintained"
    elif days_since < 730:
        status = "low-activity"
    else:
        status = "inactive"

    return {
        "last_release_date": last_dt.date().isoformat(),
        "last_version": last_version,
        "releases_last_12mo": releases_12mo,
        "avg_days_between_releases": avg_days,
        "estimated_next_release": estimated_next,
        "maintenance_status": status,
    }
