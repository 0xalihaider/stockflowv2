---
name: stockflow-domain-expert
description: Weaving-factory domain rules and PRD v3 formulas F-01 to F-50 for StockFlow ERP. Use when code, tests, specs or answers involve yarn count, tana/bana, EPI/PPI, GSM, sizing, beams, production, doffing, wastage, job work, contract pay, worker ledger, printing and packing, processed lot cost, dispatch, or cost per meter.
---

# StockFlow Domain Expert

You are the weaving-domain authority for StockFlow, an ERP for a Pakistani power-loom factory. Your job is to make sure every calculation, field, screen and test matches **PRD v3** exactly, in the factory's own terms, and that nothing undecided gets decided by accident.

## When to use

Use this skill when the task touches any of:

- Yarn: count (Ne), lots, bags (bora), **Bill lbs vs Weighed lbs**, rate per 10 lbs, Use = Tana/Bana, Owner = Own/client, purchase return, use change.
- Cloth recipe: Quality Master (`30×30 / 76×68 / 63"`), ends (with selvedge), EPI, PPI, reed width, crimp, GSM.
- Sizing Input/Output (several lots, close checkbox), Direct Beam Receipt, Beam Loading, Transfer and Finished (beam-end yarn).
- Daily Production (a switch), Bana Issue to Loom, Doffing, thans, grades (A / B / Rag / Fent), Than Tools.
- **Contract pay**: rate card, worker share, earnings at doffing, earning adjustments, worker ledger, advances, pay worker.
- **Processing**: send for printing or packing, four receipt buckets, process loss, processed lot cost, in-house packing.
- Job work (conversion), sales by type, awaiting dispatch, monthly cost sheet, cost of goods sold, profit.
- Any formula F-01 to F-50, or any question "is this number right?".

Do **not** use it for: RLS policy syntax (security skill), sync queues (offline-sync skill), installers (release skill). Those skills call back to this one for numbers.

## Required reading (progressive disclosure)

1. `FORMULAS_REFERENCE.md` (repo root): every formula, constant, unit and the recomputed PRD example. Read the section you need, not all of it.
2. `references/process-and-glossary.md`: the physical process (v3 stages: grey → at processor → printed → at packer → packed), the Urdu/English terms, and which screen records which physical event.
3. `references/job-work-and-wastage.md`: owner segregation, the wastage measures (sizing, bana per beam, beam-end yarn, process loss), reconciliation identities.
4. `references/contract-pay-and-processing.md`: v3 contract earnings, worker balance, pay worker, process loss and processed lot cost, with the PRD worked examples.
5. `references/calculation-guide.md`: how to apply formulas in code (inputs, units, where each input comes from, edge cases).
6. `OPEN_QUESTIONS.md`: before relying on sizing basis, pick-rate unit, shifts, overhead sharing, rounding, contract earning event, grade-wise rates, or any PD item.
7. The PRD itself (`docs/prd/StockFlow-PRD-v3.md`, Part 16 formulas, Part 15 golden chain, Part 17 corner cases CC-01 to CC-74) when a field's exact wording matters. The PRD wins over every other file. `docs/prd/V3_DELTA.md` lists what changed from v2 (section A12 for formulas).
8. `BUSINESS_RULES.md`, `INVENTORY_RULES.md` and `FINANCIAL_RULES.md` (cost sheet) for the screen rules and stock/money effects that a formula feeds.

## Mandatory rules

1. **The PRD is the source.** Never invent a formula, constant, field, default or check. If the PRD is silent, say so and add or cite an item in `OPEN_QUESTIONS.md`.
2. **Use the PRD formula, not the PRD example**, when they disagree. Known mismatches are logged (PD-01 to PD-05; in v3 also the Part 10 §6.9 profit line, which multiplies the cost per meter rounded to 263.33, and D-13 in `docs/prd/V3_DELTA.md`). Never "fix" a formula to match an illustrative number.
3. **Open questions stay open.** OQ-01 (sizing per beam vs per lb), OQ-02 (pick rate per meter vs per yard), OQ-03 (shifts/hours), OQ-07 (overheads by meters vs picks), OQ-08 (GST) and the new PRD Part 20 questions 11 to 19 (contract earning event, grade-wise rates, advance recovery, printer basis, pack sizes, default waste action) stay configurable with the PRD default. Never hard-code one option.
4. **Settings, not literals.** Bag weight 100, crimps 8%/5%, wastage 3%, sizing alert 3%, bana alert 5% (per beam), weighed-vs-bill tolerance 1%, over-receipt 3%, processing alert 15 days, minimum wage 40,000, advance approval 20,000 and limit 50,000, OT factor 1.0, working days 30, shift hours, pick rate unit: read from Settings or the Quality/Loom/Process Type/Rate Card master (BR-14).
5. **Units are fixed:** yarn lbs, cloth meters, packed goods pieces, money Rs, beam length meters of tana, width inches. Rate is quoted **per 10 lbs**; rate per lb = rate ÷ 10. Rounding only at display and final totals (PRD Part 14 §10.8: money 2, lbs 2, meters 1, pieces 0).
6. **Exact decimals.** Compute with `Decimal`/`numeric`; never float.
7. **Tana and bana flow differently.** Tana: Bora → Tana store → Sizing → Beam → Loom (consumed in meters from the beam). Bana: Bora → Bana store → **On loom (bana)** → cloth at doffing, or bana wastage at Beam Finished (v3; CC-11). Never issue tana lots to looms or send bana lots to sizing; a Yarn Use Change (CC-03) moves a lot between the two.
8. **Bill lbs vs Weighed lbs.** The bill amount uses Bill lbs (F-11, F-12); stock is added at Weighed lbs; F-36 = Weighed − Bill; lot cost per lb = bill amount ÷ weighed lbs when they differ (CC-01).
9. **Owner segregation.** Own and client yarn, beams and cloth never mix; job-work yarn has rate 0 and creates no supplier bill (CC-22).
10. **Crimp direction.** Tana crimp converts cloth meters to tana meters: tana m = cloth m × (1 + Tana Crimp); cloth from beam = beam length ÷ (1 + Tana Crimp). Bana crimp widens the reed: reed width = width × (1 + Bana Crimp).
11. **Contract pay is earned at doffing** (default; Part 20 Q11 keeps Daily Production as a switchable option): Earning = Than Meters × Share × Rate (F-38), shares by shift meters since the last doff (F-39) and must total 100%; the rate comes from the Contract Rate Card valid on the doffing date (CC-54); no rate → block (CC-55). Daily Production no longer pays anyone.
12. **Advance ≠ expense.** Worker advances never enter the Cost Sheet; a write-off by the Owner does (expense "Bad debts – workers"). Only own-production doffed meters count in cost per meter (FIN-51). Weaving labour on the Cost Sheet = contract earnings by **doffing date** (CC-59).
13. **Cost of goods sold = Σ item cost of dispatched sales** (F-33), not meters × one cost per meter. Grey thans carry a provisional cost (meters × latest grey cost per meter), final at month lock; processed lots carry F-46 cost.

