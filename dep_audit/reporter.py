"""Generate Markdown audit report from collected package data."""

import datetime
from dep_audit import __version__

# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------


def generate_markdown_report(
    packages: list[dict],
    source_file: str,
    scan_warnings: list[str],
) -> str:
    """
    Render all package data into a single Markdown string.

    *packages* is a list of fully-populated package dicts as produced by
    cli.build_package_entry().  Each dict must have at minimum the keys
    defined in _REQUIRED_KEYS below.
    """
    today = datetime.date.today().isoformat()

    explicit = [p for p in packages if p["dep_type"] == "explicit"]
    transitive = [p for p in packages if p["dep_type"] == "transitive"]
    stdlib = [p for p in packages if p["dep_type"] == "stdlib"]

    vuln_packages = [p for p in packages if p.get("vulnerabilities")]
    outdated = [
        p
        for p in packages
        if p["dep_type"] != "stdlib"
        and p.get("is_outdated")
        and not p.get("is_vcs")
    ]
    inactive = [
        p
        for p in packages
        if p.get("maintenance_status") in ("inactive", "low-activity")
        and p["dep_type"] != "stdlib"
    ]

    sections = [
        _header(today, source_file, packages, explicit, transitive, stdlib, vuln_packages, outdated, inactive),
    ]

    # Vulnerability alert table (only if there are vulns)
    if vuln_packages:
        sections.append(_vuln_alert_section(vuln_packages))

    # Outdated packages summary
    if outdated:
        sections.append(_outdated_section(outdated))

    # Main package sections
    sections.append(_packages_section("Explicit Dependencies", explicit, "direct"))
    if transitive:
        sections.append(_packages_section("Transitive Dependencies", transitive, "transitive"))
    if stdlib:
        sections.append(_stdlib_section(stdlib))

    # Parse warnings footer
    if scan_warnings:
        sections.append(_warnings_section(scan_warnings))

    sections.append(_footer(today))

    return "\n".join(sections)


# ---------------------------------------------------------------------------
# Section builders
# ---------------------------------------------------------------------------


def _header(
    today, source_file, packages, explicit, transitive, stdlib,
    vuln_packages, outdated, inactive
) -> str:
    n_vulns = sum(len(p.get("vulnerabilities", [])) for p in packages)
    status_line = (
        "**STATUS: VULNERABILITIES FOUND — Review required before deployment**"
        if vuln_packages
        else "**STATUS: No known vulnerabilities detected in scanned versions**"
    )

    return f"""\
# Python Dependency Security Audit Report

> **Organisation:** Aidvantage / Maximus
> **Generated:** {today}
> **Source file:** `{source_file}`
> **Tool:** dep-audit v{__version__}
> {status_line}

---

## Executive Summary

| Metric | Count |
|--------|-------|
| Explicit dependencies | {len(explicit)} |
| Transitive (indirect) dependencies | {len(transitive)} |
| Standard library modules detected | {len(stdlib)} |
| **Total packages documented** | **{len(packages)}** |
| Known vulnerability entries (OSV.dev) | {n_vulns} |
| Packages with any vulnerability | {len(vuln_packages)} |
| Outdated packages (newer version on PyPI) | {len(outdated)} |
| Low-activity or inactive packages | {len(inactive)} |

"""


def _vuln_alert_section(vuln_packages: list) -> str:
    lines = [
        "## Vulnerability Alerts\n",
        "> These packages have known CVEs in the version being used. "
        "Update immediately and review patch notes before deploying in a FedRAMP environment.\n",
        "| Package | Version Used | Severity | CVE / OSV ID | Summary |",
        "|---------|-------------|----------|--------------|---------|",
    ]
    for p in vuln_packages:
        for v in p.get("vulnerabilities", []):
            cve = v["cve_ids"][0] if v["cve_ids"] else v["id"]
            summary = v.get("summary", "")[:90].replace("|", "&#124;")
            link = v.get("link", "")
            cve_cell = f"[{cve}]({link})" if link else cve
            lines.append(
                f"| `{p['name']}` | {p.get('version_used','?')} "
                f"| {v.get('severity','Unknown')} | {cve_cell} | {summary} |"
            )
    return "\n".join(lines) + "\n"


