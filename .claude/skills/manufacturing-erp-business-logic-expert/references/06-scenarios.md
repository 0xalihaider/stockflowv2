# 06. Practical scenarios (14)

Format: **Start · Action · Validation · Database · Inventory · Accounting · Reports · Edge cases.** All are [PAT]/[REC] unless a product is named. Tables: `doc_header`, `doc_line`, `stock_ledger` (append-only), `stock_balance` (cache), `gl_entry` (append-only), `allocation`, `audit_log`, `idempotency`.

## S1. Partial receipt against a PO
- **Start**: PO-10 for 500 kg RM-A @ 56, open qty 500.
- **Action**: GRN-20 receives 300 kg, lot L-1.
- **Validation**: PO posted and not closed; 300 ≤ open × (1 + tolerance) (ERPNext default tolerance 0 %) [PROD] M11; supplier matches; lot provided for lot-tracked item; posting date in open period; idempotency key unused.
- **Database**: insert GRN header/line (ref PO line); stock_ledger +300 MAIN L-1 @ 56; update balance cache; PO line received_qty += 300; gl_entry rows; audit.
- **Inventory**: on hand +300; ordered qty −300 (projected unchanged).
- **Accounting**: Dr Inventory 16,800 / Cr GRNI 16,800.
- **Reports**: PO status "Partly received"; GRNI aging +16,800; stock ledger row.
- **Edge cases**: second GRN for 250 kg exceeds open 200 → block or tolerance; receipt in different UoM (bags) → convert with stored factor; receipt dated before PO date → warn.

## S2. Cancel a PO after partial receipt
- **Start**: PO-10 500 kg, 300 received (S1), 0 billed.
- **Action**: user wants to cancel the rest.
- **Validation**: posted receipts exist → full cancel is blocked; offer **Close / short-close** remaining 200 [REC]. (ERPNext requires cancelling linked documents before the parent [PROD] M13.)
- **Database**: PO status Closed, closed_qty 200, reason; no ledger rows.
- **Inventory**: ordered qty −200 (projected falls); on hand unchanged.
- **Accounting**: none (commitments are not journal entries).
- **Reports**: open PO list drops it; supplier performance: fill rate 60 %.
- **Edge cases**: bill already for 300 → fine; supplier ships the 200 later → needs a new PO or reopen with approval.

## S3. Material returned to supplier
- **Start**: GRN-20 300 kg L-1 @ 56, billed (AP 16,800), 100 kg found defective.
- **Action**: Purchase return PR-3 for 100 kg L-1 referencing GRN-20 + debit note.
- **Validation**: return qty ≤ received − already returned; lot L-1 on hand ≥ 100 in that location; original rate used.
- **Database**: return doc; stock_ledger −100 L-1 @ 56 (original cost, not current average) [REC]; debit note; gl rows; GRN line returned_qty += 100.
- **Inventory**: −100 kg.
- **Accounting**: if billed: Dr AP 5,600 / Cr Inventory 5,600 (taxes reversed too); if not billed: Dr GRNI / Cr Inventory.
- **Reports**: supplier rejection rate; AP reduced.
- **Edge cases**: material already issued to production → only remaining qty returnable; moving-average item where rate changed → difference to price variance [PAT].

## S4. Transfer between warehouses
- **Start**: MAIN 250 kg RM-A; PLANT-2 0.
- **Action**: Transfer TR-5: 100 kg MAIN → PLANT-2 (in transit for 1 day).
- **Validation**: source on hand and available ≥ 100 (reserved respected); lot specified; destination active.
- **Database**: two-step: dispatch (MAIN → TRANSIT) then receipt (TRANSIT → PLANT-2), each with ledger rows; or one-step if same site.
- **Inventory**: MAIN −100, TRANSIT +100, then PLANT-2 +100; company total unchanged.
- **Accounting**: none if both warehouses map to the same inventory account; else Dr PLANT-2 Inventory / Cr MAIN Inventory at moving cost.
- **Reports**: in-transit report; warehouse stock.
- **Edge cases**: receipt qty < dispatched → loss-in-transit adjustment with approval; transfer across companies is a sale/purchase, not a transfer.

