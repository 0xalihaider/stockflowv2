#### 1. Business purpose
Shows, per issue, what was sent, what came back and what is still with each processor. Read only.

#### 2. Screen [U]
Processor dropdown (All processors), checkbox **Only cloth still out** (on by default), **Print statement**, search,
Columns, Excel, PDF, Print. Double-click a row to open the issue. A message counts issues out longer than the alert days.

![With data](screenshots/processor_stock_data.png)

#### 3. Columns [S]
Columns: **Processor**, **Issue**, **Sent On**, **Sent (m)**, **Good**, **Rejected**, **Returned**, **Fents**, **Loss**,
**Still at Processor**, **Days Out**, **Expected Back**, **Status**. All calculated from issues, receipts and stock movements.

#### 4. Workflow
Choose a processor, review overdue rows, press Print statement (a processor must be chosen).

#### 5. Add line
None.

#### 6. Business logic [S]
Sent = Good + Rejected + Returned + Fents + Loss + Still at Processor. Overdue when days out exceed
`processing_alert_days`. Status Closed, Partly received or Open.

Runtime [R]: three issues showed Closed, Closed and Open; the open one 24 days out and overdue.

#### 7. Technical mapping
`ui/pages/processor_stock.py` (`ProcessorStockPage`); `services/ops/processor_stock.py` (`rows`, `statement`); reads
`document_live`, `stock_movement_live`, `party`. No write, no server function. Permission
`processing.processor_stock` (view).

#### 8. Dependencies
Send for Processing and Receive from Processing.

#### 9. Errors
`Choose a processor first` when printing without one [S]. `The printer could not be used` [S].

#### 10. Change impact
Depends on the receipt bucket keys (`good_m`, `rejected_m`, `returned`, `fents`, `loss`).

#### 11. Test cases
Totals of a row must add up to Sent; untick Only cloth still out to see closed issues; print the statement.

#### 12. Needs Verification [NV]
Statement layout on paper (the PDF file is produced [R]); speed with large data.
