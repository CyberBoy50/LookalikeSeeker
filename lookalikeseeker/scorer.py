"""Candidate scoring: compare a candidate handle/domain against a brand."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

from .distance import (
    doubled_letter_only_diff,
    levenshtein,
    similarity_ratio,
    single_edit_kind,
)
from .models import Signal, Verdict, verdict_for_score
from .rules import AFFIXES, RULES_BY_ID
from .skeleton import (
    confusable_chars,
    has_fullwidth,
    has_zero_width,
    is_mixed_script,
    skeleton,
)

_DOMAIN_RE = re.compile(r"^(?=.{1,253}$)([a-z0-9_-]+\.)+[a-z]{2,}$", re.IGNORECASE)


def _clean(raw: str) -> str:
    """Strip scheme/path/port and a leading @ from a brand or candidate."""
    s = raw.strip()
    s = re.sub(r"^https?://", "", s, flags=re.IGNORECASE)
    s = s.split("/")[0].split("?")[0].split("#")[0]
    s = re.sub(r":\d+$", "", s)
    if s.startswith("@"):
        s = s[1:]
    return s.rstrip(".")


def looks_like_domain(text: str) -> bool:
    return bool(_DOMAIN_RE.match(_clean(text)))


def decode_label(label: str) -> str | None:
    """Decode an xn-- punycode label; None if it is not valid punycode."""
    if not label.lower().startswith("xn--"):
        return None
    try:
        return label.encode("ascii").decode("idna")
    except (UnicodeError, ValueError):
        return None


@dataclass
class Parsed:
    raw: str
    cleaned: str
    is_domain: bool
    labels: list[str]  # domain labels, or [cleaned] for handles
    tld: str | None
    core: str  # registrable label for domains, else the cleaned string
    core_skeleton: str
    decoded: str | None  # full punycode-decoded domain, when any label was xn--


def parse(text: str) -> Parsed:
    cleaned = _clean(text)
    is_domain = looks_like_domain(cleaned)
    if is_domain:
        labels = cleaned.split(".")
        decoded_labels = []
        any_puny = False
        for label in labels:
            decoded = decode_label(label)
            if decoded is not None:
                any_puny = True
                decoded_labels.append(decoded)
            else:
                decoded_labels.append(label)
        core = decoded_labels[-2] if len(decoded_labels) >= 2 else decoded_labels[0]
        return Parsed(
            raw=text,
            cleaned=cleaned,
            is_domain=True,
            labels=decoded_labels,
            tld=labels[-1].lower(),
            core=core,
            core_skeleton=skeleton(core),
            decoded=".".join(decoded_labels) if any_puny else None,
        )
    return Parsed(
        raw=text,
        cleaned=cleaned,
        is_domain=False,
        labels=[cleaned],
        tld=None,
        core=cleaned,
        core_skeleton=skeleton(cleaned),
        decoded=None,
    )


def _signal(rule_id: str, evidence: str, base: int | None = None,
            bonus: int | None = None) -> Signal:
    rule = RULES_BY_ID[rule_id]
    return Signal(
        rule_id=rule_id,
        name=rule.name,
        evidence=evidence,
        base=rule.points if base is None and rule.kind == "base" else (base or 0),
        bonus=rule.points if bonus is None and rule.kind == "bonus" else (bonus or 0),
    )


def _separator_only_diff(brand: Parsed, cand: Parsed) -> bool:
    def strip_seps(s: str) -> str:
        s = unicodedata.normalize("NFKC", s).casefold()
        return "".join(ch for ch in s if ch not in "-_ .")

    if brand.core.casefold() == cand.core.casefold():
        return False
    return strip_seps(brand.core) == strip_seps(cand.core)


def _affix_match(brand_skel: str, cand_skel: str) -> str | None:
    """Return the affix word if cand = brand+affix or affix+brand."""
    affix_skels = {skeleton(a): a for a in AFFIXES}
    if cand_skel.startswith(brand_skel) and len(cand_skel) > len(brand_skel):
        rest = cand_skel[len(brand_skel):]
        if rest in affix_skels:
            return affix_skels[rest]
    if cand_skel.endswith(brand_skel) and len(cand_skel) > len(brand_skel):
        rest = cand_skel[: -len(brand_skel)]
        if rest in affix_skels:
            return affix_skels[rest]
    return None


def score_candidate(brand: Parsed, candidate_text: str) -> Verdict:
    cand = parse(candidate_text)
    b_skel = brand.core_skeleton
    c_skel = cand.core_skeleton
    signals: list[Signal] = []

    exact = brand.cleaned.casefold() == cand.cleaned.casefold()
    if exact:
        signals.append(_signal(
            "LS-002",
            "candidate is character-for-character identical to the brand",
        ))

    # A subdomain of the brand's own registrable domain belongs to the
    # brand owner — report it as such instead of scoring impersonation.
    if brand.is_domain and cand.is_domain and not exact \
            and b_skel and b_skel == c_skel \
            and brand.tld == cand.tld and len(cand.labels) > 2:
        return Verdict(
            candidate=candidate_text,
            score=10,
            verdict=verdict_for_score(10),
            brand_skeleton=b_skel,
            candidate_skeleton=c_skel,
            signals=[_signal(
                "LS-017",
                f"'{cand.cleaned}' sits under the brand's own domain "
                f"'{brand.cleaned}' — owner-controlled, not impersonation",
            )],
            decoded=cand.decoded,
        )

    skeleton_identical = bool(b_skel) and b_skel == c_skel
    if skeleton_identical and not exact:
        signals.append(_signal(
            "LS-001",
            f"both fold to skeleton '{b_skel}' — visually the same name",
        ))

    if _separator_only_diff(brand, cand):
        signals.append(_signal(
            "LS-010",
            "differs from the brand only by separators (- _ .) or case",
        ))

    # --- domain-specific rules -------------------------------------------
    if cand.is_domain and brand.is_domain and skeleton_identical \
            and brand.tld != cand.tld:
        signals.append(_signal(
            "LS-011",
            f"same name '{cand.core}' on TLD .{cand.tld} "
            f"(brand uses .{brand.tld})",
        ))

    if cand.is_domain and len(cand.labels) > 2:
        registrable_skel = skeleton(cand.labels[-2])
        subdomain_labels = cand.labels[:-2]
        if registrable_skel != b_skel and any(
            skeleton(lbl) == b_skel for lbl in subdomain_labels
        ):
            signals.append(_signal(
                "LS-012",
                f"brand name appears as a subdomain of "
                f"'{'.'.join(cand.labels[-2:])}' — the eye reads the brand first",
            ))

    if cand.decoded is not None:
        dist = levenshtein(b_skel, c_skel)
        if skeleton_identical or dist <= 1:
            signals.append(_signal(
                "LS-013",
                f"punycode decodes to '{cand.decoded}', whose skeleton "
                f"'{c_skel}' matches the brand",
            ))

    # --- affix impersonation ----------------------------------------------
    affix = _affix_match(b_skel, c_skel) if not skeleton_identical else None
    if affix:
        signals.append(_signal(
            "LS-009",
            f"brand name glued to trust word '{affix}'",
        ))

    # --- edit distance ------------------------------------------------------
    dist = levenshtein(b_skel, c_skel)
    brand_len = len(b_skel)
    kind = single_edit_kind(b_skel, c_skel)
    if kind == "transposition":
        dist = 1  # one typo event, though plain Levenshtein counts it as 2
    if dist == 1:
        base = 78 if brand_len >= 5 else (68 if brand_len == 4 else 55)
        signals.append(_signal(
            "LS-003",
            f"skeletons differ by one edit ({kind or 'substitution'}): "
            f"'{b_skel}' vs '{c_skel}'",
            base=base,
        ))
        if kind in ("keyboard-substitution", "transposition"):
            signals.append(_signal(
                "LS-014",
                "the differing letter is a QWERTY neighbour / transposed "
                "pair — a classic fat-finger typo",
            ))
        if doubled_letter_only_diff(b_skel, c_skel):
            signals.append(_signal(
                "LS-016",
                "differs only by one doubled/undoubled letter",
            ))
    elif dist == 2:
        base = 55 if brand_len >= 8 else (45 if brand_len >= 5 else 32)
        signals.append(_signal(
            "LS-004",
            f"skeletons differ by two edits: '{b_skel}' vs '{c_skel}'",
            base=base,
        ))

    # --- containment --------------------------------------------------------
    if not skeleton_identical and not affix and b_skel and c_skel:
        if b_skel in c_skel or c_skel in b_skel:
            extra = abs(len(c_skel) - len(b_skel))
            if 0 < extra <= max(3, brand_len // 3):
                signals.append(_signal(
                    "LS-015",
                    f"brand skeleton '{b_skel}' sits inside candidate "
                    f"skeleton '{c_skel}' with {extra} extra character(s)",
                    base=60 if extra <= 3 else 45,
                ))

    # --- unicode tricks -------------------------------------------------------
    # Judge the rendered form: for punycode candidates that is the decoded
    # string, not the xn-- ASCII armour.
    rendered = cand.decoded if cand.decoded is not None else cand.cleaned
    tricky = confusable_chars(rendered)
    if tricky and (skeleton_identical or dist <= 2 or affix):
        shown = ", ".join(sorted(set(tricky))[:6])
        signals.append(_signal(
            "LS-005",
            f"contains lookalike character(s) that fold into brand letters: {shown}",
        ))
    mixed = (any(is_mixed_script(lbl) for lbl in rendered.split("."))
             if cand.is_domain else is_mixed_script(rendered))
    if mixed:
        signals.append(_signal(
            "LS-006",
            "mixes letters from more than one script in a single name",
        ))
    if has_zero_width(rendered):
        signals.append(_signal(
            "LS-007",
            "contains invisible zero-width characters — renders like the "
            "brand but is a different string",
        ))
    if has_fullwidth(rendered):
        signals.append(_signal(
            "LS-008",
            "uses fullwidth letter forms that read as the brand",
        ))

    # --- combine --------------------------------------------------------------
    base = max((s.base for s in signals), default=0)
    bonus = sum(s.bonus for s in signals)
    ratio = similarity_ratio(b_skel, c_skel)
    floor = round(ratio * 55) if ratio >= 0.5 else 0
    score = min(100, max(base + bonus, floor))

    return Verdict(
        candidate=candidate_text,
        score=score,
        verdict=verdict_for_score(score),
        brand_skeleton=b_skel,
        candidate_skeleton=c_skel,
        signals=signals,
        decoded=cand.decoded,
    )
