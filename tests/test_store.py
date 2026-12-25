import pytest

from open_osint.errors import ValidationError
from open_osint.store import Workspace


def test_case_lifecycle_and_integrity(tmp_path):
    workspace = Workspace(tmp_path / "workspace")
    workspace.new_case("demo", "Demo case")
    evidence = tmp_path / "report.txt"
    evidence.write_text("Synthetic public report fixture.", encoding="utf-8")
    source = workspace.add_file("demo", evidence, "Fixture Publisher",
                                "2026-12-24T12:00:00Z", "manual fixture intake")
    claim = workspace.add_claim("demo", "The fixture contains a report.", "fact",
                                 [source["source_id"]], "medium", "Directly observed in fixture.")
    assert workspace.verify("demo")[0]["status"] == "ok"
    assert workspace.export("demo")["case"]["claims"][0]["claim_id"] == claim["claim_id"]


def test_duplicate_url_rejected(tmp_path):
    workspace = Workspace(tmp_path)
    workspace.new_case("demo", "Demo")
    workspace.add_url("demo", "https://example.org/a#one", "Publisher",
                      "2026-12-24T12:00:00Z", "manual")
    with pytest.raises(ValidationError):
        workspace.add_url("demo", "https://EXAMPLE.org/a#two", "Publisher",
                          "2026-12-24T12:00:00Z", "manual")


def test_claim_requires_registered_source(tmp_path):
    workspace = Workspace(tmp_path)
    workspace.new_case("demo", "Demo")
    with pytest.raises(ValidationError):
        workspace.add_claim("demo", "Claim text", "fact", ["unknown"], "low", "Rationale.")
