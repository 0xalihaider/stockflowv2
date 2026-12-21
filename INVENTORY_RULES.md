# StockFlow Inventory Rules

**Source:** `docs/prd/StockFlow-PRD-v3.md` Part 3 §3.4, Part 6, Part 7, Part 8, Part 9, Part 15, Part 17, Part 18. Rules here restate the PRD and add engineering rules (marked **[ENG]**) that protect the PRD rules. Business wording wins over engineering wording if they ever disagree. IDs from v2 keep their meaning; dropped rules are **Retired in v3** and never reused.

## 1. Stock places (PRD Part 3 §3.4, Part 7 §7.0, Part 8 §4.1)

| Place | Unit | Keyed by |
| --- | --- | --- |
| Tana store | lbs | lot (incl. reusable BE-yarn lots), owner |
| At sizing | lbs | lot(s), sizing party, Sizing Input, owner |
| Bana store | lbs | lot, owner |
| On loom (bana) **(v3)** | lbs | lot, beam, loom, owner |
| Beams ready | beams and meters | beam, owner |
| On loom | meters of tana | beam, loom, owner |
| Grey cloth | meters (and thans) | than, quality, grade, owner |
| At processor **(v3)** | meters | issue, processor party, item, owner |
| Printed **(v3)** | meters | printed lot (PL-), design, grade, owner |
| Packed **(v3)** | pieces (packs, cartons, bales with Multi-unit switch) | packed lot (PK-), design, owner |
| Fents **(v3)** | meters | fent lot, quality, owner |
| Sold, awaiting dispatch **(v3)** | meters / pieces | item, invoice (or delivery, other sale), owner |
| Waste | lbs | waste type (sizing, bana, beam-end yarn, loom sweep, cloth cut / rag; processing loss is non-physical), owner |

"Dispatched" and "process loss" are not places: a dispatch takes stock out; loss is a movement out of At processor (or Printed/Grey in in-house packing). The built place, source and waste CHECKs (local 0011, server 20270103) predate v3 and need new append-only migrations (INV-E7).

## 2. Core rules

