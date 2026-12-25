def markdown_report(bundle: dict) -> str:
    case = bundle["case"]
    lines = [
        f"# {case['title']}",
        "",
        f"- Case ID: {case['case_id']}",
        f"- Created: {case['created_at']}",
        f"- Exported: {bundle['exported_at']}",
        "",
        "## Sources",
        "",
    ]
    if not case["sources"]:
        lines.append("_No sources registered._")
    for source in case["sources"]:
        lines += [
            f"### {source['source_id']}",
            "",
            f"- Type: {source['type']}",
            f"- Publisher: {source['publisher']}",
            f"- Retrieved: {source['retrieved_at']}",
            f"- Status: {source['status']}",
        ]
        if source.get("url"):
            lines.append(f"- URL: {source['url']}")
        if source.get("content_sha256"):
            lines.append(f"- SHA-256: {source['content_sha256']}")
        lines.append("")
    lines += ["## Claims", ""]
    if not case["claims"]:
        lines.append("_No claims recorded._")
    for claim in case["claims"]:
        lines += [
            f"### {claim['claim_id']}",
            "",
            claim["text"],
            "",
            f"- Classification: {claim['kind']}",
            f"- Confidence: {claim['confidence']}",
            f"- Rationale: {claim['confidence_rationale']}",
            f"- Sources: {', '.join(claim['source_ids'])}",
            "",
        ]
    lines += ["## Evidence integrity", ""]
    lines += [f"- {item['source_id']}: {item['status']}" for item in bundle["integrity"]]
    lines += [
        "",
        "> Confidence is an analyst assessment, not proof of truth.",
        "> URL registration stores metadata only and does not fetch remote pages.",
        "",
    ]
    return "\n".join(lines)
