# 02. Yarn purchase and inventory, sizing, beam management

Tags: [V] verified (Sx in `10-sources.md`), [P] factory policy, [S] software-specific, [R] recommended ERP design. Formula numbers LF-xx are in `06-formula-reference.md`.

## C. Yarn purchase and yarn inventory

### C.1 Process and its effects

| Step | Document | Stock effect | Money effect |
| --- | --- | --- | --- |
| Supplier set-up | Party master (supplier; credit days; rate unit) | none | none |
| Purchase order | PO: count, type, brand/mill, quantity, rate, rate unit, delivery date | none (open commitment) | none |
| Gate inward | Gate entry: vehicle, driver, bilty/challan no., bags count | none, or "in transit/at gate" status | none |
| Goods receipt (bora entry) | Per bag or per lot: gross, tare, net, lot no., count, use (tana/bana), owner | **+ yarn** to store, by lot and owner | none yet (or GRNI accrual) |
| Supplier bill | Bill against receipt: invoiced weight, rate, taxes, freight | none (or adjust value) | **+ supplier payable**; inventory value |
| Weight/rate difference | Debit note or claim | none | − payable |
| Payment | Cash/bank/cheque, allocated to bills | none | − payable, − cash/bank |
| Purchase return | Return note + gate outward | **− yarn** (same lot, same rate) | − payable (debit note) |
| Issue to sizing / winding / looms | Issue note | moves lot from store to process or sizer (still own stock) | none (cost moves to WIP when consumed) |

### C.2 Bag (bora) entry and weights

- **Gross weight**: bag + yarn as weighed. **Tare (empty bag/cone/carton) weight**: packaging. **Net = Gross − tare × bags** (LF-04).
  Example: 10 bags weigh 460.5 kg gross; tare 0.35 kg per bag → net 457.0 kg. Invoice says 10 × 45.36 kg = 453.6 kg. Difference +3.4 kg.
- **Why weights differ**: scale error, moisture, cone/paper tube weight not counted, short-weight bags. Cotton absorbs moisture (regain), so the same yarn weighs more in humid weather [V] S40. Trade often invoices at a "commercial regain" (conditioned weight = oven-dry weight × (1 + regain), LF-05). The commonly quoted commercial regain for cotton is 8.5 %; the authoritative table is ASTM D1909, which this skill did not read (paywalled), so confirm the value used in your contract [S41, not verified].
- **Recommended rule** [R]: store both invoiced weight and received net weight; post stock at received net weight; value at the bill amount; raise a weight-difference claim when the difference exceeds a tolerance set in settings [P].

### C.3 Lots, counts, use and ownership [R]

- Each receipt line creates or adds to a **lot**: supplier, mill/brand, count, blend, lot no. printed on bags, receipt date, owner, use (tana/bana/either).
- **Tana vs bana separation**: the same count may be used for both. Record intended use at receipt but allow transfer between tana and bana stock with a document (never by editing the receipt).
- **Own vs customer-owned yarn**: owner is a key of the stock balance: (item, lot, owner, location). A client's yarn never enters own valuation. Odoo implements this idea with an "Owner" on received stock ("Consignment" setting); owned-by-others stock is excluded from stock valuation [S] S34.
- **Lot-wise valuation**: weighted average per item or per lot, or FIFO (IAS 2 permits FIFO or weighted average; same formula for similar items) [V] S21. Lot-wise actual cost is closest to "specific identification" and suits weaving because each beam is made from known lots [R].
- **Yarn returns**: to the supplier (purchase return) or from a process back to store (e.g. spare yarn from sizing, unused weft from loom) must reference the original lot.
- **Stock reconciliation**: periodic physical count by lot; book − physical = difference posted as a stock adjustment with a reason and approval [R].

## D. Sizing management

### D.1 Why size [V] S12

Warp yarn is rubbed by heald eyes, drop wires and the reed thousands of times and stretched at every shed opening. Sizing coats it with a film that increases strength and abrasion resistance and lays down hairs, so warp breaks fall and loom efficiency rises. The optimum pick-up gives the fewest warp breaks with good fabric quality; it is set slightly above the minimum because uniform pick-up is hard to hold [V] S13.

### D.2 Ingredients [V] S12

| Component | Examples | Role |
| --- | --- | --- |
| Film former / adhesive | Starch and derivatives (about 75 % of sizing agents), PVA, polyacrylates, polyesters, CMC | Strength, film |
| Lubricant / softener | Fats, oils, waxes | Reduce friction, keep film flexible |
| Binder | Acrylics, polyesters | Reduce skinning, adjust viscosity |
| Others | Humectants, wetting agents, defoamers | Application aids |

Size recipe, concentration and viscosity are set by the sizer for each count/blend [P].

### D.3 Process and machine [V] S12, S15

Creel of warper's beams → size box (immersion and squeeze rolls) → drying cylinders → splitting (lease/bust rods) → headstock winding onto weaver's beams. Controls: squeeze pressure, speed, size temperature and concentration, moisture after drying [V] S12, S13.

Warping first: total ends = EPI × width (+ selvedge). Direct warping divides ends over several warper's beams (e.g. 11,600 ends ÷ 580 creel = 20 beams of 580 ends) [V] S15. Sectional warping builds the warp in sections on a drum (e.g. 7,000 ends ÷ 504 ends per section = 14 sections) [V] S15. Many small weaving units do not warp or size themselves: they send yarn to a **sizing party** (commission sizer) and receive ready beams [P]; the ERP must then treat the sizer as an external location holding the unit's yarn [R].

### D.4 Sizing records [R]

