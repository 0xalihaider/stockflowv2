#### 1. Business Purpose
Shows, per issue, what was sent, what came back and what is still with each processor. Read only.

##### Real-world purpose
Before paying a processor, or when cloth is late, the owner asks: what did we send, what came back, what is still
there, and since when? This view answers it and prints a statement to show the processor.

##### When to use it, before you start and common mistakes

- **When to use it:** Before you pay a processor, or when cloth is late.
- **Before you start:** At least one issue in Send for Processing.
- **Example (DEMO DATA):** Demo Printer still holds 100 m of one issue for 12 days.

Common mistakes:

- Reading an empty list as "nothing was ever sent". **Only cloth still out** hides finished issues.

#### 2. UI Overview
Processor dropdown (All processors), checkbox **Only cloth still out** (on by default), **Print statement**, search,
Columns, Excel, PDF, Print. Double-click a row to open the issue. A message counts issues out longer than the alert days.

![With data](screenshots/processor_stock_data.png)

##### The screen in parts
Filter bar (processor, **Only cloth still out**, search), the table, export and print buttons, and an overdue count.
It has no form: nothing is entered here.

#### 3. Field-by-Field Explanation
Columns: **Processor**, **Issue**, **Sent On**, **Sent (m)**, **Good**, **Rejected**, **Returned**, **Fents**, **Loss**,
**Still at Processor**, **Days Out**, **Expected Back**, **Status**. All calculated from issues, receipts and stock movements.

##### How to read a row
Each row is one issue. The quantities from Good to Still at Processor must add up to Sent. **Days out** counts from
the issue date.

#### 4. Buttons and Actions
None.

| Control | Result |
|---|---|
| Processor dropdown | Limits rows to one processor |
| Only cloth still out | Hides finished issues |
| Print statement | Statement of the chosen processor |
| Search, Columns, Excel, PDF, Print | Standard list tools |
| Double-click | Opens the issue |

#### 5. Step-by-Step Workflow
Choose a processor, review overdue rows, press Print statement (a processor must be chosen).

##### Walk-through [R]
1. Open Stock at Processors. 2. Choose a processor. 3. Look at rows counted as overdue. 4. Double-click to check the
issue. 5. **Print statement** and reconcile with the processor.

#### 6. Business Logic
Sent = Good + Rejected + Returned + Fents + Loss + Still at Processor. Overdue when days out exceed
`processing_alert_days`. Status Closed, Partly received or Open.

Runtime [R]: three issues showed Closed, Closed and Open; the open one 24 days out and overdue.

#### 7. Calculations and Validations
| Value | Rule |
|---|---|
| Still at Processor | Sent − Good − Rejected − Returned − Fents − Loss |
| Days out | Today − issue date |
| Overdue | Still out and days above setting `processing_alert_days` |
| Status | Closed, Partly received, Open |
| Print without a processor | `Choose a processor first` |

#### 8. Data Flow
Read only: nothing is written locally, queued or sent to the server.

#### 9. Technical Mapping
`ui/pages/processor_stock.py` (`ProcessorStockPage`); `services/ops/processor_stock.py` (`rows`, `statement`); reads
`document_live`, `stock_movement_live`, `party`. No write, no server function. Permission
`processing.processor_stock` (view).

#### 10. Module Dependencies
Send for Processing and Receive from Processing.

#### 11. Error Handling
`Choose a processor first` when printing without one [S]. `The printer could not be used` [S].

#### 12. Edge Cases
| Edge case | What happens | Evidence |
|---|---|---|
| Cancelled receipt | Its quantities leave the row | [S] |
| Over-receipt | Still at Processor shows what the movements give | [NV] |
| Receipt pending approval | No stock effect until approved | [S] |

#### 13. Testing Scenarios
Totals of a row must add up to Sent; untick Only cloth still out to see closed issues; print the statement.

#### 14. Known Issues
No defect was found. The view reads everything in one query; speed on large data is not measured.

#### 15. Change-Impact Analysis
Depends on the receipt bucket keys (`good_m`, `rejected_m`, `returned`, `fents`, `loss`).

#### 16. Verification Status
**Needs Verification [NV]. Not yet checked:** Statement layout on paper (the PDF file is produced [R]); speed with large data.

| Area | State |
|---|---|
| Source read | Yes [S] |
| Run on a local database | Three issues, statement PDF [R] |
| Paper layout, large data | Not verified |
| Fully Verified | **No** |