| ID | Rule | PRD |
| --- | --- | --- |
| INV-01 | Stock is never typed or stored as an editable number. It is the sum of stock movements. | Part 3 §3.4; Part 8 |
| INV-02 | Every movement records: date, place, lot / beam / than / processed lot, quality, owner, signed quantity, unit, source type, source document number, user. | Part 3 §3.4; Part 8 §4.10 |
| INV-03 | Valid source types: Bora, Purchase Return, Sizing In, Sizing Out, Beam Receipt, Beam Load, Beam Transfer, Beam Finish, Production, Bana Issue, Doffing, Process Issue, Process Receipt, In-house Packing, Unpack, Regrade, Split, Use Change, Sale, Dispatch, Return, Delivery, Waste Disposal, Adjustment, Opening. The built Waste Sale source stays valid for saved WS- documents (BR-42). | Part 8 §4.10 |
| INV-04 | Owner is carried on every movement, processing included. Own and client stock are never mixed (CC-22): a Sales Invoice uses only Owner = Own items; Job Work Delivery only that client's thans; a bana lot issued to a loom must match the beam's count and owner (CC-12); client cloth goes for processing only if its order allows (CC-35); client waste is only returned or written off; client yarn cannot be purchase-returned. | Part 1; Part 6 §2.2, §2.7, §2.10; Part 7 §7.0; Part 8 §4.5 |
| INV-05 | Negative stock is blocked: Sizing Input weight > lot balance; Purchase Return lbs > lot balance; Bana Issued > lot balance; Sizing Output yarn in beams + returned > yarn still at sizing; a sale, process issue or gatepass of an item that is not In stock / not awaiting dispatch / already dispatched; sale quantity more than the item holds; process receipt above Still at processor + allowance (INV-14). No place, lot, than or processed lot may go below zero (Part 18); a red row is an Integrity alert. | Part 6 §2.2–§2.7; Part 7 §3.1, §3.2; Part 8 §4.2; Part 9 §5.1, §5.2; Part 18 |
| INV-06 | Stock Adjustment: Owner only; reason required; System Quantity is calculated; Difference = Counted − System is written as a movement with source Adjustment, logged, and shown as an explained difference in the Integrity Check. Places: Tana, Bana, Grey, Printed, Packed, Fents, Waste, At processor (after agreeing a statement). | Part 8 §4.8 |
| INV-07 | Lot numbers are unique (Bora Entry blocks a used Lot No). Beam numbers are unique per factory (Sizing Output and Direct Beam Receipt block duplicates; the user adds a suffix, CC-08). Than numbers are auto; split pieces are TH-0501-1, -2. Processed lots are auto PL- / PK-. | Part 6 §2.1, §2.4, §2.5, §2.8; Part 7 §7.0; Part 8 §4.6 |
| INV-08 | **Retired in v3.** "Hand-made gatepasses never move stock": v3 has no hand-made gatepass (BR-71). Dispatch movements: INV-10. | Part 9 §5.2 |
| INV-09 | Every displayed stock number is drillable to its movements, and each movement's reference opens its Detail View. | Part 8; §4.10; Part 4 §4.1 |
| INV-10 | **Dispatch**: saving an invoice, Job Work Delivery or Other Sale moves items to Sold, awaiting dispatch (still counted, not sellable); a Dispatch Gatepass moves them out as Dispatched; cancelling the gatepass moves them back (CC-40 to CC-43). Every invoice item is either awaiting dispatch or on exactly one gatepass. Switch off: the items leave at invoice save. | Part 9 §5.1, §5.2; F-49 |
| INV-11 | **Bana on loom**: bana issued (Daily Production or Bana Issue to Loom) moves Bana store → On loom (bana); Doffing moves the than's bana into the cloth; Beam Finished posts the remainder as bana wastage (F-18) to Waste (bana) or auto write-off (CC-11). | Part 6 §2.6–§2.8 |
| INV-12 | **Beam-end yarn** at Beam Finished (F-50): user chooses Waste (beam-end yarn) or a reusable BE-yarn lot in Tana store (CC-10). Its cost is PD-74. | Part 6 §2.6 |
| INV-13 | **Waste tracking off**: each wastage is posted and immediately written off by one automatic Disposal per source entry, reason "Waste tracking off"; existing waste stays visible until disposed. | Part 8 §4.5; Part 4 §4.3 |
| INV-14 | **Processing**: an issue moves items to At processor; receipts add Good, Rejected, Returned unprocessed (back to the original thans where possible) and Fents; loss (F-44) is written off from At processor only when the issue is closed. A receipt above Still at processor + 3% needs Owner approval; negative loss only with that approval (CC-25). | Part 7 §3.1, §3.2 |
| INV-15 | **Cost travels with quantity**: processed lots link to and take cost from their sources (F-46); split, fent and use-change movements carry the item's cost; unpack keeps packing cost in the cloth. | Part 7 §3.2, §3.4; Part 8 §4.6, §4.7 |
| INV-16 | **Than Tools**: a split's pieces plus the typed cut loss equal the original meters; regrade and fent are movements with reason, never edits of the than. | Part 8 §4.6 |
| INV-17 | **Opening**: opening quantities are movements with source Opening dated the go-live date, entered only through the Owner-only wizard, re-openable until the first month is locked (PD-58, PD-79). Open processor issues at go-live are entered as open issues. | Part 8 §4.9 |
| INV-18 | **Stock Value (Own)** = Σ quantity × unit cost at every place. Built: yarn only, marked Partial (PD-40). | Part 8 §4.1 |
| INV-19 | **Bora weight**: stock is added at Weighed lbs; the bill uses Bill lbs; Short/Excess (F-36) is kept and may be claimed (CC-01). | Part 6 §2.1 |

## 3. Movements written by each document

