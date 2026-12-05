"""Edit distance and keyboard-typo analysis for LookalikeSeeker."""

from __future__ import annotations


def levenshtein(a: str, b: str) -> int:
    """Classic Levenshtein edit distance (insert/delete/substitute)."""
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    previous = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        current = [i]
        for j, cb in enumerate(b, start=1):
            current.append(
                min(
                    previous[j] + 1,  # deletion
                    current[j - 1] + 1,  # insertion
                    previous[j - 1] + (0 if ca == cb else 1),  # substitution
                )
            )
        previous = current
    return previous[-1]


def similarity_ratio(a: str, b: str) -> float:
    """1.0 for identical strings, 0.0 for completely different ones."""
    longest = max(len(a), len(b))
    if longest == 0:
        return 1.0
    return 1.0 - levenshtein(a, b) / longest


# QWERTY rows used for keyboard-adjacency (fat-finger) detection.
_KEYBOARD_ROWS = (
    "1234567890",
    "qwertyuiop",
    "asdfghjkl",
    "zxcvbnm",
)


def _build_neighbours() -> dict[str, set[str]]:
    neighbours: dict[str, set[str]] = {}
    for row in _KEYBOARD_ROWS:
        for idx, ch in enumerate(row):
            near = neighbours.setdefault(ch, set())
            if idx > 0:
                near.add(row[idx - 1])
            if idx + 1 < len(row):
                near.add(row[idx + 1])
    # Vertical neighbours: same column (±1) in the row above/below.
    for r, row in enumerate(_KEYBOARD_ROWS):
        for idx, ch in enumerate(row):
            for other_row in (_KEYBOARD_ROWS[r - 1] if r > 0 else "",
                              _KEYBOARD_ROWS[r + 1] if r + 1 < len(_KEYBOARD_ROWS) else ""):
                for delta in (-1, 0, 1):
                    j = idx + delta
                    if 0 <= j < len(other_row):
                        neighbours[ch].add(other_row[j])
    return neighbours


KEYBOARD_NEIGHBOURS = _build_neighbours()


def are_keyboard_neighbours(a: str, b: str) -> bool:
    """True if *a* and *b* sit next to each other on a QWERTY keyboard."""
    return b in KEYBOARD_NEIGHBOURS.get(a, set())


def single_edit_kind(a: str, b: str) -> str | None:
    """Classify the single edit turning *a* into *b*, or None if not one edit.

    Returns one of: "substitution", "keyboard-substitution",
    "transposition", "insertion", "deletion".
    """
    if a == b:
        return None
    if len(a) == len(b):
        diffs = [i for i, (ca, cb) in enumerate(zip(a, b)) if ca != cb]
        if len(diffs) == 1:
            i = diffs[0]
            if are_keyboard_neighbours(a[i], b[i]):
                return "keyboard-substitution"
            return "substitution"
        if len(diffs) == 2:
            i, j = diffs
            if j == i + 1 and a[i] == b[j] and a[j] == b[i]:
                return "transposition"
        return None
    if abs(len(a) - len(b)) != 1:
        return None
    longer, shorter = (a, b) if len(a) > len(b) else (b, a)
    for i in range(len(longer)):
        if longer[:i] + longer[i + 1:] == shorter:
            return "insertion" if len(b) > len(a) else "deletion"
    return None


def doubled_letter_only_diff(a: str, b: str) -> bool:
    """True if *b* differs from *a* only by one doubled/undoubled letter.

    E.g. "fleetzone" vs "fleetzzone" (doubled) or "fletzone" (undoubled).
    """
    if a == b or abs(len(a) - len(b)) != 1:
        return False
    longer, shorter = (a, b) if len(a) > len(b) else (b, a)
    for i in range(len(longer) - 1):
        if longer[i] == longer[i + 1] and longer[:i] + longer[i + 1:] == shorter:
            return True
    return False
