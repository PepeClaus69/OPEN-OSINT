import pytest

from open_osint.core import canonical_url, validate_timestamp
from open_osint.errors import ValidationError


def test_url_normalization():
    assert canonical_url("HTTPS://Example.COM:443/a#part") == "https://example.com/a"


def test_reject_credential_and_non_http_urls():
    with pytest.raises(ValidationError):
        canonical_url("https://user:pass@example.org/")
    with pytest.raises(ValidationError):
        canonical_url("file:///etc/passwd")


def test_timestamp_requires_timezone():
    with pytest.raises(ValidationError):
        validate_timestamp("2026-01-01T12:00:00")
    assert validate_timestamp("2026-01-01T10:00:00-07:00") == "2026-01-01T17:00:00Z"
