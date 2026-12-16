# 04. Wastage, job work / conversion, sales and dispatch, gate movement

Tags: [V] verified (Sx in `10-sources.md`), [P] factory policy, [S] software-specific, [R] recommended ERP design.

## J. Wastage management

General rule: waste % = (input − good output) ÷ input × 100 (LF-27). Always say what the base is (yarn sent, yarn used, cloth produced).

| Category | Where it originates | How measured | How recorded [R] | Stock effect | Costing effect | Report |
| --- | --- | --- | --- | --- | --- | --- |
| Winding/warping waste | Breaks, cone ends, gara cones [V] S16 | Weigh collected waste | Waste receipt against the process/set | − yarn (by balance), + waste stock | Normal: stays in beam cost | Warping waste % per set |
| Sizing waste | Size-box start/end, broken ends, lappers, leftover on creel | Balance: sent − beams − returned (LF-17) | Sizing set close-out | − yarn at sizer, + waste if returned | Normal within limit; excess → claim/expense | Sizing waste % per sizer and set |
| Warp waste in weaving | Knotting, gaiting, loom setting, beam residue (thrums) [V] S16 | Weigh; beam-end converted to yarn equivalent | Beam completion entry | − beam WIP, + waste | In cloth cost | Warp waste % per beam/loom |
| Weft waste | Cut fringe, faulty cones, loom setting [V] S16; pirn ends on shuttle looms | Issued − returned − theoretical (LF-28) | Weft reconciliation per beam/period | − bana issued, + waste (weighed portion) | In cloth cost | Bana waste % per loom/quality/weaver |
| Beam-end waste | Unwoven warp at beam end | Weigh or metres left × lb/m | At beam completion | as above | In cloth cost | Beam-end per beam |
| Production waste / fents | Cut pieces, defective ends of thans, samples | Metres and kg | Doffing/inspection | − fabric, + fent stock | Normal: in cost; abnormal expensed [V] S21 | Fent % per quality |
| Rejected fabric | Inspection grade R | Metres, kg | Inspection status change | Than moves to Rejected stock at NRV | Write-down to NRV [V] S21 | Rejection % by loom/weaver/quality |
| Waste recovery | Waste reused (e.g. selvedge yarn reuse [V] S16) | kg | Transfer waste → yarn | − waste, + yarn | Credit to cost | Recovery |
| Waste stock and sale | All the above, sorted by type | kg | Waste stock by type and owner | − waste on sale | By-product NRV deducted from main product cost, or other income [V] S21 | Waste sales register |

Benchmarks from research (do not use as limits without factory data): warp waste 2.59–3.96 % and weft waste 2.43–3.51 % in two cotton air-jet mills [V] S16.

Job-work waste belongs to the client unless the contract says otherwise. In India, a registered job worker may supply waste generated at its premises on payment of tax (CGST s.143(5)) [V] S22.

## K. Job work / conversion management

### K.1 Three business models

| Model | Who owns yarn | Who owns cloth | Factory earns | Stock in factory books |
| --- | --- | --- | --- | --- |
| Own production | Factory | Factory | Sale price − cost | Yarn and cloth valued at cost |
| Customer-owned yarn production (conversion against yarn) | Client | Client | Conversion charge (per pick or per metre), maybe plus own yarn added | Client yarn and cloth tracked by quantity only, not valued |
| Job work (factory is the job worker) | Principal (client) | Principal | Processing charge | Same as above; legal rules may apply |
| (Reverse) Outsourced job work | Factory sends its own yarn/beams to another weaver or sizer | Factory | — (factory pays charge) | Factory stock held at third party location |

Under Indian GST, goods sent to a job worker remain the principal's; inputs must come back within 1 year and capital goods within 3 years; a challan is required [V] S22. Other countries have their own rules; check local law [P].

### K.2 Keeping ownership separate [R]

- Stock key = item + lot + **owner** + location. Every document line carries owner.
- Client yarn receipt: gate inward + yarn receipt with owner = client, rate = 0 (or memo value), lot = client's lot.
- Client beams: if the client sends sized beams, receive them as beams with owner = client.
- Production on a loom carries the owner of the beam; weft issued must have the same owner or a recorded "factory-supplied weft" line that is billed.
- Physical separation (separate racks) plus system separation. Never allow issue of client A yarn to client B's order without a transfer document agreed by both.
- Odoo's consignment feature (Owner on received stock, excluded from valuation) and ERPNext's Subcontracting Inward (customer engages you to manufacture; streamlined in v16) are product examples of this concept [S] S30, S34.

### K.3 Client order to payment

