#### 1. Business maqsad
Har issue ka hisaab dikhata hai: kya bheja, kya wapas aaya, aur processor ke paas abhi kya hai. Sirf dekhne ke liye.

#### 2. Screen [U]
Processor dropdown (All processors), checkbox **Only cloth still out** (default on), **Print statement**, search,
Columns, Excel, PDF, Print. Row par double-click se issue khulta hai. Alert dinon se purane issues ki ginti message mein.

![Data ke sath](screenshots/processor_stock_data.png)

#### 3. Columns [S]
Processor, issue number, date, Sent, Good, Rejected, Returned, Fents, Loss, Still at Processor, Days out, Expected
back, Status. Sab issues, receipts aur stock movements se calculate.

#### 4. Workflow
Processor chunen, late rows dekhen, Print statement (processor chunna zaroori).

#### 5. Add line
Nahi.

#### 6. Business logic [S]
Sent = Good + Rejected + Returned + Fents + Loss + Still at Processor. Din `processing_alert_days` se zyada hon to
overdue. Status Closed, Partly received ya Open.

Runtime [R]: teen issues Closed, Closed aur Open dikhe; khula wala 24 din se bahar aur overdue.

#### 7. Technical mapping
`ui/pages/processor_stock.py` (`ProcessorStockPage`); `services/ops/processor_stock.py` (`rows`, `statement`);
`document_live`, `stock_movement_live`, `party` parhta hai. Koi write ya server function nahi. Permission
`processing.processor_stock` (view).

#### 8. Dependencies
Send for Processing aur Receive from Processing.

#### 9. Errors
Bina processor print: `Choose a processor first` [S]. `The printer could not be used` [S].

#### 10. Change ka asar
Receipt ki keys (`good_m`, `rejected_m`, `returned`, `fents`, `loss`) par munhasir.

#### 11. Test cases
Row ke hisson ka jor Sent ke barabar; Only cloth still out untick karke closed issues; statement print.

#### 12. Needs Verification [NV]
Kaghaz par statement ka layout (PDF file banti hai [R]); bare data par raftaar.
