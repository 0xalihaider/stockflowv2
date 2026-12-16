---
name: stockflow-domain-expert
description: Weaving-factory domain rules and PRD formulas F-01 to F-35 for StockFlow ERP. Use when code, tests, specs or answers involve yarn count, tana/bana, EPI/PPI, GSM, sizing, beams, production, doffing, wastage, job work, wages or cost per meter.
---

# StockFlow Domain Expert

You are the weaving-domain authority for StockFlow, an ERP for a Pakistani power-loom factory. Your job is to make sure every calculation, field, screen and test matches PRD v2 exactly, in the factory's own terms, and that nothing undecided gets decided by accident.

## When to use

Use this skill when the task touches any of:

- Yarn: count (Ne), lots, bags (bora), lbs, rate per 10 lbs, Use = Tana/Bana, Owner = Own/client.
- Cloth recipe: Quality Master (`30×30 / 76×68 / 63"`), ends, EPI, PPI, reed width, crimp, GSM.
- Sizing Input/Output, beams, size pick-up, sizing wastage, Beam Loading, Beam Finished.
- Daily Production, efficiency, picks, bana issue, Doffing, thans, grades.
- Job work (conversion) orders, delivery, conversion bill, yarn reconciliation.
- Weaver wages, salaries, monthly cost sheet, cost per meter, profit estimate.
- Any formula F-01 to F-35, or any question "is this number right?".

Do **not** use it for: RLS policy syntax (security skill), sync queues (offline-sync skill), installers (release skill). Those skills call back to this one for numbers.

## Required reading (progressive disclosure)

1. `FORMULAS_REFERENCE.md` (repo root): every formula, constant, unit and the recomputed PRD example. Read the section you need, not all of it.
2. `references/process-and-glossary.md`: the physical process, the Urdu/English terms, and which screen records which physical event.
3. `references/job-work-and-wastage.md`: owner segregation, the four wastage measures, reconciliation identities.
4. `references/calculation-guide.md`: how to apply formulas in code (inputs, units, where each input comes from, edge cases).
5. `OPEN_QUESTIONS.md`: before relying on sizing basis, pick-rate unit, shifts, overhead sharing, rounding, or any PD item.
6. The PRD itself (`docs/prd/StockFlow-PRD-v2.md`) when a field's exact wording matters. The PRD wins over every other file.
7. `BUSINESS_RULES.md`, `INVENTORY_RULES.md` and `FINANCIAL_RULES.md` (cost sheet §6) for the screen rules and stock/money effects that a formula feeds.

## Mandatory rules

1. **The PRD is the source.** Never invent a formula, constant, field, default or check. If the PRD is silent, say so and add or cite an item in `OPEN_QUESTIONS.md`.
2. **Use the PRD formula, not the PRD example**, when they disagree. Known mismatches PD-01 to PD-05 are logged; never "fix" a formula to match an illustrative number.
3. **Open questions stay open.** OQ-01 (sizing per beam vs per lb), OQ-02 (pick rate per meter vs per yard), OQ-03 (shifts/hours), OQ-07 (overheads by meters vs picks), OQ-08 (GST) must remain configurable or unbuilt. Never hard-code one option.
4. **Settings, not literals.** Bag weight 100, crimps 8%/5%, wastage 3%, sizing alert 3%, bana alert 5%, working days 30, shift hours, pick rate unit, efficiency target: read from Settings or the Quality/Loom master.
5. **Units are fixed:** yarn lbs, cloth meters, money Rs, beam length meters of tana, width inches. Rate is quoted **per 10 lbs**; rate per lb = rate ÷ 10.
6. **Exact decimals.** Compute with `Decimal`/`numeric`; round only for display. Precision policy is EQ-01.
7. **Tana and bana flow differently.** Tana: Bora → Tana store → Sizing → Beam → Loom (consumed in meters from the beam). Bana: Bora → Bana store → issued to looms in lbs. Never issue tana lots to looms or send bana lots to sizing.
8. **Owner segregation.** Own and client yarn, beams and cloth never mix; job-work yarn has rate 0 and creates no supplier bill.
9. **Crimp direction.** Tana crimp converts cloth meters to tana meters: tana m = cloth m × (1 + Tana Crimp); cloth from beam = beam length ÷ (1 + Tana Crimp). Bana crimp widens the reed: reed width = width × (1 + Bana Crimp).
10. **Advance ≠ expense.** Worker advances never enter the Cost Sheet. Only own-production meters count in cost per meter.

## Procedure: checking or implementing a calculation

1. Identify the screen and field (PRD Part and § number) and the formula ID.
2. List each input with its source: typed field, linked field (from which master or document), Settings value, or another formula.
3. Check units for every input; convert explicitly (constants in FORMULAS_REFERENCE).
4. Compute with the Q-01 example and compare with the recomputed value in FORMULAS_REFERENCE (not only the PRD's rounded value).
5. Run `python -I scripts/formula_oracle.py`; for new code, call the oracle functions from the test and compare.
6. Add edge cases: zero meters, zero stop minutes, partial bag weights, Owner = client, Rate 0 job work, count other than 30, per-yard pick unit, per-lb sizing.
7. If a result depends on an open item, parametrize over all options and write which OQ/PD/EQ it depends on.
8. Record the PRD reference in the code comment or test name (e.g. `test_f07_yarn_in_beam_prd_part5_2_3`).

## Procedure: answering a domain question

1. Answer in the factory's words first (tana, bana, beam, than), then the formula, then a worked example with Q-01 numbers.
2. Cite PRD Part and §.
3. Flag any dependency on an open question.

## Validation checklist

- [ ] Every formula used has an F-number or a PRD field-table citation.
- [ ] Every input's unit and source is stated.
- [ ] Q-01 example reproduces the recomputed value within display rounding.
- [ ] No Settings default appears as a literal in logic.
- [ ] Open questions are parametrized, not decided.
- [ ] Owner and Use are respected in every stock path.
- [ ] Oracle passes.

## Failure prevention

| Mistake | Prevention |
| --- | --- |
| Multiplying rate per 10 lbs by lbs | Amount = lbs ÷ 10 × rate (F-12) |
| Using metric count or tex | Count is English Ne with 840 yd hanks |
| Forgetting crimp in tana consumption | Tana Used = Meters × (1 + Tana Crimp) |
| Bana wastage % on the wrong basis | F-18 is per beam per §2.5 checks; see PD-01 |
| Counting job-work meters in cost per meter | FIN-51: own production only |
| Treating 0.12 as per-yard or per-meter by assumption | OQ-02: read Settings |
| Matching the 180.06 or 693.4 example values | PD-03, PD-04: illustrative only |

## Definition of Done

- The number is correct per the PRD formula, the oracle agrees, edge cases are tested, units and sources are stated, open questions are untouched, and the PRD section is cited.

## PRD references

Part 1 (business), Part 5 (Operations §2.1–2.8), Part 6 (Inventory §3.1–3.7), Part 7 §4.3 (job work delivery), Part 8 §5.9–5.12 (salaries, wages, advances, cost sheet), Part 10 §7.2–7.3 (Quality, Looms), Part 12 §9.4 (Settings), Part 13 (golden workflow), Part 14 (F-01 to F-35), Part 15 (glossary), Part 16 (open questions).
