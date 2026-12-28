#### 1. Business Purpose (maqsad)
Factory mein aane wali yarn ki boriyan (bora) record karta hai: supplier se khareeda apna yarn, ya job-work client ka
yarn. Isi se yarn ke **lot** bante hain jin se aage ke kaam yarn lete hain, aur apne yarn par supplier ka bill banta hai.

##### Asal zindagi mein maqsad
Gate par yarn ke bags aur supplier ka bill ya challan le kar lorry aati hai. Teen cheezen ek saath record karni
hoti hain: **kya aaya** (lots aur wazan), **hum ne kitna dena hai** (bill) aur **kitna de chuke**. Ek Bora Entry
teeno karti hai, is liye store ki book aur supplier ka khata alag alag nahi ho sakte.

Job-work client ke liye wohi lorry aisa yarn laati hai jo **hamara nahi**: woh client ke naam stock hota hai aur
koi bill nahi banta.

##### Module mein jagah
Bora Entry silsile ki shuruaat hai: **Bora Entry** → Sizing Input → Sizing Output → Beam Loading → Daily
Production → Doffing. Is se side raaste: Yarn Purchase Return (yarn wapas bhejna), Bana Issue (loom ko weft), Yarn
Use Change aur Waste reuse (Inventory).

#### 2. UI Overview (screen ka taaruf)
Baayen: saved entries, Search, From, To, Party aur Status filters, Columns, Excel, PDF, Print. Daayen: form **New Bora
Entry** / **Edit Bora Entry**: upar ke fields, Add line aur Remove line wali grid, totals, photo, aur Save, New, Cancel
entry. List ki row click karne se Detail View khulta hai: tabs Summary, Lines, Effects, Linked entries, Attachments,
History; buttons Prev, Next, Print / PDF, Edit, Cancel entry.

![Saved entries ke sath](screenshots/bora_entry_data.png)
![Detail View](screenshots/bora_entry_detail.png)
![Dropdown](screenshots/bora_entry_dropdown.png)
![Warning popup](screenshots/save_anyway_popup.png)

##### Screen ke hisse
| Hissa | Kis kaam ka |
|---|---|
| List (bayen) | Har saved entry. Search, From, To, Party aur Status se chhoti hoti hai |
| Header form (dayen, upar) | Poori delivery ki baatein: kaun, kab, kis ka yarn, transport, paisa |
| Line grid | Har lot ki ek row |
| Grid ke neeche totals aur summary rows | Khud calculate hote hain; kuch type nahi karna |
| Photo | Supplier ke bill ya kante ki slip ki tasveer |
| Buttons | Save, New, Cancel entry, Add line, Remove line |

#### 3. Field-by-Field Explanation (har field)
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

##### Har field ka matlab aur bharne ka tareeqa
| Field | Kaise bharein | Kyun zaroori |
|---|---|---|
| Date | Jis din yarn aaya, type karne wala din nahi | Credit days aur lot ki umar yahin se shuru hoti hai |
| Supplier | Party chunein. Na ho to pehle Masters > Parties mein banayein. Client yarn ke liye sirf Job Work Client qabool hai | Paisa aur malkiyat isi party se jurti hai |
| Owner | Khareede yarn ke liye **Own** rehne dein. Yarn client ka rahe to **Client (job work)** | Ghalat chunao se factory ko aisa stock aur bill milta hai jo nahi hona chahiye |
| Job Work Order | Sirf client yarn ke liye. Client ka open order chunein | Yarn ko order se jorta hai, reconciliation aur client return ke liye |
| Invoice No | Supplier ka bill ya challan number bilkul waisa likhein | Supplier ke kaghaz se yahi ek rishta hai. App repeat **check nahi karti** (PD-98) |
| Vehicle No, Driver Name, Driver Phone | Lorry se | Jhagre mein hawala |
| Credit Days | Party ke din lagane ke liye khali chhorein | Due Date aur Payables isi se |
| Paid Now | Sirf abhi haath mein diya paisa | Asli payment banti hai; wohi paisa Make Payment mein dobara na dalein |
| Paid From | Istemal hua cash ya bank account | Us account ka balance kam hota hai |
| Claim from supplier | Jab kam wazan supplier se katna ho to tick | Debit Note banta hai jo aap ka dena kam karta hai |
| Notes | Jo yaad rakhne layaq ho | Free text |
| Yarn Type, Count | Bag ke label se | Count tay karta hai lot kis sizing aur quality ke kaam ka hai |
| Use | **Tana** (warp) ya **Bana** (weft) | Store tay hota hai, aur sirf Tana lots sizing ja sakte hain |
| Lot No | Agla T-### ya B-### ke liye khali chhorein, ya apna likhein | Baad ki har entry lot ko isi number se chunti hai |
| Bags, Pounds/Bag | Aaye bags; ek bag ka wazan | Bill Pounds banta hai, jis ke paise lagte hain |
| Weighed Pounds | Apne kante ki reading; tola na ho to khali | Wazan jo asal mein stock mein jata hai |
| Rate per 10 Pounds | Supplier ke bill par jo likha hai | Amount aur lot cost isi se |