def _outdated_section(outdated: list) -> str:
    lines = [
        "## Outdated Packages\n",
        "| Package | Version Used | Latest on PyPI | Releases in Past Year |",
        "|---------|-------------|----------------|----------------------|",
    ]
    for p in outdated:
        lines.append(
            f"| `{p['name']}` | {p.get('version_used','?')} "
            f"| {p.get('latest_version','?')} "
            f"| {p.get('releases_last_12mo', '?')} |"
        )
    return "\n".join(lines) + "\n"


def _packages_section(title: str, packages: list, dep_type_label: str) -> str:
    if not packages:
        return f"## {title}\n\n_None found._\n\n"

    parts = [f"## {title}\n\n"]
    for p in sorted(packages, key=lambda x: x["name"]):
        parts.append(_package_block(p))
    return "".join(parts)


def _package_block(p: dict) -> str:
    name = p["name"]
    version_used = p.get("version_used") or p.get("version_spec") or "not pinned"
    latest = p.get("latest_version", "Unknown")
    is_outdated = p.get("is_outdated", False)
    is_vcs = p.get("is_vcs", False)

    # Version badge
    if is_vcs:
        ver_badge = f"`{version_used}` (VCS install — limited analysis)"
    elif is_outdated and latest not in ("Unknown", ""):
        ver_badge = f"`{version_used}` ⚠️ **outdated** — latest is `{latest}`"
    else:
        ver_badge = f"`{version_used}`"

    vulns = p.get("vulnerabilities", [])
    vuln_badge = f" 🔴 **{len(vulns)} VULN{'S' if len(vulns)>1 else ''}**" if vulns else ""

    # Section heading
    heading = f"### `{name}` — {ver_badge}{vuln_badge}\n\n"

    # Top metadata line
    license_str = p.get("license") or "Unknown"
    status = p.get("maintenance_status", "unknown")
    status_emoji = {"active": "✅", "maintained": "🟢", "low-activity": "🟡", "inactive": "🔴"}.get(status, "⚪")
    pypi_url = p.get("pypi_url", "")
    source_url = p.get("source_url", "")

    meta_parts = [
        f"**Type:** {p.get('dep_type','?').capitalize()}",
        f"**License:** {license_str}",
        f"**Maintenance:** {status_emoji} {status.replace('-', ' ').title()}",
    ]
    if pypi_url:
        meta_parts.append(f"**PyPI:** [{name}]({pypi_url})")
    if source_url and source_url != pypi_url:
        meta_parts.append(f"**Source:** [Repo]({source_url})")
    meta_line = "  |  ".join(meta_parts) + "\n\n"

    # Description
    summary = p.get("summary", "")
    description = p.get("description", "")
    desc_block = ""
    if summary:
        desc_block += f"**Summary:** {summary}\n\n"
    if description and description != summary:
        first_para = description.split("\n\n")[0].replace("\n", " ").strip()
        if first_para and first_para != summary:
            desc_block += f"**Description:** {first_para}\n\n"

    # Use cases
    use_cases = p.get("use_cases", [])
    use_block = ""
    if use_cases:
        items = "\n".join(f"- {u}" for u in use_cases)
        use_block = f"**Use cases:**\n{items}\n\n"

    # Security capabilities
    caps = p.get("security_capabilities", [])
    caps_block = ""
    if caps:
        items = "\n".join(f"- {c}" for c in caps)
        caps_block = f"**Security capabilities:**\n{items}\n\n"

    # Security risks
    risks = p.get("security_risks", [])
    risks_block = ""
    if risks:
        items = "\n".join(f"- {r}" for r in risks)
        risks_block = f"**Security risks:**\n{items}\n\n"

    # FedRAMP notes
    fedramp = p.get("fedramp_notes", "")
    fedramp_block = f"**FedRAMP notes:** {fedramp}\n\n" if fedramp else ""

    # Release timeline
    last_rel = p.get("last_release_date", "Unknown")
    avg_days = p.get("avg_days_between_releases")
    est_next = p.get("estimated_next_release", "Unknown")
    rel_12mo = p.get("releases_last_12mo", "?")
    requires_python = p.get("requires_python", "")

    cadence = f"~every {avg_days:.0f} days" if avg_days else "unknown cadence"
    timeline_parts = [
        f"**Last release:** {last_rel}",
        f"**Releases in past 12 months:** {rel_12mo}",
        f"**Release cadence:** {cadence}",
        f"**Estimated next release:** {est_next}",
    ]
    if requires_python:
        timeline_parts.append(f"**Requires Python:** {requires_python}")
    timeline_block = "  \n".join(timeline_parts) + "\n\n"

    # Vulnerabilities detail
    vuln_block = ""
    if vulns:
        vuln_lines = ["**Known vulnerabilities:**\n"]
        for v in vulns:
            cve_str = ", ".join(v.get("cve_ids", [])) or v.get("id", "Unknown")
            link = v.get("link", "")
            sev = v.get("severity", "Unknown")
            summary_v = v.get("summary", "")[:200]
            pub = v.get("published", "")
            id_cell = f"[{v['id']}]({link})" if link else v.get("id", "?")
            vuln_lines.append(
                f"- **{id_cell}** | Severity: {sev} | Published: {pub}  \n"
                f"  CVE aliases: {cve_str}  \n"
                f"  {summary_v}"
            )
        vuln_block = "\n".join(vuln_lines) + "\n\n"
    else:
        vuln_block = "**Vulnerabilities:** None found in OSV.dev for this version.\n\n"

    return (
        heading
        + meta_line
        + desc_block
        + use_block
        + caps_block
        + risks_block
        + fedramp_block
        + timeline_block
        + vuln_block
        + "---\n\n"
    )


