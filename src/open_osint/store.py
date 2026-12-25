"""Local case storage with atomic metadata writes and bounded evidence intake."""

import json
import os
import re
import tempfile
from pathlib import Path, PurePosixPath
from uuid import uuid4

from .core import canonical_url, digest, utc_now, validate_claim, validate_id, validate_timestamp
from .errors import IntegrityError, NotFoundError, ValidationError

MAX_FILE_BYTES = 25 * 1024 * 1024
MAX_METADATA_BYTES = 10 * 1024 * 1024
MAX_RECORDS = 10_000


def _reject_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise IntegrityError(f"Duplicate metadata key: {key}")
        result[key] = value
    return result


def atomic_json(path: Path, data: dict) -> None:
    payload = json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if len(payload.encode("utf-8")) > MAX_METADATA_BYTES:
        raise ValidationError("Case metadata would exceed the 10 MiB limit.")
    atomic_text(path, payload)


def atomic_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix=".tmp-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(content)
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

    def _validated_case_dir(self, case_id: str) -> Path:
        path = self.case_path(case_id)
        if path.is_symlink():
            raise IntegrityError("Case directory must not be a symbolic link.")
        resolved = path.resolve()
        if self.root not in resolved.parents:
            raise IntegrityError("Case directory escaped the workspace.")
        return resolved

    @staticmethod
    def _validate_record(data: object, case_id: str) -> dict:
        if (
            not isinstance(data, dict)
            or data.get("schema_version") != 1
            or data.get("case_id") != case_id
            or not isinstance(data.get("title"), str)
            or not data["title"].strip()
            or not isinstance(data.get("created_at"), str)
            or not isinstance(data.get("sources"), list)
            or not isinstance(data.get("claims"), list)
        ):
            raise IntegrityError("Case metadata schema or identifier is invalid.")
        try:
            validate_timestamp(data["created_at"])
        except ValidationError as exc:
            raise IntegrityError("Case creation timestamp is invalid.") from exc

        source_ids = set()
        for source in data["sources"]:
            if not isinstance(source, dict):
                raise IntegrityError("Case contains a malformed source record.")
            source_id = source.get("source_id")
            if not isinstance(source_id, str) or not source_id or source_id in source_ids:
                raise IntegrityError("Source identifiers must be present and unique.")
            source_ids.add(source_id)
            if (
                not isinstance(source.get("publisher"), str)
                or not source["publisher"].strip()
                or not isinstance(source.get("retrieval_method"), str)
                or not source["retrieval_method"].strip()
                or not isinstance(source.get("retrieved_at"), str)
            ):
                raise IntegrityError("Source provenance fields are malformed.")
            try:
                validate_timestamp(source["retrieved_at"])
            except ValidationError as exc:
                raise IntegrityError("Source retrieval timestamp is invalid.") from exc
            if not isinstance(source.get("type"), str) or source["type"] not in {
                "url",
                "local_file",
            }:
                raise IntegrityError("Unsupported source type.")
            if source["type"] == "url":
                if (
                    source.get("status") != "registered_not_fetched"
                    or not isinstance(source.get("url"), str)
                    or not isinstance(source.get("canonical_url"), str)
                ):
                    raise IntegrityError("URL source fields are malformed.")
                try:
                    if canonical_url(source["url"]) != source["canonical_url"]:
                        raise IntegrityError("URL canonical form does not match its source URL.")
                    if source.get("published_at") is not None:
                        validate_timestamp(source["published_at"])
                except ValidationError as exc:
                    raise IntegrityError("URL source is invalid.") from exc
            else:
                if (
                    source.get("status") != "captured"
                    or not isinstance(source.get("filename"), str)
                    or not source["filename"]
                    or not isinstance(source.get("content_sha256"), str)
                    or not re.fullmatch(r"[0-9a-f]{64}", source["content_sha256"])
                    or not isinstance(source.get("evidence_path"), str)
                    or not isinstance(source.get("size_bytes"), int)
                    or isinstance(source.get("size_bytes"), bool)
                    or source["size_bytes"] < 0
                ):
                    raise IntegrityError("Local evidence metadata is malformed.")
                evidence_path = PurePosixPath(source["evidence_path"])
                if (
                    evidence_path.is_absolute()
                    or ".." in evidence_path.parts
                    or chr(92) in source["evidence_path"]
                    or evidence_path.parts[:1] != ("evidence",)
                ):
                    raise IntegrityError("Local evidence path is unsafe.")

        claim_ids = set()
        for claim in data["claims"]:
            if not isinstance(claim, dict):
                raise IntegrityError("Case contains a malformed claim record.")
            claim_id = claim.get("claim_id")
            if not isinstance(claim_id, str) or not claim_id or claim_id in claim_ids:
                raise IntegrityError("Claim identifiers must be present and unique.")
            claim_ids.add(claim_id)
            try:
                validate_claim(
                    claim.get("text"),
                    claim.get("kind"),
                    claim.get("confidence"),
                    claim.get("confidence_rationale"),
                )
                validate_timestamp(claim.get("created_at"))
            except (ValidationError, TypeError) as exc:
                raise IntegrityError("Claim fields or timestamp are invalid.") from exc
            refs = claim.get("source_ids")
            if (
                not isinstance(refs, list)
                or not refs
                or any(not isinstance(item, str) for item in refs)
                or len(set(refs)) != len(refs)
                or not set(refs) <= source_ids
            ):
                raise IntegrityError("Claim references unknown or duplicate sources.")
        return data

    def load(self, case_id: str) -> dict:
        case_dir = self._validated_case_dir(case_id)
        path = case_dir / "case.json"
        if path.is_symlink():
            raise IntegrityError("Case metadata must not be a symbolic link.")
        if not path.is_file():
            raise NotFoundError(f"Case not found: {case_id}")
        if path.stat().st_size > MAX_METADATA_BYTES:
            raise IntegrityError("Case metadata exceeds the 10 MiB limit.")
        try:
            data = json.loads(
                path.read_text(encoding="utf-8"),
                object_pairs_hook=_reject_duplicate_keys,
            )
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise IntegrityError("Case metadata is unreadable or invalid JSON.") from exc
        return self._validate_record(data, case_id)

    def save(self, case_id: str, data: dict) -> None:
        self._validated_case_dir(case_id)
        self._validate_record(data, case_id)
        atomic_json(self.case_path(case_id) / "case.json", data)

    def new_case(self, case_id: str, title: str) -> dict:
        validate_id(case_id)
        if not isinstance(title, str) or not title.strip() or len(title) > 200:
            raise ValidationError("Case title must contain 1-200 characters.")
        path = self.case_path(case_id)
        path.mkdir(parents=True, exist_ok=False)
        (path / "evidence").mkdir()
        record = {
            "schema_version": 1,
            "case_id": case_id,
            "title": title.strip(),
            "created_at": utc_now(),
            "sources": [],
            "claims": [],
        }
        try:
            self.save(case_id, record)
        except Exception:
            (path / "evidence").rmdir()
            path.rmdir()
            raise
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
        if len(data["sources"]) >= MAX_RECORDS:
            raise ValidationError(f"A case may contain at most {MAX_RECORDS} sources.")
        if any(s.get("canonical_url") == normalized for s in data["sources"]):
            raise ValidationError("Canonical URL already exists in this case.")
        if (
            not isinstance(publisher, str)
            or not publisher.strip()
            or not isinstance(method, str)
            or not method.strip()
        ):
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
        if (
            not isinstance(publisher, str)
            or not publisher.strip()
            or not isinstance(method, str)
            or not method.strip()
        ):
            raise ValidationError("Publisher and retrieval method are required.")
        retrieved_timestamp = validate_timestamp(retrieved_at)
        with source_path.open("rb") as handle:
            payload = handle.read(MAX_FILE_BYTES + 1)
        if len(payload) > MAX_FILE_BYTES:
            raise ValidationError(f"Evidence exceeds {MAX_FILE_BYTES} bytes.")
        checksum = digest(payload)
        if len(data["sources"]) >= MAX_RECORDS:
            raise ValidationError(f"A case may contain at most {MAX_RECORDS} sources.")
        if any(s.get("content_sha256") == checksum for s in data["sources"]):
            raise ValidationError("Identical evidence content already exists in this case.")
        filename = source_path.name.replace("/", "_").replace(chr(92), "_")[:120] or "evidence.bin"
        relative = f"evidence/{checksum[:16]}-{filename}"
        case = self._validated_case_dir(case_id)
        target = (case / relative).resolve()
        if case not in target.parents:
            raise ValidationError("Evidence destination escaped the case directory.")
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            with target.open("xb") as handle:
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
        except Exception:
            target.unlink(missing_ok=True)
            raise
        source = {
            "source_id": "src-" + uuid4().hex[:12],
            "type": "local_file",
            "filename": filename,
            "publisher": publisher.strip(),
            "retrieved_at": retrieved_timestamp,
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
        data = self.load(case_id)
        validate_claim(text, kind, confidence, rationale)
        if len(data["claims"]) >= MAX_RECORDS:
            raise ValidationError(f"A case may contain at most {MAX_RECORDS} claims.")
        known = {s["source_id"] for s in data["sources"]}
        if (
            not isinstance(source_ids, list)
            or not source_ids
            or any(not isinstance(item, str) for item in source_ids)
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
        case = self._validated_case_dir(case_id)
        data = self.load(case_id)
        results = []
        for source in data["sources"]:
            relative = source.get("evidence_path")
            if not relative:
                results.append(
                    {"source_id": source["source_id"], "status": "not_locally_verifiable"}
                )
                continue
            candidate = case / relative
            if candidate.is_symlink():
                results.append(
                    {"source_id": source["source_id"], "status": "missing_or_unsafe_path"}
                )
                continue
            target = candidate.resolve()
            if case not in target.parents or not target.is_file():
                status = "missing_or_unsafe_path"
            elif target.stat().st_size > MAX_FILE_BYTES:
                status = "oversized_evidence"
            else:
                try:
                    with target.open("rb") as handle:
                        payload = handle.read(MAX_FILE_BYTES + 1)
                except OSError:
                    status = "unreadable_evidence"
                else:
                    if len(payload) > MAX_FILE_BYTES:
                        status = "oversized_evidence"
                    else:
                        status = (
                            "ok"
                            if digest(payload) == source.get("content_sha256")
                            else "hash_mismatch"
                        )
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
