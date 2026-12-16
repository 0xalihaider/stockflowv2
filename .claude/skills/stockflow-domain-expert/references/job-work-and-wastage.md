# Job Work and Wastage

Source: PRD Part 1, Part 5 §2.3, §2.5, §2.8, Part 6 §3.5, Part 7 §4.3, Part 11, Part 14 F-08, F-18, F-35.

## Own production vs job work

| Aspect | Own | Job work (client) |
| --- | --- | --- |
| Bora Entry Owner | Own | the client party (role Job Work Client) |
| Rate | must be > 0 (block if 0) | 0 allowed |
| Supplier bill | yes | no |
| Stock | own places | same places, Owner = client |
| Sale | Sales Invoice (Owner = Own thans only) | Job Work Delivery (thans of that client only) |
| Income | sale amount | conversion fee: Meters × PPI × Conversion Rate (F-21) |
| Cost sheet meters | counted | shown separately, not in cost per meter |
| Bana lot on the loom | must match beam owner and count | same |

## The four wastage measures

| Measure | Formula | Alert | Where |
| --- | --- | --- | --- |
| Sizing wastage | F-08: Sent − In beams − Returned; % of Sent | Settings sizing alert 3% | Sizing Output, Sizing Wastage report |
| Size pick-up | F-09 (not a loss; starch added) | outside limits warns | Sizing Output |
| Bana wastage | F-18: (Issued − Meters × bana lbs/m) ÷ Issued | Settings bana alert 5% | Production check (per beam, PD-01), Bana Wastage report |
| Beam ends | meters left × Yarn in Beam ÷ Beam Length at Beam Finished | — | Waste stock |
| Job-work wastage | F-35 residual; % of yarn used (Received − Held) | Order Allowed Wastage % (default 3) | Job Work Order, reconciliation report |

Waste stock = sizing wastage + bana wastage + beam ends − waste sold. When bana wastage is posted to Waste is undefined (PD-06).

## Job-work reconciliation (F-35)

Received = Yarn in Cloth Delivered + Returned + Still Held + Wastage.

Example JW-007: received 660 lbs; delivered 1,000 m × (0.2244 + 0.1952) = 419.6 lbs; returned 0; held 220; wastage 20.4 lbs; used 440; 20.4 ÷ 440 = 4.6% > 3% → order flagged.

Yarn in cloth uses the quality's F-03 + F-04 (without the wastage allowance).

## Rules to keep

- Never charge conversion on own production; never invoice client cloth through Sales Invoice.
- Wastage figures are calculated, never typed (except Returned yarn, which is a measured input).
- Sizing Output blocks negative wastage (in beams + returned > sent): it signals a wrong length or count.
- Client beams received without our sizing: no screen yet (PD-15).
