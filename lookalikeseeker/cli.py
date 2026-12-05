"""Command-line interface for LookalikeSeeker.

Exit codes: 0 = nothing at/above the --fail-on verdict, 1 = findings
at/above it, 2 = usage or file error (argparse's default).
"""

from __future__ import annotations

import argparse
import sys

from . import __version__
from .models import SEVERITY_ORDER
from .report import (
    render_check_json,
    render_check_text,
    render_variants_json,
    render_variants_text,
)
from .rules import RULES
from .scorer import parse, score_candidate
from .variants import generate_variants


def _add_common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--brand", required=True,
                        help="the real brand name, handle (@name) or domain")
    parser.add_argument("--format", choices=("text", "json"), default="text",
                        help="report format (default: text)")
    parser.add_argument("--output", metavar="FILE",
                        help="write the report to FILE instead of stdout")
    parser.add_argument("--fail-on", choices=("critical", "high", "medium", "low"),
                        default="high",
                        help="exit 1 if any verdict is at/above this level "
                             "(default: high)")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="lookalikeseeker",
        description="LookalikeSeeker — brand-impersonation similarity scorer "
                    "and brand-watch variant generator.",
    )
    parser.add_argument("--version", action="version",
                        version=f"LookalikeSeeker {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    check = sub.add_parser("check", help="score candidates against a brand")
    _add_common(check)
    check.add_argument("candidates", nargs="*",
                       help="candidate handles/domains to score")
    check.add_argument("--file", metavar="FILE",
                       help="file with one candidate per line "
                            "(blank lines and # comments are skipped)")

    variants = sub.add_parser("variants",
                              help="generate lookalike variants to watch")
    _add_common(variants)
    variants.add_argument("--limit", type=int, default=50,
                          help="maximum variants to return (default: 50)")

    sub.add_parser("rules", help="list all numbered rules (LS-001 … LS-016)")
    return parser


def _emit(text: str, output: str | None) -> int:
    if output:
        try:
            with open(output, "w", encoding="utf-8") as fh:
                fh.write(text + "\n")
        except OSError as exc:
            print(f"error: cannot write {output}: {exc}", file=sys.stderr)
            return 2
    else:
        print(text)
    return 0


def _fail_code(verdicts, fail_on: str) -> int:
    threshold = SEVERITY_ORDER[fail_on]
    worst = max((SEVERITY_ORDER[v.verdict.lower()] for v in verdicts), default=-1)
    return 1 if worst >= threshold else 0


def _cmd_check(args: argparse.Namespace) -> int:
    candidates = list(args.candidates)
    if args.file:
        try:
            with open(args.file, encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if line and not line.startswith("#"):
                        candidates.append(line)
        except OSError as exc:
            print(f"error: cannot read {args.file}: {exc}", file=sys.stderr)
            return 2
    if not candidates:
        print("error: no candidates given (pass candidates or --file)",
              file=sys.stderr)
        return 2
    brand = parse(args.brand)
    verdicts = [score_candidate(brand, c) for c in candidates]
    text = (render_check_json(brand, verdicts) if args.format == "json"
            else render_check_text(brand, verdicts))
    rc = _emit(text, args.output)
    return rc if rc else _fail_code(verdicts, args.fail_on)


def _cmd_variants(args: argparse.Namespace) -> int:
    if args.limit < 1:
        print("error: --limit must be at least 1", file=sys.stderr)
        return 2
    brand = parse(args.brand)
    variants = generate_variants(brand, limit=args.limit)
    text = (render_variants_json(brand, variants) if args.format == "json"
            else render_variants_text(brand, variants))
    rc = _emit(text, args.output)
    return rc if rc else _fail_code([v.verdict for v in variants], args.fail_on)


def _cmd_rules() -> int:
    print(f"LookalikeSeeker rules ({len(RULES)}):\n")
    for rule in RULES:
        points = (f"base {rule.points}" if rule.kind == "base"
                  else f"bonus +{rule.points}")
        print(f"[{rule.rule_id}] {rule.name} ({points})")
        print(f"    {rule.description}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "check":
        return _cmd_check(args)
    if args.command == "variants":
        return _cmd_variants(args)
    if args.command == "rules":
        return _cmd_rules()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