| Document | Movements | PRD |
| --- | --- | --- |
| Bora Entry | + Weighed lbs to Tana or Bana store per line (by Use), owner from header | Part 6 §2.1 |
| Yarn Purchase Return | − lbs from the lot's store | §2.2 |
| Sizing Input | − weight Tana store (one or more lots); + weight At sizing | §2.3 |
| Sizing Output | − (yarn in beams + returned, + wastage when closing) At sizing; + N beams Beams ready; + returned lbs Tana store; + wastage Waste (sizing) or auto write-off, at close only | §2.4 |
| Direct Beam Receipt | + N beams Beams ready (owner = client or Own) | §2.5 |
| Beam Loading | − 1 beam Beams ready; + beam length meters On loom | §2.6 |
| Beam Transfer | none (loom link changes) | §2.6 |
| Beam Finished | − meters left On loom → beam-end yarn to Waste or BE-yarn lot (Tana store); − remaining bana On loom (bana) → Waste (bana) or auto write-off | §2.6 |
| Daily Production / Bana Issue to Loom | − Bana Issued Bana store, + On loom (bana); − Tana Used meters from the beam | §2.7 |
| Doffing | + meters Grey cloth (than, quality, grade, owner); − the than's bana On loom (bana) into the cloth | §2.8 |
| Client Yarn Return | − lbs client lot | §2.10 |
| Process Issue | − items from source stage; + At processor (party) | Part 7 §3.1 |
| Process Receipt | − buckets (and loss at close) At processor; + Printed / Packed / Grey / Fents | §3.2 |
| In-house Packing | − source meters (Printed or Grey); + pieces Packed; + Fents; loss | §3.3 |
| Unpack / Repack | − pieces Packed; + meters back to Printed (or Grey); repack then packs again | §3.4 |
| Waste Disposal | − lbs Waste; Reuse: + lbs to the chosen lot; Sell: through an Other Sale | Part 8 §4.5 |
| Than Tools | Regrade: − old grade, + new grade; Split: − original, + pieces, − cut loss; Fent: − than, + Fents | §4.6 |
| Yarn Use Change | − lbs one store, + lbs the other (same lot) | §4.7 |
| Stock Adjustment | ± Difference at the chosen place | §4.8 |
| Opening | + quantities at each place, source Opening | §4.9 |
| Sales Invoice / Job Work Delivery / Other Sales | − items from their stage (or lot / Waste); + Sold, awaiting dispatch | Part 9 §5.1, §5.5, §5.6 |
| Dispatch Gatepass | − Sold, awaiting dispatch (Dispatched); cancel reverses | §5.2 |
| Sales Return | + quantity to the stage it was sold from, with Return Grade | §5.4 |
| Waste Sale (built, retired) | − lbs Waste (saved WS- documents only) | BR-42 |

## 4. State machines

| Object | States | Moves on |
| --- | --- | --- |
| Than | In stock → At processor → consumed into a processed lot; In stock → Sold, awaiting dispatch → Dispatched → Returned (back In stock); Delivered (client); split into pieces; regraded; fent | Doffing, Process Issue/Receipt, Sales Invoice, Dispatch Gatepass, Sales Return, Job Work Delivery, Than Tools |
| Processed lot | In stock → At processor (re-process / packing) / Sold, awaiting dispatch → Dispatched; unpacked | Process Receipt, In-house Packing, Unpack, sale, gatepass |
| Beam | Ready → On loom (loom; may transfer) → Finished | Sizing Output / Direct Beam Receipt, Beam Loading, Beam Transfer, Beam Finished |
| Loom | Idle / Beam change → Running; Running ↔ Stopped / Repair (Loom Status form); Running → Beam change | Beam Loading, Beam Finished, Loom Status form |
| Sizing Input | Open → Partly received → Closed (explicit close checkbox) | Sizing Output |
| Process Issue | Open → Partly received → Closed (explicit close) | Process Receipt |
| Invoice dispatch | Not dispatched → Partly dispatched → Dispatched | Dispatch Gatepass |
| Dispatch Gatepass | Saved (Pending Exit) → Left Gate; Cancelled | gatepass, guard |
| Job Work Order | Open → Partly delivered → Closed (only when Yarn Still Held = 0) | deliveries, Client Yarn Return |
| Returnable gatepass | **Retired in v3** | — |

A state change and its stock movements are written in the same transaction (transaction-integrity rules).

## 5. Reconciliation identities (PRD Part 18; must hold at all times)

