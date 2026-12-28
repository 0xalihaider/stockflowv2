#### 1. Business maqsad
Apna yarn supplier ko wapas bhejta hai aur factory ka udhaar kam karta hai. Client ka yarn yahan se wapas nahi hota;
Job Work Order par Return yarn to client use karen.

#### 2. Screen [U]
Baayen filters wali list; daayen form jisme Save, New, Cancel entry aur saved entry par challan print.

![Data ke sath](screenshots/purchase_return_data.png)
![Detail View](screenshots/purchase_return_detail.png)
![Dropdown](screenshots/purchase_return_dropdown.png)

#### 3. Fields [S]
| Field | Kaise bharta hai | Rules | Kahan kaam aata hai |
|---|---|---|---|
| Date | Haath se; aaj | Sahi date | Stock aur ledger date |
| Supplier | Dropdown | Bora Entry wala supplier ho | Ledger |
| Against Bora Entry | Dropdown | Zaroori; sirf apne yarn ki entry | Lot aur bill |
| Lot | Dropdown | Usi entry ka lot | Store, rate |
| Bags Returned | Haath se, ikhtiyari | 0 ya zyada | Pounds Returned ka default |
| Pounds Returned | Haath se; khali = bags × Pounds/Bag | 0 se zyada, stock se zyada nahi | Stock out, raqam |
| Reason | Haath se | Zaroori | Record |
| Vehicle No, Driver | Haath se, ikhtiyari | Text | Challan |
| Weight Returned (Pounds), Rate per Pound, Return Amount | Calculate hote hain | Lot ka bill wala rate | Ledger |

#### 4. Workflow
1. Supplier, phir Against Bora Entry, phir Lot chunen.
2. Bags ya Pounds aur Reason likhen. Save karen.

#### 5. Add line
Line grid nahi: ek entry mein ek lot. Zyada lots ke liye alag entries. [S]

#### 6. Business logic [S]
- Raqam = Pounds × lot ka rate per Pound.
- Stock lot ke Use ke mutabiq Tana ya Bana store se nikalta hai.
- Supplier ke ledger mein debit; raqam usi Bora Entry ke bill par lagti hai. Jo bill mein na samaye woh supplier
  advance rehta hai, warning ke sath.
- Is PC par yarn cost na aayi ho to warning aati hai ke raqam server par nikalegi.

Runtime [R]: B-032 se 50 Pounds → Bana store −50, ledger debit 15,000 (300 per Pound).

#### 7. Technical mapping
Screen `SPECS["yarn_return"]`, `YarnReturnPage`. Rules `services/ops/purchase_return.py` (`YarnReturn`). Server
`private.doc_yarn_return`. Tables `document`, `stock_movement`, `ledger_line`, `bill_allocation`, `outbox`.
Permission `operations.purchase_return`.

#### 8. Dependencies
Bora Entry se lots aur bills leta hai. Yarn Stock, Party Ledger, Payables ko deta hai.

#### 9. Errors aur edge cases
| Halat | Nateeja |
|---|---|
| Bora Entry nahi chuni [S] | `entry_id: choose a Bora Entry` |
| Client ka yarn [S] | `is client yarn: use the Job Work yarn return` |
| Store se zyada [R] | `lbs: only 450.00 lbs of lot B-032 are in store` |
| Reason khali [S] | `return_reason: required` |

#### 10. Change ka asar
Rate ka rule supplier balance aur Payables par asar karta hai. Yeh Bora line se `rate_per_lb` (ya `rate_per_10`) parhta
hai, isliye naam badalne se purani entries ke return toot jayenge. `private.doc_yarn_return` sath badlen.

#### 11. Test cases
50 Pounds return: stock −50, debit 50 × rate. Stock se zyada: refuse. Baqi bill se zyada return: warning, baqi advance.
Cancel: stock aur balance wapas.

#### 12. Needs Verification [NV]
Challan print ka layout; bill se zyada wali warning chala kar; server upload.