#### 4. Buttons and Actions (buttons aur kaam)
Add line khali row jorta hai; Remove line selected row hatata hai. Kam az kam ek line zaroori hai. Har line ek lot hai
jiska apna `id` hai, `document.data.lines[]` mein save hoti hai; view `yarn_lot` inhi lines se banta hai. Stock har
line ka alag post hota hai; bill lines ki raqam ka jor hai. Lot number form ya database mein dobara nahi ho sakta.

##### Har control
| Control | Kab | Natija |
|---|---|---|
| Add line | Har lot ke liye ek baar | Khali row; type karte hi totals badalte hain |
| Remove line | Ghalti se bani row | Row sirf form se hat-ti hai |
| Save | Form poora ho | Validation, warnings, phir ek transaction |
| New | Agli delivery shuru karni ho | Form saaf; jo save nahi hua woh chala jata hai |
| Cancel entry | Entry honi hi nahi chahiye thi | Stock, bill aur ledger ulta; record rehta hai; reason zaroori |
| Dropdowns | Supplier, Owner, Job Work Order, Paid From, Yarn Type, Use | Sirf sahi records dikhte hain |
| Claim from supplier | Kam wazan | Checkbox; kuch kam na ho to inkaar |
| Photo | Bill lagana | Entry ke saath save |
| List row click | Entry parhna | History aur Effects wala Detail View |

##### Line level par behaviour
- Bags, Pounds/Bag ya Weighed Pounds type karte hi Bill Pounds aur Short / Excess dobara calculate hote hain.
- Weighed Pounds khali chhora jaye to Bill Pounds ke barabar save hota hai. Entry dobara kholne par box phir khali
  dikhta hai, is liye Bags badalne se wazan bhi badalta hai.
- Do lines mein same yarn aur count ho sakta hai; phir bhi woh alag numbers wale alag lots hain.
- Har line ka ek chhupa identifier hota hai. Edit wohi identifier rakhta hai, is liye baad ki entries lot se juri
  rehti hain.

#### 5. Step-by-Step Workflow (qadam ba qadam)
1. Operations → Bora Entry kholen. Purani entry dikh rahi ho to New dabayen.
2. Date, Supplier, Owner chunen; client ke yarn ke liye Job Work Order chunen.
3. Har lot ke liye Add line: Yarn Type, Count, Use, Bags, Rate per 10 Pounds, aur tola ho to Weighed Pounds.
4. Chahen to Paid Now ke sath Paid From, ya Claim from supplier tick karen.
5. Zaroorat ho to photo lagayen, Save dabayen, warning popup aaye to jawab den.
6. Entry ko number milta hai (BE-0001), Saved dikhti hai, aur online hone par upload hoti hai.

##### Asli figures ke saath walk-through [R]
**Maqsad:** supplier 5 bags warp aur 5 bags weft 3,000 fi 10 Pounds par udhaar deta hai.

1. **New** dabayein. Delivery date rakhein aur supplier chunein. Owner Own rahega.
2. Pehle list mein Invoice No dhoondein, phir type karein.
3. **Add line**: Cotton, count 30, Tana, 5 bags. Pounds/Bag khali (100) ho to Bill Pounds 500 dikhta hai.
4. Rate 3000 type karein. Line amount 500 ÷ 10 × 3000 = 150,000.
5. Bana ke liye inhi figures se dobara **Add line**.
6. **Save** dabayein. Natija: do lots, Tana store +500 Pounds, Bana store +500 Pounds, supplier ko 300,000 dena hai.

**Doosri soorat, kam wazan:** ek lot kante par 480 Pounds nikla. Weighed Pounds mein 480 likhein. Save par warning aati
hai. Jari rakhne ke liye Yes. Stock 480, bill 150,000 hi rehta hai. **Claim from supplier** tick karein to 20 Pounds ×
300 = 6,000 ka Debit Note DN-001 banta hai.

**Doosri soorat, client yarn:** Owner = Client, client aur order chunein, rate 0 rehne dein. Stock client ke naam;
na bill, na ledger line.

##### Save ke baad
List naya number dikhati hai. Payables mein bill due date ke saath. Yarn Stock mein lots. Entry upload queue mein
online hone tak intezar karti hai.

