# Data model

Schema version 1 stores a case identifier, title, creation timestamp, source array, and claim array.

Sources include a unique ID, type, publisher, retrieval timestamp and method, status, and available provenance fields. URL sources have a canonical URL and status registered_not_fetched. Local-file sources include SHA-256, byte size, and a relative evidence path.

Claims include a unique ID, statement, classification (fact, inference, allegation, unverified_lead), one or more source IDs, qualitative confidence (low, medium, high), rationale, and creation timestamp.

The JSON export envelope identifies the format and export version, includes the case, export timestamp, and local evidence integrity results.
