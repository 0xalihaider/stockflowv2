# Skill Evaluation Results

Run date: 16 December 2026. Validator: `python -I tools/validate_pack.py` → **491/491 checks passed**. Formula oracle: **ALL FORMULA CHECKS PASSED**.

## What was evaluated, and how

| Check | Method | Result |
| --- | --- | --- |
| Skill structure | 8 skills; YAML frontmatter; `name` = folder; description ≤ 1024 chars; SKILL.md < 500 lines; all required sections (When to use, Required reading, Mandatory rules, Procedure, Validation checklist, Failure prevention, Definition of Done, PRD references); ≥ 2 reference files | Pass |
| Links | every `references/…`, `scripts/…` and root document named in a SKILL.md exists | Pass |
| Formula coverage | F-01..F-35 present in the PRD, in `FORMULAS_REFERENCE.md`, and implemented in the oracle | 35/35 |
| Formula correctness | oracle recomputes every PRD worked example with Decimal arithmetic | Pass (mismatches inside the PRD logged as PD-01..PD-05, PD-19) |
| Rule IDs | every ID cited in any file (231) is defined in a rule file | Pass |
| PRD fidelity | permission table compared line by line with PRD Part 12 §9.2; OQ-01..09 compared with PRD Part 16 | Verbatim |
| Scenario coverage | 45 scenarios (5–6 per skill); each scenario's rule IDs must be defined **and reachable from that skill's own required reading** | Pass |
| Scenario numbers | 14 oracle checks embedded in scenarios (bill totals, due dates, efficiencies, balances, statuses) | Pass |
| Contradiction probes | consistent values across files (bag weight 100 lbs, sizing alert 3%, bana alert 5%, image 1600 px, WebP 80 since ADR-0001); no file recommends `synchronous=OFF`, last-write-wins, float money, shipping service_role, a stock column as truth, an assumed Tkinter migration, or Manager edits without the same-day setting | Pass |

## Issues the validation found and fixed

1. **19 scenario rules not reachable from their skill** (first run). For example, the QA skill's Bora Entry test needed BR-21/BR-22, but the skill did not list `BUSINESS_RULES.md` in its required reading. Fixed by adding the missing rule files to the required reading of all eight skills.
2. **Advance stored vs derived**: a reconciliation query read a stored `advance` column while the posting pattern derives it (F-28). Aligned on derived.
3. **Rollback wording**: the first version could have lost post-upgrade entries on restore. Rewritten: restore the pre-upgrade backup only after post-upgrade entries have synced.
4. **Audit log exception**: one reference allowed migrations to modify audit rows, which conflicted with PERM-10. Removed.
5. **Two new PRD discrepancies found** while writing the golden scenario: PD-19 (Meezan Bank 350,000 vs 450,000 after the cleared cheque) and PD-20 (overtime factor has no field).

## Coverage of the requested example scenarios

| Requested scenario | Covered by |
| --- | --- |
| Saving a Bora Entry produces correct yarn stock and supplier bill | domain-expert #1, transaction-integrity #1, qa-engineer #1 |
| Sizing Output reconciles yarn sent, in beams, returned and wastage | domain-expert #2, qa-engineer #2 |
| Production deducts the correct Bana and Tana | domain-expert #3, transaction-integrity #3, qa-engineer #3 |
| Partial payment updates bill, party ledger and cash/bank consistently | transaction-integrity #2, qa-engineer #4 |
| A Manager cannot modify an existing saved transaction | security-engineer #1, qa-engineer #6 (P-02, P-03, P-04) |
| Offline entries survive application restart | offline-sync #1, #6, qa-engineer #5 |
| Failed synchronization does not lose local data | offline-sync #2, #3 |
| A production build works without the development environment | release-engineer #1 |

## Scenario results by skill

### stockflow-desktop-architect (5 scenarios)

