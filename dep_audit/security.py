"""
Derive security capabilities, risks, use cases, and FedRAMP guidance
from PyPI metadata and OSV vulnerability data.

Curated profiles cover the 20+ most common packages; all others receive
classifier- and keyword-based analysis.
"""

import re

# ---------------------------------------------------------------------------
# Curated hand-written profiles for well-known packages
# ---------------------------------------------------------------------------

_KNOWN_PROFILES: dict[str, dict] = {
    "requests": {
        "capabilities": [
            "HTTPS / TLS with certificate verification enabled by default",
            "Built-in authentication helpers (Basic, Digest, Bearer tokens)",
            "Session management, cookie handling, and connection pooling",
        ],
        "risks": [
            "SSRF if URLs are assembled from user-supplied input without validation",
            "Certificate verification can be disabled (verify=False) — never do this in production",
            "Sensitive headers (Authorization, cookies) may appear in debug logs",
        ],
        "fedramp_notes": (
            "Ensure verify=True at all times (it is the default, but audit call sites). "
            "Use HTTPS endpoints only. Avoid logging request/response bodies containing PII "
            "or authentication credentials. Consider pinning CA bundles for high-assurance "
            "internal services."
        ),
    },
    "urllib3": {
        "capabilities": [
            "Connection pooling for efficient HTTPS with keep-alive",
            "TLS/SSL certificate verification and SNI support",
            "Configurable retry logic with backoff",
        ],
        "risks": [
            "Underlying HTTP engine shared by many libraries — SSRF applies transitively",
            "Proxy configurations may leak credentials if not managed carefully",
        ],
        "fedramp_notes": (
            "Direct dependency of requests. Ensure TLS verification is not disabled at "
            "any layer. Audit proxy credentials exposure in logging configurations."
        ),
    },
    "cryptography": {
        "capabilities": [
            "NIST-approved symmetric (AES-GCM, ChaCha20-Poly1305) and asymmetric (RSA, EC) primitives",
            "X.509 certificate parsing, generation, and validation",
            "Key derivation: PBKDF2, HKDF, Scrypt — FIPS 140-2 compliant options available",
            "Hazmat (low-level) and Fernet (high-level) APIs",
        ],
        "risks": [
            "Incorrect use of hazmat primitives introduces serious vulnerabilities",
            "Nonce reuse with AES-GCM leads to full key recovery",
            "Key material storage and rotation is the developer's responsibility",
        ],
        "fedramp_notes": (
            "Use FIPS-approved algorithms: AES-256, SHA-256+, RSA-2048+, ECDSA P-256+. "
            "Avoid DES, 3DES, RC4, MD5, SHA-1 for new code. "
            "Store keys in an approved KMS (AWS KMS, HashiCorp Vault, HSM). "
            "For FIPS 140-2 validation, link against an approved OpenSSL FIPS module."
        ),
    },
    "paramiko": {
        "capabilities": [
            "SSHv2 client and server implementation",
            "SFTP for secure file transfer over SSH",
            "Public key and certificate-based authentication",
        ],
        "risks": [
            "AutoAddPolicy disables host key verification — exposes MITM attacks",
            "Improperly stored private keys may be exfiltrated",
            "SFTP paths from user input can enable path traversal",
        ],
        "fedramp_notes": (
            "Always use RejectPolicy or verify host keys against a known_hosts file. "
            "Never use AutoAddPolicy in production. "
            "Prefer certificate-based authentication over passwords. "
            "Audit SFTP path handling for traversal issues."
        ),
    },
    "pyyaml": {
        "capabilities": [
            "YAML serialization and deserialization for configuration files",
        ],
        "risks": [
            "CRITICAL: yaml.load() with Loader=None executes arbitrary Python from untrusted YAML",
            "Always use yaml.safe_load() or yaml.load(stream, Loader=yaml.SafeLoader)",
            "YAML anchors/aliases allow 'billion laughs' DoS via deeply nested structures",
        ],
        "fedramp_notes": (
            "Mandate yaml.safe_load() org-wide. yaml.load() is a code-execution vector. "
            "Add a linting rule that flags yaml.load() without an explicit SafeLoader. "
            "Consider stricter alternatives like strictyaml or ruamel.yaml."
        ),
    },
    "pillow": {
        "capabilities": [
            "Image format conversion and manipulation (JPEG, PNG, GIF, TIFF, WebP, …)",
            "Drawing, compositing, and text rendering on images",
        ],
        "risks": [
            "Long history of CVEs in image format parsers — update frequently",
            "Decompression bombs (huge decompressed size) cause OOM — set Image.MAX_IMAGE_PIXELS",
            "Processing untrusted uploads in vulnerable versions can lead to RCE",
        ],
        "fedramp_notes": (
            "Pin to latest patched version; Pillow issues frequent security releases. "
            "Set Image.MAX_IMAGE_PIXELS = 50_000_000 (or lower) to limit bomb risk. "
            "Validate image MIME type and file magic bytes before processing uploads."
        ),
    },
    "sqlalchemy": {
        "capabilities": [
            "Parameterized ORM queries prevent SQL injection by default",
            "Connection pooling with configurable limits and timeouts",
            "Supports SSL/TLS encrypted database connections",
        ],
        "risks": [
            "text() with Python string formatting bypasses injection protection",
            "Connection strings containing credentials must not be hardcoded",
            "Improper session scoping may leak data between concurrent requests",
        ],
        "fedramp_notes": (
            "Use ORM queries or bindparam() — never f-strings inside text(). "
            "Load credentials from environment variables, not source code. "
            "Enable TLS for database connections (PostgreSQL: sslmode=require)."
        ),
    },
    "boto3": {
        "capabilities": [
            "AWS SDK — authentication via IAM roles, STS, or access keys",
            "AWS Signature Version 4 for request signing",
            "Compatible with AWS GovCloud (us-gov-west-1, us-gov-east-1) — FedRAMP authorized",
        ],
        "risks": [
            "Long-term IAM access keys in environment or code are high-value targets",
            "Overly permissive IAM policies violate least-privilege principle",
            "API calls and responses may inadvertently capture PII in logs",
        ],
        "fedramp_notes": (
            "Use IAM instance profiles or task roles — avoid long-term access keys. "
            "Apply least-privilege IAM policies (deny by default). "
            "Enable CloudTrail for audit logging of all API calls. "
            "Use GovCloud regions for FedRAMP High workloads. "
            "Enable S3 server-side encryption (SSE-S3 or SSE-KMS) and block public access."
        ),
    },
    "django": {
        "capabilities": [
            "Built-in CSRF protection via middleware and token validation",
            "SQL injection protection via ORM parameterization",
            "XSS mitigation through template auto-escaping",
            "PBKDF2-SHA256 password hashing by default",
            "Security headers middleware: HSTS, X-Frame-Options, X-Content-Type-Options",
        ],
        "risks": [
            "DEBUG=True in production exposes stack traces, settings, and SQL",
            "SECRET_KEY exposure allows session forgery and CSRF bypass",
            "ALLOWED_HOSTS misconfiguration allows HTTP Host header injection",
            "Raw SQL bypasses ORM protections",
        ],
        "fedramp_notes": (
            "Set DEBUG=False in production. Store SECRET_KEY in an environment variable "
            "or secrets manager — rotate it if ever exposed. "
            "Configure ALLOWED_HOSTS strictly. Enable SecurityMiddleware. "
            "Use Django's built-in auth framework rather than custom implementations."
        ),
    },
    "flask": {
        "capabilities": [
            "WSGI micro-framework — lightweight and composable",
            "Signed cookie sessions (requires strong SECRET_KEY)",
            "Extensible with Flask-Login, Flask-WTF, Flask-Talisman",
        ],
        "risks": [
            "No built-in CSRF protection — requires Flask-WTF or equivalent",
            "debug=True enables Werkzeug's interactive debugger — RCE in production",
            "Weak or hardcoded SECRET_KEY allows session cookie forgery",
            "Jinja2 SSTI if user input is rendered as template source",
        ],
        "fedramp_notes": (
            "Never run with debug=True in production. "
            "Use Flask-Talisman for HTTPS redirect and security headers. "
            "Use Flask-WTF for CSRF protection. "
            "Keep SECRET_KEY in an environment variable — treat it like a password."
        ),
    },
    "pandas": {
        "capabilities": [
            "High-performance tabular data manipulation and analysis",
            "Reads from diverse sources: CSV, Parquet, SQL, HDF5, Excel",
        ],
        "risks": [
            "DataFrame.eval() and DataFrame.query() can execute arbitrary expressions",
            "read_pickle() / to_pickle() — never unpickle untrusted data (RCE)",
            "CSV export can create injection risk if data contains formula prefixes (=, +, @)",
        ],
        "fedramp_notes": (
            "Avoid DataFrame.eval() with user-supplied expressions. "
            "Use pickle only for internal, trusted data interchange. "
            "Sanitize exported CSV values if used in Excel (escape leading =, +, -, @). "
            "Be mindful of PII in DataFrames — minimize retention in memory."
        ),
    },
    "numpy": {
        "capabilities": [
            "High-performance N-dimensional arrays with C-backed operations",
            "Foundation for scientific Python ecosystem",
        ],
        "risks": [
            "numpy.load(file, allow_pickle=True) can execute arbitrary code from untrusted .npy files",
            "Integer overflow in array indexing for very large data — subtle bugs",
        ],
        "fedramp_notes": (
            "Use numpy.load() with allow_pickle=False (the default since NumPy 1.16.3). "
            "Load .npy / .npz files only from trusted internal sources."
        ),
    },
    "fastapi": {
        "capabilities": [
            "Automatic request validation via Pydantic (input boundary enforcement)",
            "OAuth2, API key, and JWT authentication utilities built in",
            "HTTPS enforced through ASGI server (Uvicorn/Hypercorn) configuration",
            "Automatic OpenAPI documentation reduces miscommunication about contracts",
        ],
        "risks": [
            "Default CORS settings (allow_origins=['*']) are dangerously permissive",
            "JWT validation requires careful audience, issuer, and expiration checks",
            "File upload endpoints need explicit size limits and type validation",
        ],
        "fedramp_notes": (
            "Configure CORS with an explicit allowlist of origins. "
            "Use HTTPSRedirectMiddleware and TrustedHostMiddleware. "
            "Validate JWT claims: aud, iss, exp, nbf. "
            "Set file upload size limits via Starlette's MAX_UPLOAD_SIZE or Nginx."
        ),
    },
    "lxml": {
        "capabilities": [
            "Fast XML and HTML parsing with schema (DTD, RelaxNG, XSD) validation",
            "XPath and XSLT processing",
            "Encoding detection and Unicode handling",
        ],
        "risks": [
            "XXE (XML External Entity) injection if DTD resolution is not disabled",
            "XPath injection when user input is embedded in XPath expressions",
            "Billion laughs entity expansion DoS without proper limits",
        ],
        "fedramp_notes": (
            "Disable external entity resolution: "
            "XMLParser(resolve_entities=False, no_network=True). "
            "Use the defusedxml library as a safe wrapper for untrusted XML input. "
            "Never embed user input directly into XPath strings."
        ),
    },
    "celery": {
        "capabilities": [
            "Distributed task queue supporting Redis, RabbitMQ, SQS, and others",
            "Task result encryption supported via kombu",
            "Rate limiting and retry logic with exponential backoff",
        ],
        "risks": [
            "Pickle task serializer enables arbitrary code execution via malicious messages",
            "Broker connection strings often contain credentials",
            "Celery Flower dashboard exposes task history and must be access-controlled",
        ],
        "fedramp_notes": (
            "Set task_serializer='json' and accept_content=['json']. "
            "Never use pickle serializer. "
            "Load broker credentials from environment variables or a secrets manager. "
            "Put Flower behind an authenticated reverse proxy."
        ),
    },
    "psycopg2": {
        "capabilities": [
            "PostgreSQL adapter with parameterized query support",
            "SSL/TLS encrypted database connections",
            "COPY command for efficient bulk data loading",
        ],
        "risks": [
            "String-formatted SQL queries bypass parameterization and allow injection",
            "Connection strings containing credentials should not be hardcoded",
        ],
        "fedramp_notes": (
            "Always use cursor.execute(sql, params) — never format user input into SQL. "
            "Set sslmode='require' or 'verify-full' for production database connections. "
            "Store credentials in environment variables."
        ),
    },
    "jinja2": {
        "capabilities": [
            "Template auto-escaping prevents XSS in HTML output (when enabled)",
            "Sandboxed environment for partially untrusted templates",
        ],
        "risks": [
            "Server-Side Template Injection (SSTI) if user input is rendered as template source",
            "Auto-escaping must be explicitly enabled; it is not the default for all environments",
            "Sandbox is not a hard security boundary for truly adversarial templates",
        ],
        "fedramp_notes": (
            "Enable autoescape=True for HTML/XML output. "
            "Never pass user-controlled strings to render_template_string(). "
            "Code reviews should flag any Template(user_input) patterns."
        ),
    },
    "httpx": {
        "capabilities": [
            "HTTP/1.1 and HTTP/2 with TLS verification enabled by default",
            "Async and sync APIs for high-throughput pipeline use",
            "Timeout enforcement out-of-the-box",
        ],
        "risks": [
            "SSRF if request URLs are assembled from user input without validation",
            "verify=False disables certificate validation — never in production",
        ],
        "fedramp_notes": (
            "Same guidance as requests — verify=True is the default, keep it that way. "
            "Validate and allowlist URLs before making requests. Use HTTPS only."
        ),
    },
    "pydantic": {
        "capabilities": [
            "Runtime type enforcement and input validation at API boundaries",
            "SecretStr type hides sensitive values from repr/logging",
            "JSON schema generation aids contract documentation",
        ],
        "risks": [
            "model.from_orm() with deeply nested untrusted data may have unexpected behaviour",
            "Secrets will appear in logs if SecretStr is not used for sensitive fields",
        ],
        "fedramp_notes": (
            "Use SecretStr for all password/token/API-key fields to prevent logging. "
            "Pydantic at API boundaries significantly reduces injection and type-coercion risks."
        ),
    },
    "certifi": {
        "capabilities": [
            "Mozilla's curated CA certificate bundle for HTTPS verification",
            "Kept updated as CAs are added or revoked",
        ],
        "risks": [
            "Must be kept updated; stale bundles miss newly added or revoked CAs",
        ],
        "fedramp_notes": (
            "Keep certifi pinned to a recent release. "
            "For internal PKI, supplement with your organisation's root CA if needed."
        ),
    },
    "setuptools": {
        "capabilities": ["Python package build and distribution toolchain"],
        "risks": [
            "Older versions had path-traversal and zip-slip vulnerabilities",
            "setup.py runs arbitrary code at install time",
        ],
        "fedramp_notes": (
            "Keep updated. Prefer pyproject.toml builds over legacy setup.py. "
            "Use --require-hashes when installing from a requirements file."
        ),
    },
    "wheel": {
        "capabilities": ["Binary Python package distribution format"],
        "risks": ["Wheel packages execute arbitrary code at install time"],
        "fedramp_notes": (
            "Use trusted package indexes. Verify hashes with pip --require-hashes. "
            "Consider running a private mirror (Artifactory, Nexus) for supply-chain control."
        ),
    },
    "pygame": {
        "capabilities": [
            "2D game development: display, input, audio, image, font subsystems",
        ],
        "risks": [
            "Loading untrusted image or audio files could trigger format-parser vulnerabilities",
            "Network capabilities exist but are rarely used in typical game code",
        ],
        "fedramp_notes": (
            "Generally low risk for game/learning applications. "
            "If accepting user-supplied assets, validate file type via magic bytes."
        ),
    },
    "aiohttp": {
        "capabilities": [
            "Async HTTP client and server with TLS support",
            "WebSocket support",
        ],
        "risks": [
            "SSRF if client URLs are user-controlled",
            "Server-side: CSRF protection must be implemented manually",
            "SSL verification can be disabled with ssl=False — never do this in production",
        ],
        "fedramp_notes": (
            "Never set ssl=False. Validate all outbound URLs. "
            "Add CSRF middleware for server applications handling state-changing requests."
        ),
    },
    "PyJWT": {
        "capabilities": [
            "JSON Web Token encoding and decoding",
            "Supports RS256, ES256, HS256, and other JOSE algorithms",
        ],
        "risks": [
            'Accepting "alg=none" allows forged tokens if not explicitly rejected',
            "HS256 secret must be long and random — dictionary attacks on weak secrets",
            "Clock skew between services can cause valid tokens to be rejected or forged",
        ],
        "fedramp_notes": (
            'Explicitly specify the algorithms list: decode(token, key, algorithms=["RS256"]). '
            "This prevents alg:none and algorithm-confusion attacks. "
            "Validate aud, iss, and exp claims. "
            "Use RS256 (asymmetric) rather than HS256 for distributed services."
        ),
    },
    "pyjwt": {  # lowercase variant
        "capabilities": [
            "JSON Web Token encoding and decoding",
            "Supports RS256, ES256, HS256, and other JOSE algorithms",
        ],
        "risks": [
            'Accepting "alg=none" allows forged tokens if not explicitly rejected',
            "HS256 secret must be long and random — dictionary attacks on weak secrets",
        ],
        "fedramp_notes": (
            'Specify algorithms explicitly: decode(token, key, algorithms=["RS256"]). '
            "Validate aud, iss, and exp. Prefer asymmetric RS256 for distributed systems."
        ),
    },
}

# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def derive_security_info(
    name_normalized: str,
    pypi_data: dict,
    vulnerabilities: list[dict],
) -> dict:
    """
    Return a dict with keys: use_cases, security_capabilities,
    security_risks, fedramp_notes.

    Prefers hand-curated profiles; falls back to classifier/keyword analysis.
    """
    profile = _KNOWN_PROFILES.get(name_normalized, {})

    capabilities = list(profile.get("capabilities", []))
    risks = list(profile.get("risks", []))
    fedramp_notes = profile.get("fedramp_notes", "")

    classifiers = pypi_data.get("classifiers", []) if pypi_data else []
    summary = pypi_data.get("summary", "") if pypi_data else ""
    description = pypi_data.get("description", "") if pypi_data else ""
    text = (summary + " " + description).lower()

    if not capabilities:
        capabilities = _capabilities_from_signals(classifiers, text)
    if not risks:
        risks = _risks_from_signals(name_normalized, classifiers, text)

    # Append live CVE risk note
    if vulnerabilities:
        n = len(vulnerabilities)
        ids = ", ".join(
            (v["cve_ids"][0] if v["cve_ids"] else v["id"]) for v in vulnerabilities[:3]
        )
        suffix = "…" if n > 3 else ""
        risks.append(
            f"Has {n} known vulnerabilit{'y' if n==1 else 'ies'} in this version "
            f"({ids}{suffix}) — update immediately"
        )

    if not fedramp_notes:
        fedramp_notes = _generic_fedramp_notes(classifiers, text, vulnerabilities)

    use_cases = _use_cases_from_signals(classifiers, text)

    return {
        "use_cases": use_cases,
        "security_capabilities": capabilities,
        "security_risks": risks,
        "fedramp_notes": fedramp_notes,
    }


