"""Confusable-skeleton normalisation for LookalikeSeeker.

A *skeleton* is a lossy normal form of a handle or domain label: every
character that is commonly confused with another one (digit leetspeak,
Cyrillic/Greek lookalikes, fullwidth forms, accents, separators) is folded
onto a single canonical character.  Two strings with the same skeleton look
the same to a casual reader, which is exactly what an impersonator relies
on.

The confusable table here is a curated subset of the Unicode confusables
list (UTS #39), covering the substitutions seen in real handle/domain
impersonation.  It is deliberately not the full Unicode table — see the
"Known limits" section of the README.
"""

from __future__ import annotations

import unicodedata

# ---------------------------------------------------------------------------
# Character-level confusable map (applied after casefolding).
# ---------------------------------------------------------------------------

_DIGIT_LEET = {
    "0": "o",
    "1": "l",
    "2": "z",
    "3": "e",
    "4": "a",
    "5": "s",
    "7": "t",
    "8": "b",
    "9": "g",
    "@": "a",
    "$": "s",
    "!": "l",
    "|": "l",
    "+": "t",
}

# Cyrillic letters that render like Latin ones (keys are lowercase; the
# input is casefolded before lookup, so uppercase forms fold onto these).
_CYRILLIC = {
    "а": "a",  # а
    "е": "e",  # е
    "о": "o",  # о
    "р": "p",  # р
    "с": "c",  # с
    "х": "x",  # х
    "у": "y",  # у
    "к": "k",  # к
    "м": "m",  # м
    "н": "h",  # н
    "т": "t",  # т
    "в": "b",  # в
    "ѕ": "s",  # ѕ (dze)
    "і": "l",  # і (Ukrainian i)
    "ї": "l",  # ї
    "ј": "j",  # ј (je)
    "һ": "h",  # һ (shha)
    "ӏ": "l",  # ӏ (palochka, the classic l lookalike in xn--80ak6aa92e)
    "ԁ": "d",  # ԁ (komi de)
    "ɡ": "g",  # ɡ (latin small script g)
    "ԝ": "w",  # ԝ (we)
}

# Greek letters that render like Latin ones.
_GREEK = {
    "α": "a",  # alpha
    "β": "b",  # beta
    "γ": "y",  # gamma
    "ε": "e",  # epsilon
    "η": "n",  # eta
    "ι": "l",  # iota
    "κ": "k",  # kappa
    "μ": "u",  # mu
    "ν": "v",  # nu
    "ο": "o",  # omicron
    "ρ": "p",  # rho
    "τ": "t",  # tau
    "υ": "u",  # upsilon
    "χ": "x",  # chi
    "ω": "w",  # omega
    "ϲ": "c",  # lunate sigma
    "ο": "o",  # omicron (dup-safe)
}

# Latin letters folded onto a canonical twin: i/l/1 are the classic
# handle-confusion trio, so i folds onto l.
_LATIN_FOLD = {
    "i": "l",
}

CONFUSABLE_MAP: dict[str, str] = {**_DIGIT_LEET, **_CYRILLIC, **_GREEK, **_LATIN_FOLD}

# Multi-character confusables, applied before the per-character map.
MULTI_CONFUSABLES: tuple[tuple[str, str], ...] = (
    ("rn", "m"),
    ("vv", "w"),
    ("cl", "d"),
)

# Characters removed entirely from the skeleton.
SEPARATORS = frozenset("-_ .·•")

ZERO_WIDTH = frozenset("\u200b\u200c\u200d\ufeff\u00ad\u2060")


def _strip_accents(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


def skeleton(text: str) -> str:
    """Return the confusable skeleton of *text*.

    Steps: NFKC (folds fullwidth and compatibility forms) → casefold →
    drop zero-width characters → strip accents → multi-character
    confusables (rn→m, vv→w, cl→d) → per-character confusable map →
    drop separators.  A single leading ``@`` (handle marker) is ignored.
    """
    s = unicodedata.normalize("NFKC", text.strip())
    if s.startswith("@"):
        s = s[1:]
    s = s.casefold()
    s = "".join(ch for ch in s if ch not in ZERO_WIDTH)
    s = _strip_accents(s)
    for src, dst in MULTI_CONFUSABLES:
        s = s.replace(src, dst)
    out = []
    for ch in s:
        if ch in SEPARATORS:
            continue
        out.append(CONFUSABLE_MAP.get(ch, ch))
    return "".join(out)


def has_zero_width(text: str) -> bool:
    """True if *text* contains zero-width / invisible characters."""
    return any(ch in ZERO_WIDTH for ch in text)


def has_fullwidth(text: str) -> bool:
    """True if *text* contains fullwidth forms (U+FF01–U+FF5E)."""
    return any("\uff01" <= ch <= "\uff5e" for ch in text)


def script_of(ch: str) -> str | None:
    """Best-effort script tag for one character: latin/cyrillic/greek/other."""
    if not ch.isalpha():
        return None
    name = unicodedata.name(ch, "")
    if name.startswith("LATIN"):
        return "latin"
    if name.startswith("CYRILLIC"):
        return "cyrillic"
    if name.startswith("GREEK"):
        return "greek"
    return "other"


def scripts_in(text: str) -> set[str]:
    """Set of letter scripts present in *text* (digits/symbols ignored)."""
    found = set()
    for ch in text:
        tag = script_of(ch)
        if tag:
            found.add(tag)
    return found


def is_mixed_script(text: str) -> bool:
    """True if letters from 2+ scripts are mixed in one string."""
    return len(scripts_in(text)) >= 2


def confusable_chars(text: str) -> list[str]:
    """Characters in *text* that the skeleton folds onto a different char.

    Covers digit leetspeak and Cyrillic/Greek lookalikes.  The plain
    Latin i→l fold is excluded (i is an ordinary letter, not a trick).
    """
    tricky = {**_DIGIT_LEET, **_CYRILLIC, **_GREEK}
    folded = unicodedata.normalize("NFKC", text.strip()).casefold()
    return [ch for ch in folded if ch in tricky]