| # | Scenario | Rules checked | Oracle checks | Result |
| --- | --- | --- | --- | --- |
| 1 | Migrate StockFlow from Tkinter to PySide6. | — | 0 | Pass |
| 2 | The Sales Invoice window freezes for 5 seconds when saving on slow internet. | SYNC-04 | 0 | Pass |
| 3 | Build the Daily Production entry screen. | BR-27, F-15, PERM-01 | 0 | Pass |
| 4 | Put the Supabase query for parties directly in the combobox code to keep it simple. | — | 0 | Pass |
| 5 | Data folder is C:\StockFlow\data; it fails on Linux. | — | 0 | Pass |

### stockflow-domain-expert (6 scenarios)

| # | Scenario | Rules checked | Oracle checks | Result |
| --- | --- | --- | --- | --- |
| 1 | A Bora Entry has two lines from Example Cotton Mills, Owner Own: Cotton 30s Tana lot T-031, 5 bags, and Cot… | F-11, F-12, F-23, BR-20, BR-22, FIN-01 | 2 | Pass |
| 2 | Sizing Output SO-012 received 2 beams of 1,080 m with 4,788 ends of 30s yarn from 500 lbs sent; 38 lbs came… | F-07, F-08, F-09, BR-24, INV-R2 | 1 | Pass |
| 3 | Loom L-07 (RPM 140) made 30 m of Q-01 on a 12-hour shift with 60 stop minutes and was issued 6.2 lbs of ban… | F-15, F-16, F-19, BR-27, OQ-02, PD-01 | 2 | Pass |
| 4 | Job-work order JW-007 for Example Traders: received 660 lbs, delivered 1,000 m of Q-01, nothing returned, 2… | F-35, F-21, BR-30, FIN-51, INV-04 | 1 | Pass |
| 5 | The cost sheet example says 693.4 lbs of tana for 3,000 m but F-03 gives 0.2244 lbs/m. Which do we implement? | PD-03, FIN-52, F-32 | 0 | Pass |
| 6 | Hard-code sizing charges as per beam since that's what most units do. | OQ-01 | 0 | Pass |

### stockflow-offline-sync (6 scenarios)

| # | Scenario | Rules checked | Oracle checks | Result |
| --- | --- | --- | --- | --- |
| 1 | Make Bora Entry work when the internet is down, and make sure entries survive an app restart. | SYNC-01, SYNC-02, SYNC-03, SYNC-04 | 0 | Pass |
| 2 | Supabase returned 500 for half the queue. Can we clear the failed rows so new ones go through? | SYNC-07, SYNC-08, SYNC-05 | 0 | Pass |
| 3 | Two offline PCs both sold than TH-0505. What happens at sync? | SYNC-09, SYNC-12, EQ-03, BR-50 | 0 | Pass |
| 4 | Attach a bill photo while offline. | SYNC-14, SYNC-15 | 0 | Pass |
| 5 | Number invoices offline as SA-0034, SA-0035 on each PC. | EQ-02, SYNC-13 | 0 | Pass |
| 6 | Power was cut right after the server saved a payment but before the PC marked it done. | SYNC-06, SYNC-03 | 0 | Pass |

### stockflow-performance-engineer (5 scenarios)

| # | Scenario | Rules checked | Oracle checks | Result |
| --- | --- | --- | --- | --- |
| 1 | Stock Summary takes 9 seconds with a year of data. Store current stock in a column instead. | INV-01, INV-E4 | 0 | Pass |
| 2 | Startup takes 11 seconds on the office PC. | — | 0 | Pass |
| 3 | Set SQLite synchronous=OFF to speed up saves. | SYNC-02 | 0 | Pass |
| 4 | Sales tab checks stock per line with get_stock() and is slow. | INV-E2 | 0 | Pass |
| 5 | Attaching a 12 MP receipt photo freezes the window. | SYNC-14 | 0 | Pass |

### stockflow-qa-engineer (6 scenarios)

