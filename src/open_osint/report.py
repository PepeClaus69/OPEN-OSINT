"""Markdown report rendering with escaping for analyst-controlled content."""


def _escape(value: object) -> str:
    text = str(value)
    for char in "\\`*_{}[]<>()#+-.!|":
        text = text.replace(char, "\\" + char)
    return text.replace("\r", "").replace("\n", "  \n")


def markdown_report(bundle: dict) -> str:
    case = bundle["case"]
    lines = [
        f"# {_escape(case['title'])}",
        "",
        f"- Case ID: {_escape(case['case_id'])}",
        f"- Created: {_escape(case['created_at'])}",
        f"- Exported: {_escape(bundle['exported_at'])}",
        "",
        "## Sources",
        "",
    ]
    if not case["sources"]:
        lines.append("_No sources registered._")
    for source in case["sources"]:
        lines += [
            f"### {_escape(source['source_id'])}",
            "",
            f"- Type: {_escape(source['type'])}",
            f"- Publisher: {_escape(source['publisher'])}",
            f"- Retrieved: {_escape(source['retrieved_at'])}",
            f"- Status: {_escape(source['status'])}",
        ]
        if source.get("url"):
            lines.append(f"- URL: {_escape(source['url'])}")
        if source.get("content_sha256"):
            lines.append(f"- SHA-256: {_escape(source['content_sha256'])}")
        lines.append("")
    lines += ["## Claims", ""]
    if not case["claims"]:
        lines.append("_No claims recorded._")
    for claim in case["claims"]:
        lines += [
            f"### {_escape(claim['claim_id'])}",
            "",
            _escape(claim["text"]),
            "",
            f"- Classification: {_escape(claim['kind'])}",
            f"- Confidence: {_escape(claim['confidence'])}",
            f"- Rationale: {_escape(claim['confidence_rationale'])}",
            f"- Sources: {', '.join(_escape(item) for item in claim['source_ids'])}",
            "",
        ]
    lines += ["## Evidence integrity", ""]
    lines += [
        f"- {_escape(item['source_id'])}: {_escape(item['status'])}"
        for item in bundle["integrity"]
    ]
    lines += [
        "",
        "> Confidence is an analyst assessment, not proof of truth.",
        "> URL registration stores metadata only and does not fetch remote pages.",
        "",
    ]
    return "\n".join(lines)
