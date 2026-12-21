# Job Work and Wastage

Source: PRD v3 Part 1, Part 6 §2.4, §2.6, §2.7, §2.10, Part 7 §3.2, Part 8 §4.5, Part 9 §5.5, Part 13, Part 16 F-08, F-18, F-35, F-44, F-50, Part 17 CC-05, CC-06, CC-10, CC-11, CC-22, CC-35.

## Own production vs job work

| Aspect | Own | Job work (client) |
| --- | --- | --- |
| Bora Entry Owner | Own | the client party (role Job Work Client) |
| Rate | must be > 0 (block if 0) | 0 allowed |
| Supplier bill | yes | no |
| Stock | own places | same places, Owner = client |
| Sale | Sales Invoice (Owner = Own items only) | Job Work Delivery (thans of that client only), to Sold awaiting dispatch (client), out on a Dispatch Gatepass |
| Income | sale amount | conversion fee: Meters × PPI × Conversion Rate (F-21), or per meter / per yard basis; optional processing charges if the order allows processing (CC-35) |
| Cost sheet meters | counted | shown separately, not in cost per meter |
| Bana lot on the loom | must match beam owner and count | same |

## The wastage measures

| Measure | Formula | Alert | Where |
| --- | --- | --- | --- |
| Sizing wastage | F-08: Sent − In beams − Returned; % of Sent | Settings sizing alert 3% | Sizing Output, Sizing Wastage report |
| Size pick-up | F-09 (not a loss; starch added) | outside limits warns | Sizing Output |
| Bana wastage | F-18: Σ Issued on beam − Σ doffed meters × bana lbs/m; % of Issued | Settings bana alert 5% (per beam) | **Beam Finished** (v3; CC-11), Bana Wastage report |
| Beam-end yarn | F-50: meters left × Yarn in Beam ÷ Beam Length at Beam Finished | — | Waste stock **or** a reusable BE-yarn lot in the Tana store, user's choice (CC-10) |
| Process loss | F-44 at close of a processing issue; F-45 % | Process Type allowance (printing 6%, packing 1%) | Loss movement (non-physical), Processing reports |
| Job-work wastage | F-35 residual; % of yarn used (Received − Held) | Order Allowed Wastage % (default 3) | Job Work Order, reconciliation report |

Waste per type (Part 18): Σ wastage = waste in stock + Σ disposed (by action: Sell, Reuse, Give away, Write off, Return to client). Waste types: Sizing, Bana, Beam-end yarn, Loom sweep, Processing loss (non-physical), Cloth cut / rag (Part 8 §4.5). Bana wastage is posted at Beam Finished (PD-06, answered by v3). With the **Waste tracking** switch off, wastage is still calculated and written off automatically with reason "Waste tracking off". Waste is sold through Waste Disposal → Sell, which creates an Other Sale (OS-); the built Waste Sale (WS-) is retired behind a switch (`docs/prd/V3_DELTA.md` row 61).

## Job-work reconciliation (F-35)

Received = Yarn in Cloth Delivered + Returned + Still Held + Wastage.

Example JW-007: received 660 lbs; delivered 1,000 m × (0.2244 + 0.1952) = 419.6 lbs; returned 0; held 220; wastage 20.4 lbs; used 440; 20.4 ÷ 440 = 4.6% > 3% → order flagged.

Yarn in cloth uses the quality's F-03 + F-04 (without the wastage allowance).

## Rules to keep

- Never charge conversion on own production; never invoice client cloth through Sales Invoice.
- Wastage figures are calculated, never typed (except Returned yarn, which is a measured input).
- Sizing Output blocks negative wastage (in beams + returned > sent): it signals a wrong length or count.
- Client or bought beams received without our sizing: Direct Beam Receipt (DB-, switch; Part 6 §2.5, CC-07). PD-15 and PD-36 are answered by v3 (the built client-beam receipt uses SO-; v3 says DB-).
- Unwoven client yarn goes back on a Client Yarn Return (Part 6 §2.10, PD-37); the order cannot close until Yarn Still Held = 0.
- Sizing order open past the Settings alert (15 days): warn; on close, unreturned yarn is wastage and claimable (CC-06).
