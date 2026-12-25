import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .core import utc_now
from .errors import OpenOsintError, ValidationError
from .report import markdown_report
from .store import Workspace, atomic_text


def build_parser():
    parser = argparse.ArgumentParser(
        prog="open-osint", description="Local-first source and claim workspace."
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--workspace", type=Path, default=Path("./.open-osint"))
    commands = parser.add_subparsers(dest="command", required=True)
    case = commands.add_parser("new-case")
    case.add_argument("--id", required=True)
    case.add_argument("--title", required=True)
    url = commands.add_parser("add-url", help="Register URL metadata only; no fetch is performed.")
    url.add_argument("case_id")
    url.add_argument("--url", required=True)
    url.add_argument("--publisher", required=True)
    url.add_argument("--retrieved-at", default=utc_now())
    url.add_argument("--published-at")
    url.add_argument("--method", required=True)
    local = commands.add_parser("add-file")
    local.add_argument("case_id")
    local.add_argument("path", type=Path)
    local.add_argument("--publisher", required=True)
    local.add_argument("--retrieved-at", default=utc_now())
    local.add_argument("--method", default="manual local-file intake")
    claim = commands.add_parser("add-claim")
    claim.add_argument("case_id")
    claim.add_argument("--text", required=True)
    claim.add_argument(
        "--kind",
        choices=["fact", "inference", "allegation", "unverified_lead"],
        required=True,
    )
    claim.add_argument("--source", action="append", required=True, dest="sources")
    claim.add_argument("--confidence", choices=["low", "medium", "high"], required=True)
    claim.add_argument("--rationale", required=True)
    report = commands.add_parser("report")
    report.add_argument("case_id")
    export = commands.add_parser("export")
    export.add_argument("case_id")
    export.add_argument("--out", type=Path, required=True)
    verify = commands.add_parser("verify")
    verify.add_argument("case_id")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    workspace = Workspace(args.workspace)
    try:
        if args.command == "new-case":
            result = workspace.new_case(args.id, args.title)
        elif args.command == "add-url":
            result = workspace.add_url(
                args.case_id,
                args.url,
                args.publisher,
                args.retrieved_at,
                args.method,
                args.published_at,
            )
        elif args.command == "add-file":
            result = workspace.add_file(
                args.case_id, args.path, args.publisher, args.retrieved_at, args.method
            )
        elif args.command == "add-claim":
            result = workspace.add_claim(
                args.case_id, args.text, args.kind, args.sources, args.confidence, args.rationale
            )
        elif args.command == "report":
            print(markdown_report(workspace.export(args.case_id)))
            return 0
        elif args.command == "export":
            destination = args.out.expanduser().resolve()
            if destination == workspace.root or workspace.root in destination.parents:
                raise ValidationError("Export destination must be outside the workspace directory.")
            payload = (
                json.dumps(workspace.export(args.case_id), indent=2, ensure_ascii=False) + "\n"
            )
            atomic_text(destination, payload)
            print(args.out)
            return 0
        elif args.command == "verify":
            results = workspace.verify(args.case_id)
            print(json.dumps(results, indent=2))
            return int(
                any(item["status"] not in {"ok", "not_locally_verifiable"} for item in results)
            )
        else:
            return 2
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    except (OpenOsintError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