def _stdlib_section(stdlib_packages: list) -> str:
    if not stdlib_packages:
        return ""

    parts = ["## Standard Library Modules\n\n"]
    parts.append(
        "> These modules ship with Python itself. They have no PyPI entry and no "
        "separate version — their security posture is tied to the Python runtime version "
        "in use. Keep Python updated to receive stdlib security patches.\n\n"
    )

    # Simple table for stdlib (no release stats needed)
    rows = ["| Module | Description | Security notes |", "|--------|-------------|----------------|"]
    for p in sorted(stdlib_packages, key=lambda x: x["name"]):
        desc = _STDLIB_DESCRIPTIONS.get(p["name"], {}).get("desc", "Python standard library module")
        notes = _STDLIB_DESCRIPTIONS.get(p["name"], {}).get("notes", "No specific concerns")
        rows.append(f"| `{p['name']}` | {desc} | {notes} |")

    parts.append("\n".join(rows) + "\n\n")
    return "".join(parts)


def _warnings_section(warnings: list) -> str:
    items = "\n".join(f"- {w}" for w in warnings)
    return f"## Parse / Scan Warnings\n\n{items}\n\n"


def _footer(today: str) -> str:
    return (
        f"---\n\n"
        f"*Generated by dep-audit v{__version__} on {today}.*  \n"
        f"*Vulnerability data sourced from [OSV.dev](https://osv.dev) "
        f"(Google Open Source Vulnerability database).*  \n"
        f"*Package metadata sourced from [PyPI](https://pypi.org).*  \n"
        f"*This report is a point-in-time snapshot. "
        f"Re-run before each deployment to catch newly disclosed CVEs.*\n"
    )


# ---------------------------------------------------------------------------
# Stdlib module descriptions (most commonly encountered)
# ---------------------------------------------------------------------------

