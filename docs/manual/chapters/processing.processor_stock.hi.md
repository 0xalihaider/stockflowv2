#### 1. Business Purpose (maqsad)
Har issue ka hisaab dikhata hai: kya bheja, kya wapas aaya, aur processor ke paas abhi kya hai. Sirf dekhne ke liye.

##### Asal zindagi mein maqsad
Processor ko paisa dene se pehle, ya kapra late ho to, malik poochhta hai: humne kya bheja, kya wapas aaya, ab bhi
wahan kya hai, aur kab se? Yeh view jawab deta hai aur processor ko dikhane ke liye statement print karta hai.

#### 2. UI Overview (screen ka taaruf)
Processor dropdown (All processors), checkbox **Only cloth still out** (default on), **Print statement**, search,
Columns, Excel, PDF, Print. Row par double-click se issue khulta hai. Alert dinon se purane issues ki ginti message mein.

![Data ke sath](screenshots/processor_stock_data.png)

##### Screen ke hisse
Filter bar (processor, **Only cloth still out**, search), table, export aur print buttons, aur overdue ginti. Form
nahi: yahan kuch likha nahi jata.

#### 3. Field-by-Field Explanation (har field)
Processor, issue number, date, Sent, Good, Rejected, Returned, Fents, Loss, Still at Processor, Days out, Expected
back, Status. Sab issues, receipts aur stock movements se calculate.

##### Row kaise parhein
Har row ek issue hai. Good se Still at Processor tak ki quantities ka jama Sent ke barabar hona chahiye. **Days
out** issue date se ginta hai.

#### 4. Buttons and Actions (buttons aur kaam)
Nahi.

| Control | Natija |
|---|---|
| Processor dropdown | Ek processor ki rows |
| Only cloth still out | Khatam issues chhupata hai |
| Print statement | Chune processor ka statement |
| Search, Columns, Excel, PDF, Print | Aam list tools |
| Double-click | Issue kholta hai |

#### 5. Step-by-Step Workflow (qadam ba qadam)
Processor chunen, late rows dekhen, Print statement (processor chunna zaroori).

##### Walk-through [R]
1. Stock at Processors kholein. 2. Processor chunein. 3. Overdue rows dekhein. 4. Double-click se issue check
karein. 5. **Print statement** aur processor se milaan karein.

#### 6. Business Logic (kaam ke rules)
Sent = Good + Rejected + Returned + Fents + Loss + Still at Processor. Din `processing_alert_days` se zyada hon to
overdue. Status Closed, Partly received ya Open.

Runtime [R]: teen issues Closed, Closed aur Open dikhe; khula wala 24 din se bahar aur overdue.

#### 7. Calculations and Validations (hisaab aur checks)
| Value | Rule |
|---|---|
| Still at Processor | Sent − Good − Rejected − Returned − Fents − Loss |
| Days out | Aaj − issue date |
| Overdue | Ab bhi bahar aur din `processing_alert_days` setting se zyada |
| Status | Closed, Partly received, Open |
| Processor ke baghair print | `Choose a processor first` |

#### 8. Data Flow (data kahan jata hai)
Sirf parhta hai: na local likha jata hai, na queue, na server par jata hai.

#### 9. Technical Mapping (code se taluq)
`ui/pages/processor_stock.py` (`ProcessorStockPage`); `services/ops/processor_stock.py` (`rows`, `statement`);
`document_live`, `stock_movement_live`, `party` parhta hai. Koi write ya server function nahi. Permission
`processing.processor_stock` (view).

#### 10. Module Dependencies (doosre modules se taluq)
Send for Processing aur Receive from Processing.

#### 11. Error Handling (errors)
Bina processor print: `Choose a processor first` [S]. `The printer could not be used` [S].

#### 12. Edge Cases (khaas halaat)
| Edge case | Kya hota hai | Evidence |
|---|---|---|
| Cancel hui receipt | Us ki quantities row se nikal jati hain | [S] |
| Over-receipt | Still at Processor wohi jo movements dein | [NV] |
| Approval pending receipt | Approve hone tak stock par asar nahi | [S] |

#### 13. Testing Scenarios (test ke tareeqe)
Row ke hisson ka jor Sent ke barabar; Only cloth still out untick karke closed issues; statement print.

#### 14. Known Issues (maloom masail)
Koi defect nahi mila. View sab kuch ek query mein parhta hai; bare data par speed nahi naapi.

#### 15. Change-Impact Analysis (badlao ka asar)
Receipt ki keys (`good_m`, `rejected_m`, `returned`, `fents`, `loss`) par munhasir.

#### 16. Verification Status (kya verify hua)
**Needs Verification [NV]. Abhi check nahi hua:** Kaghaz par statement ka layout (PDF file banti hai [R]); bare data par raftaar.

| Cheez | Haalat |
|---|---|
| Source parha | Haan [S] |
| Local database par chalaya | Teen issues, statement PDF [R] |
| Kaghaz ka layout, bara data | Verify nahi hua |
| Fully Verified | **Nahi** |
