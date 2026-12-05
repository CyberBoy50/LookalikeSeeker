"""Text and JSON report rendering for LookalikeSeeker."""

from __future__ import annotations

import json

from .models import Verdict
from .scorer import Parsed
from .variants import Variant

_LINE = "-" * 72


def render_check_text(brand: Parsed, verdicts: list[Verdict]) -> str:
    lines = [
        "=" * 72,
        "LookalikeSeeker — Brand Impersonation Similarity Report",
        "=" * 72,
        "",
        f"Brand:           {brand.cleaned}",
        f"Brand skeleton:  {brand.core_skeleton}",
        f"Candidates:      {len(verdicts)}",
        "",
        "Summary",
        _LINE,
    ]
    counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}
    for v in verdicts:
        counts[v.verdict] += 1
    for name in ("CRITICAL", "HIGH", "MEDIUM", "LOW"):
        lines.append(f"  {name:<9} {counts[name]}")
    lines += ["", "Details (worst first)", _LINE]

    for v in sorted(verdicts, key=lambda x: -x.score):
        lines.append("")
        lines.append(f"{v.candidate}  —  {v.verdict} similarity, score {v.score}/100")
        lines.append(f"  skeletons: brand '{v.brand_skeleton}' vs "
                     f"candidate '{v.candidate_skeleton}'")
        if v.decoded is not None:
            lines.append(f"  punycode decoded: {v.decoded}")
        if v.signals:
            for s in v.signals:
                lines.append(f"  [{s.rule_id}] {s.name}: {s.evidence}")
        else:
            lines.append("  no impersonation signals fired")

    lines += [
        "",
        "Note: similarity is a warning sign, not proof of impersonation.",
        "Only assess brands you own or are authorised to protect.",
    ]
    return "\n".join(lines)


def render_check_json(brand: Parsed, verdicts: list[Verdict]) -> str:
    counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}
    for v in verdicts:
        counts[v.verdict] += 1
    payload = {
        "tool": "LookalikeSeeker",
        "brand": brand.cleaned,
        "brand_skeleton": brand.core_skeleton,
        "summary": {"candidates": len(verdicts), "by_verdict": counts},
        "results": [v.to_dict() for v in sorted(verdicts, key=lambda x: -x.score)],
    }
    return json.dumps(payload, indent=2, ensure_ascii=False)


def render_variants_text(brand: Parsed, variants: list[Variant]) -> str:
    lines = [
        "=" * 72,
        "LookalikeSeeker — Brand-Watch Variant List",
        "=" * 72,
        "",
        f"Brand:           {brand.cleaned}",
        f"Brand skeleton:  {brand.core_skeleton}",
        f"Variants:        {len(variants)} (worst first)",
        "",
        _LINE,
    ]
    for v in variants:
        lines.append(
            f"{v.verdict.score:>3}  {v.verdict.verdict:<8}  {v.text}  "
            f"({v.category})"
        )
    lines += [
        "",
        "Watch these names on the platforms and registrars that matter to",
        "the brand. Only protect brands you own or are authorised to protect.",
    ]
    return "\n".join(lines)


def render_variants_json(brand: Parsed, variants: list[Variant]) -> str:
    payload = {
        "tool": "LookalikeSeeker",
        "brand": brand.cleaned,
        "brand_skeleton": brand.core_skeleton,
        "variants": [
            {
                "variant": v.text,
                "category": v.category,
                "score": v.verdict.score,
                "verdict": v.verdict.verdict,
                "candidate_skeleton": v.verdict.candidate_skeleton,
                "signals": [s.rule_id for s in v.verdict.signals],
            }
            for v in variants
        ],
    }
    return json.dumps(payload, indent=2, ensure_ascii=False)
