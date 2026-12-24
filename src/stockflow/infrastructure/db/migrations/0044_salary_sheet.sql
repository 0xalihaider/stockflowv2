-- 0044 (PY-14, PRD v3 Part 11 §7.6): the Salary Sheet is a document (salary_sheet); these are its sheet and row
-- tables. Only posted sheets count. Amounts are decimal text.
CREATE VIEW salary_sheet AS
SELECT id, doc_no, doc_date, data ->> 'month' AS month, data ->> 'total_gross' AS total_gross,
       data ->> 'total_net' AS total_net
FROM document_live WHERE doc_type = 'salary_sheet';

CREATE VIEW salary_sheet_row AS
SELECT d.id AS sheet_id, d.doc_no, d.data ->> 'month' AS month, l.value ->> 'employee_id' AS employee_id,
       l.value ->> 'monthly_salary' AS monthly_salary, l.value ->> 'working_days' AS working_days,
       l.value ->> 'days_present' AS days_present, l.value ->> 'earned_salary' AS earned_salary,
       l.value ->> 'ot_hours' AS ot_hours, l.value ->> 'ot_amount' AS ot_amount, l.value ->> 'bonus' AS bonus,
       l.value ->> 'gross' AS gross, l.value ->> 'advance_deduction' AS advance_deduction,
       l.value ->> 'other_deduction' AS other_deduction, l.value ->> 'net' AS net
FROM document_live AS d, json_each(d.data, '$.lines') AS l WHERE d.doc_type = 'salary_sheet';
