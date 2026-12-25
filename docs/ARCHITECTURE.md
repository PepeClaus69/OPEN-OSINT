# Architecture

The workflow is deliberately local-first: manual intake -> provenance ledger -> normalized source records -> claim records -> integrity review -> portable export.

URL intake records the submitted URL and metadata only. It makes no network request. Local file intake copies an authorized file into a case-specific evidence directory and records its size and SHA-256 digest.

Case metadata is stored as versioned JSON and written through a temporary file followed by atomic replacement. Case identifiers are restricted to filename-safe characters. Evidence paths are resolved and checked to remain inside the case directory.

Trust boundaries: user-provided URLs and files are untrusted; local JSON can be edited outside the application; hashes establish byte identity only, not authenticity or truth; exports are unsigned. Future retrieval adapters must be opt-in, source-specific, rate-limited, terms-aware, and must not bypass access restrictions.