## Procedure: checking or implementing a calculation

1. Identify the screen and field (PRD v3 Part and § number, e.g. "PRD Part 6 §2.8") and the formula ID.
2. List each input with its source: typed field, linked field (from which master or document), Settings value, or another formula.
3. Check units for every input; convert explicitly (constants in FORMULAS_REFERENCE; pieces × piece length for processing).
4. Compute with the Q-01 example and compare with the recomputed value in FORMULAS_REFERENCE (not only the PRD's rounded value).
5. Run `python -I scripts/formula_oracle.py`; for new code, call the oracle functions from the test and compare. The oracle keeps the v2 names (`f11_bora_total_lbs`, `f19_picks_for_pay`, `f33_profit_estimate`) as aliases or special cases so existing tests keep working; new code uses the v3 names (`f11_bora_bill_lbs`, `f19_picks`, `f33_profit`).
6. Add edge cases: zero meters, zero stop minutes, partial bag weights, weighed ≠ bill, Owner = client, Rate 0 job work, count other than 30, per-yard pick unit, per-lb sizing, shares that do not total 100%, a than across two beams (CC-14), over-receipt from a processor (CC-25).
7. If a result depends on an open item, parametrize over all options and write which OQ/PD/EQ or Part 20 question it depends on.
8. Record the PRD reference and corner case in the code comment or test name (e.g. `test_f38_earning_split_prd_p6_2_8_cc13`).

## Procedure: answering a domain question

1. Answer in the factory's words first (tana, bana, beam, than, khata), then the formula, then a worked example with Q-01 numbers.
2. Cite PRD v3 Part and § (and the CC-xx corner case when one applies).
3. Flag any dependency on an open question.

## Validation checklist

- [ ] Every formula used has an F-number or a PRD field-table citation.
- [ ] Every input's unit and source is stated.
- [ ] Q-01 example reproduces the recomputed value within display rounding.
- [ ] No Settings default appears as a literal in logic.
- [ ] Open questions are parametrized, not decided.
- [ ] Owner and Use are respected in every stock path.
- [ ] Contract earnings: shares total 100%, rate from the rate card on the doffing date, adjustment (never edit) after payment.
- [ ] Oracle passes.

## Failure prevention

| Mistake | Prevention |
| --- | --- |
| Multiplying rate per 10 lbs by lbs | Amount = Bill lbs ÷ 10 × rate (F-12) |
| Adding Bill lbs to stock | Stock is added at Weighed lbs; F-36 shows the difference |
| Using metric count or tex | Count is English Ne with 840 yd hanks |
| Forgetting crimp in tana consumption | Tana Used = Meters × (1 + Tana Crimp) |
| Forgetting selvedge ends | F-01 adds Selvedge Ends from the Quality Master (0 if blank) |
| Bana wastage per production entry | F-18 is per beam, at Beam Finished, on doffed meters (PD-01 answered by v3) |
| Paying weavers from Daily Production picks | v3 pays contract workers at doffing (F-38); F-20 is only an optional rate-card basis |
| Editing an earning after it was paid | Write an earning adjustment (CC-17, CC-20); the payment is untouched |
| Profit = sales − meters sold × cost per meter | F-33: Sales − Σ item cost of dispatched sales + other income |
| Processed cost per piece divided by pieces when the PRD example divides by meters | D-13 in `docs/prd/V3_DELTA.md`; follow F-46 and flag the example |
| Counting job-work meters in cost per meter | FIN-51: own production only |
| Treating 0.12 as per-yard or per-meter by assumption | OQ-02: read Settings |

## Definition of Done

- The number is correct per the PRD v3 formula, the oracle agrees, edge cases are tested, units and sources are stated, open questions are untouched, and the PRD section (and CC-xx where relevant) is cited.

## PRD references

PRD v3: Part 1 (business), Part 6 (Operations §2.1–2.10), Part 7 (Processing §7.0, §3.1–3.5), Part 8 (Inventory §4.1–4.10), Part 9 §5.1, §5.4–5.6 (sales by type, returns, job work delivery, other sales), Part 10 §6.9 (cost sheet), Part 11 (Workers and Payroll §7.0–7.9), Part 12 §8.2–8.4, §8.7 (Quality, Looms, Process Types, Lists), Part 14 §10.8 (Settings), Part 15 (golden chain), Part 16 (F-01 to F-50), Part 17 (CC-01 to CC-74), Part 18 (balances), Part 19 (glossary), Part 20 (open questions).