## S5. Production order with insufficient material
- **Start**: MO-7 for 100 FG-1 needs 200 kg RM-A; available 160 (on hand 255 − reserved 80 − QC 15).
- **Action**: release MO-7.
- **Validation**: availability check (D365 runs one at release) [PROD] M18; options: block release, release partially (80 FG), or release with shortage and generate a material request [POL].
- **Database**: MO status Released; reservation rows for 160 kg; material request for 40 kg (+ requested qty).
- **Inventory**: reserved +160; no on-hand change.
- **Accounting**: none.
- **Reports**: shortage report, projected qty, MRP suggestions.
- **Edge cases**: two orders racing for the same 160 kg → reservation must be taken under a row lock or atomic conditional update (see 08 §I.5).

## S6. Production order with excess consumption
- **Start**: MO-7 standard 200 kg for 100 planned.
- **Action**: operators consume 210 kg net (215 issued, 5 returned).
- **Validation**: BOM consumption mode (Odoo Blocked / Allowed / Allowed with warning [PROD] M3); excess > tolerance needs reason and approver [POL].
- **Database**: additional issue rows; variance record (10 kg, reason).
- **Inventory**: RM −210 total.
- **Accounting**: Dr WIP / Cr Inventory 11,550; at closure the excess cost either stays in FG unit cost (actual costing) or goes to a material usage variance (standard costing) [PAT]. Abnormal waste → expense [STD] M24.
- **Reports**: consumption variance (EF-08) 10 kg = 5 % = 550.
- **Edge cases**: excess caused by wrong BOM → fix BOM version, not the history.

## S7. Partial manufacturing completion
- **Start**: MO-7 100 planned, 96 good produced, material for 100 issued.
- **Action**: report 96 as finished; decide remainder.
- **Validation**: output ≤ planned × (1 + over-production tolerance); materials issued cover output (or backflush now).
- **Database**: FG receipt 96; either keep MO open for 4, or close with shortfall, or split backorder (Odoo creates -001 done and -002 open) [PROD] M4.
- **Inventory**: FG +96; WIP retains cost of unconsumed material if order stays open.
- **Accounting**: Dr FG / Cr WIP for 96 at current cost; final cost settled at closure (D365 "Ended") [PROD] M18.
- **Reports**: yield 96 % (EF-09); WIP report shows remaining value.
- **Edge cases**: valuing first partial receipt before all costs are known → provisional cost then revaluation at closure; FG already sold before revaluation → difference to COGS/variance.

## S8. Rejected finished goods
- **Start**: inspection of 99 produced finds 3 rejects.
- **Action**: receive 96 to FG, 3 to REJECT.
- **Validation**: quality inspection record; reject reason; disposition (rework / seconds / scrap).
- **Database**: two receipt lines; QC record.
- **Inventory**: FG +96, REJECT +3 (or SCRAP with scrap value).
- **Accounting**: normal rejects: cost stays in good units; reject inventory at NRV (e.g. 3 × 20 = 60 credit to WIP) [STD] M24.
- **Reports**: rejection rate 3/99; quality by work centre/operator.
- **Edge cases**: rework order consumes reject units → new cost layer; customer-found defects → sales return (S10).

## S9. Sales order with partial dispatch
- **Start**: SO-4 for 100 FG-1 @ 300; FG on hand 96 (reserved 96).
- **Action**: deliver 80 now.
- **Validation**: credit check; delivered ≤ SO open; FG available; lot/serial picked; one stock-moving doc per shipment.
- **Database**: DN-9 lines ref SO lines; stock_ledger −80; SO delivered_qty 80; reservations −80.
- **Inventory**: FG −80.
- **Accounting**: Dr COGS 16,408.33 / Cr FG 16,408.33 (ERPNext delivery note) [PROD] M8; invoice Dr AR 24,000 / Cr Sales 24,000.
- **Reports**: SO "partly delivered"; backlog 20; "to bill".
- **Edge cases**: invoice for 100 before delivery → block or advance invoice policy; customer cancels the rest → close SO line.

