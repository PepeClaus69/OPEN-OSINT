"""Local case storage with atomic metadata writes and bounded evidence intake."""

import json
import os
import tempfile
from pathlib import Path
from uuid import uuid4

from .core import canonical_url, digest, utc_now, validate_id, validate_timestamp
from .errors import IntegrityError, NotFoundError, ValidationError

MAX_FILE_BYTES = 25 * 1024 * 1024


def atomic_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix=".tmp-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2, sort_keys=True)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp, path)
    except Exception:
        try:
            os.unlink(temp)
        except FileNotFoundError:
            pass
        raise


class Workspace:
    def __init__(self, root: Path):
        self.root = root.expanduser().resolve()

    def case_path(self, case_id: str) -> Path:
        return self.root / validate_id(case_id)

    def load(self, case_id: str) -> dict:
        path = self.case_path(case_id) / "case.json"
        if not path.is_file():
            raise NotFoundError(f"Case not found: {case_id}")
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise IntegrityError("Case metadata is unreadable or invalid JSON.") from exc
        if (
            not isinstance(data, dict)
            or data.get("schema_version") != 1
            or data.get("case_id") != case_id
        ):
            raise IntegrityError("Case metadata schema or identifier is invalid.")
        if not isinstance(data.get("sources"), list) or not isinstance(data.get("claims"), list):
            raise IntegrityError("Case source or claim collection is malformed.")
        return data

    def save(self, case_id: str, data: dict) -> None:
        atomic_json(self.case_path(case_id) / "case.json", data)

    def new_case(self, case_id: str, title: str) -> dict:
        validate_id(case_id)
        if not title.strip() or len(title) > 200:
            raise ValidationError("Case title must contain 1-200 characters.")
        path = self.case_path(case_id)
        if path.exists():
            raise ValidationError("Case already exists.")
        path.mkdir(parents=True)
        (path / "evidence").mkdir()
        record = {
            "schema_version": 1,
            "case_id": case_id,
            "title": title.strip(),
            "created_at": utc_now(),
            "sources": [],
            "claims": [],
        }
        self.save(case_id, record)
        return record

    def add_url(
        self,
        case_id: str,
        url: str,
        publisher: str,
        retrieved_at: str,
        method: str,
        published_at: str | None = None,
    ) -> dict:
        data = self.load(case_id)
        normalized = canonical_url(url)
        if any(s.get("canonical_url") == normalized for s in data["sources"]):
            raise ValidationError("Canonical URL already exists in this case.")
        if not publisher.strip() or not method.strip():
            raise ValidationError("Publisher and retrieval method are required.")
        source = {
            "source_id": "src-" + uuid4().hex[:12],
            "type": "url",
            "url": url.strip(),
            "canonical_url": normalized,
            "publisher": publisher.strip(),
            "retrieved_at": validate_timestamp(retrieved_at),
            "published_at": validate_timestamp(published_at) if published_at else None,
            "retrieval_method": method.strip(),
            "status": "registered_not_fetched",
            "content_sha256": None,
            "evidence_path": None,
        }
        data["sources"].append(source)
        self.save(case_id, data)
        return source

    def add_file(
        self,
        case_id: str,
        file_path: Path,
        publisher: str,
        retrieved_at: str,
        method: str,
    ) -> dict:
        data = self.load(case_id)
        source_path = file_path.expanduser().resolve(strict=True)
        if not source_path.is_file():
            raise ValidationError("Evidence path must be a regular file.")
        if not publisher.strip() or not method.strip():
            raise ValidationError("Publisher and retrieval method are required.")
        with source_path.open("rb") as handle:
            payload = handle.read(MAX_FILE_BYTES + 1)
        if len(payload) > MAX_FILE_BYTES:
            raise ValidationError(f"Evidence exceeds {MAX_FILE_BYTES} bytes.")
        checksum = digest(payload)
        if any(s.get("content_sha256") == checksum for s in data["sources"]):
            raise ValidationError("Identical evidence content already exists in this case.")
        filename = source_path.name.replace("/", "_").replace(chr(92), "_")[:120] or "evidence.bin"
        relative = f"evidence/{checksum[:16]}-{filename}"
        case = self.case_path(case_id).resolve()
        target = (case / relative).resolve()
        if case not in target.parents:
            raise ValidationError("Evidence destination escaped the case directory.")
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as handle:
            handle.write(payload)
        source = {
            "source_id": "src-" + uuid4().hex[:12],
            "type": "local_file",
            "filename": filename,
            "publisher": publisher.strip(),
            "retrieved_at": validate_timestamp(retrieved_at),
            "published_at": None,
            "retrieval_method": method.strip(),
            "status": "captured",
            "content_sha256": checksum,
            "size_bytes": len(payload),
            "evidence_path": relative,
        }
        data["sources"].append(source)
        try:
            self.save(case_id, data)
        except Exception:
            target.unlink(missing_ok=True)
            raise
        return source

    def add_claim(
        self,
        case_id: str,
        text: str,
        kind: str,
        source_ids: list[str],
        confidence: str,
        rationale: str,
    ) -> dict:
        from .core import validate_claim

        data = self.load(case_id)
        validate_claim(text, kind, confidence, rationale)
        known = {s["source_id"] for s in data["sources"]}
        if (
            not source_ids
            or len(set(source_ids)) != len(source_ids)
            or not set(source_ids) <= known
        ):
            raise ValidationError("Claim must reference unique source IDs from this case.")
        claim = {
            "claim_id": "clm-" + uuid4().hex[:12],
            "text": text.strip(),
            "kind": kind,
            "source_ids": source_ids,
            "confidence": confidence,
            "confidence_rationale": rationale.strip(),
            "created_at": utc_now(),
        }
        data["claims"].append(claim)
        self.save(case_id, data)
        return claim

    def verify(self, case_id: str) -> list[dict]:
        case = self.case_path(case_id).resolve()
        data = self.load(case_id)
        results = []
        for source in data["sources"]:
            relative = source.get("evidence_path")
            if not relative:
                results.append(
                    {"source_id": source["source_id"], "status": "not_locally_verifiable"}
                )
                continue
            target = (case / relative).resolve()
            if case not in target.parents or not target.is_file():
                status = "missing_or_unsafe_path"
            else:
                matches = digest(target.read_bytes()) == source.get("content_sha256")
                status = "ok" if matches else "hash_mismatch"
            results.append({"source_id": source["source_id"], "status": status})
        return results

    def export(self, case_id: str) -> dict:
        return {
            "format": "open-osint-case",
            "export_version": 1,
            "exported_at": utc_now(),
            "case": self.load(case_id),
            "integrity": self.verify(case_id),
        }
