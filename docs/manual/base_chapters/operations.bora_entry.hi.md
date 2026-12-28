#### 1. Business maqsad
Factory mein aane wali yarn ki boriyan (bora) record karta hai: supplier se khareeda apna yarn, ya job-work client ka
yarn. Isi se yarn ke **lot** bante hain jin se aage ke kaam yarn lete hain, aur apne yarn par supplier ka bill banta hai.

#### 2. Screen [U]
Baayen: saved entries, Search, From, To, Party aur Status filters, Columns, Excel, PDF, Print. Daayen: form **New Bora
Entry** / **Edit Bora Entry**: upar ke fields, Add line aur Remove line wali grid, totals, photo, aur Save, New, Cancel
entry. List ki row click karne se Detail View khulta hai: tabs Summary, Lines, Effects, Linked entries, Attachments,
History; buttons Prev, Next, Print / PDF, Edit, Cancel entry.

![Saved entries ke sath](screenshots/bora_entry_data.png)
![Detail View](screenshots/bora_entry_detail.png)
![Dropdown](screenshots/bora_entry_dropdown.png)
![Warning popup](screenshots/save_anyway_popup.png)

#### 3. Fields [S]
| Field | Kaise bharta hai | Rules | Kahan kaam aata hai |
|---|---|---|---|
| Date | Haath se; default aaj | Sahi date | Bill, due date, stock date |
| Supplier | Parties se dropdown | Own: Supplier ya Job Work Client. Client: sirf Job Work Client | Bill, ledger, lot |
| Owner | Own (default) / Client (job work) | Tay karta hai rate aur bill hoga ya nahi | Stock ki milkiyat |
| Job Work Order | Ikhtiyari dropdown | Khula order, Owner = Client, wahi client | Job reconciliation |
| Invoice No, Vehicle No, Driver Name, Driver Phone, Notes | Haath se, ikhtiyari | Sada text, duplicate check nahi | Hawala |
| Credit Days | Haath se; khali = party ke din | 0 ya zyada | Due Date = Date + Credit Days |
| Paid Now | Haath se, ikhtiyari | Bill se zyada nahi | Payment banata hai |
| Paid From | Accounts dropdown | Paid Now > 0 ho to zaroori | Cash/bank |
| Claim from supplier | Checkbox | Sirf jab apna yarn kam aaye | Debit Note banata hai |
| Yarn Type | Line dropdown | Cotton, PC, Polyester, Other | Lot |
| Count | Line, haath se | 0 se zyada | Lot; baad mein quality se milna chahiye |
| Use | Line dropdown | Tana ya Bana | Tana ya Bana store |
| Lot No | Line, haath se ya khali | Khali = agla T-### / B-###; pehle use na hua ho | Lot ki pehchan |
| Bags | Line, haath se | 0 se zyada | Bill Pounds |
| Pounds/Bag | Line; khali = setting `weight_per_bag_lbs` (100) | 0 se zyada | Bill Pounds |
| Bill Pounds | Calculate hota hai | Bags × Pounds/Bag | Bill ki raqam |
| Weighed Pounds | Line; khali = Bill Pounds | 0 se zyada | Yahi wazan stock mein jata hai |
| Short / Excess | Calculate hota hai | Weighed − Bill (minus = kam) | Warning, claim |
| Rate per 10 Pounds | Line, haath se | Own mein zaroori; Client mein 0 | Bill aur lot cost |

Calculate hone wali summary rows: Total Bags, Total Weight (Pounds), Short / Excess (Pounds), Bill Amount, Claim, Debit Note,
Due Date, Gatepass (sirf jab `legacy_gatepasses` on ho).

#### 4. Workflow
1. Operations → Bora Entry kholen. Purani entry dikh rahi ho to New dabayen.
2. Date, Supplier, Owner chunen; client ke yarn ke liye Job Work Order chunen.
3. Har lot ke liye Add line: Yarn Type, Count, Use, Bags, Rate per 10 Pounds, aur tola ho to Weighed Pounds.
4. Chahen to Paid Now ke sath Paid From, ya Claim from supplier tick karen.
5. Zaroorat ho to photo lagayen, Save dabayen, warning popup aaye to jawab den.
6. Entry ko number milta hai (BE-0001), Saved dikhti hai, aur online hone par upload hoti hai.

#### 5. Add line [S][R]
Add line khali row jorta hai; Remove line selected row hatata hai. Kam az kam ek line zaroori hai. Har line ek lot hai
jiska apna `id` hai, `document.data.lines[]` mein save hoti hai; view `yarn_lot` inhi lines se banta hai. Stock har
line ka alag post hota hai; bill lines ki raqam ka jor hai. Lot number form ya database mein dobara nahi ho sakta.

#### 6. Business logic [S]
- Bill Pounds = Bags × Pounds/Bag. Amount = Bill Pounds ÷ 10 × Rate per 10 Pounds (bill wala wazan, tola hua kabhi nahi).
- Lot cost per Pound = Amount ÷ Weighed Pounds, isliye kam wazan se yarn mehenga parta hai.
- Warning jab |Short / Excess|, Bill Pounds ke `weight_tolerance_pct` (default 1%) se zyada ho.
- Claim = kam Pounds × rate ÷ 10, sirf kam wazan wali lines par.
- Bill aur ledger credit sirf jab bill 0 se zyada ho. Paid Now = 0 ho to supplier ke purane advance adjust hote hain.
- Paid Now asal Make Payment entry banata hai; bill se bacha hissa advance rehta hai.
  `paid_now_needs_payment_permission` setting on ho to jo payment nahi kar sakta usay dono fields nahi dikhte.
