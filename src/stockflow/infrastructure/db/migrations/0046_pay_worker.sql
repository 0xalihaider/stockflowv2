-- 0046 (PY-21, PRD v3 Part 11 §7.8): Pay Worker is a document (pay_worker); this is its table. Only posted
-- payments count. Amounts are decimal text.
CREATE VIEW pay_worker AS
SELECT id, doc_no, doc_date, data ->> 'employee_id' AS employee_id, data ->> 'paid_from' AS paid_from,
       data ->> 'amount' AS amount, data ->> 'other_deduction' AS other_deduction,
       data ->> 'net_payable' AS net_payable, data ->> 'advance_recovered' AS advance_recovered,
       data ->> 'new_advance' AS new_advance
FROM document_live WHERE doc_type = 'pay_worker';
