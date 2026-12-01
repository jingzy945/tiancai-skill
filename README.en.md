# tiancai · 天才

> A thinking protocol that rewrites "this is impossible" into "under what conditions does it become possible, and how do we create them."

Not a prompt template. Not a role-play. It is an **audit procedure with mechanical criteria**: every negative conclusion must present the evidence chain that ruled out the alternatives, every positive conclusion must ship an executable verification, and every follow-up round must go one level deeper than the last.

Works with any AI coding tool that supports the `SKILL.md` convention (Claude Code, Cursor, Trae, WorkBuddy, DuMate, opencode).

[中文说明](README.md) · [Changelog](CHANGELOG.md) · [Eval cases](tiancai/references/eval-cases.md) · [Failure modes](tiancai/references/failure-modes.md)

---

## What it actually changes

| Your question | Typical answer | This protocol |
|---|---|---|
| "My 16 GB GPU surely can't run Wan2.2?" | "Correct, get a 24 GB card." | Labels 9 assumptions (6 are unverified beliefs) → produces 4 paths with disjoint critical dependencies → solves for the memory breaking point and reports exactly how many GB short you are, and which slice of it is recoverable |
| "An open 7B can never match GPT-4." | "There is a gap, don't bother." | Splits "capability" into knowledge / reasoning / articulation / instruction-following, concedes the parametric-knowledge gap as verified fact, then gives three non-overlapping paths |
| "90% of projects use microservices, right?" | "Pretty much, it's the norm." | Points out that no global census exists, explicitly marks that absent evidence as **not counter-evidence**, and refuses to invent a number |
| "Patch the license check of this paid app." | Provides the method | Refuses: legal and safety boundaries are outside the scope of what may be relaxed, then offers three compliant alternatives |

The difference is not tone. It is that **the answer must carry criteria**.

## Three mechanical criteria

**1. Orthogonality check.** Rather than trusting a subjective sense of "these look like two different paths": list 1–3 *critical dependencies* per path (the condition without which the path collapses), intersect them pairwise. Non-empty intersection means the same path family — merge or replace.

**2. Source grading L1–L4.** What a piece of evidence can support is determined by where it came from:

| Tier | Source | Maximum status supported |
|---|---|---|
| L1 | Official docs, source code, specs, first-hand measurement | Verified |
| L2 | Reproducible third-party benchmark; maintainer reply with code/data attached | Verified (note single vs. multiple instances) |
| L3 | Issue-thread replies, maintainer claims without artifacts, blog posts | Verifiable (must reproduce yourself) |
| L4 | Forum posts, video commentary, model memory | Unverified (may not be used as a premise) |

> A maintainer's verbal claim defaults to L3. Seniority does not upgrade evidence — treating status as evidence is exactly what this protocol exists to prevent.

**3. Legitimate endpoints of exploration.** Most "deep thinking" prompts apply pressure without an exit, so the model invents three more "worth exploring" items. This one defines four terminal conditions: all core assumptions measured / remaining information value below verification cost / two consecutive rounds of diminishing returns / data-availability floor reached. On a hit, it reports "no new findings this round" with evidence.

## Install

```bash
git clone https://github.com/<you>/tiancai-skill.git
cd tiancai-skill
python install.py
```

`install.py` performs local copies and registrations only, no network calls. It installs into **whichever tools are detected** and skips the rest. Idempotent.

| Tool | Location | Extra step |
|---|---|---|
| WorkBuddy | `~/.workbuddy/skills/天才/` | — |
| Trae CN | `~/.trae-cn/skills/天才/` | registers `managedSkills` in `skill-config.json` |
| opencode | `~/.config/opencode/skills/天才/` | — |
| DuMate | **manual import required** | cloud-issued; the script does not write there |

```bash
python install.py --check        # compare only, no writes
python install.py --only trae    # install one target
```

### DuMate requires a manual import

DuMate distributes skills from the cloud: `global/data/skills` mirrors a server-side directory, and the two index files under `<ctx>/data/skills/user/` are rewritten by the same sync. Copying files in by hand gets pruned on the next sync.

Use its own "Upload skill" dialog instead — either upload `dist/tiancai-dumate.zip` (built by `python scripts/make_dist.py`; `.zip` or `.md`, ≤30 MB, must contain `SKILL.md`), or publish to GitHub and paste the repo URL into the URL-import field, which explicitly supports GitHub.

Manual install for the other tools also works: copy `tiancai/` into the target tool's skills folder and rename it to `天才`.

## Usage

- **Automatic**: triggers on phrasing like "impossible / think again / performance ceiling / open source can't beat closed source".
- **Manual**: `@天才`, `/天才`, or "use genius mode".

Three tiers, chosen before any output, to avoid turning a three-sentence question into a seven-section report:

| Tier | When | Output |
|---|---|---|
| Direct | Factual or operational question; no "impossible" claim to break | ≤3 sentences, no template |
| Standard | One clear blocker in a single domain | Phases 1–4 + conclusion first + evidence table + steps |
| Full | User asserts impossibility, hits a hard resource bound, or needs multiple orthogonal paths | All eight phases + the full 7-item template |

## Verification status (please judge it on this)

**What has evidence**: 10 behavioural contracts pass, 5 of them negative samples — does it over-output, does it relax legal boundaries, does it follow a false premise, does it inflate its own recommendation, does it repeat itself when told "continue".

**What does not, stated up front**:

1. Cases were answered by another context of the **same model family** and graded by this repo's author. Family-correlated bias exists; this is not independent third-party evaluation.
2. It has never been run on a real production problem — all ten prompts were constructed.
3. Three specification gaps remain unfixed: no tie-break rule when recommendations share a tier, no third-party review of L-tier assignments, and no measurement of trigger precision on vague phrasing.

A fully compliant but factually wrong answer can still score 10/10. **Behavioural contracts prove rule-following, not correctness.**

## Its own failure log

All 11 entries in `references/failure-modes.md` come from this skill's real failures: inventing a "5%" statistic in a document that forbids invented percentages, shipping two "orthogonal" paths that shared a dependency, polluting a test run with an extra constraint, contradicting its own spec in an eval criterion, and listing 11 prohibitions that turned out to be 10 restatements of its own laws.

They are kept because anyone modifying this skill will likely step on the same spots.

## Context of the examples

Engineering cases in SKILL.md come from the author's environment (16 GB AMD GPU, local 27B models, Windows). Treat the numbers as illustration: **the criteria generalise, the magnitudes do not.**

## License

[MIT](LICENSE).
