# StockFlow Inventory Rules

**Source:** PRD Part 3 §3.4, Part 5, Part 6, Part 7, Part 13. Rules here restate the PRD and add engineering rules (marked **[ENG]**) that protect the PRD rules. Business wording wins over engineering wording if they ever disagree.

## 1. Stock places (PRD Part 3 §3.4, Part 6 §3.1)

| Place | Unit | Keyed by |
| --- | --- | --- |
| Tana store | lbs | lot, owner |
| At sizing | lbs | lot, sizing party, Sizing Input, owner |
| Bana store | lbs | lot, owner |
| Beams ready | beams and meters | beam, owner |
| On loom | meters of tana | beam, loom, owner |
| Grey cloth | meters (and thans) | than, quality, grade, owner |
| Waste | lbs | source (sizing, bana, beam ends), owner |

## 2. Core rules

| ID | Rule | PRD |
| --- | --- | --- |
| INV-01 | Stock is never typed or stored as an editable number. It is the sum of stock movements. | Part 3 §3.4 |
| INV-02 | Every movement records: date, place, lot / beam / than, quality, owner, signed quantity, unit, source type, source document number, user. | Part 3 §3.4; Part 6 §3.7 |
| INV-03 | Valid source types: Bora, Sizing In, Sizing Out, Beam Load, Production, Doffing, Sale, Return, Delivery, Waste Sale, Adjustment (plus Beam Finished, which writes to Waste). | Part 6 §3.7; Part 5 §2.4 |
| INV-04 | Owner is carried on every movement. Own and client stock are never mixed: a Sales Invoice uses only Owner = Own thans; Job Work Delivery uses only that client's thans; a bana lot issued to a loom must match the beam's count and owner. | Part 1; Part 5 §2.5; Part 7 |
| INV-05 | Negative stock is blocked where the PRD blocks it: Sizing Input weight > lot balance; Bana Issued > lot balance; a than not In stock cannot be sold; Sizing Output yarn in beams + returned > yarn sent. Yarn Stock shows a red row if a balance is ever < 0, which must be treated as a defect. | Part 5 §2.2, §2.3, §2.5; Part 6 §3.2; Part 7 §4.1 |
| INV-06 | Stock Adjustment: Owner only; reason required; System Quantity is calculated; Difference = Counted − System is written as a movement with source = adjustment and logged. | Part 6 §3.6 |
| INV-07 | Lot numbers are unique (Bora Entry blocks a used Lot No). Beam numbers are unique (Sizing Output blocks duplicates). Than numbers are auto. | Part 5 §2.1, §2.3, §2.6 |
| INV-08 | Hand-made gatepasses never move stock. | Part 9 |
| INV-09 | Every displayed stock number must be drillable to its movements. | Part 6 |

## 3. Movements written by each document

| Document | Movements | PRD |
| --- | --- | --- |
| Bora Entry | + Total lbs to Tana store or Bana store per line (by Use), owner from header | Part 5 §2.1 |
| Sizing Input | − weight Tana store (lot); + weight At sizing | §2.2 |
| Sizing Output | − yarn sent At sizing; + N beams to Beams ready; + returned lbs Tana store (same lot); + wastage lbs Waste (source sizing) | §2.3 |
| Beam Loading | − 1 beam Beams ready; + beam length meters On loom | §2.4 |
| Beam Finished | beam status Finished; unwoven tana lbs (meters left × Yarn in Beam ÷ Beam Length) to Waste (source beam ends) | §2.4 |
| Daily Production | − Bana Issued lbs Bana store (lot); − Tana Used meters from beam On loom. Bana wastage to Waste: timing undefined (PD-06) | §2.5 |
| Doffing | + meters Grey cloth (than, quality, grade, owner) | §2.6 |
| Sales Invoice | − meters Grey cloth; thans → Sold | Part 7 §4.1 |
| Sales Return | + meters Grey cloth; thans → Returned, back In stock with return grade | §4.2 |
| Job Work Delivery | − meters client Grey cloth; thans → Delivered | §4.3 |
| Waste Sale | − lbs Waste | Part 6 §3.5 |
| Stock Adjustment | ± Difference at the chosen place | Part 6 §3.6 |

## 4. State machines

| Object | States | Moves on |
| --- | --- | --- |
| Than | In stock → Sold / Delivered; Sold → Returned (back In stock) | Doffing, Sales Invoice, Job Work Delivery, Sales Return |
| Beam | Ready → On loom (loom) → Finished | Sizing Output, Beam Loading, Beam Finished |
| Loom | Idle / Beam change → Running; Running ↔ Stopped / Repair; Running → Beam change | Beam Loading, Beam Finished, Production (PD-16 for who sets Stopped/Repair) |
| Sizing Input | Open → Partly received → Closed | Sizing Output |
| Returnable gatepass | Pending → Returned | linked return entry |

A state change and its stock movements are written in the same transaction (TI rules).

## 5. Reconciliation identities (must hold at all times)

| ID | Identity | Example (Part 13) |
| --- | --- | --- |
| INV-R1 | Yarn lot: Balance = Received − Sent to sizing + Returned − Issued ± Adjusted (PRD Part 6 §3.2) | T-031: 500 − 500 + 38 = 38 |
| INV-R2 | Sizing: Yarn Sent = Σ Yarn in Beams + Returned + Wastage (F-08) | 500 = 448.8 + 38 + 13.2 |
| INV-R3 | Bana lot: Received = In cloth + Wastage + Balance | 500 = 195.2 + 9.8 + 295 |
| INV-R4 | Beam: Beam Length = Σ Tana Used + meters left (+ meters moved to waste on finish) | 1,080 = 1,080 + 0 |
| INV-R5 | Grey cloth = Σ doffed − Σ sold − Σ delivered + Σ returns | 1,000 − 900 = 100 |
| INV-R6 | Waste = Σ sizing wastage + Σ bana wastage + Σ beam ends − Σ waste sold | 13.2 + 9.8 = 23.0 |
| INV-R7 | Job work: Received = In cloth + Returned + Held + Wastage (F-35) | 660 = 419.6 + 0 + 220 + 20.4 |
| INV-R8 | Every than's meters appear exactly once in Grey cloth until Sold/Delivered | |
| INV-R9 | Σ of all movements for a cancelled document = 0 | |

## 6. Engineering rules that protect the business rules

| ID | Rule |
| --- | --- |
| INV-E1 **[ENG]** | A document and all its movements are written in one database transaction; partial writes are impossible (see transaction-integrity skill). |
| INV-E2 **[ENG]** | The balance check that blocks negative stock runs **inside** the same transaction as the movement insert, after taking a write lock on the lot/beam/than (PostgreSQL `SELECT … FOR UPDATE` on the lot row or a transaction advisory lock; SQLite `BEGIN IMMEDIATE`). A check done in the UI before Save is only a convenience. |
| INV-E3 **[ENG]** | Movements are append-only. Editing a document writes reversing movements for the old version and new movements for the new version, with the same source document reference and a version number. No UPDATE or DELETE on movement rows. |
| INV-E4 **[ENG]** | Cached balances (summary tables, materialized views) are allowed only as derived projections, updated in the same transaction, rebuildable from movements, and checked by the reconciliation job. The movements stay the truth. |
| INV-E5 **[ENG]** | Quantities use exact decimals (`numeric` in PostgreSQL; integer milli-units or decimal text in SQLite). Never float. Precision is EQ-01. |
| INV-E6 **[ENG]** | Offline, negative-stock checks run against the local replica and are re-run on the server at sync; a server rejection must never silently drop the local entry (SYNC rules). Whether several devices may write stock offline is EQ-03. |
