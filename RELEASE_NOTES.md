# OPEN-OSINT v0.1.0

An evidence-first, local-first workspace for lawful public-source research. This is the initial alpha release of the case, provenance, claim, and evidence-integrity core.

## What is included

- Python 3.10+ package with the `open-osint` CLI and no runtime third-party dependencies.
- Local case creation with versioned JSON metadata.
- Manual HTTP(S) URL registration with canonicalization and duplicate detection. URL registration is metadata-only and does not fetch remote pages.
- Local file evidence intake, capped at 25 MiB per file, with copied evidence, SHA-256 fingerprints, and duplicate-content rejection.
- Claims linked to registered source IDs and classified as fact, inference, allegation, or unverified lead.
- Qualitative confidence levels with required analyst rationale.
- Local evidence integrity verification.
- JSON export with atomic replacement and Markdown report generation with untrusted text escaped.
- Metadata validation, duplicate-key rejection, path traversal and symlink protections, bounded metadata/evidence reads, and cleanup on failed writes.
- Linux, macOS, and Windows CI across Python 3.10–3.13, including lint, formatting, tests, distribution build, clean wheel installation, and installed CLI lifecycle smoke tests.

## Install

```bash
python -m pip install open_osint-0.1.0-py3-none-any.whl
open-osint --help
```

Or install from the source distribution with pip.

## Quick start

```bash
open-osint --workspace ./research new-case --id review --title "Source review"
open-osint --workspace ./research add-url review --url https://example.org/report --publisher "Example Publisher" --method "manual URL registration"
open-osint --workspace ./research verify review
open-osint --workspace ./research report review
open-osint --workspace ./research export review --out ./review.json
```

Use the source ID printed by `add-url` when adding a claim. Use `add-file` to copy and fingerprint a local document you are authorized to possess.

## Important limitations

- No crawler, search connector, social-media scraper, remote retrieval, or automatic source discovery.
- No entity resolution, attribution engine, automated truth assessment, or probability-calibrated confidence.
- SHA-256 establishes byte identity only; it does not prove authorship, authenticity, publication date, or truth.
- Exports are unsigned and do not provide formal chain-of-custody certification.
- The project is not for doxxing, stalking, harassment, sensitive personal-data aggregation, covert surveillance, credential collection, or bypassing access restrictions.

## Verification

The release is gated on the latest-head cross-platform CI run. The release assets include the Python wheel, source distribution, and `SHA256SUMS`. Verify downloaded files with:

```bash
sha256sum -c SHA256SUMS
```

MIT licensed.