def get_source_url(project_urls: dict, home_page: str) -> str:
    """Extract source repository URL from PyPI project_urls dict."""
    for key in ("Source", "Source Code", "Repository", "GitHub", "GitLab", "Code", "Homepage"):
        for k, v in (project_urls or {}).items():
            if key.lower() in k.lower() and v:
                return v
    return home_page or ""


# ---------------------------------------------------------------------------
# Classifier / keyword analysis helpers
# ---------------------------------------------------------------------------


def _capabilities_from_signals(classifiers: list, text: str) -> list:
    caps = []
    ctext = " ".join(classifiers).lower()

    _cond(caps, "Security or cryptography functionality", "security" in ctext)
    _cond(caps, "SSL / TLS encrypted connections", any(k in text for k in ("ssl", "tls", "https")))
    _cond(caps, "Authentication support", any(k in text for k in ("authentication", "oauth", "jwt", "saml")))
    _cond(caps, "Data encryption / decryption", any(k in text for k in ("encrypt", "decrypt", "aes", "rsa")))
    _cond(caps, "Hashing and integrity verification", any(k in text for k in ("hash", "checksum", "digest", "hmac")))
    _cond(caps, "Structured logging / audit trails", any(k in text for k in ("logging", "audit", "structured")))
    _cond(caps, "Data compression", any(k in text for k in ("compress", "gzip", "zlib", "bz2", "lzma")))
    _cond(caps, "Input validation", any(k in text for k in ("validat", "schema", "pydantic")))
    _cond(caps, "Asynchronous I/O", any(k in text for k in ("async", "asyncio", "aiohttp", "trio")))
    _cond(caps, "Database access", any(k in text for k in ("database", "sql", "orm", "postgresql", "mysql")))
    _cond(caps, "HTTP client / REST", any(k in text for k in ("http client", "rest", "requests")))

    return caps if caps else ["General-purpose Python library"]


