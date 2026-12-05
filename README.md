# LookalikeSeeker

**Brand-impersonation scorer — find the handles and domains that look like your brand before your customers fall for them.**

LookalikeSeeker is a Python command-line tool that scores how deceptively similar a candidate handle or domain is to a real brand name, explains *why* with numbered rules and evidence, and generates the lookalike variants a brand owner should watch. It folds names through a confusable "skeleton" (0→o, 1→l, rn→m, Cyrillic/Greek lookalikes, fullwidth forms, separators), measures edit distance, and catches the classic impersonation tricks: homoglyph swaps, `brand_official` affixes, separator games, TLD swaps, brand-as-subdomain (`fleetzone.com.evil.example`), punycode homographs (`xn--…`), zero-width characters and keyboard typos.

Built for brand protection work: give it a client's real name, handle or domain, run a candidate list (followers, new domains, marketplace sellers) through `check`, and hand the client a `variants` watch-list of the names most worth monitoring or defensively registering.

- **17 numbered rules (LS-001 … LS-017)**, each with its own evidence text
- **Confusable skeleton**: digit leetspeak, Cyrillic/Greek homoglyphs, fullwidth, accents and separators all fold onto one canonical form
- **Score 0–100 with verdicts** (CRITICAL / HIGH / MEDIUM / LOW) and a per-signal explanation for every point
- **Domain-aware**: TLD swaps, brand-as-subdomain, and punycode (`xn--`) decoding with IDNA
- **Variant generator**: homoglyph, separator, doubled-letter, typo, affix and TLD variants, scored worst-first
- **Zero dependencies**: Python 3.10+ standard library only — nothing to `pip install`

## Upstream

