"""Numbered detection rules (LS-001 … LS-016) for LookalikeSeeker.

Each rule contributes either a *base* score (the strongest base wins) or a
*bonus* added on top.  The final score is capped at 100.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Rule:
    rule_id: str
    name: str
    kind: str  # "base" or "bonus"
    points: int  # base score, or bonus points
    description: str


RULES: tuple[Rule, ...] = (
    Rule("LS-001", "Skeleton identity", "base", 92,
         "Candidate and brand fold to the same confusable skeleton "
         "(0→o, 1→l, rn→m, Cyrillic/Greek lookalikes, separators stripped) "
         "but the raw strings differ — visually identical, technically different."),
    Rule("LS-002", "Exact match", "base", 100,
         "Candidate is character-for-character the brand (case/@-insensitive). "
         "Either the real account or a perfect clone string."),
    Rule("LS-003", "Edit distance 1", "base", 78,
         "Skeletons differ by exactly one insertion, deletion or substitution "
         "(scaled down for very short brands)."),
    Rule("LS-004", "Edit distance 2", "base", 55,
         "Skeletons differ by exactly two edits (scaled by brand length)."),
    Rule("LS-005", "Homoglyph substitution", "bonus", 6,
         "Candidate contains leetspeak digits or Cyrillic/Greek lookalike "
         "letters that fold into the brand's letters."),
    Rule("LS-006", "Mixed-script string", "bonus", 6,
         "Candidate mixes letters from two or more scripts (e.g. Latin + "
         "Cyrillic) — a hallmark of homoglyph impersonation."),
    Rule("LS-007", "Zero-width characters", "bonus", 10,
         "Candidate hides zero-width/invisible characters inside the name, "
         "so it renders like the brand but is a different string."),
    Rule("LS-008", "Fullwidth characters", "bonus", 5,
         "Candidate uses fullwidth letter forms (ｆｌｅｅｔ…) that render "
         "wide but read as the brand."),
    Rule("LS-009", "Affix impersonation", "base", 85,
         "Candidate is the brand plus a trust word (official, support, "
         "verify, real, team…) as prefix or suffix, with or without a separator."),
    Rule("LS-010", "Separator-only difference", "base", 90,
         "Candidate differs from the brand only by hyphens, underscores, "
         "dots or case (fleet-zone vs fleetzone)."),
    Rule("LS-011", "TLD swap", "base", 90,
         "Domain candidate keeps the brand's name but changes the TLD "
         "(fleetzone.net vs the real fleetzone.com)."),
    Rule("LS-012", "Brand as subdomain", "base", 90,
         "Brand name appears as a subdomain of somebody else's domain "
         "(fleetzone.com.evil.example) so the brand is what the eye reads first."),
    Rule("LS-013", "Punycode lookalike", "base", 95,
         "An xn-- (punycode) domain label decodes to a string whose "
         "skeleton matches the brand — the classic IDN homograph attack."),
    Rule("LS-014", "Keyboard typo", "bonus", 8,
         "The single differing letter is a QWERTY neighbour of the brand's "
         "letter, or two adjacent letters are transposed — a fat-finger typo "
         "an impersonator can register."),
    Rule("LS-015", "Brand containment", "base", 60,
         "The brand skeleton sits inside the candidate skeleton (or vice "
         "versa) with only a few extra characters that are not a known affix."),
    Rule("LS-016", "Doubled-letter trick", "bonus", 4,
         "Candidate differs only by one doubled or undoubled letter "
         "(fleetzzone, fletzone)."),
    Rule("LS-017", "Own-domain subdomain", "base", 10,
         "Candidate is a subdomain of the brand's own registrable domain "
         "(app.fleetzone.com vs fleetzone.com) — controlled by the brand "
         "owner, so not impersonation despite the shared name."),
)

RULES_BY_ID = {rule.rule_id: rule for rule in RULES}

# Trust words commonly glued onto a brand name by impersonators.
AFFIXES: tuple[str, ...] = (
    "official", "support", "help", "helpdesk", "real", "verify",
    "verified", "team", "care", "service", "services", "online",
    "global", "hq", "the", "get", "my", "app", "login", "secure",
    "account", "accounts", "billing", "sales", "shop", "store",
    "news", "updates", "fan", "fans", "page", "desk", "center",
    "centre", "hub", "pk", "uk", "us", "usa", "uae",
)
