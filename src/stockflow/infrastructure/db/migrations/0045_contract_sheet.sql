-- 0045 (PY-18, PRD v3 Part 11 §7.7): the Contract Pay Sheet is a document (contract_sheet); these are its sheet
-- and row tables. Only posted sheets count. Amounts are decimal text.
CREATE VIEW contract_sheet AS
SELECT id, doc_no, doc_date, data ->> 'period_from' AS period_from, data ->> 'period_to' AS period_to,
       data ->> 'total_earnings' AS total_earnings, data ->> 'total_net' AS total_net,
       data ->> 'total_pay_now' AS total_pay_now
FROM document_live WHERE doc_type = 'contract_sheet';

CREATE VIEW contract_sheet_row AS
SELECT d.id AS sheet_id, d.doc_no, d.data ->> 'period_from' AS period_from, d.data ->> 'period_to' AS period_to,
       l.value ->> 'employee_id' AS employee_id, l.value ->> 'detail' AS detail,
       l.value ->> 'earnings' AS earnings, l.value ->> 'adjustments' AS adjustments,
       l.value ->> 'earlier' AS earlier, l.value ->> 'advance_outstanding' AS advance_outstanding,
       l.value ->> 'advance_deduction' AS advance_deduction, l.value ->> 'other_deduction' AS other_deduction,
       l.value ->> 'net' AS net, l.value ->> 'pay_now' AS pay_now, l.value ->> 'carry' AS carry
FROM document_live AS d, json_each(d.data, '$.lines') AS l WHERE d.doc_type = 'contract_sheet';