def _risks_from_signals(name: str, classifiers: list, text: str) -> list:
    risks = []

    _cond(risks, "Performs network I/O — potential SSRF surface if URLs are user-controlled",
          any(k in text for k in ("http", "socket", "network", "request", "connect", "ftp", "smtp", "websocket")))
    _cond(risks, "Deserialization of data — unsafe for untrusted input (possible RCE)",
          any(k in text for k in ("deserializ", "unpickl", "unmarshal")))
    _cond(risks, "YAML loading — use yaml.safe_load(), never yaml.load() with untrusted data",
          "yaml" in name or "yaml" in text)
    _cond(risks, "Pickle deserialization — never unpickle data from untrusted sources (arbitrary RCE)",
          "pickle" in name or ("pickle" in text and "unpickl" not in text))
    _cond(risks, "Executes external processes — command injection risk if inputs are user-controlled",
          any(k in text for k in ("subprocess", "shell", "exec(", "command", "popen")))
    _cond(risks, "XML parsing — disable DTD / XXE (external entity) processing for untrusted input",
          "xml" in name or "xml" in text)
    _cond(risks, "Web serving — requires CSRF protection, input validation, and security headers",
          any(k in text for k in ("web framework", "wsgi", "asgi", "http server", "web server")))
    _cond(risks, "Database access — use parameterized queries to prevent SQL injection",
          any(k in text for k in ("sql", "database", "query", "orm")))
    _cond(risks, "Template rendering — prevent SSTI by never passing user input as template source",
          any(k in text for k in ("template", "jinja", "mako", "chameleon")))
    _cond(risks, "File system operations — validate paths to prevent directory traversal",
          any(k in text for k in ("file upload", "file read", "open file", "path")))

    return risks if risks else ["Review vendor security advisories for this package"]


