from open_osint.report import markdown_report


def test_report_escapes_untrusted_markdown():
    bundle = {
        "exported_at": "2026-12-24T12:00:00Z",
        "case": {
            "title": "# injected heading",
            "case_id": "demo",
            "created_at": "2026-12-24T12:00:00Z",
            "sources": [],
            "claims": [
                {
                    "claim_id": "clm-1",
                    "text": "# injected heading\n<script>alert(1)</script>",
                    "kind": "fact",
                    "confidence": "low",
                    "confidence_rationale": "A *reason*",
                    "source_ids": ["src-1"],
                }
            ],
        },
        "integrity": [],
    }
    report = markdown_report(bundle)
    assert "\\# injected heading" in report
    assert "\\<script\\>" in report
