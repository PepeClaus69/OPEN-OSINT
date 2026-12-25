"""Validation and canonicalization helpers. This module never accesses the network."""

import re
from datetime import datetime, timezone
from hashlib import sha256
from urllib.parse import urlsplit, urlunsplit

from .errors import ValidationError

_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")


def validate_id(value: str) -> str:
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise ValidationError("IDs must be 1-64 filename-safe characters.")
    return value


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def validate_timestamp(value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError("Timestamp must be ISO-8601.")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValidationError("Timestamp must be ISO-8601.") from exc
    if parsed.tzinfo is None:
        raise ValidationError("Timestamp must include a timezone.")
    return parsed.astimezone(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def canonical_url(value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError("URL must be a non-empty string.")
    try:
        parts = urlsplit(value.strip())
        scheme = parts.scheme.lower()
        if scheme not in {"http", "https"} or not parts.hostname:
            raise ValidationError("Only absolute HTTP(S) URLs are accepted.")
        if parts.username or parts.password:
            raise ValidationError("URLs containing embedded credentials are not accepted.")
        host = parts.hostname.encode("idna").decode("ascii").lower()
        port = parts.port
    except (UnicodeError, ValueError) as exc:
        raise ValidationError("Invalid URL host or port.") from exc
    if ":" in host and not host.startswith("["):
        host = f"[{host}]"
    default_port = (scheme == "http" and port == 80) or (scheme == "https" and port == 443)
    if port is not None and not default_port:
        host += f":{port}"
    return urlunsplit((scheme, host, parts.path or "/", parts.query, ""))


def digest(data: bytes) -> str:
    return sha256(data).hexdigest()


def validate_claim(text: str, kind: str, confidence: str, rationale: str) -> None:
    if not isinstance(text, str) or not text.strip() or len(text) > 10000:
        raise ValidationError("Claim text must contain 1-10,000 characters.")
    if not isinstance(kind, str) or kind not in {
        "fact",
        "inference",
        "allegation",
        "unverified_lead",
    }:
        raise ValidationError("Unsupported claim classification.")
    if not isinstance(confidence, str) or confidence not in {"low", "medium", "high"}:
        raise ValidationError("Confidence must be low, medium, or high.")
    if not isinstance(rationale, str) or not rationale.strip() or len(rationale) > 5000:
        raise ValidationError("A 1-5,000 character confidence rationale is required.")