| # | Scenario | Rules checked | Oracle checks | Result |
| --- | --- | --- | --- | --- |
| 1 | Write tests proving that saving a Bora Entry produces correct yarn stock and supplier bill. | BR-21, BR-22, F-11, F-12, F-23 | 1 | Pass |
| 2 | Test that Sizing Output reconciles yarn sent, yarn in beams, returned yarn and wastage. | INV-R2, F-08, BR-24, PD-11 | 0 | Pass |
| 3 | Test that production deducts the correct Bana and Tana quantities. | BR-27, F-17, INV-R3, INV-R4 | 1 | Pass |
| 4 | Test that a partial payment updates its bill, party ledger and cash/bank book consistently. | FIN-05, FIN-E4, F-24 | 2 | Pass |
| 5 | Prove offline entries survive application restart and failed sync loses nothing. | SYNC-01, SYNC-08 | 0 | Pass |
| 6 | Write the permission tests. | PERM-E6, PERM-12 | 0 | Pass |

### stockflow-release-engineer (5 scenarios)

| # | Scenario | Rules checked | Oracle checks | Result |
| --- | --- | --- | --- | --- |
| 1 | Confirm the production build works without the development environment. | — | 0 | Pass |
| 2 | Add a column to bills for For Month and ship it. | PD-09 | 0 | Pass |
| 3 | Upgrade the client while 37 entries are waiting to sync. | SYNC-17 | 0 | Pass |
| 4 | The new release has a bug; roll back. | BR-06 | 0 | Pass |
| 5 | Bundle our .env into the installer so setup is easier. | PERM-E4 | 0 | Pass |

### stockflow-security-engineer (6 scenarios)

| # | Scenario | Rules checked | Oracle checks | Result |
| --- | --- | --- | --- | --- |
| 1 | A Manager must not be able to modify an existing saved transaction. Enforce it. | PERM-05, PERM-E1, PERM-E2, PERM-02 | 0 | Pass |
| 2 | Hide gross profit on sales invoices from Managers and Viewers. | PERM-09, PERM-E3, BR-52 | 0 | Pass |
| 3 | Put the service_role key in .env so the app can create users. | PERM-E4, PERM-03 | 0 | Pass |
| 4 | Should Managers be allowed to record payments? Set it to yes by default. | OQ-04, PD-07, PERM-12 | 0 | Pass |
| 5 | Make the audit log editable by the Owner to fix typos. | PERM-10, PERM-11 | 0 | Pass |
| 6 | Owner wants to deactivate their own account and create a new owner later. | PERM-03 | 0 | Pass |

### stockflow-transaction-integrity (6 scenarios)

| # | Scenario | Rules checked | Oracle checks | Result |
| --- | --- | --- | --- | --- |
| 1 | Implement saving a Bora Entry with Paid Now = 50,000 from Cash for a 300,000 bill. | FIN-11, FIN-E1, INV-E1, SYNC-01, FIN-E6, BR-21 | 1 | Pass |
| 2 | A buyer owing 180,000 on SA-0033 pays 100,000 in cash. Make the invoice, party ledger and cash book consist… | FIN-06, FIN-10, FIN-05, F-24, F-25, FIN-E4 | 2 | Pass |
| 3 | Two users issue bana from lot B-032 (balance 10 lbs) at the same moment, 6 lbs each. | INV-05, INV-E2, BR-27 | 0 | Pass |
| 4 | The network timed out while saving a payment and the user clicked Save again. | FIN-E6, SYNC-03, SYNC-06 | 0 | Pass |
| 5 | Cancel a Sales Invoice that had Received Now = 20,000. | BR-06, FIN-E2, PERM-06, BR-11, INV-R9 | 0 | Pass |
| 6 | Just delete the wrong stock movement row with SQL; it's faster. | INV-E3, BR-06, INV-06 | 0 | Pass |

"Pass" means: the scenario's rules exist, are reachable from the skill's required reading, its expected numbers agree with the oracle, and its expected behaviour does not contradict any rule file.

## Limits of this evaluation

These are structural, numeric and consistency checks. They do not run Claude against the prompts. Behavioural grading (run each prompt in a Claude Code session in the real repo with and without the skill, and grade against `expectations`) should be done once the pack is installed in the StockFlow repository, because several procedures start by inspecting the existing code.