_STDLIB_DESCRIPTIONS: dict[str, dict] = {
    "os": {
        "desc": "OS interface: file system, processes, environment variables",
        "notes": "Avoid os.system() — use subprocess with shell=False",
    },
    "sys": {
        "desc": "Interpreter state, argv, stdin/stdout/stderr, exit",
        "notes": "No specific concerns",
    },
    "re": {
        "desc": "Regular expression matching and substitution",
        "notes": "ReDoS (catastrophic backtracking) — avoid unbounded quantifiers on untrusted input",
    },
    "subprocess": {
        "desc": "Spawn child processes",
        "notes": "Use shell=False and pass args as a list — prevents shell injection",
    },
    "json": {
        "desc": "JSON serialisation / deserialisation",
        "notes": "No execution on parse; safe for untrusted JSON (type errors are the main risk)",
    },
    "logging": {
        "desc": "Flexible logging framework",
        "notes": "Log injection possible if user data is interpolated into log messages without sanitisation",
    },
    "pathlib": {
        "desc": "Object-oriented filesystem paths",
        "notes": "Use .resolve() to canonicalise paths and prevent traversal",
    },
    "pickle": {
        "desc": "Python object serialisation",
        "notes": "NEVER unpickle data from untrusted sources — arbitrary code execution",
    },
    "hashlib": {
        "desc": "Secure hash algorithms (SHA-256, SHA-3, BLAKE2, etc.)",
        "notes": "Avoid MD5 and SHA-1 for security purposes; use SHA-256+ or BLAKE2",
    },
    "hmac": {
        "desc": "Keyed-hash message authentication",
        "notes": "Use hmac.compare_digest() for timing-safe comparison of MAC values",
    },
    "secrets": {
        "desc": "Cryptographically strong random bytes, tokens, passwords",
        "notes": "Preferred over random for security-sensitive values",
    },
    "ssl": {
        "desc": "TLS / SSL wrapper for socket objects",
        "notes": "Use ssl.create_default_context() — do not disable hostname/cert verification",
    },
    "socket": {
        "desc": "Low-level network communication",
        "notes": "Raw socket I/O — validate all input and enforce connection limits",
    },
    "http": {
        "desc": "HTTP client and server primitives",
        "notes": "Prefer higher-level libraries (requests/httpx) with better security defaults",
    },
    "urllib": {
        "desc": "URL parsing, opening, and fetching",
        "notes": "Validate URLs before fetching — SSRF risk if URLs are user-supplied",
    },
    "xml": {
        "desc": "XML parsing (expat, DOM, SAX, ElementTree)",
        "notes": "Use defusedxml for untrusted XML — stdlib xml is vulnerable to XXE by default",
    },
    "html": {
        "desc": "HTML parsing and entity handling",
        "notes": "Use html.escape() when interpolating data into HTML to prevent XSS",
    },
    "sqlite3": {
        "desc": "Lightweight embedded SQL database",
        "notes": "Use parameterized queries (?, :name) — never format user input into SQL strings",
    },
    "tempfile": {
        "desc": "Secure temporary file and directory creation",
        "notes": "Always use NamedTemporaryFile / mkdtemp (secure by design) over manual /tmp paths",
    },
    "shutil": {
        "desc": "High-level file and directory operations",
        "notes": "Validate source/dest paths — traversal risk if user-controlled",
    },
    "argparse": {
        "desc": "Command-line argument parsing",
        "notes": "No specific concerns",
    },
    "datetime": {
        "desc": "Date and time manipulation",
        "notes": "No specific concerns",
    },
    "collections": {
        "desc": "Specialised container datatypes",
        "notes": "No specific concerns",
    },
    "functools": {
        "desc": "Higher-order functions and partial application",
        "notes": "No specific concerns",
    },
    "itertools": {
        "desc": "Efficient iterators and combinatorics",
        "notes": "No specific concerns",
    },
    "typing": {
        "desc": "Type hint support",
        "notes": "No specific concerns",
    },
    "dataclasses": {
        "desc": "Data class decorator and helpers",
        "notes": "No specific concerns",
    },
    "enum": {
        "desc": "Enumeration types",
        "notes": "No specific concerns",
    },
    "abc": {
        "desc": "Abstract base classes",
        "notes": "No specific concerns",
    },
    "io": {
        "desc": "I/O stream abstractions",
        "notes": "No specific concerns",
    },
    "copy": {
        "desc": "Shallow and deep object copying",
        "notes": "deepcopy of untrusted objects can execute __reduce__ methods",
    },
    "threading": {
        "desc": "Thread-based concurrency",
        "notes": "Use threading.Lock or higher-level primitives to prevent race conditions",
    },
    "multiprocessing": {
        "desc": "Process-based parallelism",
        "notes": "Inter-process data serialised via pickle — only share trusted data",
    },
    "concurrent": {
        "desc": "High-level concurrency (ThreadPoolExecutor, ProcessPoolExecutor)",
        "notes": "No specific concerns beyond those of threading/multiprocessing",
    },
    "asyncio": {
        "desc": "Async I/O event loop and coroutines",
        "notes": "No specific concerns",
    },
    "contextlib": {
        "desc": "Utilities for context managers",
        "notes": "No specific concerns",
    },
    "math": {
        "desc": "Mathematical functions",
        "notes": "No specific concerns",
    },
    "random": {
        "desc": "Pseudo-random number generation",
        "notes": "NOT cryptographically secure — use secrets or os.urandom() for security tokens",
    },
    "statistics": {
        "desc": "Statistical functions (mean, stdev, etc.)",
        "notes": "No specific concerns",
    },
    "string": {
        "desc": "Common string constants and helpers",
        "notes": "No specific concerns",
    },
    "struct": {
        "desc": "Binary data packing/unpacking",
        "notes": "Validate sizes from untrusted data before unpacking to avoid buffer overruns",
    },
    "base64": {
        "desc": "Base-64 / Base-32 / Base-16 encoding",
        "notes": "Encoding is not encryption — do not use base64 to obscure sensitive data",
    },
    "binascii": {
        "desc": "Binary-to-ASCII conversions (hex, base64 primitives)",
        "notes": "No specific concerns",
    },
    "uuid": {
        "desc": "RFC 4122 UUID generation",
        "notes": "uuid4() is random (not sequential) — prefer for security tokens",
    },
    "ipaddress": {
        "desc": "IPv4/IPv6 address manipulation",
        "notes": "No specific concerns",
    },
    "csv": {
        "desc": "CSV file reading and writing",
        "notes": "Sanitise cell values before export — leading =, +, -, @ cause CSV injection in Excel",
    },
    "configparser": {
        "desc": ".ini / .cfg configuration file parsing",
        "notes": "No specific concerns",
    },
    "glob": {
        "desc": "Pathname pattern expansion",
        "notes": "No specific concerns",
    },
    "fnmatch": {
        "desc": "Unix shell-style filename matching",
        "notes": "No specific concerns",
    },
    "zipfile": {
        "desc": "ZIP archive reading and writing",
        "notes": "Validate member paths against zip-slip attack before extracting",
    },
    "tarfile": {
        "desc": "TAR archive reading and writing",
        "notes": "Validate member paths (tarfile.extractall() is vulnerable to path traversal)",
    },
    "gzip": {
        "desc": "GZIP compression / decompression",
        "notes": "Apply decompression size limits to prevent decompression bombs",
    },
    "lzma": {
        "desc": "LZMA/XZ compression",
        "notes": "Apply decompression size limits",
    },
    "bz2": {
        "desc": "Bzip2 compression",
        "notes": "Apply decompression size limits",
    },
    "platform": {
        "desc": "Platform identification (OS, Python version)",
        "notes": "No specific concerns",
    },
    "time": {
        "desc": "Time-related functions",
        "notes": "Use time.monotonic() for timing comparisons — time.time() can drift",
    },
    "traceback": {
        "desc": "Exception traceback printing and formatting",
        "notes": "Avoid exposing full tracebacks to end users — they reveal internal paths",
    },
    "warnings": {
        "desc": "Warning control",
        "notes": "No specific concerns",
    },
    "inspect": {
        "desc": "Runtime introspection of objects",
        "notes": "No specific concerns",
    },
    "ast": {
        "desc": "Parse Python source code into an AST",
        "notes": "ast.literal_eval() is safer than eval() for parsing literals",
    },
    "importlib": {
        "desc": "Dynamic module import",
        "notes": "Dynamic import of user-supplied names can load malicious modules",
    },
    "pprint": {
        "desc": "Pretty-printer for Python objects",
        "notes": "No specific concerns",
    },
    "weakref": {
        "desc": "Weak references to objects",
        "notes": "No specific concerns",
    },
}
