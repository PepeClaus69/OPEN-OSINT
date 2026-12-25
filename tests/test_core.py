import pytest

from open_osint.core import canonical_url, validate_timestamp
from open_osint.errors import ValidationError


def test_url_normalization():
    assert canonical_url("HTTPS://Example.COM:443/a#part") == "https://example.com/a"


def test_reject_credential_and_non_http_urls():
    for value in ("https://user:pass@example.org/", "file:///etc/passwd"):
        with pytest.raises(ValidationError):
            canonical_url(value)


def test_timestamp_requires_timezone():
    with pytest.raises(ValidationError):
        validate_timestamp("2026-01-01T12:00:00")
    assert validate_timestamp("2026-01-01T10:00:00-07:00") == "2026-01-01T17:00:00Z"


def test_url_idn_ipv6_and_port_validation():
    assert canonical_url("https://BÜCHER.example:443/a") == "https://xn--bcher-kva.example/a"
    assert canonical_url("http://[2001:db8::1]:8080") == "http://[2001:db8::1]:8080/"
    with pytest.raises(ValidationError):
        canonical_url("https://example.org:99999/")
    with pytest.raises(ValidationError):
        canonical_url(None)


def test_timestamp_rejects_non_string():
    with pytest.raises(ValidationError):
        validate_timestamp(None)