| ID | Identity | Example (Part 15) |
| --- | --- | --- |
| INV-R1 | Yarn lot: Received (weighed) + Opening + Returned from sizing ± Use changes ± Adjustments = Sent to sizing + Issued to looms + Purchase returns + Sold + Balance in store | T-031: 500 + 38 = 500 + 38 |
| INV-R2 | Sizing order (closed): Yarn Sent = Σ Yarn in Beams + Σ Returned + Wastage (F-08) | 500 = 448.8 + 38 + 13.2 |
| INV-R3 | Bana per beam (finished): Σ Issued = Σ in doffed cloth + Bana wastage; lot: Received = Issued + Balance | B-032: 205 = 195.2 + 9.8; 500 = 205 + 295 |
| INV-R4 | Beam: Beam Length = Tana used in doffed cloth + Beam-end yarn (in meters) | 1,080 = 1,080 + 0 |
| INV-R5 | Cloth per quality (meters): Σ Doffed + Opening = Grey in stock + Grey at processors + Grey sold/delivered − Grey returned + meters consumed by processing (good + rejected + fents + loss) ± Regrade / Split / Adjustments | |
| INV-R6 | Waste per type: Σ Wastage = Waste in stock + Σ Disposed (by action) | |
| INV-R7 | Job work: Received = In cloth + Returned + Held + Wastage (F-35) | 660 = 419.6 + 0 + 220 + 20.4 |
| INV-R8 | Every than's (and processed lot's) quantity appears exactly once across places until Dispatched or consumed | |
| INV-R9 | Σ of all movements for a cancelled document = 0 | |
| INV-R10 | Processing per issue: Sent = Good + Rejected + Returned + Fents + Loss + Still at processor; closed → Still = 0 | PI-0007: 500 = 474 + 6 + 0 + 0 + 20 |
| INV-R11 | Packed lots: Pieces received = Pieces in stock + Sold − Returned + Unpacked; in-house packing: source meters = F-47 + Fents + Loss | IP-0004: 200 = 195 + 4 + 1 |
| INV-R12 | Sold vs dispatched: every invoice item is Awaiting dispatch or on exactly one gatepass (F-49) | SA-0033 after GP-0205: 0 awaiting |
| INV-R13 | Stock never negative: no place, lot, than or processed lot below zero | |
| INV-R14 | Integrity Check flags looms with doffing but no production rows while Daily Production is on (CC-15) | |

Party, cash, worker and earnings checks are FIN-E4 and FIN-60 (`FINANCIAL_RULES.md`).

## 6. Engineering rules that protect the business rules

| ID | Rule |
| --- | --- |
| INV-E1 **[ENG]** | A document and all its movements are written in one database transaction; partial writes are impossible (see transaction-integrity skill). |
| INV-E2 **[ENG]** | The balance check that blocks negative stock runs **inside** the same transaction as the movement insert, after taking a write lock on the lot/beam/than/processed lot (PostgreSQL `SELECT … FOR UPDATE` on the row or a transaction advisory lock; SQLite `BEGIN IMMEDIATE`). A check done in the UI before Save is only a convenience. |
| INV-E3 **[ENG]** | Movements are append-only. Editing a document writes reversing movements for the old version and new movements for the new version, with the same source document reference and a version number. No UPDATE or DELETE on movement rows. |
| INV-E4 **[ENG]** | Cached balances (summary tables, materialized views) are allowed only as derived projections, updated in the same transaction, rebuildable from movements, and checked by the Integrity Check. The movements stay the truth. |
| INV-E5 **[ENG]** | Quantities use exact decimals (`numeric` in PostgreSQL; integer milli-units or decimal text in SQLite). Never float. Store full precision; display rounding per Settings (BR-18, EQ-01). |
| INV-E6 **[ENG]** | Offline, negative-stock checks run against the local replica and are re-run on the server at sync; a server rejection never silently drops the local entry and raises an alert (CC-70, SYNC-27). Several PCs may write offline (EQ-03, ADR-0002). |
| INV-E7 **[ENG]** | New places, source types and waste types are added by new local and server migrations (CLAUDE.md rule 10); old values stay valid for saved rows. |