#### 6. Business Logic (kaam ke rules)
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

##### Rules aise kyun hain
- Supplier ko **billed** wazan ke paise milte hain; store mein **tola hua** wazan hota hai. Dono rakhne se claim ho
  sakta hai aur stock sachha rehta hai.
- Client yarn ka rate nahi kyun ke factory us ke paise nahi deti; rate dalne se stock value aur qarz phool jate.
- Advance sirf tab lagta hai jab abhi kuch na diya ho, aur claim ki raqam us se rok li jati hai.

#### 7. Calculations and Validations (hisaab aur checks)
##### Hisaab
| Value | Formula |
|---|---|
| Bill Pounds | Bags × Pounds/Bag |
| Short / Excess | Weighed Pounds − Bill Pounds |
| Line amount | Bill Pounds ÷ 10 × Rate per 10 Pounds |
| Rate per Pound | Rate per 10 Pounds ÷ 10 |
| Lot ki cost per Pound | Amount ÷ Weighed Pounds |
| Claim | Kam wali lines ka total: short Pounds × Rate per 10 Pounds ÷ 10 |
| Due Date | Date + Credit Days |

Misaal [R]: 500 billed, 480 tola, rate 3000 → amount 150,000, cost per Pound 312.50, claim 6,000.

##### Saare checks (source: `BoraEntry.build`)
| Check | Message |
|---|---|
| Kam az kam ek line | `lines: add at least one line` |
| Job Work Order client yarn se mile | `order_id: is not this client's order` |
| Apne yarn ka rate ho | `rate_per_10: our own yarn needs a rate` |
| Client yarn ka rate na ho | `rate_per_10: job work yarn has no rate` |
| Lot number naya ho | `lot_no: lot <no> is already used` |
| Paid Now bill se zyada na ho | `paid_now: cannot be more than the bill (<amount>)` |
| Claim ke liye apna kam yarn chahiye | `claim_supplier: there is no short weight of our own yarn to claim` |
| Setting on ho to payment ka haq | `Your role cannot make payments; leave Paid Now empty` |
| Sirf warning: wazan ka farq tolerance se zyada | `lot <no>: weighed <w> lbs against <b> billed, short\|excess <d> lbs` |

