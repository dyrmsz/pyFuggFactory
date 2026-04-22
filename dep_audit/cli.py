"""
dep-audit CLI — orchestrates all analysis modules and writes the final report.

Usage
-----
    dep-audit requirements.txt [options]
    python -m dep_audit requirements.txt [options]
    cat requirements.txt | dep-audit - [options]
"""

import argparse
import re
import sys
from pathlib import Path

from dep_audit import __version__
from dep_audit.parser import parse_requirements, extract_pinned_version, extract_minimum_version
from dep_audit.pypi import fetch_package_metadata, resolve_requires_dist
from dep_audit.osv import query_vulnerabilities
from dep_audit.scanner import get_stdlib_module_names, scan_source_directory
from dep_audit.security import derive_security_info, get_source_url
from dep_audit.reporter import generate_markdown_report


# ---------------------------------------------------------------------------
# CLI definition
# ---------------------------------------------------------------------------


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="dep-audit",
        description=(
            "Generate a comprehensive security audit report for all Python "
            "dependencies in a requirements.txt file. "
            "Queries PyPI for metadata and OSV.dev for known CVEs."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples
--------
  dep-audit requirements.txt
  dep-audit requirements.txt --scan-source ./src --output audit.md
  dep-audit requirements.txt --transitive-depth 3 --verbose
  cat requirements.txt | dep-audit - --output report.md
  dep-audit requirements.txt --fail-on-vuln  # exits 1 if any CVEs found
        """,
    )
    p.add_argument(
        "requirements",
        metavar="REQUIREMENTS_FILE",
        help="Path to requirements.txt (or '-' to read from stdin)",
    )
    p.add_argument(
        "--scan-source",
        metavar="DIR",
        help="Scan this directory for Python imports to document stdlib module usage",
    )
    p.add_argument(
        "--output",
        metavar="FILE",
        default="dependency_report.md",
        help="Output file path (default: dependency_report.md)",
    )
    p.add_argument(
        "--transitive-depth",
        metavar="N",
        type=int,
        default=2,
        help="How many levels of transitive dependencies to resolve (default: 2)",
    )
    p.add_argument(
        "--fail-on-vuln",
        action="store_true",
        help="Exit with code 1 if any vulnerabilities are found (useful in CI/CD pipelines)",
    )
    p.add_argument(
        "--no-transitive",
        action="store_true",
        help="Skip transitive dependency resolution (analyse only explicit deps)",
    )
    p.add_argument(
        "--no-vuln-check",
        action="store_true",
        help="Skip OSV.dev vulnerability queries (faster, offline-friendly)",
    )
    p.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Show progress information on stderr",
    )
    p.add_argument(
        "--version",
        action="version",
        version=f"dep-audit {__version__}",
    )
    return p


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------


def main() -> None:
    parser = _build_parser()
    args = parser.parse_args()

    # Verify requests is available (only hard dependency)
    try:
        import requests  # noqa: F401
    except ImportError:
        print(
            "ERROR: The 'requests' library is required.\n"
            "Install it with:  pip install requests",
            file=sys.stderr,
        )
        sys.exit(2)

    # ------------------------------------------------------------------ #
    # Step 1: Parse requirements.txt                                       #
    # ------------------------------------------------------------------ #
    _log(args, "Parsing requirements file...")
    try:
        explicit_pkgs, parse_warnings = parse_requirements(args.requirements)
    except FileNotFoundError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(2)

    if not explicit_pkgs and not parse_warnings:
        print("WARNING: No packages found in the requirements file.", file=sys.stderr)

    for w in parse_warnings:
        print(f"  WARN: {w}", file=sys.stderr)

    _log(args, f"  Found {len(explicit_pkgs)} explicit package(s).")

    # ------------------------------------------------------------------ #
    # Step 2: Fetch PyPI metadata for explicit packages                    #
    # ------------------------------------------------------------------ #
    _log(args, "Fetching PyPI metadata for explicit packages...")
    explicit_meta: dict[str, dict | None] = {}
    for pkg in explicit_pkgs:
        name = pkg["name"]
        if name in explicit_meta:
            continue
        explicit_meta[name] = fetch_package_metadata(name, verbose=args.verbose)

    # ------------------------------------------------------------------ #
    # Step 3: Resolve transitive dependencies                              #
    # ------------------------------------------------------------------ #
    transitive_meta: dict[str, dict | None] = {}

    if not args.no_transitive and args.transitive_depth > 0:
        _log(args, f"Resolving transitive dependencies (depth={args.transitive_depth})...")
        transitive_names = _resolve_transitive(
            explicit_pkgs,
            explicit_meta,
            args.transitive_depth,
            verbose=args.verbose,
        )
        _log(args, f"  Found {len(transitive_names)} transitive package(s).")

        for name in transitive_names:
            if name not in explicit_meta and name not in transitive_meta:
                transitive_meta[name] = fetch_package_metadata(name, verbose=args.verbose)
    else:
        transitive_names = set()

    # ------------------------------------------------------------------ #
    # Step 4: Stdlib source scan (optional)                                #
    # ------------------------------------------------------------------ #
    stdlib_modules: set[str] = set()
    scan_warnings: list[str] = list(parse_warnings)

    if args.scan_source:
        _log(args, f"Scanning source directory: {args.scan_source}")
        stdlib_names = get_stdlib_module_names()
        found, sw = scan_source_directory(args.scan_source, stdlib_names, verbose=args.verbose)
        stdlib_modules = found
        scan_warnings.extend(sw)
        _log(args, f"  Found {len(stdlib_modules)} stdlib module(s) in use.")

    # ------------------------------------------------------------------ #
    # Step 5: Build package entries                                        #
    # ------------------------------------------------------------------ #
    all_packages: list[dict] = []

    # Explicit
    for pkg in explicit_pkgs:
        name = pkg["name"]
        meta = explicit_meta.get(name)
        version_used = _resolve_version_used(pkg, meta)
        entry = _build_package_entry(
            name=name,
            dep_type="explicit",
            version_spec=pkg.get("version_spec", ""),
            version_used=version_used,
            meta=meta,
            is_vcs=pkg.get("is_vcs", False),
            do_vuln_check=not args.no_vuln_check,
            verbose=args.verbose,
        )
        all_packages.append(entry)

    # Transitive
    for name in sorted(transitive_names):
        meta = transitive_meta.get(name)
        version_used = meta.get("latest_version", "Unknown") if meta else "Unknown"
        entry = _build_package_entry(
            name=name,
            dep_type="transitive",
            version_spec="",
            version_used=version_used,
            meta=meta,
            is_vcs=False,
            do_vuln_check=not args.no_vuln_check,
            verbose=args.verbose,
        )
        all_packages.append(entry)

    # Stdlib
    for mod in sorted(stdlib_modules):
        all_packages.append(
            {
                "name": mod,
                "dep_type": "stdlib",
                "version_used": f"Python {sys.version_info.major}.{sys.version_info.minor}",
                "version_spec": "",
                "latest_version": "",
                "is_outdated": False,
                "is_vcs": False,
                "summary": "",
                "description": "",
                "license": "PSF-2.0",
                "author": "Python Software Foundation",
                "pypi_url": f"https://docs.python.org/3/library/{mod}.html",
                "source_url": "https://github.com/python/cpython",
                "requires_python": "",
                "last_release_date": "N/A",
                "last_version": "",
                "releases_last_12mo": None,
                "avg_days_between_releases": None,
                "estimated_next_release": "N/A",
                "maintenance_status": "active",
                "vulnerabilities": [],
                "use_cases": [],
                "security_capabilities": [],
                "security_risks": [],
                "fedramp_notes": "",
            }
        )

    # ------------------------------------------------------------------ #
    # Step 6: Generate Markdown report                                     #
    # ------------------------------------------------------------------ #
    _log(args, "Generating Markdown report...")
    source_label = args.requirements if args.requirements != "-" else "stdin"
    report_md = generate_markdown_report(all_packages, source_label, scan_warnings)

    output_path = Path(args.output)
    output_path.write_text(report_md, encoding="utf-8")
    print(f"Report written to: {output_path.resolve()}", file=sys.stderr)

    # ------------------------------------------------------------------ #
    # Step 7: Summary + exit code                                          #
    # ------------------------------------------------------------------ #
    vuln_count = sum(len(p.get("vulnerabilities", [])) for p in all_packages)
    pkgs_with_vulns = [p for p in all_packages if p.get("vulnerabilities")]

    print(
        f"\n{'='*60}\n"
        f"dep-audit complete\n"
        f"  Total packages documented : {len(all_packages)}\n"
        f"  Known vulnerability entries: {vuln_count}\n"
        f"  Packages with CVEs         : {len(pkgs_with_vulns)}\n"
        f"{'='*60}",
        file=sys.stderr,
    )

    if pkgs_with_vulns:
        print("\nPackages requiring immediate attention:", file=sys.stderr)
        for p in pkgs_with_vulns:
            n = len(p["vulnerabilities"])
            print(f"  ⚠  {p['name']} ({p.get('version_used','?')}) — {n} vuln(s)", file=sys.stderr)

    if args.fail_on_vuln and pkgs_with_vulns:
        print(
            "\nExiting with code 1 (--fail-on-vuln is set and vulnerabilities were found).",
            file=sys.stderr,
        )
        sys.exit(1)


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _resolve_version_used(pkg: dict, meta: dict | None) -> str:
    """
    Determine the best single version string to represent 'the version in use'.
    Prefers an exact pin (==X.Y.Z), falls back to lower bound, then latest on PyPI.
    """
    pinned = extract_pinned_version(pkg.get("version_spec", ""))
    if pinned:
        return pinned
    lower = extract_minimum_version(pkg.get("version_spec", ""))
    if lower:
        return f">={lower}"
    if meta and meta.get("latest_version") not in (None, "Unknown", ""):
        return meta["latest_version"]
    return pkg.get("version_spec") or "unspecified"


def _resolve_transitive(
    explicit_pkgs: list[dict],
    explicit_meta: dict,
    max_depth: int,
    verbose: bool,
) -> set[str]:
    """BFS transitive dependency resolution via PyPI requires_dist."""
    explicit_names = {p["name"] for p in explicit_pkgs}
    visited: set[str] = set(explicit_names)
    queue: list[tuple[str, int]] = []

    # Seed the queue from explicit packages
    for name, meta in explicit_meta.items():
        if meta:
            for dep_name in resolve_requires_dist(meta.get("requires_dist", [])):
                if dep_name not in visited:
                    queue.append((dep_name, 1))
                    visited.add(dep_name)

    transitive: set[str] = set()

    while queue:
        name, depth = queue.pop(0)
        transitive.add(name)

        if depth >= max_depth:
            continue

        meta = fetch_package_metadata(name, verbose=verbose)
        if not meta:
            continue

        for dep_name in resolve_requires_dist(meta.get("requires_dist", [])):
            if dep_name not in visited:
                visited.add(dep_name)
                queue.append((dep_name, depth + 1))

    return transitive - explicit_names  # don't double-report explicit ones


def _build_package_entry(
    name: str,
    dep_type: str,
    version_spec: str,
    version_used: str,
    meta: dict | None,
    is_vcs: bool,
    do_vuln_check: bool,
    verbose: bool,
) -> dict:
    """Assemble the full data dict for one package."""
    # Vulnerability check
    vulns: list[dict] = []
    if do_vuln_check and not is_vcs and meta:
        raw_version = _strip_spec_prefix(version_used)
        if raw_version and raw_version not in ("unspecified", "Unknown", ""):
            vulns = query_vulnerabilities(name, raw_version, verbose=verbose)

    # Security analysis
    sec = derive_security_info(name, meta or {}, vulns)

    # Outdated check
    latest = (meta or {}).get("latest_version", "Unknown")
    is_outdated = _is_outdated(version_used, latest)

    source_url = get_source_url(
        (meta or {}).get("project_urls", {}),
        (meta or {}).get("home_page", ""),
    )

    return {
        "name": (meta or {}).get("name", name),
        "dep_type": dep_type,
        "version_spec": version_spec,
        "version_used": version_used,
        "latest_version": latest,
        "is_outdated": is_outdated,
        "is_vcs": is_vcs,
        "summary": (meta or {}).get("summary", ""),
        "description": (meta or {}).get("description", ""),
        "license": (meta or {}).get("license", "Unknown"),
        "author": (meta or {}).get("author", "Unknown"),
        "pypi_url": (meta or {}).get("pypi_url", f"https://pypi.org/project/{name}/"),
        "source_url": source_url,
        "requires_python": (meta or {}).get("requires_python", ""),
        "last_release_date": (meta or {}).get("last_release_date", "Unknown"),
        "last_version": (meta or {}).get("last_version", "Unknown"),
        "releases_last_12mo": (meta or {}).get("releases_last_12mo", 0),
        "avg_days_between_releases": (meta or {}).get("avg_days_between_releases"),
        "estimated_next_release": (meta or {}).get("estimated_next_release", "Unknown"),
        "maintenance_status": (meta or {}).get("maintenance_status", "unknown"),
        "vulnerabilities": vulns,
        **sec,
    }


def _strip_spec_prefix(version_str: str) -> str:
    """Remove >=, ==, ~= prefixes to get a bare version number."""
    return re.sub(r"^[><=!~^]+", "", version_str).strip()


def _is_outdated(version_used: str, latest: str) -> bool:
    """
    True if version_used appears to be strictly less than latest.
    Uses a simple tuple comparison on numeric segments — good enough for semver.
    """
    if not version_used or not latest or latest == "Unknown":
        return False
    used_bare = _strip_spec_prefix(version_used)
    if not used_bare or used_bare in ("unspecified", "Unknown"):
        return False
    try:
        used_t = _version_tuple(used_bare)
        latest_t = _version_tuple(latest)
        return used_t < latest_t
    except Exception:
        return False


def _version_tuple(v: str) -> tuple:
    """Convert 'X.Y.Z' to (X, Y, Z) for numeric comparison."""
    parts = []
    for seg in v.split(".")[:4]:
        m = re.match(r"^\d+", seg)
        parts.append(int(m.group()) if m else 0)
    return tuple(parts)


def _log(args, message: str) -> None:
    if args.verbose:
        print(message, file=sys.stderr, flush=True)