def _generic_fedramp_notes(classifiers: list, text: str, vulns: list) -> str:
    if vulns:
        return (
            "ATTENTION: This version has known vulnerabilities. "
            "Update to the latest patched release before deploying in FedRAMP environments."
        )
    if any(k in text for k in ("encrypt", "crypto", "ssl", "tls", "hash", "sign", "certificate")):
        return (
            "Use FIPS 140-2 / 140-3 validated algorithms where required (AES-256, SHA-256+, "
            "RSA-2048+). Consult NIST SP 800-series guidance for algorithm selection."
        )
    if any(k in text for k in ("http", "network", "request", "api", "socket")):
        return (
            "Ensure all connections use TLS 1.2 or higher. "
            "Do not transmit sensitive or controlled data over unencrypted channels."
        )
    return (
        "Monitor vendor security advisories. "
        "Pin to specific versions in production and review before upgrading. "
        "Include in your organisation's software inventory (CMDB / SBOM)."
    )


def _use_cases_from_signals(classifiers: list, text: str) -> list:
    use_cases: set[str] = set()
    ctext = " ".join(classifiers).lower()

    # Use "topic :: " prefix to avoid false positives from "Operating System" classifiers
    topic_map = {
        "topic :: internet :: www/http": "Web development",
        "topic :: internet :: www/http :: wsgi": "WSGI web applications",
        "topic :: software development :: testing": "Testing and quality assurance",
        "topic :: scientific/engineering :: artificial intelligence": "Machine learning / AI",
        "topic :: scientific/engineering": "Scientific computing",
        "topic :: database": "Database access",
        "topic :: security": "Security tooling",
        "topic :: system": "System administration / automation",
        "topic :: text processing": "Text processing",
        "topic :: file formats": "File format parsing or generation",
        "topic :: communications :: email": "Email processing",
        "topic :: multimedia": "Multimedia processing",
        "topic :: games/entertainment": "Game / interactive application development",
    }
    for topic, label in topic_map.items():
        if topic in ctext:
            use_cases.add(label)

    kw_map = [
        (("rest api", "http client"), "HTTP client / REST API consumption"),
        (("async i/o", "asyncio", "aiohttp", "trio"), "Asynchronous I/O"),
        (("command-line tool", "command line tool", "cli tool"), "Command-line tool development"),
        (("dataframe", "data analysis", "data manipulation"), "Tabular data processing"),
        (("machine learning", "neural network", "deep learning"), "Machine learning / deep learning"),
        (("pdf generation", "pdf parsing", "reportlab", "fpdf"), "PDF generation or processing"),
        (("excel", "xlsx", "spreadsheet"), "Spreadsheet processing"),
        (("yaml configuration", "toml configuration", "config file"), "Configuration file management"),
        (("structured logging", "log aggregation"), "Structured logging"),
        (("cloud infrastructure", "terraform", "infrastructure as code"), "Cloud / infrastructure automation"),
        (("amazon web services", "aws sdk", "boto3"), "AWS infrastructure management"),
        (("azure sdk", "microsoft azure"), "Azure infrastructure management"),
        (("object-relational mapper", "sqlalchemy", "database migration", "alembic", "database orm"), "Database ORM / migrations"),
        (("jwt", "oauth", "openid"), "Authentication / authorisation"),
        (("encrypt", "decrypt", "cryptograph"), "Encryption and data security"),
        (("compress", "decompres", "archive"), "Data compression / archiving"),
    ]
    for keywords, label in kw_map:
        if any(k in text for k in keywords):
            use_cases.add(label)

    return sorted(use_cases) if use_cases else ["General Python utility"]


def _cond(lst: list, value: str, condition: bool) -> None:
    if condition:
        lst.append(value)