## S10. Customer return after invoice
- **Start**: INV-9 80 pcs, paid 24,000 in full.
- **Action**: customer returns 5 pcs.
- **Validation**: return qty ≤ delivered − returned; references original invoice/delivery and lot/serial; return reason.
- **Database**: return receipt + credit note referencing INV-9.
- **Inventory**: +5 to QC-HOLD at original cost (5 × 205.10 = 1,025.52).
- **Accounting**: Dr Inventory 1,025.52 / Cr COGS 1,025.52; Dr Sales returns 1,500 / Cr AR 1,500 → AR −1,500 → customer credit balance (advance) or refund [POL].
- **Reports**: net sales; return rate; customer balance shows credit.
- **Edge cases**: returned goods damaged → QC then scrap/write-down; return in closed period → dated today, references old invoice.

## S11. One payment against multiple invoices
- **Start**: INV-1 50,000, INV-2 40,000 open.
- **Action**: receipt RC-3 70,000.
- **Validation**: same party and currency; allocations Σ ≤ receipt; each allocation ≤ invoice outstanding.
- **Database**: receipt + allocation rows (RC-3 → INV-1 50,000; RC-3 → INV-2 20,000).
- **Inventory**: none.
- **Accounting**: Dr Bank 70,000 / Cr AR 70,000.
- **Reports**: INV-1 Paid, INV-2 Partly paid (20,000 outstanding); aging updated.
- **Edge cases**: receipt > invoices → remainder advance; later invoice → allocate advance; bounced cheque → reverse receipt and allocations.

## S12. Duplicate payment prevention
- **Start**: user clicks Save twice / network retry / offline sync replays.
- **Action**: two identical requests arrive.
- **Validation**: idempotency key (client UUID) unique; also business duplicate check (same party, amount, cheque no., date) warns.
- **Database**: `INSERT ... ON CONFLICT (idempotency_key) DO NOTHING` (or unique constraint error caught) and return the first result.
- **Inventory/Accounting**: exactly one posting.
- **Reports**: none duplicated.
- **Edge cases**: same cheque number reused by the bank → unique (bank, cheque_no) constraint; genuine second payment of same amount → allowed with a new key.

## S13. Cancelled transaction and accounting impact
- **Start**: GRN-20 posted (Dr Inventory / Cr GRNI 16,800), not billed, stock untouched.
- **Action**: cancel GRN-20.
- **Validation**: no posted child (bill, return); stock of L-1 still ≥ 300 in MAIN (else block); period open.
- **Database**: status Cancelled; reversing stock_ledger −300 and reversing gl rows (Dr GRNI / Cr Inventory 16,800) with reference to original; original rows kept (ERPNext docstatus 2) [PROD] M12.
- **Inventory**: −300.
- **Accounting**: net zero; both entries visible in ledger drill-down.
- **Reports**: shows cancelled document; balances as if never posted.
- **Edge cases**: period closed → post a reversing document in open period instead; moving-average item with later movements → reposting of valuation for subsequent rows needed (ERPNext reposts) [PROD].

## S14. Stock reconciliation after physical count
- **Start**: book RM-A MAIN 255 kg at count cut-off.
- **Action**: count 250 kg.
- **Validation**: count timestamp; movements after cut-off excluded; difference beyond tolerance needs approval [POL].
- **Database**: reconciliation document with counted qty, book qty, difference; stock_ledger −5.
- **Inventory**: −5 kg.
- **Accounting**: Dr Inventory adjustment 275 / Cr Inventory 275 (ERPNext posts difference to stock adjustment account) [PROD] M8.
- **Reports**: adjustment report; shrinkage KPI.
- **Edge cases**: late receipt dated before cut-off posted after the count → recount or adjust; lot-wise differences offset in total but not per lot → reconcile per lot.
