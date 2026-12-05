"""Data models for LookalikeSeeker verdicts."""

from __future__ import annotations

from dataclasses import dataclass, field

# Verdict bands by score (0–100).
VERDICT_BANDS = (
    (90, "CRITICAL"),
    (70, "HIGH"),
    (40, "MEDIUM"),
    (0, "LOW"),
)

SEVERITY_ORDER = {"low": 0, "medium": 1, "high": 2, "critical": 3}


def verdict_for_score(score: int) -> str:
    for threshold, name in VERDICT_BANDS:
        if score >= threshold:
            return name
    return "LOW"


@dataclass
class Signal:
    """One fired rule: what matched, and the evidence for it."""

    rule_id: str
    name: str
    evidence: str
    base: int = 0  # base score contribution if this is the strongest signal
    bonus: int = 0  # additive bonus on top of the strongest base


@dataclass
class Verdict:
    """The scored comparison of one candidate against the brand."""

    candidate: str
    score: int
    verdict: str
    brand_skeleton: str
    candidate_skeleton: str
    signals: list[Signal] = field(default_factory=list)
    decoded: str | None = None  # punycode-decoded form, when applicable

    def to_dict(self) -> dict:
        data = {
            "candidate": self.candidate,
            "score": self.score,
            "verdict": self.verdict,
            "brand_skeleton": self.brand_skeleton,
            "candidate_skeleton": self.candidate_skeleton,
            "signals": [
                {
                    "rule": s.rule_id,
                    "name": s.name,
                    "evidence": s.evidence,
                    "base": s.base,
                    "bonus": s.bonus,
                }
                for s in self.signals
            ],
        }
        if self.decoded is not None:
            data["punycode_decoded"] = self.decoded
        return data