1. Client order: quality, metres or beams, conversion rate and basis, wastage allowance %, delivery terms.
2. Yarn receipt (by lot, owner = client).
3. Sizing (if done by factory or its sizer on client's behalf) → client beams.
4. Production against order; thans owner = client.
5. Delivery challan + gatepass → thans leave; client stock reduces.
6. Conversion invoice: metres delivered × rate (per metre) or metres × PPI × rate per pick (convention, LF-36); plus any factory-supplied yarn or sizing charges.
7. Receivable → receipts → outstanding.
8. Yarn reconciliation (below), returning or billing differences.

### K.4 Yarn reconciliation for a client (example)

Client sends 500 lb warp and 420 lb weft for Q-REF. Factory delivers 2,000 m. Allowance 3 % [P].

| Item | Warp (lb) | Weft (lb) |
| --- | --- | --- |
| Received | 500.00 | 420.00 |
| Standard use (2,000 m × 0.2244 / 0.1952) | 448.82 | 390.42 |
| Allowance 3 % of standard | 13.46 | 11.71 |
| Allowed total | 462.28 | 402.13 |
| Balance due to client (yarn or waste) | 37.72 | 17.87 |

The balance is returned as yarn, as waste (by weight), adjusted in the next order, or charged/credited at an agreed rate [P]. Actual waste above allowance is the factory's loss.

### K.5 Conversion charge basis [P]

- Per metre: metres × Rs/m.
- "Per pick" convention: metres × PPI × rate per pick, e.g. 1,000 m × 68 × Rs 0.15 = Rs 10,200. Whether the length unit is metre or yard must be written on the order; the same rate applied to the length in yards gives a 9.4 % higher bill (1,000 m = 1,093.6 yd).
- Per 1,000 actual picks (from loom counters): rare for billing, more for wages.

## L. Sales and dispatch

| Step | Document | Stock effect | Money effect |
| --- | --- | --- | --- |
| Sales order | Quality, grade, metres, rate, delivery, credit check | Reservation (optional) | none |
| Than selection | Pick list of specific than numbers | Reserved | none |
| Dispatch / delivery | Delivery challan + outward gatepass, vehicle, driver | **− thans** (exact numbers) | none or COGS |
| Sales invoice | Than-wise metres × rate − discount + freight (if charged) + tax | (if not already) − thans | + buyer receivable, + revenue, COGS at than cost |
| Receipt | Cash/bank/cheque, allocated to invoices (partial allowed) | none | − receivable |
| Sales return | Return note referencing original invoice and thans + inward gatepass | **+ same thans** with grade after re-inspection | credit note, − receivable, reverse COGS |

Rules [R]:
- Metres invoiced = Σ metres of selected thans (or agreed folding length); never free-typed metres.
- Credit limit check at order and invoice: outstanding + new invoice ≤ limit; block or require approval [P].
- Discounts: trade (on rate), cash/early payment (at receipt) — record separately.
- Freight: paid by seller (expense) or charged to buyer (invoice line) [P].
- Partial payments are allocated to specific invoices (FIFO by due date by default) [R]; unallocated amounts sit as advance.
- Returns restore the **same than numbers** at their original cost; re-graded thans change grade by inspection, not by editing the return.

## Q. Gate and physical goods movement

### Q.1 Concepts

- **Gate inward / outward**: every vehicle and parcel crossing the gate is logged: date/time, direction, vehicle no., driver name/phone/CNIC-ID [P], party, reference document, packages, weight (if weighbridge), guard name.
- **Returnable gatepass (RGP)**: goods leaving temporarily (beams to sizer, parts for repair, empty beam flanges, samples). Expected return date; stays pending until matched with an inward entry.
- **Non-returnable gatepass (NRGP)**: goods leaving for good (sales, waste sales, purchase returns, scrap).
- Microsoft Dynamics AX (India) links inward gate entries to purchase receipts, sales-return packing slips and transfer orders, and outward entries to sales, purchase returns, transfers and returnable gate passes, with vehicle entry, measurement, tare check and vehicle exit steps [S] S23.

### Q.2 Design rule: no double stock movement [R]

The **operational document moves stock** (yarn receipt, delivery challan, waste sale, sizing issue). The gate record only **confirms physical passage** and references that document. Implementation:
- Creating a delivery challan auto-creates a pending outward gate record (status: Awaiting exit). Guard verifies packages and vehicle → Exited. Stock was already moved by the challan (or, by policy, the challan's stock posting waits until gate exit) — choose one, never both.
- Gate inward can exist before the receipt (vehicle arrived, goods unloading); the yarn receipt then references the gate entry.
- Pending reports: inward gate entries without receipt; outward documents without gate exit; returnable passes past due date.

### Q.3 Gatepass reconciliation [R]

Daily: every stock document with physical movement has a gate record and vice versa; packages and weights agree within tolerance; returnable items' balance = sent − returned; differences are investigated by the store and security heads.
