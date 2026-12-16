# Validation record (16 Dec 2026)

Not loaded by the skill at run time; kept as evidence of the self-review.

## Numeric check

`python3 -I scripts/loom_calc.py` → `ALL CHECKS PASSED (70 checks)`. It asserts every worked example in the skill, including three examples reproduced from sources (S1 GSM 122.3; S1 count 40s = 14.76 tex; S2 30-loom shift 1,936.4 m) and two from S18/S19 (OEE 73.5 %; MTBF 333.3 h, MTTR 2 h).

## Structural check

Every source ID used in the files exists in `references/10-sources.md`; every source listed is used; every LF-number referenced exists (LF-01 to LF-40).

## The 12 test questions

| # | Question | Result | Where answered |
| --- | --- | --- | --- |
| 1 | Explain how a complete weaving factory works? | Yes | SKILL.md "factory in one paragraph"; 01 A.1; 07 W1 |
| 2 | Calculate theoretical yarn consumption? | Yes | LF-09, LF-10, LF-29 with Q-REF numbers |
| 3 | Difference between warp and weft? | Yes | 01 A.2; SKILL.md rule 1; LF-09 vs LF-10 |
| 4 | Beam creation and consumption? | Yes | 02 D.5, E.1–E.3; LF-13, LF-14, LF-18; 07 W3 |
| 5 | Loom production and efficiency? | Yes | 03 F.2–F.3; LF-19 to LF-22; 07 W4 |
| 6 | Sizing reconciliation? | Yes | 02 D.6; LF-17; 07 W5 |
| 7 | Track a than from production to sale? | Yes | 03 H; 04 L; 08 rules 6–8; 07 W1, W6 |
| 8 | Own production vs job work? | Yes | 04 K.1–K.5; 07 W2 |
| 9 | Production cost per metre? | Yes | 05 O.2; LF-37; 07 W8 |
| 10 | Identify inventory inconsistencies? | Yes | 08 §3 queries; 07 W7 |
| 11 | How every module affects inventory and finance? | Yes (after adding the module effects matrix in 08 §0 during review) | 08 §0; 02 C.1; 04 L |
| 12 | Find missing business rules in a proposed ERP? | Yes | 08 §5 checklist; SKILL.md failure modes |

## Fixes made during review

- Corrected an air-jet production example (320.04 m, not an earlier mis-typed figure) and a shift picks example (max picks per 12 h shift at 140 rpm = 100,800).
- Corrected the yard-vs-metre direction for per-pick rates (yards give a 9.4 % higher bill).
- Removed unverified claims: a nominal bag weight, an unverified shop-floor term, Odoo Quality/Maintenance details not read.
- Added the module effects matrix (question 11).

## Limits

- Behavioural evaluation (running the skill against live prompts) was not run; only content, numeric and cross-reference checks.
- Open technical questions are listed in `references/10-sources.md`.