- Edit mein Bags aur Pounds/Bag na badlen to purana Bill Pounds rehta hai.

Runtime [R]: 5-5 bags ki 2 lines, rate 3000 → 500 Pounds Tana, 500 Pounds Bana, supplier credit 300,000. 500 ke bajaye 480
tola aur claim → stock 480, bill 150,000, claim 6,000, Debit Note DN-001.

#### 7. Technical mapping
| Hissa | Jagah |
|---|---|
| Screen | `ui/pages/operations.py`: `SPECS["bora_entry"]`, `BoraPage`; base `ui/pages/document_page.py` |
| Rules | `services/ops/purchase.py`: `BoraEntry.build`, `next_lot_no` |
| Formulas | `domain/formulas.py`: `bora_bill_lbs`, `bora_amount`, `short_excess`, `due_date` |
| Server | `sf_save_document` → `private.doc_bora_entry` |
| Tables | `document`, `stock_movement`, `bill`, `ledger_line`, `bill_allocation`, `outbox`; view `yarn_lot` |
| Permission | `operations.bora_entry` |

#### 8. Dependencies
Leta hai: Parties, Accounts, Job Work Orders, Settings. Deta hai: Sizing Input, Daily Production, Bana Issue, Yarn
Purchase Return aur Yarn Stock ko lots; Payables ko bills; Party Ledger ko ledger lines.

#### 9. Errors aur edge cases [R]
| Halat | Nateeja |
|---|---|
| Koi line nahi | `lines: add at least one line` |
| Lot pehle se use | `lot_no: lot T-031 is already used` |
| Apna yarn, rate 0 | `rate_per_10: our own yarn needs a rate` |
| Paid Now bill se zyada | `paid_now: cannot be more than the bill (150,000.00)` |
| Kam wazan | Popup `lot T-092: weighed 480 lbs against 500 billed, short 20 lbs` |
| Lot use hone ke baad cancel | `entry: cannot change: already used by ...` |

##### Supplier invoice ke duplicate ka khatra
**Tasdeeq ho gayi** [S][R]: ek supplier ke liye Invoice No `INV-77` do dafa save kiya to BE-0001 aur BE-0002 bane,
150,000 ke do bill aur double stock, koi warning nahi.

- `services/ops/purchase.py`, `invoice_no` ko sada text rakhta hai, kabhi talash nahi karta.
- `services/duplicates.py` mein sirf `payment` aur `purchase_bill` ke rules hain, `bora_entry` ka nahi.
- `bill` table par na SQLite (`0013_bills.sql`) mein unique constraint hai na server (`20270105000000_bills.sql`) par.
- Bill ka number Bora wala (BE-) hota hai, supplier ka invoice number bill par nahi jata.
- Purchase Bill ki warning supplier, total aur date milati hai, supplier invoice number nahi.
- Rule SYNC-25 usi supplier bill par possible-duplicate warning mangta hai. Bora Entry yeh nahi karti.

**Mumkin nuqsan:** supplier ka balance zyada, ek bill do dafa ada, aisa yarn stock jo store mein hai hi nahi, ghalat
lot cost, aur na-maujood stock se sizing ya return.

**Kya dobara number kabhi jaiz hai?** [NV] Ho sakta hai: ek invoice ka maal kai lorries mein aaye aur har lorry alag
entry ho, ya supplier har saal numbering dobara shuru kare. Faisla client ka: warning, block, ya ijazat
(OPEN_QUESTIONS PD-98). Application mein koi tabdeeli nahi ki gayi.

**Faisle tak:** save se pehle Bora Entry ki list mein talash karen aur supplier ka statement milayen.

#### 10. Change ka asar
Line ki key badalne se view `yarn_lot` (local migrations), server function, purani entries ka edit/reload, stock
reports aur lot cost par asar parta hai. Amount formula badalne se bills, ledger, claims, purchase return aur sizing
claim ki value badalti hai. Python aur server SQL sath badlen aur `zz_parity_test.sql` dobara banayen.

#### 11. Test cases
| # | Karen | Nateeja |
|---|---|---|
| 1 | Own, 5 bags × 100, rate 3000 | Stock +500 Pounds, bill 150,000 |
| 2 | Weighed 480 | Warning; stock 480; bill wahi |
| 3 | Wahi, claim tick | Debit Note 6,000 |
| 4 | Client owner ke sath rate | Refuse: `job work yarn has no rate` |
| 5 | Paid Now 10,000 | Payment entry, cash out, bill thora ada |
| 6 | Unused entry cancel | Stock aur ledger wapas |

Automated tests: `tests/test_bora_v3.py`.

#### 12. Needs Verification [NV]
Asli server par upload; photo upload; list ka Print output; Manager, Accountant aur Viewer ke liye screen ka bartao;
chhupe cost fields ke sath export ka content.
