"""Lookalike-variant generation: the names a brand owner should watch."""

from __future__ import annotations

from dataclasses import dataclass

from .distance import KEYBOARD_NEIGHBOURS
from .models import Verdict
from .scorer import Parsed, parse, score_candidate

_LEET_SWAPS = {
    "o": ["0"], "l": ["1", "i"], "i": ["1", "l"], "e": ["3"],
    "a": ["4", "@"], "s": ["5", "$"], "t": ["7"], "b": ["8"],
    "g": ["9"], "z": ["2"], "m": ["rn"], "w": ["vv"], "d": ["cl"],
}

_CYRILLIC_SWAPS = {
    "a": "а", "e": "е", "o": "о", "p": "р", "c": "с", "x": "х",
    "y": "у", "k": "к", "m": "м", "h": "н", "t": "т", "b": "в",
    "s": "ѕ", "i": "і", "j": "ј", "l": "ӏ",
}

_GENERATION_AFFIXES = (
    "official", "support", "help", "real", "verify", "verified",
    "team", "care", "online", "hq", "the", "get", "app", "pk",
)

_TLDS = (
    "com", "net", "org", "io", "co", "pk", "xyz", "top", "online",
    "site", "info", "biz", "me", "app", "dev", "tv", "cc", "click",
    "link", "live",
)

_SEPARATORS = ("-", "_", ".")


@dataclass
class Variant:
    text: str
    category: str
    verdict: Verdict


def _core_variants(core: str) -> list[tuple[str, str]]:
    """(variant_core, category) pairs for a brand core label/handle."""
    out: list[tuple[str, str]] = []
    low = core.casefold()

    # Homoglyph / leetspeak single swaps.
    for i, ch in enumerate(low):
        for alt in _LEET_SWAPS.get(ch, ()):
            out.append((low[:i] + alt + low[i + 1:], "homoglyph swap"))
        if ch in _CYRILLIC_SWAPS:
            out.append((low[:i] + _CYRILLIC_SWAPS[ch] + low[i + 1:],
                        "Cyrillic homoglyph"))

    # Separator insertion / removal / swap.
    for i in range(1, len(low)):
        for sep in _SEPARATORS:
            if low[i] not in _SEPARATORS:
                out.append((low[:i] + sep + low[i:], "separator insertion"))
    stripped = "".join(ch for ch in low if ch not in "-_.")
    if stripped != low:
        out.append((stripped, "separator removal"))
        for sep in _SEPARATORS:
            swapped = "".join(sep if ch in "-_." else ch for ch in low)
            if swapped != low:
                out.append((swapped, "separator swap"))

    # Doubled / undoubled letters.
    for i, ch in enumerate(low):
        if ch.isalpha():
            out.append((low[:i] + ch + low[i:], "doubled letter"))
    for i in range(len(low) - 1):
        if low[i] == low[i + 1]:
            out.append((low[:i] + low[i + 1:], "undoubled letter"))

    # Single deletion and adjacent transposition (typos).
    for i in range(len(low)):
        out.append((low[:i] + low[i + 1:], "letter deletion"))
    for i in range(len(low) - 1):
        if low[i] != low[i + 1]:
            out.append((low[:i] + low[i + 1] + low[i] + low[i + 2:],
                        "letter transposition"))

    # Keyboard-neighbour substitutions (max 2 neighbours per position).
    for i, ch in enumerate(low):
        for alt in sorted(KEYBOARD_NEIGHBOURS.get(ch, ()))[:2]:
            out.append((low[:i] + alt + low[i + 1:], "keyboard typo"))

    # Affix impersonation forms.
    for affix in _GENERATION_AFFIXES:
        for sep in ("", "-", "_", "."):
            out.append((f"{low}{sep}{affix}", "affix impersonation"))
            out.append((f"{affix}{sep}{low}", "affix impersonation"))

    return out


def generate_variants(brand: Parsed, limit: int = 50) -> list[Variant]:
    """Generate scored lookalike variants of *brand*, worst first.

    The brand itself is excluded; duplicates are removed.  For domain
    brands, label variants keep the original TLD and TLD-swap variants
    are added.  For plain names/handles, common domain forms are added
    as well, since a brand-watch list needs domains to watch too.
    """
    core = brand.core.casefold()
    raw: list[tuple[str, str]] = []

    for variant_core, category in _core_variants(core):
        if brand.is_domain:
            raw.append((f"{variant_core}.{brand.tld}", category))
        else:
            raw.append((variant_core, category))

    # TLD forms.
    for tld in _TLDS:
        if brand.is_domain and tld == brand.tld:
            continue
        category = "TLD swap" if brand.is_domain else "domain form"
        raw.append((f"{core}.{tld}", category))

    brand_clean = brand.cleaned.casefold()
    seen: set[str] = set()
    variants: list[Variant] = []
    for text, category in raw:
        key = text.casefold()
        if key in seen or key == brand_clean:
            continue
        seen.add(key)
        verdict = score_candidate(brand, text)
        variants.append(Variant(text=text, category=category, verdict=verdict))

    variants.sort(key=lambda v: (-v.verdict.score, v.text))
    return variants[:limit]