LookalikeSeeker is an independent upgrade inspired by the public concept of **[RGCAMER/lookalike-guard](https://github.com/RGCAMER/lookalike-guard)** (MIT License), a brand-impersonation handle/domain scorer. LookalikeSeeker keeps the skeleton-scoring idea, rewrites it from scratch in dependency-free Python, and adds numbered rules with evidence, punycode decoding, affix/domain trick detection, a scored variant generator and CI-friendly exit codes. **No upstream code is copied** — every rule, table and report line here is original.

## Quick start (step by step)

You need: Python 3.10 or newer. Nothing else — no `pip install`, no API key, fully offline.

**Step 1 — Download the tool**

```bash
git clone https://github.com/CyberBoy50/LookalikeSeeker.git
cd LookalikeSeeker
```

**Step 2 — Check it runs**

```bash
python3 -m lookalikeseeker --version
```

You should see:

```
LookalikeSeeker 1.0.0
```

**Step 3 — Run the included example**

```bash
python3 -m lookalikeseeker check --brand fleetzone --file examples/candidates.txt
```

You should see (first lines):

```
LookalikeSeeker — Brand Impersonation Similarity Report

Brand:           fleetzone
Candidates:      9

Summary
  CRITICAL  5
  HIGH      3
  MEDIUM    0
  LOW       1
```

**Step 4 — Check lookalikes of your own brand**

```bash
python3 -m lookalikeseeker check --brand yourbrand yourbrand_official y0urbrand
```

Full command list: see [Usage](#usage) below. All rules: `python3 -m lookalikeseeker rules`.

## Install

LookalikeSeeker needs only Python 3.10 or newer:

```bash
git clone https://github.com/CyberBoy50/LookalikeSeeker.git
cd LookalikeSeeker
python3 -m lookalikeseeker --version
```

Optionally install the `lookalikeseeker` command:

```bash
pip install .
lookalikeseeker --version
```

## Usage

### Check candidates against a brand

```bash
# Score candidates given on the command line
python3 -m lookalikeseeker check --brand fleetzone f1eetzone fleetzone_official bluesky

# Score a list from a file (one candidate per line)
python3 -m lookalikeseeker check --brand fleetzone --file examples/candidates.txt

# Machine-readable JSON
python3 -m lookalikeseeker check --brand fleetzone.com --format json fleetzone.net

# Stricter CI gate: fail on MEDIUM or worse
python3 -m lookalikeseeker check --brand fleetzone --fail-on medium --file candidates.txt
```

The brand can be a name (`fleetzone`), a handle (`@fleetzone`) or a domain (`fleetzone.com`). Candidates can be handles or domains, mixed freely.

Exit codes make LookalikeSeeker CI-friendly: `0` = nothing at/above your `--fail-on` verdict, `1` = findings at/above it (default `--fail-on high`), `2` = usage or file error.

### Generate a brand-watch variant list

```bash
# The 50 riskiest lookalikes of a brand, worst first
python3 -m lookalikeseeker variants --brand fleetzone

# Domain brand: label variants keep the TLD, TLD swaps are added
python3 -m lookalikeseeker variants --brand fleetzone.com --limit 25 --format json
```

### List the rules

```bash
python3 -m lookalikeseeker rules
```

## Example

Real output for a fictional brand (synthetic candidates in [`examples/candidates.txt`](examples/candidates.txt)):

```bash
$ python3 -m lookalikeseeker check --brand fleetzone f1eetzone fleetzone_official bluesky
========================================================================
LookalikeSeeker — Brand Impersonation Similarity Report
========================================================================

Brand:           fleetzone
Brand skeleton:  fleetzone
Candidates:      3

Summary
------------------------------------------------------------------------
  CRITICAL  1
  HIGH      1
  MEDIUM    0
  LOW       1

Details (worst first)
------------------------------------------------------------------------

f1eetzone  —  CRITICAL similarity, score 98/100
  skeletons: brand 'fleetzone' vs candidate 'fleetzone'
  [LS-001] Skeleton identity: both fold to skeleton 'fleetzone' — visually the same name
  [LS-005] Homoglyph substitution: contains lookalike character(s) that fold into brand letters: 1

fleetzone_official  —  HIGH similarity, score 85/100
  skeletons: brand 'fleetzone' vs candidate 'fleetzoneofflclal'
  [LS-009] Affix impersonation: brand name glued to trust word 'official'

bluesky  —  LOW similarity, score 0/100
  skeletons: brand 'fleetzone' vs candidate 'bluesky'
  no impersonation signals fired
```

The full 9-candidate example file scores 5 CRITICAL, 3 HIGH and 1 LOW — including `fleetzone.com.evil.example` at 90 (LS-012, brand as subdomain) and `fl33tzone` at 98 (LS-001 + LS-005).

And the variant generator's top of the watch-list:

```bash
$ python3 -m lookalikeseeker variants --brand fleetzone --limit 12
100  CRITICAL  fleetzonе  (Cyrillic homoglyph)
100  CRITICAL  fleetzоne  (Cyrillic homoglyph)
...
 98  CRITICAL  f1eetzone  (homoglyph swap)
 98  CRITICAL  fleetz0ne  (homoglyph swap)
```

(The top rows hide Cyrillic letters inside an otherwise Latin name — exactly the trick LS-006 flags.)

Punycode homographs are decoded before scoring, so the classic `xn--80ak6aa92e.com` (Cyrillic "аррӏе") scores 100 against the brand `apple` under LS-013.

## Rules

| Rule | Signal | Points |
|------|--------|--------|
| LS-001 | Skeleton identity — same confusable skeleton, different raw string | base 92 |
| LS-002 | Exact match (case/@-insensitive) | base 100 |
| LS-003 | Edit distance 1 between skeletons (scaled for short brands) | base 78 |
| LS-004 | Edit distance 2 between skeletons (scaled by length) | base 55 |
| LS-005 | Homoglyph substitution (leetspeak digits, Cyrillic/Greek lookalikes) | bonus +6 |
| LS-006 | Mixed-script string (e.g. Latin + Cyrillic in one label) | bonus +6 |
| LS-007 | Zero-width / invisible characters hidden in the name | bonus +10 |
| LS-008 | Fullwidth letter forms | bonus +5 |
| LS-009 | Affix impersonation (`brand_official`, `support-brand`, …) | base 85 |
| LS-010 | Separator-only difference (`fleet-zone` vs `fleetzone`) | base 90 |
| LS-011 | TLD swap — same name, different TLD | base 90 |
| LS-012 | Brand as subdomain (`fleetzone.com.evil.example`) | base 90 |
| LS-013 | Punycode (`xn--`) label decoding to a brand lookalike | base 95 |
| LS-014 | Keyboard typo — QWERTY-neighbour substitution or transposition | bonus +8 |
| LS-015 | Brand containment — brand skeleton inside candidate with few extras | base 60 |
| LS-016 | Doubled-letter trick (`fleetzzone`, `fletzone`) | bonus +4 |
| LS-017 | Own-domain subdomain (`app.fleetzone.com`) — owner-controlled, not impersonation | base 10 |

## How scoring works

Every rule contributes either a **base** score or a **bonus**. The strongest base wins, bonuses stack on top, and the total is capped at 100. A similarity-ratio floor keeps near-misses visible even when no single rule dominates. Verdicts: **CRITICAL** ≥ 90, **HIGH** ≥ 70, **MEDIUM** ≥ 40, **LOW** below that.

The skeleton is the heart of it: NFKC normalisation (folds fullwidth), casefolding, zero-width stripping, accent stripping, multi-character folds (`rn→m`, `vv→w`, `cl→d`), then a per-character confusable map (digits, Cyrillic, Greek, and the `i/l/1` trio folded together), then separator removal. If two names land on the same skeleton, a human skimming a follower list or a browser address bar will read them as the same name — that is why LS-001 alone is worth 92.

Every verdict lists the signals that fired with evidence, so a client report can say *why* `f1eetzone` scored 98 instead of asking anyone to trust a bare number.

## The agency brand-watch workflow

1. Take the client's real handle/domain as `--brand`.
2. Run `variants` and hand the client the watch-list: these are the names to monitor, report, or defensively register first.
3. Collect suspicious names (new followers, copycat shops, lookalike domains from certificate-transparency feeds) into a text file and run `check --file` — CRITICAL/HIGH rows are the report-and-takedown queue.
4. Re-run weekly; `--fail-on high` makes the exit code usable in a scheduled job.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

**131 tests, all passing.** The suite covers skeleton normalisation (including Cyrillic/Greek homoglyphs, fullwidth, zero-width), Levenshtein correctness, keyboard adjacency, every rule positive and negative, punycode decoding, variant generation (no duplicates, brand excluded, worst-first), CLI exit codes and JSON output. All brands and candidates in tests and examples are synthetic.

## AUTHORISED USE ONLY

LookalikeSeeker is a defensive tool for protecting brands **you own or have written permission to protect** — your own handles and domains, or a client's under an agreed brand-protection or security review. Do not use it to create impersonation accounts, register deceptive domains, or harass legitimate namesakes: a high similarity score is a warning sign to investigate, not proof that an account is fraudulent, and many similar names are innocent (common words, real surnames, unrelated businesses in other countries). Verify before you report, and use platform/registrar reporting channels for takedowns.

## Known limits (honest list)

- **Similarity is not proof of impersonation.** The tool measures how a name *looks*, not intent, ownership or behaviour. A CRITICAL score means "investigate first", not "guilty".
- **The confusable table is a curated subset**, not the full Unicode confusables list (UTS #39). It covers digit leetspeak, the common Cyrillic/Greek lookalikes and fullwidth forms; rarer scripts (Armenian, Cherokee, mathematical alphanumerics beyond NFKC folding) can still slip past LS-001, though edit-distance rules usually still catch them at HIGH.
- **The `i/l/1` fold is aggressive by design.** Folding `i` onto `l` makes `instagram` and `lnstagram` skeleton-identical — correct for impersonation hunting, but it also means a legitimate brand containing `i` gets a slightly wider net.
- **No live availability checks.** LookalikeSeeker never queries platforms or registrars: it cannot tell you whether a variant is registered, available, or already taken down. The watch-list is for *your* monitoring workflow.
- **Registrable-domain handling is approximated** as the last two labels. Two-part public suffixes (`co.uk`, `com.pk`) are not special-cased, so subdomain/TLD reasoning on those can be off by one label.
- **Text similarity only.** Logos, profile photos, bios, follower counts and posting behaviour — often the strongest impersonation evidence — are out of scope.
- **Short brands score noisier.** For 3–4 letter brands, edit-distance bases are scaled down, but one-edit neighbours of short names are common innocent words; read the evidence before acting.

## Project layout

```text
lookalikeseeker/
├── lookalikeseeker/
│   ├── __main__.py    # python -m lookalikeseeker
│   ├── cli.py         # argument parsing, exit codes
│   ├── skeleton.py    # confusable-skeleton normalisation
│   ├── distance.py    # Levenshtein, keyboard adjacency, typo kinds
│   ├── rules.py       # the 17 numbered rules (LS-001 … LS-017) + affix list
│   ├── scorer.py      # brand/candidate parsing + scoring
│   ├── variants.py    # watch-list variant generation
│   ├── report.py      # text + JSON reports
│   └── models.py      # Signal/Verdict dataclasses, verdict bands
├── tests/             # 131 unittest tests
└── examples/          # synthetic candidate list
```

## License

MIT — see [LICENSE](LICENSE). Copyright (c) 2026 CyberBoy50.

Upstream concept: [RGCAMER/lookalike-guard](https://github.com/RGCAMER/lookalike-guard) (MIT). LookalikeSeeker is an original reimplementation with numbered rules, punycode handling and a variant generator; it is not affiliated with the upstream project.
