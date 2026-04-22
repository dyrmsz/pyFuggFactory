"""Parse requirements.txt into a list of package specifications."""

import re
import sys
from pathlib import Path

# PEP 508 package name pattern
_PKG_NAME_RE = re.compile(
    r'^(?P<name>[A-Za-z0-9]([A-Za-z0-9._-]*[A-Za-z0-9])?)'
    r'(?:\[(?P<extras>[^\]]+)\])?'
    r'(?P<version_spec>[^;#\n]*)?'
    r'(?:;(?P<markers>[^#\n]*))?'
)


def parse_requirements(source, _depth=0):
    """
    Parse a requirements.txt file or stdin ('-').

    Returns (packages, warnings).

    packages is a list of dicts:
        name          -- normalized lowercase name (hyphens, not underscores)
        version_spec  -- raw specifier string e.g. ">=2.28,<3" or ""
        dep_type      -- always "explicit" from this function
        extras        -- extras string or None
        markers       -- environment marker string or None
        raw_line      -- original line from file
        is_vcs        -- True if this is a VCS/URL direct install
    """
    if _depth > 5:
        return [], ["Maximum recursive -r include depth (5) reached"]

    if source == "-":
        content = sys.stdin.read()
        base_dir = Path(".")
    else:
        path = Path(source)
        if not path.exists():
            raise FileNotFoundError(f"Requirements file not found: {source}")
        content = path.read_text(encoding="utf-8", errors="replace")
        base_dir = path.parent

    packages = []
    warnings = []

    for raw_line in content.splitlines():
        line = raw_line.strip()

        if not line or line.startswith("#"):
            continue

        # Strip inline comments
        if " #" in line:
            line = line[: line.index(" #")].strip()

        # -r / --requirement recursive includes
        if line.startswith(("-r ", "--requirement ")):
            ref = line.split(None, 1)[1].strip()
            ref_path = base_dir / ref
            sub_pkgs, sub_warns = parse_requirements(str(ref_path), _depth + 1)
            packages.extend(sub_pkgs)
            warnings.extend(sub_warns)
            continue

        # -c constraints (informational only)
        if line.startswith(("-c ", "--constraint ")):
            continue

        # -e editable installs
        if line.startswith(("-e ", "--editable ")):
            warnings.append(f"Editable install skipped (limited PyPI analysis): {raw_line.strip()}")
            continue

        # pip options (--index-url, --trusted-host, etc.)
        if line.startswith("--"):
            continue

        # Single-dash options that are not -r/-c/-e
        if re.match(r"^-[^rce]", line):
            continue

        # VCS / URL direct installs
        if line.startswith(("http://", "https://", "git+", "hg+", "svn+", "bzr+")):
            warnings.append(
                f"VCS/URL install noted — only limited analysis available: {raw_line.strip()}"
            )
            egg = re.search(r"#egg=([A-Za-z0-9._-]+)", line)
            if egg:
                packages.append(
                    {
                        "name": _normalize_name(egg.group(1)),
                        "version_spec": "",
                        "dep_type": "explicit",
                        "extras": None,
                        "markers": None,
                        "raw_line": raw_line.strip(),
                        "is_vcs": True,
                    }
                )
            continue

        # Standard PEP 508 requirement line
        m = _PKG_NAME_RE.match(line)
        if not m:
            warnings.append(f"Could not parse requirements line: {raw_line.strip()!r}")
            continue

        name = _normalize_name(m.group("name"))
        version_spec = (m.group("version_spec") or "").strip()
        extras = (m.group("extras") or "").strip() or None
        markers = (m.group("markers") or "").strip() or None

        if not name:
            continue

        packages.append(
            {
                "name": name,
                "version_spec": version_spec,
                "dep_type": "explicit",
                "extras": extras,
                "markers": markers,
                "raw_line": raw_line.strip(),
                "is_vcs": False,
            }
        )

    return packages, warnings


def _normalize_name(name: str) -> str:
    """Normalize to lowercase with hyphens (PEP 503 canonical form)."""
    return re.sub(r"[-_.]+", "-", name).lower()


def extract_pinned_version(version_spec: str):
    """Return the pinned version string if spec is ==X.Y.Z, else None."""
    if not version_spec:
        return None
    m = re.match(r"^==\s*([^\s,]+)", version_spec.strip())
    return m.group(1) if m else None


def extract_minimum_version(version_spec: str):
    """Return the lower-bound version if spec has >= or ~=, else None."""
    if not version_spec:
        return None
    m = re.search(r"[>~]=\s*([^\s,]+)", version_spec.strip())
    return m.group(1) if m else None
