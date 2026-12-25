import json
import os

import pytest

from open_osint.errors import IntegrityError, ValidationError
from open_osint.store import MAX_FILE_BYTES, Workspace


def test_case_lifecycle_and_integrity(tmp_path):
    workspace = Workspace(tmp_path / "workspace")
    workspace.new_case("demo", "Demo case")
    evidence = tmp_path / "report.txt"
    evidence.write_text("Synthetic public report fixture.", encoding="utf-8")
    source = workspace.add_file(
        "demo", evidence, "Fixture Publisher", "2026-12-24T12:00:00Z", "manual fixture intake"
    )
    claim = workspace.add_claim(
        "demo",
        "The fixture contains a report.",
        "fact",
        [source["source_id"]],
        "medium",
        "Directly observed in fixture.",
    )
    assert workspace.verify("demo")[0]["status"] == "ok"
    assert workspace.export("demo")["case"]["claims"][0]["claim_id"] == claim["claim_id"]


def test_duplicate_url_rejected(tmp_path):
    workspace = Workspace(tmp_path)
    workspace.new_case("demo", "Demo")
    workspace.add_url(
        "demo", "https://example.org/a#one", "Publisher", "2026-12-24T12:00:00Z", "manual"
    )
    with pytest.raises(ValidationError):
        workspace.add_url(
            "demo", "https://EXAMPLE.org/a#two", "Publisher", "2026-12-24T12:00:00Z", "manual"
        )


def test_claim_requires_registered_source(tmp_path):
    workspace = Workspace(tmp_path)
    workspace.new_case("demo", "Demo")
    with pytest.raises(ValidationError):
        workspace.add_claim("demo", "Claim text", "fact", ["unknown"], "low", "Rationale.")


def test_tampered_nested_metadata_is_rejected(tmp_path):
    workspace = Workspace(tmp_path)
    workspace.new_case("demo", "Demo")
    path = workspace.case_path("demo") / "case.json"
    data = json.loads(path.read_text())
    data["claims"].append({"claim_id": "clm-bad"})
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(IntegrityError):
        workspace.load("demo")


def test_duplicate_json_keys_are_rejected(tmp_path):
    workspace = Workspace(tmp_path)
    workspace.new_case("demo", "Demo")
    path = workspace.case_path("demo") / "case.json"
    path.write_text('{"schema_version":1,"schema_version":1}', encoding="utf-8")
    with pytest.raises(IntegrityError):
        workspace.load("demo")


def test_oversized_evidence_is_rejected(tmp_path):
    workspace = Workspace(tmp_path)
    workspace.new_case("demo", "Demo")
    evidence = tmp_path / "large.bin"
    with evidence.open("wb") as handle:
        handle.truncate(MAX_FILE_BYTES + 1)
    with pytest.raises(ValidationError):
        workspace.add_file("demo", evidence, "Publisher", "2026-12-24T12:00:00Z", "manual")


@pytest.mark.skipif(os.name == "nt", reason="Symlink creation requires elevated Windows privileges")
def test_symlink_case_directory_is_rejected(tmp_path):
    workspace = Workspace(tmp_path / "workspace")
    workspace.root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "case.json").write_text("{}", encoding="utf-8")
    workspace.case_path("link").symlink_to(outside, target_is_directory=True)
    with pytest.raises(IntegrityError):
        workspace.load("link")


def test_tampered_evidence_path_traversal_is_rejected(tmp_path):
    workspace = Workspace(tmp_path)
    workspace.new_case("demo", "Demo")
    evidence = tmp_path / "report.txt"
    evidence.write_text("Fixture content.", encoding="utf-8")
    workspace.add_file(
        "demo", evidence, "Publisher", "2026-12-24T12:00:00Z", "manual"
    )
    path = workspace.case_path("demo") / "case.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["sources"][0]["evidence_path"] = "../../outside.txt"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(IntegrityError):
        workspace.load("demo")


def test_invalid_file_timestamp_does_not_leave_orphan_evidence(tmp_path):
    workspace = Workspace(tmp_path)
    workspace.new_case("demo", "Demo")
    evidence = tmp_path / "report.txt"
    evidence.write_text("Fixture content.", encoding="utf-8")
    with pytest.raises(ValidationError):
        workspace.add_file("demo", evidence, "Publisher", "not-a-date", "manual")
    assert list((workspace.case_path("demo") / "evidence").iterdir()) == []


def test_oversized_case_metadata_is_rejected(tmp_path):
    from open_osint.store import MAX_METADATA_BYTES

    workspace = Workspace(tmp_path)
    workspace.new_case("demo", "Demo")
    path = workspace.case_path("demo") / "case.json"
    path.write_bytes(b" " * (MAX_METADATA_BYTES + 1))
    with pytest.raises(IntegrityError, match="10 MiB"):
        workspace.load("demo")
