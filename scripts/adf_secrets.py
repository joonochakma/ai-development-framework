"""Best-effort secret redaction shared by adf.py and adf_coord.py. Stdlib only.

This is NOT a secret scanner. It lowers the chance that an obvious credential lands in a log or
handover; it misses many formats (bare high-entropy strings, split values, encoded values).
Use a real scanner (`python3 scripts/adf.py scan`, which runs Gitleaks when installed) for assurance.
"""
import re

_KEYWORDS = r"(?:password|passwd|secret|secret_access_key|client_secret|token|api[ _-]?key|access[ _-]?key)"
_SPOKEN = r"(?:password|passwd|secret|api[ _-]?key)"
PATTERNS = [re.compile(p) for p in (
    r"\b(?:AKIA|ASIA|AGPA|AIDA|AROA)[0-9A-Z]{16}\b",                      # AWS access key id / temporary key id
    r"(?i)aws[\w ./-]{0,30}(?:secret|key)[\w ./-]{0,20}[=:]\s*[\"']?[A-Za-z0-9/+=]{40}\b",  # AWS secret in context
    r"\bgh[pousr]_[A-Za-z0-9]{20,}",                                       # GitHub tokens
    r"github_pat_[A-Za-z0-9_]{20,}", r"glpat-[A-Za-z0-9_-]{16,}", r"npm_[A-Za-z0-9]{30,}",
    r"xox[abprs]-[A-Za-z0-9-]{10,}",                                       # Slack
    r"\b[sr]k_(?:live|test)_[A-Za-z0-9]{16,}", r"\bsk-[A-Za-z0-9_-]{16,}",  # Stripe / OpenAI style
    r"\bAIza[0-9A-Za-z_-]{30,}",                                           # Google API key
    r"\beyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}",   # JWT
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----(?:[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----|[\s\S]*\Z|)",
    r"(?i)\b(?:Bearer|Basic)\s+[A-Za-z0-9._~+/=-]{16,}",
    r"AccountKey=[A-Za-z0-9+/=]{20,}",                                     # Azure storage connection string
    r"\bSG\.[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{16,}", r"\bSK[0-9a-f]{32}\b",  # SendGrid, Twilio
    r"hooks\.slack\.com/services/[A-Za-z0-9/]+",                           # Slack webhook
    r"\b[A-Za-z][A-Za-z0-9+.-]{1,20}://[^\s:/@\"']+:[^\s@/\"']+@",           # credentials inside a URL
    r"(?i)[\"']?(?<![A-Za-z])" + _KEYWORDS + r"[\"']?\s*[=:]\s*[\"']?[^\s\"',;]{4,}",       # name=value, "name": "value"
    # "the password is hunter22": only when the value has a digit or symbol, so prose like "the token is invalid" survives
    r"(?i)(?<![A-Za-z])" + _SPOKEN + r"\s+is\s+[\"']?(?=[^\s\"',;]*[0-9_!@#$%^&*])[^\s\"',;]{4,}",
)]


def redact(s):
    for p in PATTERNS:
        s = p.sub("[REDACTED]", s)
    return s


def find(text):
    """Return True if any pattern matches."""
    return any(p.search(text) for p in PATTERNS)