#### 8. Data Flow (data kahan jata hai)
Screen form → `DocumentService.save` (permission, switch, locks) → us type ka `build` (validation aur hisaab) → ek hi SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` server par sab kuch dobara check karta hai.

| Entry type | Server function | Server par likhi jane wali tables |
|---|---|---|
| `bora_entry` | `private.doc_bora_entry` `supabase/migrations/20270120000000_debit_note.sql:59` | `bill` (via `post_bill`), `bill_allocation` (via `post_allocation`), `gatepass` (via `post_gatepass`), `ledger_line` (via `post_ledger`), `stock_movement` (via `post_movement`) |

**Ek Save kya likhta hai** [S]
| Record | Kab |
|---|---|
| `document` (lines `data` ke andar) | Hamesha |
| `stock_movement`, har line ka ek | Hamesha |
| `bill` aur `ledger_line` (supplier credit) | Bill 0 se upar |
| Payment aur `cash_line` | Paid Now 0 se upar |
| `bill_allocation` | Payment ya advance lage |
| Debit Note | Claim tick ho |
| `gatepass` | Sirf jab legacy gatepasses on hon |
| `outbox`, audit log | Hamesha |

**Aage kaun parhta hai:** view `yarn_lot` Sizing Input, Daily Production, Bana Issue, returns aur Yarn Stock ko
data deta hai.

#### 9. Technical Mapping (code se taluq)
| Hissa | Jagah |
|---|---|
| Screen | `ui/pages/operations.py`: `SPECS["bora_entry"]`, `BoraPage`; base `ui/pages/document_page.py` |
| Rules | `services/ops/purchase.py`: `BoraEntry.build`, `next_lot_no` |
| Formulas | `domain/formulas.py`: `bora_bill_lbs`, `bora_amount`, `short_excess`, `due_date` |
| Server | `sf_save_document` → `private.doc_bora_entry` |
| Tables | `document`, `stock_movement`, `bill`, `ledger_line`, `bill_allocation`, `outbox`; view `yarn_lot` |
| Permission | `operations.bora_entry` |

**Field se save hone wali value** (source se generate; dash ka matlab koi local view yeh key nahi parhta):

| Entry type | Screen field | Save hone wali key | Local view columns | Status |
|---|---|---|---|---|
| `bora_entry` | Date | `date` | - | Confirmed from source |
| `bora_entry` | Supplier | `party_id` | - | Confirmed from source |
| `bora_entry` | Owner | `owner` | `yarn_lot.owner` | Confirmed from source |
| `bora_entry` | Job Work Order | `order_id` | `yarn_lot.order_id` | Confirmed from source |
| `bora_entry` | Invoice No | `invoice_no` | - | Confirmed from source |
| `bora_entry` | Vehicle No | `vehicle_no` | - | Confirmed from source |
| `bora_entry` | Driver Name | `driver_name` | - | Confirmed from source |
| `bora_entry` | Driver Phone | `driver_phone` | - | Confirmed from source |
| `bora_entry` | Credit Days | `credit_days` | - | Confirmed from source |
| `bora_entry` | Paid Now | `paid_now` | - | Confirmed from source |
| `bora_entry` | Paid From | `paid_from` | - | Confirmed from source |
| `bora_entry` | Claim from supplier | `claim_supplier` | - | Confirmed from source |
| `bora_entry` | Notes | `notes` | - | Confirmed from source |
| `bora_entry` | Yarn Type (line) | `yarn_type` | `yarn_lot.yarn_type` | Confirmed from source |
| `bora_entry` | Count (line) | `count` | `yarn_lot.count` | Confirmed from source |
| `bora_entry` | Use (line) | `use` | `yarn_lot.use` | Confirmed from source |
| `bora_entry` | Lot No (line) | `lot_no` | `yarn_lot.lot_no` | Confirmed from source |
| `bora_entry` | Bags (line) | `bags` | `yarn_lot.bags` | Confirmed from source |
| `bora_entry` | Pounds/Bag (line) | `lbs_per_bag` | `yarn_lot.lbs_per_bag` | Confirmed from source |
| `bora_entry` | Bill Pounds (line) | `bill_lbs` | - | Confirmed from source |
| `bora_entry` | Weighed Pounds (line) | `weighed_lbs` | - | Confirmed from source |
| `bora_entry` | Short / Excess (line) | `short_excess_lbs` | - | Confirmed from source |
| `bora_entry` | Rate per 10 Pounds (line) | `rate_per_10` | `yarn_lot.rate_per_10` | Confirmed from source |

#### 10. Module Dependencies (doosre modules se taluq)
Leta hai: Parties, Accounts, Job Work Orders, Settings. Deta hai: Sizing Input, Daily Production, Bana Issue, Yarn
Purchase Return aur Yarn Stock ko lots; Payables ko bills; Party Ledger ko ledger lines.

##### Rishtey
| Module | Rishta |
|---|---|
| Masters | Parties, accounts, settings (bag wazan, tolerance) |
| Operations | Lots Sizing Input, Daily Production, Bana Issue mein; wapsi Yarn Purchase Return se |
| Inventory | Yarn Stock, Use Change, Stock Adjustment |
| Finance | Payables, Party Ledger, Cash and Bank |
| Reports | Purchase aur stock ke figures |

#### 11. Error Handling (errors)
| Halat | Nateeja |
|---|---|
| Koi line nahi | `lines: add at least one line` |
| Lot pehle se use | `lot_no: lot T-031 is already used` |
| Apna yarn, rate 0 | `rate_per_10: our own yarn needs a rate` |
| Paid Now bill se zyada | `paid_now: cannot be more than the bill (150,000.00)` |
| Kam wazan | Popup `lot T-092: weighed 480 lbs against 500 billed, short 20 lbs` |
| Lot use hone ke baad cancel | `entry: cannot change: already used by ...` |

##### Fail hone par kya hota hai
Refuse hua Save kuch nahi likhta. Message form ke neeche field ke naam ke saath aata hai. Warning **Save anyway?**
kholti hai; No kehne par form waisa hi rehta hai. Baad mein server upload refuse kare to entry Sync Conflicts mein
aati hai aur wahin hal hoti hai.

#### 12. Edge Cases (khaas halaat)
| Edge case | Kya hota hai | Evidence |
|---|---|---|
| Save do dafa dabaya | Sirf ek entry: form ka ek hi `post_id` | [S] |
| Tola Bill se zyada (excess) | Stock excess leta hai, bill wohi, tolerance se upar warning | [S] |
| Wohi supplier invoice do dafa | Dono save; Known Issues dekhein | [R] |
| Lot ka hissa istemal hone ke baad Bags edit | Baad ki entry bina stock reh jaye to inkaar | [S] |
| Supplier ka advance ho | Paid Now 0 ho to naye bill par lag jata hai | [S] |
| Offline | Local save, baad mein upload | [S] |
| Bina PC code do PC offline | Same entry number mumkin; server doosre ko refuse karta hai | [S] |

#### 13. Testing Scenarios (test ke tareeqe)
| # | Karen | Nateeja |
|---|---|---|
| 1 | Own, 5 bags × 100, rate 3000 | Stock +500 Pounds, bill 150,000 |
| 2 | Weighed 480 | Warning; stock 480; bill wahi |
| 3 | Wahi, claim tick | Debit Note 6,000 |
| 4 | Client owner ke sath rate | Refuse: `job work yarn has no rate` |
| 5 | Paid Now 10,000 | Payment entry, cash out, bill thora ada |
| 6 | Unused entry cancel | Stock aur ledger wapas |

Automated tests: `tests/test_bora_v3.py`.

##### Aur scenarios
| # | Kya karein | Kya ho |
|---|---|---|
| 7 | Bina lines Save | `lines: add at least one line` |
| 8 | Do lines ka same Lot No | Doosri refuse |
| 9 | Wohi Invoice No dobara | Save ho jata hai (maujooda behaviour, PD-98) |
| 10 | Paid Now bill se zyada | Bill amount ke saath inkaar |

#### 14. Known Issues (maloom masail)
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

| ID | Masla | Status |
|---|---|---|
| PD-98 | Dobara wohi supplier invoice par koi warning nahi | Open; behaviour nahi badla |

Limitations: Bora challan print nahi hota; sirf lists print hoti hain; shared PC par doosre user ki queued entries
us ke sign in tak intezar karti hain.

**Defect P2: cancelled entry ke Effects tab mein internal IDs dikhte hain**

| Item | Tafseel |
|---|---|
| Actual behaviour | Entry cancel karne ke baad Effects tab, table *Stock movements*, column *Item* mein internal ID. |
| Expected nateeja (matlooba nateeja, confirm shuda business rule nahi) | Lot ya beam number, jaisa cancel se pehle. |
| Dobara paida karne ke steps | 1. Bora Entry: aik lot save karein. 2. Reason ke saath entry cancel karein. 3. Dobara kholein, Effects tab. |
| Jin views par asar | Cancelled Bora Entry Detail View: Effects. |
| User par asar | Cancelled entry ki history lot ya beam number se nahi parhi ja sakti. Stock figures par asar nahi. |
| Technical wajah | Number aisi view se dhoonda jata hai jo cancelled entry ke lots ya beams nahi lautati, is liye `_name` ID lautata hai. |
| Source ka saboot | `services/detail_service.py` mein `_name` aur `_NAMED`; views `yarn_lot` aur `beam`. |
| Database relationship | `stock_movement.lot_id` / `beam_id` aisi rows ki taraf hain jo cancel ke baad `yarn_lot` / `beam` nahi lautatein. |
| Code change chahiye | Haan, display mein. Koi fix try nahi ki. |
| Verification status | [R] Bora Entry, Sizing Output, Direct Beam Receipt, Opening Yarn aur Opening Beams throwaway databases par, working tree. Cancelled Sizing Input, Unpack, In-house Packing aur Receive from Processing mein ID nahi dikha. Doosri entry types: test nahi hui. [S] |

![P2](screenshots/bora_entry_cancelled_effects.png)

#### 15. Change-Impact Analysis (badlao ka asar)
Line ki key badalne se view `yarn_lot` (local migrations), server function, purani entries ka edit/reload, stock
reports aur lot cost par asar parta hai. Amount formula badalne se bills, ledger, claims, purchase return aur sizing
claim ki value badalti hai. Python aur server SQL sath badlen aur `zz_parity_test.sql` dobara banayen.

##### Is screen ko badalne se pehle
| Agar badlein | Yeh bhi dekhein |
|---|---|
| Line ki koi key | View `yarn_lot`, `private.doc_bora_entry`, `next_lot_no`, returns, purani entries |
| Amount formula | Bill, ledger, claim, purchase return, sizing claim |
| Tolerance rule | Warning text, tests, Settings help |
| Duplicate rule lagana | Pehle business faisla chahiye; local service aur server ek jaise hon |

#### 16. Verification Status (kya verify hua)
**Needs Verification [NV]. Abhi check nahi hua:** Asli server par upload; photo upload; list ka Print output; Manager, Accountant aur Viewer ke liye screen ka bartao;
chhupe cost fields ke sath export ka content.

| Cheez | Haalat |
|---|---|
| Source parha | Haan [S] |
| Local database par chalaya | Haan, main aur error cases [R] |
| Screen dekhi | Owner ke screenshots [U] |
| Server, doosre roles, printing | Verify nahi hua |
| Fully Verified | **Nahi** |
