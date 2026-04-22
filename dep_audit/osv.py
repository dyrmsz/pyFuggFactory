"""OSV.dev vulnerability database client (https://osv.dev)."""

import json
import sys
import time

try:
    import requests as _requests

    _HAS_REQUESTS = True
except ImportError:
    _HAS_REQUESTS = False

try:
    import urllib.request as _urllib_req

    _HAS_URLLIB = True
except ImportError:
    _HAS_URLLIB = False

OSV_QUERY_URL = "https://api.osv.dev/v1/query"
_CALL_DELAY = 0.1
_TIMEOUT = 12

# CVSS v3 base score → human label
_CVSS_LABELS = [
    (9.0, "Critical"),
    (7.0, "High"),
    (4.0, "Medium"),
    (0.1, "Low"),
]


def query_vulnerabilities(name: str, version: str, verbose: bool = False) -> list[dict]:
    """
    Query OSV.dev for known vulnerabilities for *name* at *version*.

    Returns a list of dicts with keys:
        id, aliases, cve_ids, summary, severity, published, link
    Returns an empty list if the package/version has no known CVEs or if the
    network call fails (caller should treat None-ish as "check failed").
    """
    if not version or version in ("Unknown", ""):
        return []

    if verbose:
        print(f"  [osv]  {name}@{version}", file=sys.stderr, flush=True)

    time.sleep(_CALL_DELAY)

    body = {"package": {"name": name, "ecosystem": "PyPI"}, "version": version}
    data = _post(OSV_QUERY_URL, body)
    if data is None:
        return []

    results = []
    for v in data.get("vulns", []):
        aliases = v.get("aliases") or []
        cve_ids = [a for a in aliases if a.startswith("CVE-")]
        severity = _parse_severity(v)

        results.append(
            {
                "id": v.get("id", "Unknown"),
                "aliases": aliases,
                "cve_ids": cve_ids,
                "summary": (v.get("summary") or v.get("details") or "")[:300],
                "severity": severity,
                "published": (v.get("published") or "")[:10],
                "link": f"https://osv.dev/vulnerability/{v.get('id', '')}",
            }
        )

    return results


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _parse_severity(vuln: dict) -> str:
    """Return a human-readable severity string from an OSV vuln object."""
    for sev in vuln.get("severity") or []:
        t = sev.get("type", "")
        score_str = sev.get("score", "")
        if t in ("CVSS_V3", "CVSS_V2") and score_str:
            try:
                # OSV sometimes gives the full CVSS vector string; extract
                # numeric score from the start.
                numeric = float(score_str.split("/")[0] if "/" in score_str else score_str)
                for threshold, label in _CVSS_LABELS:
                    if numeric >= threshold:
                        return f"{label} (CVSS {numeric})"
            except ValueError:
                pass
    # Fall back to database-specific severity if present
    for sev in vuln.get("severity") or []:
        if sev.get("score"):
            return str(sev["score"])
    return "Unknown"


def _post(url: str, body: dict) -> dict | None:
    """HTTP POST with JSON body, returns parsed JSON or None."""
    payload = json.dumps(body).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "User-Agent": "dep-audit/1.0 (compliance-tool)",
    }

    if _HAS_REQUESTS:
        try:
            r = _requests.post(url, data=payload, headers=headers, timeout=_TIMEOUT)
            return r.json() if r.status_code == 200 else None
        except Exception:
            return None

    if _HAS_URLLIB:
        try:
            req = _urllib_req.Request(url, data=payload, headers=headers)
            with _urllib_req.urlopen(req, timeout=_TIMEOUT) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception:
            return None

    return None
