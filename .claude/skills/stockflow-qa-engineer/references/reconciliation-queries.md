# Reconciliation Queries

Run after every integration test module and nightly in production (read-only). Any returned row is a defect. Adapt table names to the real schema.

```sql
-- R1: no negative stock at any place/key
select place, lot_id, beam_id, than_id, owner_id, sum(qty) as bal
from stock_movements group by 1,2,3,4,5 having sum(qty) < 0;

-- R2: cancelled documents net to zero in every book
select source_type, source_id, sum(qty) from stock_movements m
join documents d on d.id = m.source_id and d.status = 'Cancelled'
group by 1,2 having sum(qty) <> 0;
select doc_type, doc_id, sum(debit - credit) from ledger_lines l
join documents d on d.id = l.doc_id and d.status = 'Cancelled'
group by 1,2 having sum(debit - credit) <> 0;

-- R3: bill Paid = sum of live allocations; status matches F-24 / FIN-05
select b.id, b.paid, coalesce(sum(a.amount),0) as alloc
from bills b left join allocations a on a.bill_id = b.id and not a.reversed
group by b.id, b.paid having b.paid <> coalesce(sum(a.amount),0);

-- R4: allocations never exceed bill total
select b.id from bills b join allocations a on a.bill_id = b.id and not a.reversed
group by b.id, b.total having sum(a.amount) > b.total;

-- R5: allocations never exceed the payment; advance (F-28) = amount - allocations is derived, never negative
select p.id from payments p left join allocations a on a.payment_id = p.id and not a.reversed
where p.status <> 'Cancelled'
group by p.id, p.amount having coalesce(sum(a.amount),0) > p.amount;

-- R6: party balance projection = ledger
select party_id from party_balances pb
join (select party_id, sum(debit) - sum(credit) as bal from ledger_lines group by 1) l using (party_id)
where pb.balance <> l.bal;

-- R7: account balance = opening + in - out (F-29)
select a.id from accounts a
left join cash_lines c on c.account_id = a.id
group by a.id, a.opening_balance, a.balance
having a.balance <> a.opening_balance + coalesce(sum(c.money_in),0) - coalesce(sum(c.money_out),0);

-- R8: every than is in exactly one state consistent with movements
select t.id from thans t
join (select than_id, sum(qty) q from stock_movements where place='grey_cloth' group by 1) m on m.than_id = t.id
where (t.status in ('In stock','Returned') and m.q <> t.meters)
   or (t.status in ('Sold','Delivered') and m.q <> 0);

-- R9: sizing closed orders satisfy F-08 with wastage >= 0
select si.id from sizing_inputs si where si.status = 'Closed'
and si.yarn_sent <> si.yarn_in_beams + si.returned + si.wastage or si.wastage < 0;

-- R10: every money document has its ledger line and (if not cheque) its cash line
select p.id from payments p where p.status <> 'Cancelled' and p.mode <> 'cheque'
and not exists (select 1 from cash_lines c where c.doc_type='payment' and c.doc_id=p.id);

-- R11: no UPDATE/DELETE possible on books (privilege check)
select table_name, privilege_type from information_schema.role_table_grants
where grantee in ('authenticated','anon')
and table_name in ('stock_movements','ledger_lines','cash_lines','allocations','audit_log')
and privilege_type in ('UPDATE','DELETE','TRUNCATE','INSERT');
```

## PRD v3 Part 18 checks (Integrity Check, Part 14 §10.7)

The Integrity Check screen runs these nightly and on demand and never fixes data. Each returns the records that break the equation. Build each query when its feature exists; until then list it as pending in the test report, not as passing.

| Check | Equation (must be true) | Query shape |
| --- | --- | --- |
| Yarn per lot | Received (weighed) + Opening + Returned from sizing ± Use changes ± Adjustments = Sent to sizing + Issued to looms + Purchase returns + Sold + Balance in store | group movements by lot and source type; compare both sides |
| Sizing per order (closed) | Yarn sent = Σ in beams + Σ returned + wastage | R9 above, over several lots per order (CC-04) |
| Bana per beam (finished) | Σ issued = Σ in doffed cloth + bana wastage | bana_on_loom movements per beam net to 0 after Beam Finished |
| Beam | Beam length = tana used in doffed cloth + beam-end yarn (m) | per finished beam |
| Cloth per quality (m) | Σ doffed + opening = grey in stock + at processors + sold/delivered − returned + consumed by processing ± regrade/split/adjustments | per quality and owner |
| Processing per issue | Sent = good + rejected + returned + fents + loss + still at processor (F-48) | per process issue |
| Packed lots | Pieces received = in stock + sold − returned + unpacked | per PK- lot |
| Sold vs dispatched | Every invoice item is awaiting dispatch or on exactly one gatepass (F-49) | items with 0 or more than 1 live gatepass line |
| Waste per type | Σ wastage = waste in stock + Σ disposed (by action) | per waste type |
| Party | Σ Debit − Σ Credit = Σ open bill/invoice balances − Σ advances | R6 plus open-balance side |
| Cash and bank | Opening + Σ in − Σ out; daily closing differences explained | R7 |
| Worker | Balance = Σ earned + Σ adjustments − Σ advances − Σ paid − Σ deductions (F-41); every advance recovered, outstanding or written off | per worker, from the worker ledger |
| Earnings vs doffing | Σ per-meter earnings per than = than meters × rate; shares total 100% | per than with contract earnings |
| Stock never negative | No place, lot, than or processed lot below zero | R1 extended to processed lots and new places |

SQLite versions of R1–R10 run against the local replica; additionally check `outbox` has no row in `sending` after a clean shutdown.
