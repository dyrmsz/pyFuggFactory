# dep-audit — Python Dependency Security Audit Tool

A compliance-grade documentation and security audit tool for Python projects.
Feed it a `requirements.txt`; get back a thorough Markdown report covering
every library — explicit, transitive, and stdlib — with use-case descriptions,
security analysis, CVE data, and FedRAMP-relevant guidance.

Built for regulated environments (FedRAMP, FISMA, SOC 2) where a complete
software inventory is a compliance requirement.

---

## What it produces

For every package in scope the report includes:

| Field | Source |
|-------|--------|
| Name, pinned version, latest version | `requirements.txt` + PyPI |
| Short + long description | PyPI metadata |
| Use cases | PyPI classifiers + keyword analysis |
| Security capabilities | Curated profiles + classifiers |
| Security risks | Curated profiles + keyword analysis |
| FedRAMP compliance notes | Curated profiles |
| License | PyPI |
| Last release date | PyPI release history |
| Estimated next release | Extrapolated from release cadence |
| Known CVEs / vulnerabilities | [OSV.dev](https://osv.dev) (free, no key required) |
| Maintenance status (active / maintained / low-activity / inactive) | PyPI release history |
| Source repository URL | PyPI project URLs |

Stdlib modules (os, sys, json, datetime, …) get their own section with
per-module security notes.

---

## Installation

```bash
# From the repo root
pip install .

# Or install the single dependency and run directly
pip install requests
python -m dep_audit requirements.txt
```

---

## Usage

```
dep-audit REQUIREMENTS_FILE [options]

Positional arguments:
  REQUIREMENTS_FILE     Path to requirements.txt  (use '-' for stdin)

Options:
  --scan-source DIR     Scan this directory for Python source files
                        to detect stdlib module usage
  --output FILE         Output file (default: dependency_report.md)
  --transitive-depth N  Levels of transitive deps to resolve (default: 2)
  --no-transitive       Skip transitive dependency resolution
  --no-vuln-check       Skip OSV.dev vulnerability queries (faster, offline)
  --fail-on-vuln        Exit with code 1 if any CVEs are found (CI/CD gate)
  --verbose, -v         Show progress on stderr
  --version             Show version and exit
```

### Common examples

```bash
# Basic audit
dep-audit requirements.txt

# Full audit with source scan and verbose output
dep-audit requirements.txt --scan-source ./src --verbose

# Save report to a specific path
dep-audit requirements.txt --output reports/audit_2026_Q2.md

# CI/CD gate — fails the build if any CVEs are present
dep-audit requirements.txt --fail-on-vuln

# Read from stdin (works in pipelines)
cat requirements.txt | dep-audit - --output report.md

# Faster run without transitive resolution or CVE checks
dep-audit requirements.txt --no-transitive --no-vuln-check
```

---

## Output structure

```
dependency_report.md
│
├── Executive Summary         (counts: packages, CVEs, outdated, inactive)
├── Vulnerability Alerts      (table — only present when CVEs found)
├── Outdated Packages         (table — only present when updates available)
│
├── Explicit Dependencies     (one section per package in requirements.txt)
│   └── per-package block:
│       ├── Metadata          (type, license, maintenance status, URLs)
│       ├── Description       (summary + long description)
│       ├── Use cases
│       ├── Security capabilities
│       ├── Security risks
│       ├── FedRAMP notes
│       ├── Release timeline  (last release, cadence, estimated next)
│       └── Vulnerability detail (CVE IDs, severity, links)
│
├── Transitive Dependencies   (same per-package blocks)
│
├── Standard Library Modules  (table: module, description, security notes)
│
└── Parse / Scan Warnings     (anything skipped or unparseable)
```

---

## Requirements for the tool itself

| Package | Version | Why |
|---------|---------|-----|
| requests | >=2.28 | PyPI and OSV.dev API calls |
| Python | >=3.8 | Type annotations and stdlib features |

That's it. No heavy framework dependencies.

---

## How transitive resolution works

The tool uses PyPI's `requires_dist` field on each package to resolve the
dependency graph up to `--transitive-depth` levels deep (default: 2).
This is done at analysis time via the PyPI JSON API — no local `pip install`
is required.

Note: conditional requirements (`;python_version...`, extras) are included
regardless of your environment so the inventory is exhaustive.

---

## Vulnerability data

CVE and security advisory data comes from [OSV.dev](https://osv.dev), the
Google Open Source Vulnerability database. It aggregates advisories from
GitHub Advisory Database, PyPA Advisory Database, NIST NVD, and others.

The tool queries `https://api.osv.dev/v1/query` for each package at its
resolved version. No API key is required. Data is fetched at run time —
re-run the tool to pick up newly published advisories.

---

## FedRAMP compliance context

Under FedRAMP and FISMA controls (CM-8, SA-10, SR-3) organisations must
maintain a complete inventory of all software components. This tool directly
supports that requirement by:

- Documenting the full dependency graph (not just `requirements.txt`)
- Including stdlib modules (often overlooked but subject to Python CVEs)
- Surfacing known CVEs with severity and links to advisory databases
- Providing FedRAMP-specific guidance per library
- Producing a point-in-time report suitable for inclusion in a System
  Security Plan (SSP) or Continuous Monitoring artefacts

Pair this tool with a private package mirror (Artifactory, Nexus) and
`pip install --require-hashes` to enforce supply-chain integrity.

---

## Moving this tool to its own repository

When you're ready to promote this to a standalone repo:

1. Copy the `dep_audit/` directory and `pyproject.toml` to the new repo root.
2. Copy `README_AUDIT.md` → `README.md` in the new repo.
3. `git init && git add . && git commit -m "Initial dep-audit release"`
4. Push to your organisation's internal git host.
5. Publish to your private PyPI mirror if desired.

---

*dep-audit v1.0.0 — Aidvantage / Maximus*