**Sizing input (yarn sent)**: sizer, date, quality, ends per beam, planned beam length, number of beams (a "set"), lots and weights sent, gate outward reference.
**Sizing output (beams received)**: per beam: beam no., ends, length (m), gross and tare (empty beam) weight → sized yarn net weight, sizer's beam ticket no.; plus spare/returned yarn and its lot.
**Sizing bill**: rate basis per beam / per kg-lb / per set [P], amount, taxes.

### D.5 Sizing calculations (Q-REF, two beams, 1,080 m each)

1. Ends per beam: 4,788 (body only, for simplicity).
2. Yarn in one beam (unsized, LF-13): 4,788 × 1,080 m × 1.09361 yd/m ÷ (840 × 30) = **224.41 lb**. Two beams = 448.82 lb.
3. Cloth expected from one beam (LF-14): 1,080 ÷ 1.08 = **1,000 m** (before gaiting/beam-end loss).
4. Beam net (sized) weight from scale: 238 lb. Size pick-up (LF-16, factory form): (238 − 224.41) ÷ 224.41 = **6.06 %**.
5. Yarn sent 500 lb; returned spare 38 lb. Sizing waste (LF-17): 500 − 448.82 − 38 = **13.18 lb = 2.64 %** of yarn sent.
6. Sizing charge: e.g. Rs 20,000 per beam × 2 = Rs 40,000 (illustrative rate) [P].

**Expected vs actual output**: compare actual beam lengths and net weights with planned; compare waste % with the factory limit [P]; compare pick-up with the sizer's target. Flag any beam whose weight implies negative pick-up (scale or ends error).

**Important limitation**: step 4 uses as-is weights. The textbook definition of add-on uses dry weights (the J. Cotton Science method desizes and dries samples) [V] S14. A factory calculation can therefore show "pick-up" that includes moisture differences. Report it as "apparent pick-up" unless dried samples are used.

### D.6 Sizing reconciliation (must balance) [R]

`Yarn sent = Yarn in beams (unsized equivalent) + Spare yarn returned + Sizing waste (+ yarn still at sizer if open)`

Close the sizing set only when all beams and spare yarn are received; before that, show waste as provisional. Waste above limit → claim against the sizer or investigation.

### D.7 Sizing quality control

Pick-up %, moisture, stretch (elongation loss), beam hardness/density, number of ends (no missing/crossed ends), length accuracy, lease and beam winding faults [V] S12 (pick-up, stretch, moisture as control points); specific tolerance values are [P].

## E. Beam management

### E.1 Beam identification [R]

A beam has two identities that must not be confused:
- **Physical beam (flange set)**: a reusable asset with a stamped number, tare weight and flange diameter. It circulates: empty → sizer → loaded → empty.
- **Warp beam (the yarn on it)**: a stock/WIP object created at sizing output, e.g. `B-2026-0412`. It carries: physical beam no., quality, ends, length, net sized weight, unsized yarn equivalent, lots used (with shares), owner, sizing set and bill, cost.

### E.2 Lifecycle

| # | Stage | Record and checks |
| --- | --- | --- |
| 1 | Planning | Beam length = target cloth × (1 + warp crimp) + gaiting/knotting and beam-end allowance (LF-15). Example: 1,000 m × 1.08 + 6 m = 1,086 m |
| 2 | Creation | Sizing output; beam ID; length, ends, weights |
| 3 | Identification | Tag/barcode on beam; physical beam no. |
| 4 | Receipt | Gate inward from sizer; ownership stays as yarn owner |
| 5 | Inspection | Ends count, length ticket, weight, visible damage; status Accepted/Hold/Rejected |
| 6 | Storage | Location; beams waiting count by quality (drives loom planning) |
| 7 | Allocation | Reserved to a loom/order |
| 8 | Loading (gaiting) | Loom, date/time, starting beam counter; loom status → Running; one active beam per loom (per warp position) |
| 9 | Consumption | Each production entry consumes warp = cloth m × (1 + warp crimp) (LF-18) |
| 10 | Remaining length | Beam length − consumed warp. Example: 1,080 − 300 × 1.08 = 756 m (157.09 lb of yarn equivalent) |
| 11 | Replacement | New beam loaded when old one finishes or is removed |
| 12 | Removal | Reason: finished / quality change / damage / transfer; remaining metres measured |
| 13 | Completion | Final metres woven; beam-end waste weighed; variance vs expected |
| 14 | History | Immutable log of every event above, with user and time |

### E.3 Edge cases [R]

- **Partially consumed beam removed**: record remaining warp metres (measure or compute); beam returns to store with status Partial and its remaining length; it can be loaded on another loom of the same reed/width later.
- **Beam transfer between looms**: unload event on loom A, load event on loom B; production before and after the transfer belongs to different looms; the beam's consumption continues.
- **Damaged beam**: Hold status; damaged ends repaired (more knots, lower efficiency) or beam rejected; claim against sizer if pre-existing.
- **Length difference**: actual cloth from beam ≠ expected. Causes: wrong crimp assumption, sizer length error, stretch, more gaiting waste. Track the variance per beam and per sizer.
- **Replacement before completion**: same as partial removal; cost of the remaining yarn stays on the beam.
- **Beam-end (thrum) waste**: warp left unwoven at the end; weigh it; convert to yarn equivalent; post to waste stock. The JTATM study found beam residue after weaving insignificant, while warping and sizing-zone waste were significant, in the two air-jet mills it studied [V] S16. In shuttle power looms it may differ; measure it [P].
- **Ends mismatch**: beam ends ≠ quality ends → block loading or require override with reason.
- **Two beams on one loom** (e.g. ground + pile or selvedge beam): model a loom with warp positions [R].
