> **Historical project notice:** This repository is preserved as part of the original PepeClaus project. PepeClaus is no longer the active creator identity; ongoing work continues under [HuffmanMainNode](https://github.com/HuffmanMainNode). The original 13-entry roadmap was not fully published, and this repository is not evidence that all planned projects were completed. Existing code and releases remain available as historical artifacts. See the [project transition record](https://github.com/PepeClaus69/Pepe-Claus/blob/main/PROJECT-TRANSITION.md).

---

# OPEN-OSINT

Release 06 in the PepeClaus open-source program: an evidence-first, privacy-conscious workspace for lawful public-source research.

## Capabilities
- Local research cases with source and claim records.
- Manual URL registration (metadata only; no network fetching).
- Local evidence intake with SHA-256 fingerprints and duplicate detection.
- Claims classified as fact, inference, allegation, or unverified lead.
- Qualitative confidence with a required rationale and source links.
- Local evidence integrity checks and JSON/Markdown exports.
- Python 3.10+, Linux/macOS/Windows, no runtime third-party dependencies.

## Safety boundary
For lawful research using public sources and material you are authorized to possess. Not for doxxing, stalking, harassment, dossiers on private people, sensitive personal-data aggregation, credential collection, covert surveillance, or bypassing authentication, paywalls, robots policies, or access controls. Respect source terms, licenses, privacy, and copyright.

This release intentionally performs no web crawling, search-engine querying, scraping, entity resolution, attribution, or automated truth assessment. Registering a URL does not fetch it. Local file intake copies the file into the case workspace.

## Install
~~~bash
python -m venv .venv
. .venv/bin/activate
python -m pip install -e .
open-osint --help
~~~

For development: install with [dev] extra, then run pytest, ruff check ., ruff format --check ., and python -m build.

## Quick start
~~~bash
open-osint --workspace ./research new-case --id policy-review --title "Policy review"
open-osint --workspace ./research add-url policy-review --url https://example.org/report --publisher "Example Institute" --method "manual URL registration"
open-osint --workspace ./research add-claim policy-review --text "The source states the program began in 2024." --kind fact --source SOURCE_ID --confidence medium --rationale "Directly stated; independent corroboration pending."
open-osint --workspace ./research report policy-review
open-osint --workspace ./research export policy-review --out ./policy-review.json
open-osint --workspace ./research verify policy-review
~~~

Replace SOURCE_ID with the ID printed by add-url. Use add-file to copy and hash an authorized local document.

## Integrity and export handling

Case metadata is validated when loaded, including record shapes, timestamps, unique IDs, source references, and evidence paths. Evidence intake is size-bounded and content-addressed. Verification reads only bounded local files and reports missing, unsafe, oversized, unreadable, or hash-mismatched evidence. JSON exports use atomic replacement and must be written outside the active workspace to avoid overwriting case data. Markdown report fields are escaped before rendering.

## Research discipline
Separate direct statements from interpretation. Attribute claims, record uncertainty and contradictory evidence, and do not treat repeated derivative reporting as independent corroboration. Confidence is an analyst assessment, not a probability or truth score. A SHA-256 hash detects content changes; it does not prove authorship, authenticity, publication date, or truth. Exports are unsigned.

## Documentation
- [Architecture](docs/ARCHITECTURE.md)
- [Data model](docs/DATA-MODEL.md)
- [Methodology](docs/METHODOLOGY.md)
- [Safety and privacy](docs/SAFETY-AND-PRIVACY.md)
- [Development](docs/DEVELOPMENT.md)
- [Security policy](SECURITY.md)

MIT licensed. Rights to third-party source material remain with their respective owners.


---

## Historical account closeout

**Status:** This repository is preserved as a historical source project. The PepeClaus identity was a secondary holiday-alt / holiday-gauntlet campaign identity and is retired as the active creator identity. The creator's primary public identity is [HuffmanMainNode](https://github.com/HuffmanMainNode). This fork is part of a documentation-only transition proposal; it is not a declaration that this repository has been transferred, renamed, archived, or placed under ongoing maintenance.

Repository-specific state at closeout: the README describes a local, evidence-first workspace for lawful public-source research, including manually registered URLs, local evidence intake, provenance, claim classification, and exports. It explicitly does not crawl, scrape, attribute entities, or automatically assess truth. Respect the documented privacy and authorization boundaries.

The original PepeClaus roadmap was not fully published as planned. The current independent movement is [GateSmashers](https://github.com/HuffmanMainNode/GateSmashers); it is not represented as a direct code successor to this repository. No direct successor is designated for this repository by this notice. The original source repository remains at its existing URL unless its owner separately approves a transfer or rename. This README does not create a Git transport redirect.
