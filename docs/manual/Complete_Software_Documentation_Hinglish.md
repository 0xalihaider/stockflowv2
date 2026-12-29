# StockFlow — Mukammal Software Documentation

**Muawwiz Weaving** · Version 0.1.0 · Last Verified Date 27-12-2026

## Fehrist (Table of Contents)

3. Dashboard
4. Operations
5. Processing
6. Inventory
7. Sales
8. Finance
9. Workers and Payroll
10. Masters
11. Reports
12. Admin
N. Entry form ka layout

## 1. Software ka Taaruf

StockFlow power-loom weaving factory ka desktop ERP hai. Yeh offline bhi chalta hai: har entry pehle PC par save hoti hai aur baad mein upload hoti hai.

## 2. Verification status

Verified = chalti app ya code se parha gaya. Inferred = code ke structure se andaza, chala kar check nahi kiya. Needs Verification = abhi pakka nahi. Koi module abhi 'Fully Verified' nahi hai.


## 3. Dashboard

### 3.1 Dashboard

**Kahan se kholen (Navigation path):** Dashboard → Dashboard · **Status:** Technical Verification Pending

![Dashboard ](screenshots/dashboard_0.png)


## 4. Operations

**Is module mein saboot ke tags:** [R] aarzi database par chala kar dekha (`tools/docs_scenarios.py`), [S] source code
mein parha, [U] screen par dekha, [NV] Needs Verification (abhi pakka nahi).

#### Module ka taaruf
Operations factory ke kaam ka record rakhta hai: yarn (dhaga) aata hai, sizing par jata hai, beam ban kar wapas aata
hai, loom par charhta hai, bunai hoti hai, aur kapra than (roll) ki shakal mein utarta hai.

```mermaid
flowchart LR
  BE[Bora Entry] --> SI[Sizing Input] --> SO[Sizing Output] --> BL[Beam Loading] --> DP[Daily Production] --> DF[Doffing]
  BE --> YR[Yarn Purchase Return]
  DBR[Direct Beam Receipt] --> BL
  BL --> BF[Beam Finished]
  LS[Loom Status Board] -.repair blocks.-> BL
  JW[Job Work Orders] -.client yarn.-> BE
```

#### Operations mein har Save kaise hota hai [S]
Source: `services/ops/service.py`, `DocumentService.save`.

1. Naye form ko ek pakka `post_id` milta hai, isliye Save do dafa dabane par bhi entry ek hi banti hai.
2. Role ki permission aur feature switch check hote hain. Chhupe ya sirf-dekhne wale fields saaf kiye jate hain (`Locks`).
3. Us entry type ka `build` method validation aur hisaab karta hai.
4. Ek hi SQLite transaction mein `document`, stock (`stock_movement`), paisa (`ledger_line`, `bill`,
   `bill_allocation`, `cash_line`), upload queue (`outbox`) aur audit log likhe jate hain.
5. Stock zero se neeche nahi ja sakta (loom par charha kapra is se mustasna hai).
6. Warning ho to jab tak user **Save anyway?** par Yes na kare, kuch save nahi hota.
7. Upload server function `sf_save_document` ko call karta hai, jo `private.doc_<type>` chalata hai.

**Edit** purani posting ulta (reverse) karke nayi post karta hai; **Reason for change** zaroori hai. **Cancel entry**
asar ulta karta hai aur record rakhta hai. Dono refuse ho jate hain agar baad ki koi entry isay use kar chuki ho [R],
entry pehle se cancel ho, ya server ne refuse ki ho (pehle Sync Conflicts mein hal karen).
`manager_edit_own_same_day` setting on ho to Manager apni aaj ki entry edit kar sakta hai.

#### Aam error messages [S]
| Message | Matlab | Kya karen |
|---|---|---|
| `<field>: required` | Zaroori value khali hai | Bharen |
| `<field> must be above 0` / `0 or more` | Zero ya minus number | Number theek karen |
| `<field>: not found` / `is not active` | Master record nahi ya deactivate hai | Active record chunen |
| `changed by <user> at <time>; reload and try again` | Naya version save ho chuka | Entry dobara kholen |
| `this would leave less than nothing in <place>` | Stock minus ho jata | Quantity aur pichli entries check karen |
| `cannot change: already used by <numbers>` | Baad ki entries is par depend karti hain | Pehle unhen cancel karen |

<!-- module-extension -->

#### Is module ke submodules
| Submodule | Kis kaam ka | Kahan se leta hai | Kahan deta hai |
|---|---|---|---|
| Bora Entry | Yarn ke bags stock mein lena | Parties, Job Work Orders | Yarn Stock, payables |
| Yarn Purchase Return | Yarn supplier ko wapas | Bora Entry | Yarn Stock, ledger |
| Sizing Input | Warp yarn sizing par bhejna | Yarn Stock | Sizing Output |
| Sizing Output | Beams, wastage aur bill lena | Sizing Input | Beam Stock, Waste, payables |
| Direct Beam Receipt | Khareede ya client ke beams | Parties, Quality | Beam Stock, payables |
| Beam Loading | Beam load, move, weft aur finish | Beam Stock | Production, Doffing |
| Daily Production | Shift ke meters, weft aur rukawat | Beam Loading | Efficiency, wages |
| Doffing | Kapra than bana kar utarna | Beam Loading | Cloth Stock, wages |
| Loom Status Board | Running, stopped, repair | Looms | Downtime, load checks |
| Job Work Orders | Client ke bunai orders | Parties, Quality | Bora, Sizing, delivery |

#### Kaun kya kar sakta hai (built-in roles)
| Owner | Manager | Accountant | Viewer |
|---|---|---|---|
| Add, view, edit, cancel | Add, view | View | View |

Is module ke har submenu par lagta hai (`domain/permissions.py`) [S]. Owner inhein badal sakta hai. Sirf Owner ki screens chalayi gayin [R].

#### Defect register (27-12-2026)

Open defects. Application code mein koi tabdeeli nahi ki gayi.

##### bora_entry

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

##### sizing_output

**Defect P2: cancelled entry ke Effects tab mein internal IDs dikhte hain**

| Item | Tafseel |
|---|---|
| Actual behaviour | Entry cancel karne ke baad Effects tab, table *Stock movements*, column *Item* mein internal ID. |
| Expected nateeja (matlooba nateeja, confirm shuda business rule nahi) | Lot ya beam number, jaisa cancel se pehle. |
| Dobara paida karne ke steps | 1. Sizing Output: beams receive karke save karein. 2. Beam use hone se pehle cancel karein. 3. Effects tab. |
| Jin views par asar | Cancelled Sizing Output Detail View: Effects. |
| User par asar | Cancelled entry ki history lot ya beam number se nahi parhi ja sakti. Stock figures par asar nahi. |
| Technical wajah | Number aisi view se dhoonda jata hai jo cancelled entry ke lots ya beams nahi lautati, is liye `_name` ID lautata hai. |
| Source ka saboot | `services/detail_service.py` mein `_name` aur `_NAMED`; views `yarn_lot` aur `beam`. |
| Database relationship | `stock_movement.lot_id` / `beam_id` aisi rows ki taraf hain jo cancel ke baad `yarn_lot` / `beam` nahi lautatein. |
| Code change chahiye | Haan, display mein. Koi fix try nahi ki. |
| Verification status | [R] Bora Entry, Sizing Output, Direct Beam Receipt, Opening Yarn aur Opening Beams throwaway databases par, working tree. Cancelled Sizing Input, Unpack, In-house Packing aur Receive from Processing mein ID nahi dikha. Doosri entry types: test nahi hui. [S] |

##### direct_beam_receipt

**Defect P2: cancelled entry ke Effects tab mein internal IDs dikhte hain**

| Item | Tafseel |
|---|---|
| Actual behaviour | Entry cancel karne ke baad Effects tab, table *Stock movements*, column *Item* mein internal ID. |
| Expected nateeja (matlooba nateeja, confirm shuda business rule nahi) | Lot ya beam number, jaisa cancel se pehle. |
| Dobara paida karne ke steps | 1. Direct Beam Receipt: aik beam save karein. 2. Beam use hone se pehle cancel karein. 3. Effects tab. |
| Jin views par asar | Cancelled Direct Beam Receipt Detail View: Effects. |
| User par asar | Cancelled entry ki history lot ya beam number se nahi parhi ja sakti. Stock figures par asar nahi. |
| Technical wajah | Number aisi view se dhoonda jata hai jo cancelled entry ke lots ya beams nahi lautati, is liye `_name` ID lautata hai. |
| Source ka saboot | `services/detail_service.py` mein `_name` aur `_NAMED`; views `yarn_lot` aur `beam`. |
| Database relationship | `stock_movement.lot_id` / `beam_id` aisi rows ki taraf hain jo cancel ke baad `yarn_lot` / `beam` nahi lautatein. |
| Code change chahiye | Haan, display mein. Koi fix try nahi ki. |
| Verification status | [R] Bora Entry, Sizing Output, Direct Beam Receipt, Opening Yarn aur Opening Beams throwaway databases par, working tree. Cancelled Sizing Input, Unpack, In-house Packing aur Receive from Processing mein ID nahi dikha. Doosri entry types: test nahi hui. [S] |

### 4.1 Bora Entry

**Kahan se kholen (Navigation path):** Operations → Bora Entry · **Status:** In Progress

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

![Bora Entry ](screenshots/operations_bora_entry_0.png)

| No | Screen |
|---|---|
| 1 | Add line |
| 2 | Remove line |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | party_id |
| 9 | owner |
| 10 | order_id |
| 11 | invoice_no |
| 12 | vehicle_no |
| 13 | driver_name |
| 14 | driver_phone |
| 15 | credit_days |
| 16 | paid_now |
| 17 | paid_from |
| 18 | claim_supplier |
| 19 | notes |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Add line | Grid mein ek khali line add karta hai. Grid ke neeche totals lines ke hisaab se badalte hain. | Only on Save |
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Remove line | Selected line form se hata deta hai. | Only on Save |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `bora_entry.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `bora_entry.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `bora_entry` (Inferred) |

##### `bora_entry.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `bora_entry.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `bora_entry.party_id`

Urdu help (app se): دھاگہ بھیجنے والا سپلائر یا جاب ورک گاہک

|  |  |
|---|---|
| Maqsad | Supplier ya job-work client jis ne yarn bheja |
| Input type | ref |
| Source | Needs Verification (list: suppliers) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['party_id']`, doc_type `bora_entry` (Inferred) |

##### `bora_entry.owner`

Urdu help (app se): مال کس کا ہے: ہمارا یا جاب ورک گاہک کا

|  |  |
|---|---|
| Maqsad | Maal kis ka hai: hamara apna ya job-work client ka |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | own |
| Editable | Needs Verification |
| Options | Own, Client (job work) |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['owner']`, doc_type `bora_entry` (Inferred) |

##### `bora_entry.order_id`

Urdu help (app se): جاب ورک آرڈر جس کا یہ اندراج ہے

|  |  |
|---|---|
| Maqsad | Job Work Order jis se yeh entry juri hai |
| Input type | ref |
| Source | Needs Verification (list: job_orders) |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['order_id']`, doc_type `bora_entry` (Inferred) |

##### `bora_entry.invoice_no`

Urdu help (app se): سپلائر کا اپنا بل یا چالان نمبر

|  |  |
|---|---|
| Maqsad | Supplier ka apna bill ya challan number |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['invoice_no']`, doc_type `bora_entry` (Inferred) |

##### `bora_entry.vehicle_no`

Urdu help (app se): مال لانے یا لے جانے والی گاڑی کا نمبر

|  |  |
|---|---|
| Maqsad | Maal laane wali gari ka number |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['vehicle_no']`, doc_type `bora_entry` (Inferred) |

##### `bora_entry.driver_name`

Urdu help (app se): گاڑی کے ڈرائیور کا نام

|  |  |
|---|---|
| Maqsad | Gari ke driver ka naam |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['driver_name']`, doc_type `bora_entry` (Inferred) |

##### `bora_entry.driver_phone`

Urdu help (app se): ڈرائیور کا فون نمبر

|  |  |
|---|---|
| Maqsad | Driver ka phone number |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['driver_phone']`, doc_type `bora_entry` (Inferred) |

##### `bora_entry.credit_days`

Urdu help (app se): یہ بل ادا کرنے کے لیے دنوں کی مہلت

|  |  |
|---|---|
| Maqsad | Yeh bill ada karne ke liye kitne din milte hain |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | party_credit_days |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['credit_days']`, doc_type `bora_entry` (Inferred) |

##### `bora_entry.paid_now`

Urdu help (app se): اندراج کے وقت ادا کی گئی رقم

|  |  |
|---|---|
| Maqsad | Entry ke waqt diya gaya paisa |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | zero |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['paid_now']`, doc_type `bora_entry` (Inferred) |

##### `bora_entry.paid_from`

Urdu help (app se): جس نقد یا بینک کھاتے سے ادائیگی ہوئی

|  |  |
|---|---|
| Maqsad | Cash ya bank account jis se paisa diya |
| Input type | ref |
| Source | Needs Verification (list: accounts) |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['paid_from']`, doc_type `bora_entry` (Inferred) |

##### `bora_entry.claim_supplier`

Urdu help (app se): کم وزن کا کلیم سپلائر پر ڈالیں

|  |  |
|---|---|
| Maqsad | Kam wazan ka claim supplier se karna |
| Input type | check |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['claim_supplier']`, doc_type `bora_entry` (Inferred) |

##### `bora_entry.notes`

Urdu help (app se): کوئی بھی یادداشت جو رکھنی ہو

|  |  |
|---|---|
| Maqsad | Koi bhi note jo aap rakhna chahen |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['notes']`, doc_type `bora_entry` (Inferred) |

##### `bora_entry.total_bags`

Urdu help (app se): تمام سطروں کی کل بوریاں

|  |  |
|---|---|
| Maqsad | Saari lines ke bags |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Saari lines ke bags ka total |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `bora_entry.total_lbs`

Urdu help (app se): اسٹاک میں جانے والا کل وزن

|  |  |
|---|---|
| Maqsad | Wazan jo stock mein jata hai |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Saari lines ke weighed Pounds ka total |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `bora_entry.short_excess_lbs`

Urdu help (app se): بل کے وزن سے فرق؛ منفی کا مطلب کمی

|  |  |
|---|---|
| Maqsad | Billed wazan se farq; minus ka matlab kam |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Weighed Pounds − Bill Pounds |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `short_excess_lbs` (Inferred) |

##### `bora_entry.bill_total`

Urdu help (app se): سپلائر کے بل کی رقم

|  |  |
|---|---|
| Maqsad | Supplier ke bill ki raqam |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Lines ki raqam ka total |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `bora_entry.claim_amount`

Urdu help (app se): کم وزن کے کلیم کی رقم

|  |  |
|---|---|
| Maqsad | Claim kiye gaye kam wazan ki value |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Short Pounds ÷ 10 × 10 Pounds ka rate |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `bora_entry.debit_note_no`

Urdu help (app se): کلیم کے لیے بنائے گئے ڈیبٹ نوٹ کا نمبر

|  |  |
|---|---|
| Maqsad | Claim ke liye bane debit note ka number |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `bora_entry.due_date`

Urdu help (app se): ادائیگی کی آخری تاریخ

|  |  |
|---|---|
| Maqsad | Ada karne ki aakhri date |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Bill date jama credit days |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `bora_entry.gatepass_no`

Urdu help (app se): پرانے گیٹ پاس نظام کا نمبر؛ بند ہونے پر خالی رہتا ہے

|  |  |
|---|---|
| Maqsad | Purane gatepass system ka gatepass number; system band ho to khali |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `bora_entry.yarn_type`

Urdu help (app se): دھاگے کی قسم (مٹیریل)

|  |  |
|---|---|
| Maqsad | Yarn ka material |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `yarn_type` (Inferred) |

##### `bora_entry.count`

Urdu help (app se): کاؤنٹ: دھاگے کی موٹائی؛ زیادہ کاؤنٹ = باریک دھاگہ

|  |  |
|---|---|
| Maqsad | Yarn ki motai; bara number = bareek |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `count` (Inferred) |

##### `bora_entry.use`

Urdu help (app se): دھاگہ تانے کے لیے ہے یا بانے کے لیے

|  |  |
|---|---|
| Maqsad | Yarn tana ke liye hai ya bana ke liye |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `use` (Inferred) |

##### `bora_entry.lot_no`

Urdu help (app se): لاٹ: ایک بل سے آنے والے دھاگے کی کھیپ

|  |  |
|---|---|
| Maqsad | Ek bill se aaye yarn ka ek batch |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | next_lot_no |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `lot_no` (Inferred) |

##### `bora_entry.bags`

Urdu help (app se): بوری: دھاگے کا تھیلا، عام طور پر 100 پاؤنڈ

|  |  |
|---|---|
| Maqsad | Yarn ka bag, aam tor par 100 Pounds |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `bags` (Inferred) |

##### `bora_entry.lbs_per_bag`

Urdu help (app se): ایک بوری کا وزن، پاؤنڈ میں

|  |  |
|---|---|
| Maqsad | Ek bag ka wazan Pounds mein |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | setting_weight_per_bag |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `lbs_per_bag` (Inferred) |

##### `bora_entry.bill_lbs`

Urdu help (app se): وہ وزن جس کا سپلائر پیسہ لیتا ہے

|  |  |
|---|---|
| Maqsad | Wazan jis ke supplier paise leta hai |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Bags × fi bag Pounds |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `bill_lbs` (Inferred) |

##### `bora_entry.weighed_lbs`

Urdu help (app se): ہمارے کانٹے پر تولا گیا وزن

|  |  |
|---|---|
| Maqsad | Hamare kante par nikla wazan |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `weighed_lbs` (Inferred) |

##### `bora_entry.rate_per_10`

Urdu help (app se): 10 پاؤنڈ دھاگے کا ریٹ

|  |  |
|---|---|
| Maqsad | 10 Pounds yarn ki qeemat |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `rate_per_10` (Inferred) |

##### `bora_entry.rate_per_lb`

Urdu help (app se): ایک پاؤنڈ کا ریٹ

|  |  |
|---|---|
| Maqsad | Ek Pound ki qeemat |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | 10 Pounds ka rate ÷ 10 |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `bora_entry.cost_per_lb`

Urdu help (app se): اسٹاک میں ایک پاؤنڈ کی لاگت

|  |  |
|---|---|
| Maqsad | Stock mein ek Pound ki cost |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Amount ÷ Weighed Pounds |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `bora_entry.amount`

Urdu help (app se): اس سطر کی رقم

|  |  |
|---|---|
| Maqsad | Is line ki raqam |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Bill Pounds ÷ 10 × 10 Pounds ka rate |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `amount` (Inferred) |

##### `bora_entry.rate_per_bag`

Urdu help (app se): ایک بوری کا ریٹ

|  |  |
|---|---|
| Maqsad | Price of one bag |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Amount ÷ Bags |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `rate_per_bag` (Inferred) |

### 4.2 Yarn Purchase Return

**Kahan se kholen (Navigation path):** Operations → Yarn Purchase Return · **Status:** In Progress

#### 1. Business Purpose (maqsad)
Apna yarn supplier ko wapas bhejta hai aur factory ka udhaar kam karta hai. Client ka yarn yahan se wapas nahi hota;
Job Work Order par Return yarn to client use karen.

##### Asal zindagi mein maqsad
Yarn aane ke baad kharab, ghalat count ka ya faltu nikle to gari par wapas jata hai. Ek hi entry mein store se
wazan kam ho aur supplier ke khate se us ki value ghate, aur maal ke saath challan jaye.

#### 2. UI Overview (screen ka taaruf)
Baayen filters wali list; daayen form jisme Save, New, Cancel entry aur saved entry par challan print.

![Data ke sath](screenshots/purchase_return_data.png)
![Detail View](screenshots/purchase_return_detail.png)
![Dropdown](screenshots/purchase_return_dropdown.png)

##### Screen ke hisse
| Hissa | Kis kaam ka |
|---|---|
| List | Saved returns, Search, date, party aur status filters ke saath |
| Form | Teen jure dropdowns (Supplier → Bora Entry → Lot), phir quantity aur reason |
| Calculated rows | Wapas wazan, rate, amount |
| Print challan | Saved entry par aata hai |

#### 3. Field-by-Field Explanation (har field)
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

##### Jure hue fields ka behaviour
Pehle **Supplier** chunein. Phir **Against Bora Entry** us supplier ki entries dikhata hai, aur **Lot** chuni hui
entry ke lots. Upar wala field badalne se neeche ki choices saaf ho jati hain. **Bags Returned** sahulat hai: Pounds
Returned khali chhorein to Pounds = bags × lot ka Pounds/Bag. Adhe bags ke liye Pounds seedha likhein.

#### 4. Buttons and Actions (buttons aur kaam)
Line grid nahi: ek entry mein ek lot. Zyada lots ke liye alag entries. [S]

| Control | Natija |
|---|---|
| Print challan | Saved entry ka return challan print |
| Save | Validation, warnings, posting |
| Cancel entry | Yarn store mein wapas; ledger debit aur bill allocation ulta |
| New | Khali form |

Lines nahi hain. Ek entry ek lot se wapsi karti hai.

#### 5. Step-by-Step Workflow (qadam ba qadam)
1. Supplier, phir Against Bora Entry, phir Lot chunen.
2. Bags ya Pounds aur Reason likhen. Save karen.

##### Walk-through [R]
**Maqsad:** weft lot B-032 ke 50 Pounds wapas bhejna.

**Shuru karne se pehle:** supplier, woh Bora Entry jis par yarn aaya, wazan aur wajah maloom ho.

1. **New** dabayein, date rakhein, supplier chunein.
2. Bora Entry chunein, phir lot B-032.
3. Pounds Returned mein 50 likhein. Rate (300) aur amount (15,000) khud nikalte hain.
4. Reason likhein; challan ke liye vehicle aur driver dalein.
5. **Save**, phir **Print challan**.

Save ke baad: Bana store −50 Pounds; supplier ledger debit 15,000; Bora bill ka baqaya 15,000 kam.

#### 6. Business Logic (kaam ke rules)
- Raqam = Pounds × lot ka rate per Pound.
- Stock lot ke Use ke mutabiq Tana ya Bana store se nikalta hai.
- Supplier ke ledger mein debit; raqam usi Bora Entry ke bill par lagti hai. Jo bill mein na samaye woh supplier
  advance rehta hai, warning ke sath.
- Is PC par yarn cost na aayi ho to warning aati hai ke raqam server par nikalegi.

Runtime [R]: B-032 se 50 Pounds → Bana store −50, ledger debit 15,000 (300 per Pound).

#### 7. Calculations and Validations (hisaab aur checks)
##### Hisaab
| Value | Formula |
|---|---|
| Pounds (khali ho to) | Bags × lot ka Pounds/Bag |
| Return Amount | Pounds × billed rate per Pound |
| Bill ke khilaf lagna | Return Amount aur bill balance mein se chhota |

##### Saare checks (source: `YarnReturn.build`)
| Check | Message |
|---|---|
| Bora Entry chuni ho | `entry_id: choose a Bora Entry` |
| Apna yarn ho | `entry_id: is client yarn: use the Job Work yarn return` |
| Isi supplier ki ho | `entry_id: is not this supplier's entry` |
| Lot usi entry ka ho | `lot_id: choose a lot of this Bora Entry` |
| Wazan 0 se upar aur store mein ho | `lbs: only <n> lbs of lot <no> are in store` |
| Reason likha ho | `return_reason: required` |
| Warning: cost is PC par nahi | `the return amount is worked out on the server` |
| Warning: baqaye se zyada | `this is more than the bill still has to be paid; the rest is a supplier advance` |

#### 8. Data Flow (data kahan jata hai)
Screen form → `DocumentService.save` (permission, switch, locks) → us type ka `build` (validation aur hisaab) → ek hi SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` server par sab kuch dobara check karta hai.

| Entry type | Server function | Server par likhi jane wali tables |
|---|---|---|
| `yarn_return` | `private.doc_yarn_return` `supabase/migrations/20270156000000_yarn_return.sql:35` | `bill_allocation` (via `post_allocation`), `ledger_line` (via `post_ledger`), `stock_movement` (via `post_movement`) |

Ek stock movement (source `purchase_return`, minus), aur amount 0 se upar ho to supplier ledger debit aur bill
allocation. Cash nahi hilta: paise mein refund mile to woh alag finance entry hai [kaunsi screen, NV].

#### 9. Technical Mapping (code se taluq)
Screen `SPECS["yarn_return"]`, `YarnReturnPage`. Rules `services/ops/purchase_return.py` (`YarnReturn`). Server
`private.doc_yarn_return`. Tables `document`, `stock_movement`, `ledger_line`, `bill_allocation`, `outbox`.
Permission `operations.purchase_return`.

**Field se save hone wali value** (source se generate; dash ka matlab koi local view yeh key nahi parhta):

| Entry type | Screen field | Save hone wali key | Local view columns | Status |
|---|---|---|---|---|
| `yarn_return` | Date | `date` | - | Confirmed from source |
| `yarn_return` | Supplier | `party_id` | - | Confirmed from source |
| `yarn_return` | Against Bora Entry | `entry_id` | - | Confirmed from source |
| `yarn_return` | Lot | `lot_id` | - | Confirmed from source |
| `yarn_return` | Bags Returned | `bags` | - | Confirmed from source |
| `yarn_return` | Pounds Returned | `lbs` | - | Confirmed from source |
| `yarn_return` | Reason | `return_reason` | - | Confirmed from source |
| `yarn_return` | Vehicle No | `vehicle_no` | - | Confirmed from source |
| `yarn_return` | Driver | `driver_name` | - | Confirmed from source |

#### 10. Module Dependencies (doosre modules se taluq)
Bora Entry se lots aur bills leta hai. Yarn Stock, Party Ledger, Payables ko deta hai.

#### 11. Error Handling (errors)
| Halat | Nateeja |
|---|---|
| Bora Entry nahi chuni [S] | `entry_id: choose a Bora Entry` |
| Client ka yarn [S] | `is client yarn: use the Job Work yarn return` |
| Store se zyada [R] | `lbs: only 450.00 lbs of lot B-032 are in store` |
| Reason khali [S] | `return_reason: required` |

#### 12. Edge Cases (khaas halaat)
| Edge case | Kya hota hai | Evidence |
|---|---|---|
| Lot ka hissa sizing ja chuka | Sirf store mein bacha hua wapas ho sakta hai | [S] |
| Bill poora ada ho chuka | Allocation nahi; poori raqam supplier ke paas advance | [S] |
| Lot ka rate na ho | Paisa post nahi hota | [S] |
| Cost ka haq na rakhne wala user | Amount server post karta hai, warning ke saath | [S] |

#### 13. Testing Scenarios (test ke tareeqe)
50 Pounds return: stock −50, debit 50 × rate. Stock se zyada: refuse. Baqi bill se zyada return: warning, baqi advance.
Cancel: stock aur balance wapas.

| # | Kya karein | Kya ho |
|---|---|---|
| 1 | 2 bags wapas, Pounds khali, 100 Pounds/Bag | 200 Pounds bahar |
| 2 | Client ki entry chunein | Refuse |
| 3 | Poori payment ke baad return | Warning; advance |

#### 14. Known Issues (maloom masail)
Is screen mein koi defect nahi mila. Verify nahi: kaghaz par challan ka layout.

#### 15. Change-Impact Analysis (badlao ka asar)
Rate ka rule supplier balance aur Payables par asar karta hai. Yeh Bora line se `rate_per_lb` (ya `rate_per_10`) parhta
hai, isliye naam badalne se purani entries ke return toot jayenge. `private.doc_yarn_return` sath badlen.

#### 16. Verification Status (kya verify hua)
**Needs Verification [NV]. Abhi check nahi hua:** Challan print ka layout; bill se zyada wali warning chala kar; server upload.

| Cheez | Haalat |
|---|---|
| Source parha | Haan [S] |
| Local database par chalaya | Main case aur stock limit [R] |
| Server, printing, doosre roles | Verify nahi hua |
| Fully Verified | **Nahi** |

![Yarn Purchase Return ](screenshots/operations_purchase_return_0.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | party_id |
| 9 | entry_id |
| 10 | lot_id |
| 11 | bags |
| 12 | lbs |
| 13 | return_reason |
| 14 | vehicle_no |
| 15 | driver_name |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `yarn_return.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `yarn_return.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `yarn_return` (Inferred) |

##### `yarn_return.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `yarn_return.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `yarn_return.party_id`

Urdu help (app se): وہ سپلائر جسے دھاگہ واپس جا رہا ہے

|  |  |
|---|---|
| Maqsad | Supplier jise yarn wapas jata hai |
| Input type | ref |
| Source | Needs Verification (list: suppliers) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['party_id']`, doc_type `yarn_return` (Inferred) |

##### `yarn_return.entry_id`

Urdu help (app se): وہ بورا انٹری جس سے دھاگہ آیا تھا

|  |  |
|---|---|
| Maqsad | Bora Entry jis par yarn aaya tha |
| Input type | ref |
| Source | Needs Verification (list: return_entries) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['entry_id']`, doc_type `yarn_return` (Inferred) |

##### `yarn_return.lot_id`

Urdu help (app se): جو لاٹ واپس کی جا رہی ہے

|  |  |
|---|---|
| Maqsad | Lot jo wapas ho raha hai |
| Input type | ref |
| Source | Needs Verification (list: return_lots) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['lot_id']`, doc_type `yarn_return` (Inferred) |

##### `yarn_return.bags`

Urdu help (app se): واپس کی گئی بوریوں کی تعداد

|  |  |
|---|---|
| Maqsad | Wapas kiye gaye bags |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['bags']`, doc_type `yarn_return` (Inferred) |

##### `yarn_return.lbs`

Urdu help (app se): واپس کیا گیا وزن (پاؤنڈ)

|  |  |
|---|---|
| Maqsad | Wapas kiya gaya wazan pounds mein |
| Input type | number |
| Source | Calculate hota hai |
| Zaroori? | Yes |
| Default | bags_weight |
| Editable | No |
| Options | — |
| Formula | Bags × lot ke fi bag Pounds |
| Kahan use hota hai | — |
| Database mapping | `document.data['lbs']`, doc_type `yarn_return` (Inferred) |

##### `yarn_return.rate_per_lb`

Urdu help (app se): لاٹ کا ریٹ فی پاؤنڈ

|  |  |
|---|---|
| Maqsad | Lot ka fi pound rate |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `yarn_return.amount`

Urdu help (app se): واپس کیے گئے دھاگے کی قیمت؛ سپلائر کا اتنا قرض کم ہوگا

|  |  |
|---|---|
| Maqsad | Value of the yarn returned; the payable to the supplier goes down by this much |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Pounds × fi Pound rate |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `yarn_return.return_reason`

Urdu help (app se): دھاگہ واپس کرنے کی وجہ

|  |  |
|---|---|
| Maqsad | Yarn wapas jane ki wajah |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['return_reason']`, doc_type `yarn_return` (Inferred) |

##### `yarn_return.vehicle_no`

Urdu help (app se): مال لانے یا لے جانے والی گاڑی کا نمبر

|  |  |
|---|---|
| Maqsad | Maal laane wali gari ka number |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['vehicle_no']`, doc_type `yarn_return` (Inferred) |

##### `yarn_return.driver_name`

Urdu help (app se): گاڑی کے ڈرائیور کا نام

|  |  |
|---|---|
| Maqsad | Gari ke driver ka naam |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['driver_name']`, doc_type `yarn_return` (Inferred) |

### 4.3 Sizing Input

**Kahan se kholen (Navigation path):** Operations → Sizing Input · **Status:** In Progress

#### 1. Business Purpose (maqsad)
Tana (warp) yarn bahar ke sizing unit ko bhejta hai aur order record karta hai: kitne beam, kitni length, kis rate par.

##### Asal zindagi mein maqsad
Warp yarn seedha loom par nahi charh sakta. Sizing unit us par size lagata hai aur beams par lapet-ta hai. Yeh
entry us unit ko factory ka order hai aur saboot ke store se kitna yarn gaya. Bahar hote hue bhi yarn hamara hai,
is liye **At sizing** naam ki jagah mein rehta hai aur beams wapas aane par hisaab hota hai.

#### 2. UI Overview (screen ka taaruf)
Baayen list; daayen yarn lot ki grid wala form. Saved entry par **Print challan** (Sizing Challan) aata hai.

![Data ke sath](screenshots/sizing_input_data.png)
![Detail View](screenshots/sizing_input_detail.png)
![Dropdown](screenshots/sizing_input_dropdown.png)

##### Screen ke hisse
| Hissa | Kis kaam ka |
|---|---|
| Status wali list | Kaunse order open ya closed hain |
| Order header | Unit, quality, ends, beam length, beams ki tadad, rate |
| Lot grid | Kaunse tana lots aur kitna kitna store se jata hai |
| Calculated rows | Zaroori yarn, faltu ya kami, expected cloth, expected bill |
| Print challan | Yarn ke saath bhejne wala Sizing Challan |

#### 3. Field-by-Field Explanation (har field)
| Field | Kaise bharta hai | Rules | Kahan kaam aata hai |
|---|---|---|---|
| Date | Haath se; aaj | Sahi date | Order ki umar |
| Sizing Party | Dropdown | Role Sizing Unit | Baad mein bill |
| Quality | Dropdown | Zaroori | Ends, crimp |
| Total Ends | Haath se; khali = quality ke ends | 0 se zyada | Zaroori yarn |
| Beam Length (m) | Haath se | 0 se zyada | Zaroori yarn, andazan kapra |
| No. of Beams | Haath se | Poora number, 0 se zyada | Order band karna |
| Sizing Rate | Haath se; khali = party ka default rate | 0 ya zyada | Andazan bill |
| Rate Basis | Per beam (default) / Per Pound | | Bill ka tareeqa |
| Job Work Order | Ikhtiyari; lots ka ek hi order ho to wahi | Khula, wahi client | Job work |
| Vehicle No, Driver | Haath se | Text | Challan |
| Yarn Lot | Line dropdown | Tana lot, repeat nahi; count, yarn type, owner same | Stock |
| Bags Sent | Line | 0 ya zyada | Default wazan |
| Weight (Pounds, part bags) | Line; khali = bags × Pounds/Bag | 0 se zyada, lot balance se zyada nahi | Stock move |

Calculate hone wale: Count, Yarn Type, Owner, Total Bags aur doosri summary rows.

##### Dhyan wale fields
- **Quality** default ends aur expected cloth wala crimp tay karti hai.
- **Total Ends**, **Beam Length** aur **No. of Beams** mil kar order ka zaroori yarn batate hain. Lorry jane se
  pehle "yarn needed" check karein.
- **Sizing Rate** aur **Rate Basis** woh bill tay karte hain jis ki Sizing Output tawaqqo karega. Rate khali ho to
  party ka default rate.
- Lot line ka **Weight** poore bags bhejne ke liye khali chhora ja sakta hai.

#### 4. Buttons and Actions (buttons aur kaam)
Har line ek tana lot hai, `document.data.lines[]` mein save hoti hai. Sab lines ka count, yarn type aur owner same ho.
Baad mein istemal aur wastage pehli line se pehle kata jata hai; baqi aakhri line leti hai.

| Control | Natija |
|---|---|
| Add line / Remove line | Har tana lot ki ek row |
| Lot dropdown | Books se tana lots, page khud bharta hai |
| Print challan | Saved entry ka Sizing Challan |
| Save / New / Cancel entry | Module introduction jaisa; Cancel yarn Tana store mein wapas karta hai |

##### Line level par behaviour
Saari lines ka count, yarn type aur owner ek hona chahiye, kyun ke woh beams ka ek set banti hain. Beams aur wapsi
aane par pehle pehli line se liya jata hai; bacha hua aakhri line leti hai.

#### 5. Step-by-Step Workflow (qadam ba qadam)
Sizing Party aur Quality chunen, length, beams aur rate likhen, har lot ke liye Add line, Save, Print challan.

##### Walk-through [R]
**Maqsad:** count 30 warp ke 500 Pounds se 1,080 m ke 2 beams, 4,788 ends, 20,000 fi beam par order karna.

**Shuru karne se pehle:** Sizing Unit Parties mein ho; lot mein stock ho; quality bani ho.

1. **New**; sizing party aur quality chunein (ends quality se bharte hain).
2. Beam length 1080, beams 2, rate 20000, basis Per beam.
3. **Add line**, lot T-031 chunein, weight 500 likhein.
4. Figures parhein: yarn needed 448.81 Pounds, spare 51.19, expected cloth 1,000 m, expected bill 40,000.
5. **Save**, phir **Print challan** aur yarn ke saath bhejein.

Save ke baad: Tana store −500, At sizing +500. Koi paisa post nahi hota. Order Sizing Output mein open dikhta hai.

#### 6. Business Logic (kaam ke rules)
- Zaroori yarn = ek beam ka yarn (ends, length, count) × beams. Spare = wazan − zaroori. Kam yarn par warning.
- Andazan kapra = beam length, quality ke tana crimp ke hisaab se kam.
- Andazan bill = beams × rate, ya Pounds × rate.
- Stock: Tana store −, At sizing +. Yahan koi paisa post nahi hota.

Runtime [R]: 500 Pounds, 1080 m ke 2 beam, 4788 ends, rate 20,000 per beam → zaroori yarn 448.81 Pounds, spare 51.19,
andazan kapra 1000 m, andazan bill 40,000.

#### 7. Calculations and Validations (hisaab aur checks)
##### Hisaab
| Value | Formula |
|---|---|
| Yarn needed | Ends × Beam Length × 1.0936 ÷ (840 × Count) × Beams |
| Spare | Bheja wazan − Yarn needed |
| Expected cloth | Beam Length ÷ (1 + Tana Crimp) |
| Expected bill | Rate × beams (per beam) ya Rate × bheje Pounds (per Pound) |

##### Saare checks (source: `SizingInput.build`, `_lots`, `_order`)
| Check | Message |
|---|---|
| Party Sizing Unit ho | `party_id: choose a Sizing Unit` |
| Kam az kam ek lot | `lot_id: add a yarn lot` |
| Sirf warp lots | `lot_id: only tana yarn is sized` |
| Koi lot do dafa nahi | `lot_id: lot <no> is entered twice` |
| Count, type, owner ek | `lot_id: the lots must have the same count, yarn type and owner` |
| Stock kaafi ho | `weight: more than the lot balance (<n> lbs)` |
| Beams poora number | `beams: a whole number` |
| Order yarn wale client ka ho | `order_id: is not this client's order` |
| Warning: yarn kam | `the yarn sent is <n> lbs short of what is needed` |

#### 8. Data Flow (data kahan jata hai)
Screen form → `DocumentService.save` (permission, switch, locks) → us type ka `build` (validation aur hisaab) → ek hi SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` server par sab kuch dobara check karta hai.

| Entry type | Server function | Server par likhi jane wali tables |
|---|---|---|
| `sizing_input` | `private.doc_sizing_input` `supabase/migrations/20270124000000_sizing_lots.sql:12` | `gatepass` (via `post_gatepass`), `stock_movement` (via `post_movement`) |

Har lot ki movements (source `sizing_in`): Tana store −, At sizing +, jis par sizing party aur is entry ka tag hota
hai. View `sizing_order` order aur status dikhata hai. Bill ya ledger row nahi.

#### 9. Technical Mapping (code se taluq)
`SPECS["sizing_input"]`, `SizingInputPage`; `services/ops/sizing.py` (`SizingInput`, `_lots`); server
`private.doc_sizing_input`; tables `document`, `stock_movement`, `outbox`; view `sizing_order`. Permission
`operations.sizing_input`.

**Field se save hone wali value** (source se generate; dash ka matlab koi local view yeh key nahi parhta):

| Entry type | Screen field | Save hone wali key | Local view columns | Status |
|---|---|---|---|---|
| `sizing_input` | Date | `date` | - | Confirmed from source |
| `sizing_input` | Sizing Party | `party_id` | - | Confirmed from source |
| `sizing_input` | Quality | `quality_id` | `sizing_order.quality_id` | Confirmed from source |
| `sizing_input` | Total Ends | `ends` | `sizing_order.ends` | Confirmed from source |
| `sizing_input` | Beam Length (m) | `beam_length` | `sizing_order.beam_length` | Confirmed from source |
| `sizing_input` | No. of Beams | `beams` | `sizing_order.beams` | Confirmed from source |
| `sizing_input` | Sizing Rate | `rate` | `sizing_order.rate` | Confirmed from source |
| `sizing_input` | Rate Basis | `rate_basis` | `sizing_order.rate_basis` | Confirmed from source |
| `sizing_input` | Job Work Order | `order_id` | `sizing_order.order_id` | Confirmed from source |
| `sizing_input` | Vehicle No | `vehicle_no` | - | Confirmed from source |
| `sizing_input` | Driver | `driver_name` | - | Confirmed from source |
| `sizing_input` | Yarn Lot (line) | `lot_id` | `sizing_order.lot_id` | Confirmed from source |
| `sizing_input` | Bags Sent (line) | `bags` | - | Confirmed from source |
| `sizing_input` | Weight (Pounds, part bags) (line) | `weight` | `sizing_order.weight` | Confirmed from source |

#### 10. Module Dependencies (doosre modules se taluq)
Lots (Bora Entry, client yarn), Quality, Parties leta hai. Khula order Sizing Output ko deta hai.

#### 11. Error Handling (errors)
| Halat | Nateeja |
|---|---|
| Balance se zyada wazan [R] | `weight: more than the lot balance (0.00 lbs)` |
| Bana lot [S] | `only tana yarn is sized` |
| Wahi lot do dafa [S] | `lot <no> is entered twice` |
| Alag count/type/owner [S] | `the lots must have the same count, yarn type and owner` |
| Adhoora beam number [S] | `beams: a whole number` |
| Sizing Unit nahi [S] | `party_id: choose a Sizing Unit` |

#### 12. Edge Cases (khaas halaat)
| Edge case | Kya hota hai | Evidence |
|---|---|---|
| Zaroorat se kam yarn | Warning ke baad save | [S] |
| Alag job orders ke lots | Koi order khud nahi chunta | [S] |
| Client yarn | Beams aur wapsi client ki rehti hai | [S] |
| Receipt ke baad cancel | Pehle receipt cancel karni hogi | [S] |

#### 13. Testing Scenarios (test ke tareeqe)
500 Pounds bhejen: Tana −500, At sizing +500. Balance se zyada: refuse. Do alag count: refuse. Receipt se pehle cancel:
yarn Tana store mein wapas.

#### 14. Known Issues (maloom masail)
Koi defect nahi mila. Verify nahi: challan print, server upload.

#### 15. Change-Impact Analysis (badlao ka asar)
Sizing Output is entry se `count`, `ends`, `rate`, `rate_basis`, `lines`, `quality_id` parhta hai. Inmein tabdeeli se
wastage, sizing bill, claim aur At sizing stock par asar parta hai.

#### 16. Verification Status (kya verify hua)
**Needs Verification [NV]. Abhi check nahi hua:** Challan print; party default rate ka screen par bharna; server upload.

| Cheez | Haalat |
|---|---|
| Source parha | Haan [S] |
| Local database par chalaya | Main case aur balance se zyada [R] |
| Server, printing, doosre roles | Verify nahi hua |
| Fully Verified | **Nahi** |

![Sizing Input ](screenshots/operations_sizing_input_0.png)

| No | Screen |
|---|---|
| 1 | Add line |
| 2 | Remove line |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | party_id |
| 9 | quality_id |
| 10 | ends |
| 11 | beam_length |
| 12 | beams |
| 13 | rate |
| 14 | rate_basis |
| 15 | order_id |
| 16 | vehicle_no |
| 17 | driver_name |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Add line | Grid mein ek khali line add karta hai. Grid ke neeche totals lines ke hisaab se badalte hain. | Only on Save |
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Remove line | Selected line form se hata deta hai. | Only on Save |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `sizing_input.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `sizing_input.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `sizing_input` (Inferred) |

##### `sizing_input.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `sizing_input.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `sizing_input.party_id`

Urdu help (app se): دھاگہ لینے والی سائزنگ فیکٹری

|  |  |
|---|---|
| Maqsad | Sizing factory jise yarn milta hai |
| Input type | ref |
| Source | Needs Verification (list: sizers) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['party_id']`, doc_type `sizing_input` (Inferred) |

##### `sizing_input.quality_id`

Urdu help (app se): کپڑے کی کوالٹی (ترکیب)

|  |  |
|---|---|
| Maqsad | Kapre ki quality (recipe) |
| Input type | ref |
| Source | Needs Verification (list: qualities) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['quality_id']`, doc_type `sizing_input` (Inferred) |

##### `sizing_input.ends`

Urdu help (app se): اینڈز: تانے کے دھاگے؛ فی انچ

|  |  |
|---|---|
| Maqsad | Tana ke dhaage; fi inch |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | quality_ends |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['ends']`, doc_type `sizing_input` (Inferred) |

##### `sizing_input.beam_length`

Urdu help (app se): ہر بیم پر مطلوبہ تانے کی لمبائی، میٹر

|  |  |
|---|---|
| Maqsad | Har beam par chahiye tana lambai, meters mein |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['beam_length']`, doc_type `sizing_input` (Inferred) |

##### `sizing_input.beams`

Urdu help (app se): کتنے بیم بنانے ہیں

|  |  |
|---|---|
| Maqsad | Banne wale beams ki tadad |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['beams']`, doc_type `sizing_input` (Inferred) |

##### `sizing_input.rate`

Urdu help (app se): سائزنگ کی اجرت، فی بیم یا فی پاؤنڈ

|  |  |
|---|---|
| Maqsad | Sizing charge fi beam ya fi Pound |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | party_default_rate |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['rate']`, doc_type `sizing_input` (Inferred) |

##### `sizing_input.rate_basis`

Urdu help (app se): ریٹ فی بیم ہے یا فی پاؤنڈ

|  |  |
|---|---|
| Maqsad | Rate fi beam hai ya fi Pound |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | per_beam |
| Editable | Needs Verification |
| Options | Per beam, Per Pound |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['rate_basis']`, doc_type `sizing_input` (Inferred) |

##### `sizing_input.order_id`

Urdu help (app se): جاب ورک آرڈر جس کا یہ اندراج ہے

|  |  |
|---|---|
| Maqsad | Job Work Order jis se yeh entry juri hai |
| Input type | ref |
| Source | Needs Verification (list: job_orders) |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['order_id']`, doc_type `sizing_input` (Inferred) |

##### `sizing_input.vehicle_no`

Urdu help (app se): مال لانے یا لے جانے والی گاڑی کا نمبر

|  |  |
|---|---|
| Maqsad | Maal laane wali gari ka number |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['vehicle_no']`, doc_type `sizing_input` (Inferred) |

##### `sizing_input.driver_name`

Urdu help (app se): گاڑی کے ڈرائیور کا نام

|  |  |
|---|---|
| Maqsad | Gari ke driver ka naam |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['driver_name']`, doc_type `sizing_input` (Inferred) |

##### `sizing_input.count`

Urdu help (app se): کاؤنٹ: دھاگے کی موٹائی؛ زیادہ کاؤنٹ = باریک دھاگہ

|  |  |
|---|---|
| Maqsad | Yarn ki motai; bara number = bareek |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `sizing_input.yarn_type`

Urdu help (app se): دھاگے کی قسم (مٹیریل)

|  |  |
|---|---|
| Maqsad | Yarn ka material |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `sizing_input.owner`

Urdu help (app se): مال کس کا ہے: ہمارا یا جاب ورک گاہک کا

|  |  |
|---|---|
| Maqsad | Maal kis ka hai: hamara apna ya job-work client ka |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `sizing_input.bags`

Urdu help (app se): بوری: دھاگے کا تھیلا، عام طور پر 100 پاؤنڈ

|  |  |
|---|---|
| Maqsad | Yarn ka bag, aam tor par 100 Pounds |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `bags` (Inferred) |

##### `sizing_input.weight`

Urdu help (app se): بھیجا گیا دھاگہ، پاؤنڈ میں

|  |  |
|---|---|
| Maqsad | Bheja gaya yarn, Pounds mein |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | bags_weight |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `weight` (Inferred) |

##### `sizing_input.yarn_needed`

Urdu help (app se): مطلوبہ بیموں کے لیے درکار دھاگہ

|  |  |
|---|---|
| Maqsad | Order kiye beams ko chahiye yarn |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Ends × Beam Length × 1.0936 ÷ (840 × Count) × Beams |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `sizing_input.spare`

Urdu help (app se): ضرورت سے زائد دھاگہ؛ منفی کا مطلب کمی

|  |  |
|---|---|
| Maqsad | Zaroorat se zyada bheja yarn; minus ka matlab kam |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Bheja wazan − chahiye yarn |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `sizing_input.expected_cloth`

Urdu help (app se): ایک بیم سے متوقع کپڑا

|  |  |
|---|---|
| Maqsad | Ek beam se banne wala kapra |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Beam Length ÷ (1 + Tana Crimp) |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `sizing_input.expected_bill`

Urdu help (app se): متوقع سائزنگ بل

|  |  |
|---|---|
| Maqsad | Mutawaqqa sizing charge |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Rate × beams ki tadad, ya Rate × bheje Pounds |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `sizing_input.gatepass_no`

Urdu help (app se): پرانے گیٹ پاس نظام کا نمبر؛ بند ہونے پر خالی رہتا ہے

|  |  |
|---|---|
| Maqsad | Purane gatepass system ka gatepass number; system band ho to khali |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `sizing_input.lot_id`

Urdu help (app se): لاٹ: ایک بل سے آنے والے دھاگے کی کھیپ

|  |  |
|---|---|
| Maqsad | Ek bill se aaye yarn ka ek batch |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `lot_id` (Inferred) |

### 4.4 Sizing Output

**Kahan se kholen (Navigation path):** Operations → Sizing Output · **Status:** In Progress

#### 1. Business Purpose (maqsad)
Sizing unit se tayyar beam (aur bacha yarn) wapas leta hai, wastage nikalta hai, aur sizing bill record karta hai.

##### Asal zindagi mein maqsad
Sizing unit beams wapas bhejta hai, aksar ek se zyada lorry mein, kuch bacha yarn aur bill ke saath. Factory ko
jaanna hota hai kaunse beams aaye, kitna yarn gayab hua (wastage) aur kitna dena hai. Yeh entry Sizing Input ke
order ka hisaab karti hai.

#### 2. UI Overview (screen ka taaruf)
List aur beam grid wala form; purane khule orders form ke neeche alert ke taur par dikhte hain.

![Data ke sath](screenshots/sizing_output_data.png)

##### Screen ke hisse
| Hissa | Kis kaam ka |
|---|---|
| Sizing Input dropdown | Jis open order ki receipt hai |
| Header | Wapas yarn, close box, claim, bill aur due date |
| Beam grid | Har physical beam ki ek row |
| Form ke neeche alerts | Der se open orders |

#### 3. Field-by-Field Explanation (har field)
| Field | Kaise bharta hai | Rules | Kahan kaam aata hai |
|---|---|---|---|
| Date | Haath se; aaj | Sahi date | Bill, stock |
| Sizing Input | Khule orders ka dropdown | Closed na ho | Party, rate, lots |
| Returned Yarn (Pounds) | Haath se | 0 ya zyada | Tana store mein wapas |
| Close Sizing Input? | Checkbox; sab beam aa jayen to khud tick | | Wastage posting |
| Claim unreturned yarn | Checkbox | Wastage zaroori (close) | Debit Note |
| Claim Amount | Haath se; khali = lot cost par yarn | 0 se zyada | Debit Note |
| Sizing Bill | Haath se; khali = expected | 0 ya zyada | Payable |
| Due Date | Ikhtiyari; khali = party ke credit days | Sahi date | Payable |
| Vehicle No | Haath se | Text | Record |
| Beam lines: beam number, ends, length, weight | Line grid | Number naya; ends aur length 0 se zyada | Beam stock |

Calculate hone wale: Wastage (Pounds), Wastage %, Expected Bill aur doosri summary rows.

##### Dhyan wale fields
- **Close Sizing Input?** Tick ho to jo na beam mein hai na wapas, woh wastage ban jata hai aur aur receipts qabool
  nahi. Aaye beams order ki tadad tak pohanchen to app khud tick karti hai; aur yarn ya beams aane hon to badlein.
- **Sizing Bill** expected amount se bharta hai. Unit ka asal figure likhein; farq par warning hoti hai, inkaar
  nahi.
- **Claim unreturned yarn** sirf band karne wali receipt par jahan wastage ho.
- Beam ka **weight** aur **length** beam-mein-yarn ka figure banate hain, is liye beam ticket se parhein.

#### 4. Buttons and Actions (buttons aur kaam)
Har line ek asal beam hai, `document.data.beams_in[]` mein; view `beam` isi se banta hai. Duplicate number refuse hota
hai aur suffix tajweez hota hai (jaise `BM-0101-2`).

| Control | Natija |
|---|---|
| Add line / Remove line | Har beam ki ek row |
| Close box | Band karwata ya rokta hai |
| Claim box aur Claim Amount | Sizing unit ke khilaf Debit Note |
| Save / New / Cancel entry | Cancel beams hatata aur At sizing bahaal karta hai; beam istemal ho chuka ho to inkaar |

#### 5. Step-by-Step Workflow (qadam ba qadam)
Sizing Input chunen, har aaye beam ki ek line, wapas yarn aur bill likhen, aur kuch na aana ho to Close tick, Save.

##### Walk-through [R]
**Maqsad:** 500 Pounds wale order ke dono beams lena, 38 Pounds yarn wapas.

1. **New**; Sizing Input chunein.
2. Do dafa **Add line**: beam number, ends, length, weight.
3. Returned Yarn mein 38. 2 mein se 2 beams aa gaye is liye close box on hai.
4. Wastage (13.19 Pounds, 2.64%) aur bill (40,000) check karein.
5. **Save**.

Save ke baad: At sizing −500; do beams Ready; Tana store +38; Waste +13.19 Pounds (sizing); unit ko 40,000 dena hai.

**Part receipt:** abhi ek beam lein aur box off rakhein. Band karne wali receipt tak wastage post nahi hota.

#### 6. Business Logic (kaam ke rules)
- Beam mein yarn ends, length aur count se nikalta hai; size pickup % likhe wazan se.
- Aaye beam No. of Beams tak pahunchen to order band, jab tak box haath se set na ho.
- Wastage (sirf close par) = bheja − sab beams ka yarn − wapas. `sizing_wastage_alert_pct` se zyada par warning.
- Bill: per beam = aaye beam × rate; per Pound = (beams + wapas + wastage) Pounds × rate. Alag bill par warning.
- `sizing_open_alert_days` se purane order par, aur (switch `weaving_checks`) ends quality se alag ya beam apne yarn se
  bohat bhari hone par bhi warning.
- Stock: At sizing −, har beam Beams ready +1, wapas yarn Tana store, wastage Waste (source sizing).

Runtime [R]: 2 beam, 38 Pounds wapas, close → At sizing −500, do beam ready, Tana +38, waste 13.19 Pounds (2.64%), ledger
credit 40,000.

#### 7. Calculations and Validations (hisaab aur checks)
##### Hisaab
| Value | Formula |
|---|---|
| Beam mein yarn | Ends × Length × 1.0936 ÷ (840 × Count) |
| Size pickup % | (Beam wazan − beam mein yarn) ÷ beam mein yarn × 100 |
| Wastage (close par) | Bheja − is aur pehli receipts ke saare beams mein yarn − saara wapas |
| Wastage % | Wastage ÷ Bheja × 100 |
| Charged quantity | Aaye beams (per beam), ya beams ka yarn + wapas + wastage (per Pound) |
| Expected bill | Rate × charged quantity |
| Claim amount (khali) | Wapas na aaye Pounds × lot cost per Pound |

##### Saare checks (source: `SizingOutput.build`, `beam_rows`, `_claim`)
| Check | Message |
|---|---|
| Order open ho | `input_id: <no> is closed: everything has been received` |
| Beam ho ya close | `beams_in: add a beam, or close the order` |
| Bheje se zyada nahi | `returned: yarn in beams and returned is more than was sent` |
| Beam number naya ho | `beam_no: beam <no> is already used: add a suffix, such as <free>` |
| Claim ke liye wastage | `claim_unreturned: there is no unreturned yarn to claim: close the order with wastage` |
| Cost na maloom ho to amount | `claim_amount: type the amount to claim` |
| Warnings | wastage `sizing_wastage_alert_pct` se upar; bill expected se alag; order `sizing_open_alert_days` se zyada open; beams par weaving checks |

#### 8. Data Flow (data kahan jata hai)
Screen form → `DocumentService.save` (permission, switch, locks) → us type ka `build` (validation aur hisaab) → ek hi SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` server par sab kuch dobara check karta hai.

| Entry type | Server function | Server par likhi jane wali tables |
|---|---|---|
| `sizing_output` | `private.doc_sizing_output` `supabase/migrations/20270125000000_sizing_claim.sql:3` | `bill` (via `post_bill`), `bill_allocation` (via `post_allocation`), `gatepass` (via `post_gatepass`), `ledger_line` (via `post_ledger`), `stock_movement` (via `post_movement`) |

Movements (source `sizing_out`): At sizing −, har beam par Beams ready +1, Tana store + (wapas), Waste + (sizing).
Bill aur supplier ledger credit; pehle ke advance lagte hain, claim rok kar. Views `beam` aur `sizing_order`.

#### 9. Technical Mapping (code se taluq)
`SPECS["sizing_output"]`, `SizingOutputPage`, `SizingOutputTabs`; `services/ops/sizing.py` (`SizingOutput`,
`beam_rows`, `_claim`); server `private.doc_sizing_output`; tables `document`, `stock_movement`, `bill`,
`ledger_line`; views `beam`, `sizing_order`. Permission `operations.sizing_output`. Purani entries ke liye legacy
Client Beams form bhi hai.

**Field se save hone wali value** (source se generate; dash ka matlab koi local view yeh key nahi parhta):

| Entry type | Screen field | Save hone wali key | Local view columns | Status |
|---|---|---|---|---|
| `sizing_output` | Date | `date` | - | Confirmed from source |
| `sizing_output` | Sizing Input | `input_id` | - | Confirmed from source |
| `sizing_output` | Returned Yarn (Pounds) | `returned` | - | Confirmed from source |
| `sizing_output` | Close Sizing Input? | `close` | - | Confirmed from source |
| `sizing_output` | Claim unreturned yarn | `claim_unreturned` | - | Confirmed from source |
| `sizing_output` | Claim Amount | `claim_amount` | - | Confirmed from source |
| `sizing_output` | Sizing Bill | `bill` | - | Confirmed from source |
| `sizing_output` | Due Date | `due_date` | - | Confirmed from source |
| `sizing_output` | Vehicle No | `vehicle_no` | - | Confirmed from source |
| `sizing_output` | Beam No (line) | `beam_no` | `beam.beam_no` | Confirmed from source |
| `sizing_output` | Ends (line) | `ends` | `sizing_order.ends`, `beam.ends` | Confirmed from source |
| `sizing_output` | Length (m) (line) | `length` | `beam.length` | Confirmed from source |
| `sizing_output` | Weight (Pounds) (line) | `weight` | `sizing_order.weight`, `beam.weight` | Confirmed from source |
| `sizing_output` | Yarn in Beam (line) | `yarn_lbs` | `beam.yarn_lbs` | Confirmed from source |
| `sizing_output` | Pick-up % (line) | `pickup_pct` | - | Confirmed from source |

#### 10. Module Dependencies (doosre modules se taluq)
Sizing Input se order leta hai. Beam Loading ko beam, Payables ko bill, Inventory ko waste deta hai.

#### 11. Error Handling (errors)
| Halat | Nateeja |
|---|---|
| Band order [R] | `SI-001 is closed: everything has been received` |
| Na beam na close [S] | `add a beam, or close the order` |
| Beam aur wapas yarn bheje se zyada [S] | `yarn in beams and returned is more than was sent` |
| Wastage ke baghair claim [S] | `there is no unreturned yarn to claim: close the order with wastage` |

#### 12. Edge Cases (khaas halaat)
| Edge case | Kya hota hai | Evidence |
|---|---|---|
| Do units ka same beam number | Khali suffix bata kar inkaar | [S] |
| PC ko rate nahi mila | Bill server par nikalta hai | [S] |
| Order par kai lots | Istemal, wapas aur waste wazan lot ba lot, pehli line pehle | [S] |
| Band karne wali receipt | Order ki pehli receipts lock | [S] |

#### 13. Testing Scenarios (test ke tareeqe)
Sab beam aayen: order Closed. Do mein se ek: khula, wastage nahi. Bill badlen: warning. Duplicate beam number: refuse.
Jis receipt ka beam loom par hai usay cancel: refuse.

#### 14. Known Issues (maloom masail)
Neeche defect P2 baad mein mila. Verify nahi: runtime par claim, alert list, server upload.

**Defect P2: cancelled entry ke Effects tab mein internal IDs dikhte hain**

| Item | Tafseel |
|---|---|
| Actual behaviour | Entry cancel karne ke baad Effects tab, table *Stock movements*, column *Item* mein internal ID. |
| Expected nateeja (matlooba nateeja, confirm shuda business rule nahi) | Lot ya beam number, jaisa cancel se pehle. |
| Dobara paida karne ke steps | 1. Sizing Output: beams receive karke save karein. 2. Beam use hone se pehle cancel karein. 3. Effects tab. |
| Jin views par asar | Cancelled Sizing Output Detail View: Effects. |
| User par asar | Cancelled entry ki history lot ya beam number se nahi parhi ja sakti. Stock figures par asar nahi. |
| Technical wajah | Number aisi view se dhoonda jata hai jo cancelled entry ke lots ya beams nahi lautati, is liye `_name` ID lautata hai. |
| Source ka saboot | `services/detail_service.py` mein `_name` aur `_NAMED`; views `yarn_lot` aur `beam`. |
| Database relationship | `stock_movement.lot_id` / `beam_id` aisi rows ki taraf hain jo cancel ke baad `yarn_lot` / `beam` nahi lautatein. |
| Code change chahiye | Haan, display mein. Koi fix try nahi ki. |
| Verification status | [R] Bora Entry, Sizing Output, Direct Beam Receipt, Opening Yarn aur Opening Beams throwaway databases par, working tree. Cancelled Sizing Input, Unpack, In-house Packing aur Receive from Processing mein ID nahi dikha. Doosri entry types: test nahi hui. [S] |

#### 15. Change-Impact Analysis (badlao ka asar)
Beam ki keys view `beam`, Beam Loading, Production, Doffing, Beam Finished (beam-end wazan `yarn_lbs` se) ko jati hain.
Close wali receipt usi order ki pichli receipts lock kar deti hai.

#### 16. Verification Status (kya verify hua)
**Needs Verification [NV]. Abhi check nahi hua:** Claim flow chala kar; alert list ki shakal; server upload.

| Cheez | Haalat |
|---|---|
| Source parha | Haan [S] |
| Local database par chalaya | Poori receipt aur closed order [R] |
| Server, printing, doosre roles | Verify nahi hua |
| Fully Verified | **Nahi** |

#### Tab: From sizing

![Sizing Output From sizing](screenshots/operations_sizing_output_0.png)

| No | Screen |
|---|---|
| 1 | Add line |
| 2 | Remove line |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | input_id |
| 9 | returned |
| 10 | close |
| 11 | claim_unreturned |
| 12 | claim_amount |
| 13 | bill |
| 14 | due_date |
| 15 | vehicle_no |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Add line | Grid mein ek khali line add karta hai. Grid ke neeche totals lines ke hisaab se badalte hain. | Only on Save |
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Remove line | Selected line form se hata deta hai. | Only on Save |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `sizing_output.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `sizing_output.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `sizing_output` (Inferred) |

##### `sizing_output.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `sizing_output.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `sizing_output.input_id`

Urdu help (app se): جس سائزنگ ان پٹ سے یہ بیم آئے

|  |  |
|---|---|
| Maqsad | Sizing Input jis se yeh beams aaye |
| Input type | ref |
| Source | Needs Verification (list: open_sizing) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['input_id']`, doc_type `sizing_output` (Inferred) |

##### `sizing_output.returned`

Urdu help (app se): سائزنگ سے واپس آیا دھاگہ، پاؤنڈ میں

|  |  |
|---|---|
| Maqsad | Sizing factory ka wapas bheja yarn, Pounds mein |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | zero |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['returned']`, doc_type `sizing_output` (Inferred) |

##### `sizing_output.close`

Urdu help (app se): جب مزید کچھ واپس نہ آنا ہو تو نشان لگائیں

|  |  |
|---|---|
| Maqsad | Jab aur kuch wapas nahi aana to tick karein |
| Input type | check |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['close']`, doc_type `sizing_output` (Inferred) |

##### `sizing_output.claim_unreturned`

Urdu help (app se): کم دھاگے کا کلیم سائزنگ والے پر ڈالیں

|  |  |
|---|---|
| Maqsad | Gum yarn ka claim sizing factory se karna |
| Input type | check |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['claim_unreturned']`, doc_type `sizing_output` (Inferred) |

##### `sizing_output.claim_amount`

Urdu help (app se): کم دھاگے کے کلیم کی رقم

|  |  |
|---|---|
| Maqsad | Gum yarn ke liye claim ki gayi raqam |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['claim_amount']`, doc_type `sizing_output` (Inferred) |

##### `sizing_output.claim_expected`

Urdu help (app se): واپس نہ آنے والے دھاگے کی قیمت

|  |  |
|---|---|
| Maqsad | Wapas na aaye yarn ki value |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Wapas na aaye Pounds × lot ki fi Pound cost |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `sizing_output.bill`

Urdu help (app se): سائزنگ والے کے بل کی رقم

|  |  |
|---|---|
| Maqsad | Sizing factory ke bill ki raqam |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['bill']`, doc_type `sizing_output` (Inferred) |

##### `sizing_output.due_date`

Urdu help (app se): ادائیگی کی آخری تاریخ

|  |  |
|---|---|
| Maqsad | Ada karne ki aakhri date |
| Input type | optional_date |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Bill date jama credit days |
| Kahan use hota hai | — |
| Database mapping | `document.data['due_date']`, doc_type `sizing_output` (Inferred) |

##### `sizing_output.vehicle_no`

Urdu help (app se): مال لانے یا لے جانے والی گاڑی کا نمبر

|  |  |
|---|---|
| Maqsad | Maal laane wali gari ka number |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['vehicle_no']`, doc_type `sizing_output` (Inferred) |

##### `sizing_output.wastage`

Urdu help (app se): سائزنگ میں ضائع ہوا دھاگہ، آرڈر بند ہونے پر

|  |  |
|---|---|
| Maqsad | Sizing mein zaya yarn, order band hone par nikalta hai |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Bheja − saare beams mein yarn − saara wapas |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `sizing_output.wastage_pct`

Urdu help (app se): سائزنگ کا ضیاع فیصد میں

|  |  |
|---|---|
| Maqsad | Sizing wastage percent mein |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Wastage ÷ Bheja × 100 |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `sizing_output.expected_bill`

Urdu help (app se): متوقع سائزنگ بل

|  |  |
|---|---|
| Maqsad | Mutawaqqa sizing charge |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Rate × beams ki tadad, ya Rate × charged Pounds |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `sizing_output.debit_note_no`

Urdu help (app se): کلیم کے لیے بنائے گئے ڈیبٹ نوٹ کا نمبر

|  |  |
|---|---|
| Maqsad | Claim ke liye bane debit note ka number |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `sizing_output.gatepass_no`

Urdu help (app se): پرانے گیٹ پاس نظام کا نمبر؛ بند ہونے پر خالی رہتا ہے

|  |  |
|---|---|
| Maqsad | Purane gatepass system ka gatepass number; system band ho to khali |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `sizing_output.beam_no`

Urdu help (app se): بیم: سائز شدہ تانے والا بیلن

|  |  |
|---|---|
| Maqsad | Sized tana wala roller |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `beam_no` (Inferred) |

##### `sizing_output.ends`

Urdu help (app se): اینڈز: تانے کے دھاگے؛ فی انچ

|  |  |
|---|---|
| Maqsad | Tana ke dhaage; fi inch |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | ordered_ends |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `ends` (Inferred) |

##### `sizing_output.length`

Urdu help (app se): بیم پر تانے کی لمبائی، میٹر میں

|  |  |
|---|---|
| Maqsad | Beam par tana lambai, meters mein |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `length` (Inferred) |

##### `sizing_output.weight`

Urdu help (app se): بیم پر مایہ لگے دھاگے کا وزن، پاؤنڈ

|  |  |
|---|---|
| Maqsad | Beam par sized yarn ka wazan, Pounds mein |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `weight` (Inferred) |

##### `sizing_output.yarn_lbs`

Urdu help (app se): بیم میں کچے دھاگے کا وزن، مایہ کے بغیر

|  |  |
|---|---|
| Maqsad | Beam mein kacha yarn, size ke baghair |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Ends × Beam Length × 1.0936 ÷ (840 × Count) |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `yarn_lbs` (Inferred) |

##### `sizing_output.pickup_pct`

Urdu help (app se): مایہ سے بڑھا ہوا وزن، فیصد میں

|  |  |
|---|---|
| Maqsad | Size se barha wazan |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | (Beam wazan − beam mein yarn) ÷ beam mein yarn × 100 |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `pickup_pct` (Inferred) |

#### Tab: Client beams

![Sizing Output Client beams](screenshots/operations_sizing_output_1.png)

| No | Screen |
|---|---|
| 1 | Add line |
| 2 | Remove line |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | party_id |
| 9 | quality_id |
| 10 | order_id |
| 11 | vehicle_no |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Add line | Grid mein ek khali line add karta hai. Grid ke neeche totals lines ke hisaab se badalte hain. | Only on Save |
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Remove line | Selected line form se hata deta hai. | Only on Save |

#### Fields

##### `client_beams.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `client_beams.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `client_beams` (Inferred) |

##### `client_beams.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `client_beams.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `client_beams.party_id`

Urdu help (app se): بیم بھیجنے والا گاہک

|  |  |
|---|---|
| Maqsad | Client jis ne beams bheje |
| Input type | ref |
| Source | Needs Verification (list: clients) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['party_id']`, doc_type `client_beams` (Inferred) |

##### `client_beams.quality_id`

Urdu help (app se): کپڑے کی کوالٹی (ترکیب)

|  |  |
|---|---|
| Maqsad | Kapre ki quality (recipe) |
| Input type | ref |
| Source | Needs Verification (list: qualities) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['quality_id']`, doc_type `client_beams` (Inferred) |

##### `client_beams.order_id`

Urdu help (app se): جاب ورک آرڈر جس کا یہ اندراج ہے

|  |  |
|---|---|
| Maqsad | Job Work Order jis se yeh entry juri hai |
| Input type | ref |
| Source | Needs Verification (list: job_orders) |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['order_id']`, doc_type `client_beams` (Inferred) |

##### `client_beams.vehicle_no`

Urdu help (app se): مال لانے یا لے جانے والی گاڑی کا نمبر

|  |  |
|---|---|
| Maqsad | Maal laane wali gari ka number |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['vehicle_no']`, doc_type `client_beams` (Inferred) |

##### `client_beams.gatepass_no`

Urdu help (app se): پرانے گیٹ پاس نظام کا نمبر؛ بند ہونے پر خالی رہتا ہے

|  |  |
|---|---|
| Maqsad | Purane gatepass system ka gatepass number; system band ho to khali |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `client_beams.beam_no`

Urdu help (app se): بیم: سائز شدہ تانے والا بیلن

|  |  |
|---|---|
| Maqsad | Sized tana wala roller |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `beam_no` (Inferred) |

##### `client_beams.ends`

Urdu help (app se): اینڈز: تانے کے دھاگے؛ فی انچ

|  |  |
|---|---|
| Maqsad | Tana ke dhaage; fi inch |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | ordered_ends |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `ends` (Inferred) |

##### `client_beams.length`

Urdu help (app se): بیم پر تانے کی لمبائی، میٹر میں

|  |  |
|---|---|
| Maqsad | Beam par tana lambai, meters mein |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `length` (Inferred) |

##### `client_beams.weight`

Urdu help (app se): بیم پر مایہ لگے دھاگے کا وزن، پاؤنڈ

|  |  |
|---|---|
| Maqsad | Beam par sized yarn ka wazan, Pounds mein |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `weight` (Inferred) |

##### `client_beams.yarn_lbs`

Urdu help (app se): بیم میں کچے دھاگے کا وزن، مایہ کے بغیر

|  |  |
|---|---|
| Maqsad | Beam mein kacha yarn, size ke baghair |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Ends × Beam Length × 1.0936 ÷ (840 × Count) |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `yarn_lbs` (Inferred) |

##### `client_beams.pickup_pct`

Urdu help (app se): مایہ سے بڑھا ہوا وزن، فیصد میں

|  |  |
|---|---|
| Maqsad | Size se barha wazan |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | (Beam wazan − beam mein yarn) ÷ beam mein yarn × 100 |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `pickup_pct` (Inferred) |

### 4.5 Direct Beam Receipt

**Kahan se kholen (Navigation path):** Operations → Direct Beam Receipt · **Status:** In Progress

#### 1. Business Purpose (maqsad)
Woh tayyar beam record karta hai jo hamari Sizing Input se nahi aaye: khareede hue tayyar beam, ya job-work client ke.

##### Asal zindagi mein maqsad
Har beam hamare sizing order se nahi aata. Factory tayyar beam khareed sakti hai, ya client bunwane ke liye apna
warp bhej sakta hai. Dono Beam Stock mein aane chahiye taake load ho sakein, aur sirf khareede beams qarz banate
hain.

#### 2. UI Overview (screen ka taaruf)
![Data ke sath](screenshots/direct_beam_receipt_data.png)
![Detail View](screenshots/direct_beam_receipt_detail.png)
![Dropdown](screenshots/direct_beam_receipt_dropdown.png)

##### Screen ke hisse
Header (party, owner, order, quality, paisa, transport), beam grid jis mein har beam ka apna count, aur saved
entries ki list.

#### 3. Field-by-Field Explanation (har field)
| Field | Kaise bharta hai | Rules | Kahan kaam aata hai |
|---|---|---|---|
| Date | Haath se | Sahi date | Stock, bill |
| From Party | Dropdown | Supplier, Sizing Unit ya Job Work Client | Bill, owner |
| Owner | Own (bought) / Client (job work); default party role se | Role se mile | Milkiyat |
| Job Work Order | Ikhtiyari | Khula, wahi client | Job work |
| Quality | Dropdown | Zaroori | Ends, count |
| Rate per beam | Haath se | 0 ya zyada; client ke liye nahi | Bill |
| Amount | Haath se; khali = rate × beams | Client ke liye nahi | Bill |
| Vehicle No, Driver | Haath se | Text | Record |
| Beam lines (Count samet) | Line grid | Beam number naya; har beam ka count | Beam stock |

##### Dhyan wale fields
- **From Party** default **Owner** tay karta hai: job work on ho aur party Job Work Client ho to Client, warna Own.
- **Quality** beams ke default ends aur count deti hai.
- **Rate per beam** ya **Amount**: khareede beam ke liye ek dein. Client beams ke liye dono khali.

#### 4. Buttons and Actions (buttons aur kaam)
Har beam ki ek line `document.data.beams_in[]` mein. Kam az kam ek zaroori.

| Control | Natija |
|---|---|
| Add line / Remove line | Har beam ki ek row |
| Save | Beams Beams ready mein; amount ho to bill |
| Cancel entry | Beams aur bill ulta; beam load ho chuka ho to inkaar |
| New | Khali form |

#### 5. Step-by-Step Workflow (qadam ba qadam)
From Party aur Quality chunen, har beam ki line, khareede beam ke liye rate ya amount, Save.

##### Walk-through [R]
**Maqsad:** 25,000 ka ek khareeda beam record karna.

1. **New**; supplier aur quality chunein. Owner Own dikhta hai.
2. **Add line**: beam number DB-1, ends, length, weight, count likhein.
3. Rate per beam 25000. Amount khud.
4. **Save**.

Save ke baad: Beams ready +1, supplier credit 25,000, party ke credit days baad due.

**Client beams:** client chunein, paisa khali, Save: sirf stock.

#### 6. Business Logic (kaam ke rules)
Har beam Beams ready mein 1 jorta hai. Amount wale khareede beam supplier bill aur ledger credit banate hain aur purane
advance adjust karte hain; due date = date + party ke credit days. Rate/amount na ho: warning, bill nahi. Amount, rate ×
beams se alag ho: warning.

Runtime [R]: 25,000 ka ek beam → Beams ready +1, ledger credit 25,000.

#### 7. Calculations and Validations (hisaab aur checks)
##### Hisaab
| Value | Formula |
|---|---|
| Amount (khali) | Rate per beam × beams ki tadad |
| Due Date | Date + party ke credit days |

##### Saare checks (source: `DirectBeam.build`)
| Check | Message |
|---|---|
| Client owner ko client party chahiye | `owner: the party is not a Job Work Client` |
| Apne beams ko bechne wala chahiye | `party_id: choose a Supplier or Sizing Unit to buy beams from` |
| Kam az kam ek beam | `beams_in: add a beam` |
| Client beams par paisa nahi | `amount: a client's beams have no supplier bill` |
| Beam number naya ho | `beam_no: beam <no> is already used: add a suffix, such as <free>` |
| Warnings | `no rate or amount: no supplier bill is made`; `the amount is not the rate times the number of beams`; weaving checks |

#### 8. Data Flow (data kahan jata hai)
Screen form → `DocumentService.save` (permission, switch, locks) → us type ka `build` (validation aur hisaab) → ek hi SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` server par sab kuch dobara check karta hai.

| Entry type | Server function | Server par likhi jane wali tables |
|---|---|---|
| `direct_beam` | `private.doc_direct_beam` `supabase/migrations/20270157000000_direct_beam.sql:87` | `bill` (via `post_bill`), `bill_allocation` (via `post_allocation`), `ledger_line` (via `post_ledger`), `stock_movement` (via `post_movement`) |

Har beam ki ek movement (source `beam_receipt`); khareede beams ke liye purchase `bill`, ledger credit aur advance
ka istemal. View `beam`.

#### 9. Technical Mapping (code se taluq)
`SPECS["direct_beam"]`, `DirectBeamPage`; `services/ops/direct_beam.py`; server `private.doc_direct_beam`; tables
`document`, `stock_movement`, `bill`, `ledger_line`. Permission `operations.direct_beam_receipt`; switch
`direct_beam_receipt`.

Line fields ka screen cell se table tak poora raasta: `Technical_Mapping.md` section 2a.

**Field se save hone wali value** (source se generate; dash ka matlab koi local view yeh key nahi parhta):

| Entry type | Screen field | Save hone wali key | Local view columns | Status |
|---|---|---|---|---|
| `direct_beam` | Date | `date` | - | Confirmed from source |
| `direct_beam` | From Party | `party_id` | - | Confirmed from source |
| `direct_beam` | Owner | `owner` | `beam.owner` | Confirmed from source |
| `direct_beam` | Job Work Order | `order_id` | `beam.order_id` | Confirmed from source |
| `direct_beam` | Quality | `quality_id` | `beam.quality_id` | Confirmed from source |
| `direct_beam` | Rate per beam | `rate` | - | Confirmed from source |
| `direct_beam` | Amount | `amount` | - | Confirmed from source |
| `direct_beam` | Vehicle No | `vehicle_no` | - | Confirmed from source |
| `direct_beam` | Driver | `driver_name` | - | Confirmed from source |
| `direct_beam` | Beam No (line) | `beam_no` | `beam.beam_no` (view) | UI aur local DB: runtime par confirm. Server: sirf source, chalaya nahi |
| `direct_beam` | Ends (line) | `ends` | `beam.ends` (view) | UI aur local DB: runtime par confirm. Server: sirf source, chalaya nahi |
| `direct_beam` | Length (m) (line) | `length` | `beam.length` (view) | UI aur local DB: runtime par confirm. Server: sirf source, chalaya nahi |
| `direct_beam` | Count (line) | `count` | `beam.count` | Confirmed from source |
| `direct_beam` | Weight (Pounds) (line) | `weight` | `beam.weight` (view) | UI aur local DB: runtime par confirm. Server: sirf source, chalaya nahi |
| `direct_beam` | Yarn in Beam (line) | `yarn_lbs` | `beam.yarn_lbs` (view); calculate hota hai, type nahi hota | UI aur local DB: runtime par confirm. Server: sirf source, chalaya nahi |
| `direct_beam` | Pick-up % (line) | `pickup_pct` | sirf `document.data`; calculate hota hai, type nahi hota | UI aur local DB: runtime par confirm. Server: sirf source, chalaya nahi |

#### 10. Module Dependencies (doosre modules se taluq)
Parties, Quality, Job Work Orders leta hai. Beam Loading ko beam; Payables ko bill deta hai.

#### 11. Error Handling (errors)
| Halat | Nateeja |
|---|---|
| Duplicate number [R] | `beam DB-1 is already used: add a suffix, such as DB-1-2` |
| Koi beam nahi [S] | `beams_in: add a beam` |
| Client beam par amount [S] | `a client's beams have no supplier bill` |
| Ghalat role [S] | `the party is not a Job Work Client` / `choose a Supplier or Sizing Unit` |

#### 12. Edge Cases (khaas halaat)
| Edge case | Kya hota hai | Evidence |
|---|---|---|
| Amount rate × beams se alag | Warning ke baad save | [S] |
| Party client bhi aur supplier bhi | Owner default Client; khareed ho to badlein | [S] |
| Job work off | Owner default Own | [S] |

#### 13. Testing Scenarios (test ke tareeqe)
Rate wala khareeda beam: bill. Client beam: bill nahi. Duplicate number: refuse. Load na hua beam cancel: stock se hatta.

#### 14. Known Issues (maloom masail)
Neeche defect P2 baad mein mila. Verify nahi: client wali receipt runtime par.

**Defect P2: cancelled entry ke Effects tab mein internal IDs dikhte hain**

| Item | Tafseel |
|---|---|
| Actual behaviour | Entry cancel karne ke baad Effects tab, table *Stock movements*, column *Item* mein internal ID. |
| Expected nateeja (matlooba nateeja, confirm shuda business rule nahi) | Lot ya beam number, jaisa cancel se pehle. |
| Dobara paida karne ke steps | 1. Direct Beam Receipt: aik beam save karein. 2. Beam use hone se pehle cancel karein. 3. Effects tab. |
| Jin views par asar | Cancelled Direct Beam Receipt Detail View: Effects. |
| User par asar | Cancelled entry ki history lot ya beam number se nahi parhi ja sakti. Stock figures par asar nahi. |
| Technical wajah | Number aisi view se dhoonda jata hai jo cancelled entry ke lots ya beams nahi lautati, is liye `_name` ID lautata hai. |
| Source ka saboot | `services/detail_service.py` mein `_name` aur `_NAMED`; views `yarn_lot` aur `beam`. |
| Database relationship | `stock_movement.lot_id` / `beam_id` aisi rows ki taraf hain jo cancel ke baad `yarn_lot` / `beam` nahi lautatein. |
| Code change chahiye | Haan, display mein. Koi fix try nahi ki. |
| Verification status | [R] Bora Entry, Sizing Output, Direct Beam Receipt, Opening Yarn aur Opening Beams throwaway databases par, working tree. Cancelled Sizing Input, Unpack, In-house Packing aur Receive from Processing mein ID nahi dikha. Doosri entry types: test nahi hui. [S] |

#### 15. Change-Impact Analysis (badlao ka asar)
Beam ka structure Sizing Output jaisa hai, isliye beam key badalne se dono aur view `beam` parhne wali har cheez par
asar parta hai.

#### 16. Verification Status (kya verify hua)
**Needs Verification [NV]. Abhi check nahi hua:** Client-owned receipt chala kar; server upload.

| Cheez | Haalat |
|---|---|
| Source parha | Haan [S] |
| Local database par chalaya | Khareeda beam aur duplicate number [R] |
| Server, doosre roles | Verify nahi hua |
| Fully Verified | **Nahi** |

![Direct Beam Receipt ](screenshots/operations_direct_beam_receipt_0.png)

| No | Screen |
|---|---|
| 1 | Add line |
| 2 | Remove line |
| 3 | Save |
| 4 | New |
| 5 | Columns |
| 6 | Excel |
| 7 | PDF |
| 8 | Print |
| 9 | date |
| 10 | party_id |
| 11 | owner |
| 12 | order_id |
| 13 | quality_id |
| 14 | rate |
| 15 | amount |
| 16 | vehicle_no |
| 17 | driver_name |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Add line | Grid mein ek khali line add karta hai. Grid ke neeche totals lines ke hisaab se badalte hain. | Only on Save |
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Remove line | Selected line form se hata deta hai. | Only on Save |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `direct_beam.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `direct_beam.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `direct_beam` (Inferred) |

##### `direct_beam.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `direct_beam.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `direct_beam.party_id`

Urdu help (app se): بیم بھیجنے والا گاہک، یا بیچنے والی پارٹی

|  |  |
|---|---|
| Maqsad | Client jis ne beams bheje, ya jis ne beche |
| Input type | ref |
| Source | Needs Verification (list: beam_senders) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['party_id']`, doc_type `direct_beam` (Inferred) |

##### `direct_beam.owner`

Urdu help (app se): مال کس کا ہے: ہمارا یا جاب ورک گاہک کا

|  |  |
|---|---|
| Maqsad | Maal kis ka hai: hamara apna ya job-work client ka |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | from_party |
| Editable | Needs Verification |
| Options | Own (bought), Client (job work) |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['owner']`, doc_type `direct_beam` (Inferred) |

##### `direct_beam.order_id`

Urdu help (app se): جاب ورک آرڈر جس کا یہ اندراج ہے

|  |  |
|---|---|
| Maqsad | Job Work Order jis se yeh entry juri hai |
| Input type | ref |
| Source | Needs Verification (list: job_orders) |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['order_id']`, doc_type `direct_beam` (Inferred) |

##### `direct_beam.quality_id`

Urdu help (app se): کپڑے کی کوالٹی (ترکیب)

|  |  |
|---|---|
| Maqsad | Kapre ki quality (recipe) |
| Input type | ref |
| Source | Needs Verification (list: qualities) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['quality_id']`, doc_type `direct_beam` (Inferred) |

##### `direct_beam.rate`

Urdu help (app se): خریدے گئے ایک بیم کی قیمت

|  |  |
|---|---|
| Maqsad | Ek khareede beam ki qeemat |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['rate']`, doc_type `direct_beam` (Inferred) |

##### `direct_beam.amount`

Urdu help (app se): خریدے گئے بیموں کا سپلائر بل

|  |  |
|---|---|
| Maqsad | Khareede beams ka supplier bill |
| Input type | number |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Fi beam rate × beams ki tadad |
| Kahan use hota hai | — |
| Database mapping | `document.data['amount']`, doc_type `direct_beam` (Inferred) |

##### `direct_beam.due_date`

Urdu help (app se): بل ادا کرنے کی تاریخ

|  |  |
|---|---|
| Maqsad | Date jab bill ada karna hai |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Date + credit days |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `direct_beam.vehicle_no`

Urdu help (app se): مال لانے یا لے جانے والی گاڑی کا نمبر

|  |  |
|---|---|
| Maqsad | Maal laane wali gari ka number |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['vehicle_no']`, doc_type `direct_beam` (Inferred) |

##### `direct_beam.driver_name`

Urdu help (app se): گاڑی کے ڈرائیور کا نام

|  |  |
|---|---|
| Maqsad | Gari ke driver ka naam |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['driver_name']`, doc_type `direct_beam` (Inferred) |

##### `direct_beam.beam_no`

Urdu help (app se): بیم: سائز شدہ تانے والا بیلن

|  |  |
|---|---|
| Maqsad | Sized tana wala roller |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `beam_no` (Inferred) |

##### `direct_beam.ends`

Urdu help (app se): اینڈز: تانے کے دھاگے؛ فی انچ

|  |  |
|---|---|
| Maqsad | Tana ke dhaage; fi inch |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | ordered_ends |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `ends` (Inferred) |

##### `direct_beam.length`

Urdu help (app se): بیم پر تانے کی لمبائی، میٹر میں

|  |  |
|---|---|
| Maqsad | Beam par tana lambai, meters mein |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `length` (Inferred) |

##### `direct_beam.weight`

Urdu help (app se): بیم پر مایہ لگے دھاگے کا وزن، پاؤنڈ

|  |  |
|---|---|
| Maqsad | Beam par sized yarn ka wazan, Pounds mein |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `weight` (Inferred) |

##### `direct_beam.yarn_lbs`

Urdu help (app se): بیم میں کچے دھاگے کا وزن، مایہ کے بغیر

|  |  |
|---|---|
| Maqsad | Beam mein kacha yarn, size ke baghair |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Ends × Beam Length × 1.0936 ÷ (840 × Count) |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `yarn_lbs` (Inferred) |

##### `direct_beam.pickup_pct`

Urdu help (app se): مایہ سے بڑھا ہوا وزن، فیصد میں

|  |  |
|---|---|
| Maqsad | Size se barha wazan |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | (Beam wazan − beam mein yarn) ÷ beam mein yarn × 100 |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `pickup_pct` (Inferred) |

##### `direct_beam.count`

Urdu help (app se): کاؤنٹ: دھاگے کی موٹائی؛ زیادہ کاؤنٹ = باریک دھاگہ

|  |  |
|---|---|
| Maqsad | Yarn ki motai; bara number = bareek |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | quality_count |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `count` (Inferred) |

### 4.6 Beam Loading

**Kahan se kholen (Navigation path):** Operations → Beam Loading · **Status:** In Progress

#### 1. Business Purpose (maqsad)
Beam ko loom par charhata hai. Isi screen se beam khatam (**Beam Finished**), doosre loom par muntaqil (**Beam
Transfer**) aur, Daily Production off ho to, weft yarn issue (**Bana Issue to Loom**) hota hai.

##### Asal zindagi mein maqsad
Sized beam tab tak bekaar hai jab tak loom par joora na jaye. Us waqt se loom woh warp "pakre" hota hai: production,
doffing aur mazdoori sab load record par tiki hain. Yeh screen loom par beam ki poori zindagi sambhalti hai:
**load**, **move**, **weft dena**, aur **finish**.

#### 2. UI Overview (screen ka taaruf)
List aur form. Saved load par Beam Finished aur Beam Transfer buttons aate hain; Bana Issue to Loom sirf tab dikhta hai
jab `daily_production` switch off ho.

![Data ke sath](screenshots/beam_loading_data.png)
![Beam Finished dialog](screenshots/beam_finished_dialog.png)
![Beam Transfer](screenshots/beam_transfer_form.png)
![Bana Issue to Loom](screenshots/bana_issue_form.png)

##### Ek screen mein chaar forms
| Form | Kaise khulta hai | Kya record karta hai |
|---|---|---|
| Beam Loading | Screen khud | Kaunsa beam kis loom par, fitter, weavers |
| Beam Transfer | Saved load ka button, ya Loom Status Board | Adha buna beam doosre loom par |
| Bana Issue to Loom | Button (sirf Daily Production off ho), ya board | Loom ko diya weft |
| Beam Finished | Saved load ka button | Beam ka khatma, bacha warp aur weft wastage |

#### 3. Field-by-Field Explanation (har field)
| Form | Field | Rules |
|---|---|---|
| Load | Date | Beam aane se pehle ho to warning |
| Load | Loom | Khali loom (1 beam, double-beam par 2), Repair mein na ho |
| Load | Beam | Status Ready |
| Load | Fitter (Knotter) | Ikhtiyari employee |
| Load | Weavers by shift | Loom se bharte hain; badal sakte hain |
| Load | Expected Finish | Calculate hota hai |
| Beam Finished | Yarn left on the beam | Waste, ya Reusable beam-end yarn (Tana store) |
| Beam Finished | The last than runs onto the next beam | Checkbox |
| Transfer | From Loom, Beam (two-beam loom), To Loom, Reason for moving | Reason zaroori; To Loom khali |
| Bana Issue | Loom, Beam (two-beam loom), Bana Lot, Bana Issued (Pounds) | Sahi count aur owner wala bana lot |

##### Dhyan wale fields
- **Loom**: double-beam loom do loads leta hai; phir har baad ki entry **Beam** poochhti hai.
- **Weavers** loom master se aate hain. Yeh beam koi aur bune to yahan badlein: kamai inhi ki hoti hai.
- **Yarn left on the beam**: *Waste* sira waste stock mein bhejta hai; *Reusable beam-end yarn* naya Tana lot banata
  hai.
- **The last than runs onto the next beam**: tab tick karein jab kapra loom par hai aur agle beam ke saath katega.

#### 4. Buttons and Actions (buttons aur kaam)
Line grid nahi. [S]

| Button | Kab | Asar |
|---|---|---|
| Save | Loading | Beam Ready se On loom |
| Beam Finished | Beam khatam | Dialog; load band |
| Beam Transfer | Loom kharab ya plan badla | Meters aur weft doosre loom par |
| Bana Issue to Loom | Production log nahi ho rahi | Weft store se loom par |
| Cancel entry | Ghalat load ya finish | Ulta; baad ki entries depend karein, ya loom par ab doosra beam ho to inkaar |

#### 5. Step-by-Step Workflow (qadam ba qadam)
Load: Loom aur Beam chunen, weavers dekhen, Save. Finish: aakhri than utaren, load kholen, Beam Finished dabayen, bache
yarn ka faisla karen, OK.

##### Walk-through [R]
**Load:** New → khali loom chunein → Ready beam chunein → fitter aur weavers check → Save. Beams ready −1, On loom
+1,080 m; Expected Finish dikhta hai.

**Transfer:** load kholein → Beam Transfer → To Loom → reason → Save. Run mein 1,047.6 m aur 1.12 Pounds weft gaya.

**Finish:** pehle aakhri than doff karein (ya cross wala box tick) → load kholein → **Beam Finished** → bache yarn ka
faisla → OK. Run mein: On loom −1,047.6 m, 217.67 Pounds waste (beam end) aur 10.14 Pounds weft waste.

#### 6. Business Logic (kaam ke rules)
- Load: Beams ready −1, On loom + beam length. Contract pay on ho to fitter ki kamai post hoti hai.
- Expected Finish = date + beam ka kapra ÷ rozana expected meters.
- Finish: jab tak buna hua bina-utara kapra `doffing_over_length_pct` se zyada ho refuse, siwaye jab aakhri than agle
  beam par jaye. Beam end meters = length − kapra × (1 + crimp); uska Pounds Waste ya naye lot `BE-yarn <beam>` mein. Zarurat
  se zyada issue hua bana Waste banta hai; `bana_wastage_alert_pct` se zyada par warning.
- Transfer: baqi meters aur bana naye loom par; us beam ki baad wali entries se pehle ki date nahi ho sakti.

Runtime [R]: load → Beams ready −1, On loom +1080 m. Transfer → 1047.6 m aur 1.12 Pounds bana muntaqil. Finish (aakhri
than cross) → On loom −1047.6, beam end waste 217.67 Pounds aur bana waste 10.14 Pounds.

#### 7. Calculations and Validations (hisaab aur checks)
##### Hisaab
| Value | Formula |
|---|---|
| Beam par kapra | Beam length ÷ (1 + tana crimp) |
| Expected Finish | Load date + kapra ÷ rozana expected meters, upar round |
| Doff nahi hua | Daily Production meters − doffed meters |
| Beam end meters | Beam length − buna kapra × (1 + crimp), 0 se kam nahi |
| Beam end Pounds | End meters ke tanasub se beam yarn Pounds (F-50) |

##### Saare checks (source: `BeamLoading`, `BeamTransfer`, `BeamFinish`, `BanaIssue`)
| Check | Message |
|---|---|
| Loom mein jagah | `loom_id: this loom already has a beam` / `two beams` |
| Loom Repair mein na ho | `<loom> is in Repair: mark it Running on Loom Status first` |
| Beam Ready ho | `beam_id: the beam is <status>, not ready` |
| Loom par beam ho | `loom_id: there is no beam on this loom`; `beam_id: this loom has two beams; choose one` |
| Date ki tarteeb | `date: is before the beam was on this loom`; `is before entries already made on this beam` |
| Transfer ka nishana | `the beam is already on this loom`; `this loom has no room for another beam` |
| Bana lot | `is not bana yarn`; ghalat count; alag owner; `more than the lot balance (<n> lbs)` |
| Finish ek baar | `this beam is already finished` |
| Pehle doff | `<m> m woven on beam <no> is not doffed: doff the last than first` |
| Cancel | `cannot cancel: <loom> has another beam on it now` |
| Warnings (`weaving_checks`) | reed width loom se zyada; beam load date ke baad aaya; finish par bohat warp bina buna; bana wastage `bana_wastage_alert_pct` se upar |

#### 8. Data Flow (data kahan jata hai)
Screen form → `DocumentService.save` (permission, switch, locks) → us type ka `build` (validation aur hisaab) → ek hi SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` server par sab kuch dobara check karta hai.

| Entry type | Server function | Server par likhi jane wali tables |
|---|---|---|
| `beam_loading` | `private.doc_beam_loading` `supabase/migrations/20270193000000_weaving_checks.sql:39` | koi nahi: sirf `document` row save hoti hai |
| `beam_finish` | `private.doc_beam_finish` `supabase/migrations/20270135000000_beam_finished_v3.sql:227` | `stock_movement` (via `post_movement`) |
| `beam_transfer` | `private.doc_beam_transfer` `supabase/migrations/20270193000000_weaving_checks.sql:47` | koi nahi: sirf `document` row save hoti hai |
| `bana_issue` | `private.doc_bana_issue` `supabase/migrations/20270158000000_beam_transfer_bana_issue.sql:117` | `stock_movement` (via `post_movement`) |

Load: do beam movements (Beams ready −1, On loom +length) aur contract pay on ho to fitter earning. Finish: On loom
aur On loom bana saaf, beam end Waste ya naye Tana lot mein, faltu weft Waste mein.

#### 9. Technical Mapping (code se taluq)
`SPECS["beam_loading"]`, `BeamLoadingPage`, `BeamEndDialog`; `services/ops/weaving.py` (`BeamLoading`, `BeamFinish`,
`BeamTransfer`, `BanaIssue`); server `private.doc_beam_loading`, `doc_beam_finish`, `doc_beam_transfer`,
`doc_bana_issue`; views `beam_load`, `beam`. Permission `operations.beam_loading`.

**Field se save hone wali value** (source se generate; dash ka matlab koi local view yeh key nahi parhta):

| Entry type | Screen field | Save hone wali key | Local view columns | Status |
|---|---|---|---|---|
| `beam_loading` | Date | `date` | - | Confirmed from source |
| `beam_loading` | Loom | `loom_id` | `beam_load.loom_id` | Confirmed from source |
| `beam_loading` | Beam | `beam_id` | `beam_load.beam_id` | Confirmed from source |
| `beam_loading` | Fitter (Knotter) | `fitter_id` | `beam_load.fitter_id` | Confirmed from source |
| `beam_loading` | Weavers by shift | `weavers` | - | Confirmed from source |
| `beam_transfer` | Date | `date` | - | Confirmed from source |
| `beam_transfer` | From Loom | `loom_id` | `beam_load.loom_id` | Confirmed from source |
| `beam_transfer` | Beam (two-beam loom) | `beam_id` | `beam_load.beam_id` | Confirmed from source |
| `beam_transfer` | To Loom | `to_loom_id` | - | Confirmed from source |
| `beam_transfer` | Reason for moving | `move_reason` | - | Confirmed from source |
| `bana_issue` | Date | `date` | - | Confirmed from source |
| `bana_issue` | Loom | `loom_id` | - | Confirmed from source |
| `bana_issue` | Beam (two-beam loom) | `beam_id` | - | Confirmed from source |
| `bana_issue` | Bana Lot | `bana_lot_id` | `bana_issued.lot_id` | Confirmed from source |
| `bana_issue` | Bana Issued (Pounds) | `bana_lbs` | `bana_issued.lbs` | Confirmed from source |

#### 10. Module Dependencies (doosre modules se taluq)
Beam (Sizing Output, Direct Beam Receipt), looms, employees, Loom Status leta hai. Chalta load Daily Production aur
Doffing ko deta hai.

#### 11. Error Handling (errors)
| Halat | Nateeja |
|---|---|
| Loom bhara hua [R] | `this loom already has a beam` |
| Loom Repair mein [S] | `<loom> is in Repair: mark it Running on Loom Status first` |
| Beam ready nahi [S] | `the beam is <status>, not ready` |
| Bina utare kapre ke sath finish [R] | `5.00 m woven on beam BM-0101 is not doffed: doff the last than first` |
| Do dafa finish [S] | `this beam is already finished` |

#### 12. Edge Cases (khaas halaat)
| Edge case | Kya hota hai | Evidence |
|---|---|---|
| Double-beam loom | Do open loads; entries beam poochhti hain | [S] |
| Over-length tolerance ke andar undoffed kapre ke saath finish | Ijazat | [S] |
| 0 Pounds reusable beam end | Naya lot nahi | [S] |
| Contract pay on magar user pay nahi dekh sakta | Earning server par chhori jati hai | [S] |

#### 13. Testing Scenarios (test ke tareeqe)
Ready beam load; single loom par doosra beam (refuse); bina utare kapre ke sath finish (refuse); reuse ke sath finish
(naya Tana lot); transfer ke baad pehla loom bhara ho to cancel (refuse).

#### 14. Known Issues (maloom masail)
Koi defect nahi mila. Open question: double-beam loom do warps se ek kapra bunta hai ya nahi (PD-82). Weaving checks
ki server copy ek aise migration mein hai jo commit nahi hua (`20270193000000`).

#### 15. Change-Impact Analysis (badlao ka asar)
Load record se Production, Doffing, Loom Status Board, contract earnings, waste stock aur yarn reuse chalte hain.
Finish karne se us beam ke than lock ho jate hain. Weaving checks ek uncommitted server migration (`20270193000000`)
mein bhi hain.

#### 16. Verification Status (kya verify hua)
**Needs Verification [NV]. Abhi check nahi hua:** Reuse option aur Daily Production off par Bana Issue screen par; fitter ki kamai; server upload.

| Cheez | Haalat |
|---|---|
| Source parha | Haan [S] |
| Local database par chalaya | Load, transfer, finish, inkaar [R] |
| Reuse option, production off par Bana Issue, server | Verify nahi hua |
| Fully Verified | **Nahi** |

![Beam Loading ](screenshots/operations_beam_loading_0.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Beam Transfer |
| 4 | Columns |
| 5 | Excel |
| 6 | PDF |
| 7 | Print |
| 8 | date |
| 9 | loom_id |
| 10 | beam_id |
| 11 | fitter_id |
| 12 | weavers |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Beam Transfer | Needs Verification | Needs Verification |
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `beam_loading.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `beam_loading.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `beam_loading` (Inferred) |

##### `beam_loading.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `beam_loading.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `beam_loading.loom_id`

Urdu help (app se): لوم

|  |  |
|---|---|
| Maqsad | Loom number |
| Input type | ref |
| Source | Needs Verification (list: free_looms) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['loom_id']`, doc_type `beam_loading` (Inferred) |

##### `beam_loading.beam_id`

Urdu help (app se): بیم: سائز شدہ تانے والا بیلن

|  |  |
|---|---|
| Maqsad | Sized tana wala roller |
| Input type | ref |
| Source | Needs Verification (list: ready_beams) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['beam_id']`, doc_type `beam_loading` (Inferred) |

##### `beam_loading.fitter_id`

Urdu help (app se): لوم پر بیم جوڑنے والا فٹر (گنڈھائی)

|  |  |
|---|---|
| Maqsad | Fitter jis ne beam loom par joora |
| Input type | ref |
| Source | Needs Verification (list: employees) |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['fitter_id']`, doc_type `beam_loading` (Inferred) |

##### `beam_loading.weavers`

Urdu help (app se): اس بیم پر ہر شفٹ کا کاریگر

|  |  |
|---|---|
| Maqsad | Is beam ke liye har shift ka weaver |
| Input type | weavers |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['weavers']`, doc_type `beam_loading` (Inferred) |

##### `beam_loading.expected_finish`

Urdu help (app se): بیم ختم ہونے کی متوقع تاریخ

|  |  |
|---|---|
| Maqsad | Date jab beam khatam hone ki umeed hai |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

### 4.7 Daily Production

**Kahan se kholen (Navigation path):** Operations → Daily Production · **Status:** In Progress

#### 1. Business Purpose (maqsad)
Har loom aur shift ke liye bune meters, istemal hua weft yarn aur rukawat record karta hai.

##### Asal zindagi mein maqsad
Har shift ke aakhir mein likha jata hai ke har loom ne kitna buna, kitna weft lagaya aur kitni der khara raha. Isi
record se loom efficiency, warp aur weft ka istemal, wastage aur weaver ki kamai chalti hai.

#### 2. UI Overview (screen ka taaruf)
Do tabs. **Shift grid**: Date, Shift, har charhe beam ki ek row jiski entry nahi hui, **Save shift**. **Entries**: list
aur single form. Grid khali ho to ya koi beam load nahi ya us date/shift ki sab entries ho chuki. Jis ke paas add
permission nahi usay sirf Entries dikhta hai.

![Shift grid](screenshots/daily_production_data.png)
![Entries tab](screenshots/daily_production_entries.png)

##### Entry ke do tareeqe
| Tareeqa | Istemal |
|---|---|
| Shift grid | Ek date aur shift ke saare loaded looms ek saath |
| Entries tab / single form | Ek loom; theek ya cancel karna; pick counter |

![Entries](screenshots/daily_production_entries.png)

#### 3. Field-by-Field Explanation (har field)
| Field | Kaise bharta hai | Rules |
|---|---|---|
| Date | Default working date | Beam load se pehle nahi |
| Shift | List | Ek loom, date, shift ki ek entry (double-beam par har beam ki) |
| Loom, Beam | Grid mein khud; form par chunte hain | Loom par beam ho |
| Weaver | Load se bharta hai | Badal sakte hain |
| Pick Counter | Ikhtiyari, sirf form | `pick_counter` switch on ho to meters banata hai |
| Meters | Haath se | Shift mein loom ki capacity se zyada nahi |
| Bana Lot | Dropdown | Beam ke count aur owner wala bana lot |
| Bana Issued (Pounds) / Bana Pounds | Haath se | Lot balance se zyada nahi |
| Stop Minutes / Stop Min | Haath se | Shift se lamba nahi |
| Stop Reason | List | Stop minutes hon to zaroori |
| Max Meters, Efficiency %, Running Efficiency %, Bana Expected (Pounds), Picks, Tana Used (m) | Calculate hote hain | |

##### Dhyan wale fields
- **Shift** sahi ho: har loom, date aur shift ki ek hi entry.
- **Meters** sirf is shift ka buna kapra hai, running total nahi.
- **Bana Issued (Pounds)** woh weft hai jo abhi store se loom par gaya, apne **Bana Lot** ke saath.
- **Stop Minutes** aur **Stop Reason** running efficiency ko shift efficiency se alag karte hain.

#### 4. Buttons and Actions (buttons aur kaam)
Grid mein Add line nahi: rows load hue looms se aati hain. [S]

| Control | Natija |
|---|---|
| Save shift | Meters wali har row apni alag entry ban kar save; error wali rows wajah ke saath rehti hain |
| Save (single form) | Ek entry |
| Cancel entry | Meters, weft aur earnings ulti |

Grid mein Add line nahi: rows woh looms hain jin par beam hai.

#### 5. Step-by-Step Workflow (qadam ba qadam)
Daily Production kholen, Date aur Shift set karen, har row mein meters (bana, stops) likhen, Save shift. Bina meters wali
row chhor di jati hai. Har row alag entry banti hai; fail row wajah ke sath grid mein rehti hai.

##### Walk-through [R]
1. Daily Production kholein; Date aur Shift rakhein.
2. Har loom ke liye Meters (30), Bana (6 Pounds), Stop Min (60) aur wajah.
3. **Save shift**. Jo row reh jaye use parh kar theek karein.
4. Us row ka natija: max 37.65 m, efficiency 79.68%, running 86.92%, tana used 32.4 m.

#### 6. Business Logic (kaam ke rules)
- Max meters RPM, PPI aur shift hours se. Efficiency % poori shift par; running efficiency stop time nikal kar.
- Tana used = meters × (1 + crimp), On loom se. Bana, Bana store se On loom bana mein.
- Contract pay on ho to kamai settle hoti hai.
- Warnings: beam ke bache se zyada meters; (`weaving_checks`) poori shift band magar meters, loom Repair mein, weft
  yarn type alag, pick counter alag.

Runtime [R]: 30 m, 6 Pounds bana, 60 stop min → max 37.65 m, efficiency 79.68%, running 86.92%, tana used 32.4 m.

#### 7. Calculations and Validations (hisaab aur checks)
##### Hisaab
| Value | Formula |
|---|---|
| Pick counter se meters | Pick counter ÷ (PPI × 39.37) |
| Max meters | RPM × 60 ÷ (PPI × 39.37) × shift hours |
| Efficiency % | Meters ÷ Max meters × 100 |
| Running efficiency % | Wohi, shift minutes − stop minutes par |
| Tana used | Meters × (1 + tana crimp) |
| Bana expected | Meters × quality ka fi meter bana Pounds |
| Picks | Meters × PPI (pick rate fi yard ho to × 1.0936) |

##### Saare checks (source: `Production.build`)
| Check | Message |
|---|---|
| Loom par beam | `loom_id: there is no beam on this loom` |
| Fi shift ek | `shift: <loom> already has an entry for this date and shift` |
| Capacity ke andar | `meters: the loom cannot make more than <n> meters in this shift` |
| Stop time | `stop_min: is longer than the shift` |
| Weft lot | bana yarn, beam ka count, beam ka owner, balance ke andar |
| Warnings | beam ke bache se zyada meters; poori shift band aur meters; loom Repair mein; pick counter alag; weft yarn type alag |

#### 8. Data Flow (data kahan jata hai)
Screen form → `DocumentService.save` (permission, switch, locks) → us type ka `build` (validation aur hisaab) → ek hi SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` server par sab kuch dobara check karta hai.

| Entry type | Server function | Server par likhi jane wali tables |
|---|---|---|
| `production` | `private.doc_production` `supabase/migrations/20270155000000_settlement_ledger_checks.sql:383` | `worker_line` (via `settle_earnings`) |

Tana: On loom −. Weft: Bana store −, On loom bana +. Weft wastage entry par lene ki setting ho to Waste rows. Weaver
earnings (day rate, aur jahan pay event production ho to meter rate). View `production_row`.

#### 9. Technical Mapping (code se taluq)
`ui/pages/production.py` (`ProductionPage`, `save_all`), `SPECS["production"]`; `services/ops/weaving.py`
(`Production`); server `private.doc_production`; view `production_row`. Permission `operations.daily_production`;
switch `daily_production`.

**Field se save hone wali value** (source se generate; dash ka matlab koi local view yeh key nahi parhta):

| Entry type | Screen field | Save hone wali key | Local view columns | Status |
|---|---|---|---|---|
| `production` | Date | `date` | - | Confirmed from source |
| `production` | Shift | `shift` | `production_row.shift` | Confirmed from source |
| `production` | Loom | `loom_id` | `production_row.loom_id` | Confirmed from source |
| `production` | Beam (two-beam loom) | `beam_id` | `production_row.beam_id` | Confirmed from source |
| `production` | Weaver | `weaver_id` | `production_row.weaver_id` | Confirmed from source |
| `production` | Pick Counter | `pick_counter` | - | Confirmed from source |
| `production` | Meters | `meters` | `production_row.meters` | Confirmed from source |
| `production` | Bana Lot | `bana_lot_id` | `production_row.bana_lot_id`, `bana_issued.lot_id` | Confirmed from source |
| `production` | Bana Issued (Pounds) | `bana_lbs` | `production_row.bana_lbs`, `bana_issued.lbs` | Confirmed from source |
| `production` | Stop Minutes | `stop_min` | `production_row.stop_min` | Confirmed from source |
| `production` | Stop Reason | `stop_reason` | `production_row.stop_reason` | Confirmed from source |

#### 10. Module Dependencies (doosre modules se taluq)
Load (Beam Loading), Quality, Loom, bana lots, weavers leta hai. Meters Doffing checks, stock, payroll, reports ko.

#### 11. Error Handling (errors)
| Halat | Nateeja |
|---|---|
| Wahi loom, date, shift | `L-07 already has an entry for this date and shift` |
| Capacity se zyada | `the loom cannot make more than 37.65 meters in this shift` |
| Lot se zyada bana | `bana_lbs: more than the lot balance (444.00 lbs)` |

#### 12. Edge Cases (khaas halaat)
| Edge case | Kya hota hai | Evidence |
|---|---|---|
| Meters ke baghair row | Chhor di jati hai | [S] |
| Double-beam loom | Har beam ki alag entry | [S] |
| Edit se weaver ya date badle | Purane worker ka din dobara cover hota hai | [S] |
| Poori shift band | Running efficiency nahi | [S] |

#### 13. Testing Scenarios (test ke tareeqe)
Do loom ek sath save; wahi shift do dafa (refuse); capacity se zyada (refuse); meters edit karke stock dekhen.

#### 14. Known Issues (maloom masail)
Koi defect nahi mila. `daily_production` switch off ho to weft Bana Issue se record hota hai.

#### 15. Change-Impact Analysis (badlao ka asar)
Tana ya bana ka hisaab badalne se On loom stock, Beam Finished waste, Doffing aur cost par asar parta hai.

#### 16. Verification Status (kya verify hua)
**Needs Verification [NV]. Abhi check nahi hua:** Rows ke sath Save shift chala kar (sirf single-entry service chalayi); contract earnings ki raqam; server upload.

| Cheez | Haalat |
|---|---|
| Source parha | Haan [S] |
| Local database par chalaya | Single entry ke figures [R] |
| Screen par grid ki adhi nakami, earning amounts, server | Verify nahi hua |
| Fully Verified | **Nahi** |

#### Tab: Shift grid

![Daily Production Shift grid](screenshots/operations_daily_production_0.png)

| No | Screen |
|---|---|
| 1 | Save shift |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Save shift | Needs Verification | Needs Verification |

#### Tab: Entries

![Daily Production Entries](screenshots/operations_daily_production_1.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | shift |
| 9 | loom_id |
| 10 | beam_id |
| 11 | weaver_id |
| 12 | pick_counter |
| 13 | meters |
| 14 | bana_lot_id |
| 15 | bana_lbs |
| 16 | stop_min |
| 17 | stop_reason |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `production.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `production.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `production` (Inferred) |

##### `production.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `production.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `production.shift`

Urdu help (app se): اس اندراج کی شفٹ

|  |  |
|---|---|
| Maqsad | Is entry ki shift |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Morning (12 h), Night (12 h) |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['shift']`, doc_type `production` (Inferred) |

##### `production.loom_id`

Urdu help (app se): لوم

|  |  |
|---|---|
| Maqsad | Loom number |
| Input type | ref |
| Source | Needs Verification (list: running_looms) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['loom_id']`, doc_type `production` (Inferred) |

##### `production.beam_id`

Urdu help (app se): بیم: سائز شدہ تانے والا بیلن

|  |  |
|---|---|
| Maqsad | Sized tana wala roller |
| Input type | ref |
| Source | Needs Verification (list: loom_beams) |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['beam_id']`, doc_type `production` (Inferred) |

##### `production.weaver_id`

Urdu help (app se): اس شفٹ میں لوم چلانے والا کاریگر

|  |  |
|---|---|
| Maqsad | Weaver jis ne is shift mein loom chalaya |
| Input type | ref |
| Source | Needs Verification (list: weavers) |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['weaver_id']`, doc_type `production` (Inferred) |

##### `production.pick_counter`

Urdu help (app se): لوم کے پک میٹر کی ریڈنگ

|  |  |
|---|---|
| Maqsad | Loom ke pick counter ki reading |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['pick_counter']`, doc_type `production` (Inferred) |

##### `production.meters`

Urdu help (app se): اس شفٹ میں بُنا گیا کپڑا، میٹر

|  |  |
|---|---|
| Maqsad | Is shift mein bana kapra, meters mein |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['meters']`, doc_type `production` (Inferred) |

##### `production.bana_lot_id`

Urdu help (app se): لوم کو دیا گیا بانے کا لاٹ

|  |  |
|---|---|
| Maqsad | Loom ko diya gaya bana yarn lot |
| Input type | ref |
| Source | Needs Verification (list: bana_lots) |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['bana_lot_id']`, doc_type `production` (Inferred) |

##### `production.bana_lbs`

Urdu help (app se): لوم کو دیا گیا بانا، پاؤنڈ

|  |  |
|---|---|
| Maqsad | Loom ko diya gaya bana yarn, Pounds mein |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['bana_lbs']`, doc_type `production` (Inferred) |

##### `production.stop_min`

Urdu help (app se): لوم کتنے منٹ بند رہا

|  |  |
|---|---|
| Maqsad | Loom kitne minute band raha |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['stop_min']`, doc_type `production` (Inferred) |

##### `production.stop_reason`

Urdu help (app se): لوم رکنے کی وجہ

|  |  |
|---|---|
| Maqsad | Loom band hone ki wajah |
| Input type | ref |
| Source | Needs Verification (list: list:stop_reason) |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | Warp break, Weft break, Beam change, Power cut, No weaver, Mechanical, Air pressure, Other |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['stop_reason']`, doc_type `production` (Inferred) |

##### `production.max_meters`

Urdu help (app se): اس شفٹ میں لوم زیادہ سے زیادہ کتنا بُن سکتا ہے

|  |  |
|---|---|
| Maqsad | Is shift mein loom zyada se zyada kitna bun sakta hai |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | RPM × 60 ÷ (PPI × 39.37) × shift hours |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `production.efficiency`

Urdu help (app se): ایفیشنسی: اصل میٹر ÷ ممکنہ میٹر

|  |  |
|---|---|
| Maqsad | Asal meters ÷ mumkin meters |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Asal meters ÷ mumkin meters |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `production.running_efficiency`

Urdu help (app se): صرف چلنے کے وقت کی ایفیشنسی

|  |  |
|---|---|
| Maqsad | Sirf chalne ke waqt ki efficiency |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Meters ÷ (RPM × (shift minutes − stop minutes) ÷ (PPI × 39.37)) × 100 |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `production.bana_expected`

Urdu help (app se): ان میٹروں پر متوقع بانا

|  |  |
|---|---|
| Maqsad | In meters par lagna chahiye bana |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Meters × fi meter bana Pounds |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `production.picks`

Urdu help (app se): بُنے گئے پک

|  |  |
|---|---|
| Maqsad | Bune gaye picks |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Meters × PPI (pick rate fi yard ho to × 1.0936) |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `production.tana_used`

Urdu help (app se): بیم سے استعمال ہوا تانا

|  |  |
|---|---|
| Maqsad | Beam se laga tana |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Meters × (1 + Tana Crimp) |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `production.loom_no`

Urdu help (app se): لوم کا نمبر

|  |  |
|---|---|
| Maqsad | Loom ka number |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `production.beam_no`

Urdu help (app se): بیم: سائز شدہ تانے والا بیلن

|  |  |
|---|---|
| Maqsad | Sized tana wala roller |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

### 4.8 Doffing

**Kahan se kholen (Navigation path):** Operations → Doffing · **Status:** In Progress

#### 1. Business Purpose (maqsad)
Buna hua kapra loom se **than** (roll) ki shakal mein utarta hai, grey cloth stock mein dalta hai aur record karta hai
ke kamai kis ki hai.

##### Asal zindagi mein maqsad
Doffing woh lamha hai jab kapra gine jane wali cheez banta hai. Is se pehle factory ke paas loom par meters hote
hain; is ke baad number wala roll, jis ka grade, owner aur banane wale workers hote hain. Sales, processing aur
mazdoori sab isi record se shuru hoti hain.

#### 2. UI Overview (screen ka taaruf)
List aur form; saved than par **Print label** aata hai.

![Data ke sath](screenshots/doffing_data.png)
![Detail View](screenshots/doffing_detail.png)
![Dropdown](screenshots/doffing_dropdown.png)

##### Screen ke hisse
Thans ki list; loom, meters, grade, weight aur split wala form; share grid (sirf Manual %); **Print label**.

#### 3. Field-by-Field Explanation (har field)
| Field | Kaise bharta hai | Rules |
|---|---|---|
| Date | Haath se | Beam load se pehle nahi |
| Loom; Beam (two-beam loom) | Dropdown | Loom par beam ho |
| Previous beam (than crosses a beam change) | Ikhtiyari | Just pehle wala beam; quality, owner, order same |
| Meters from previous beam | Previous beam ke sath | 0 se zyada aur Meters se kam |
| Meters | Haath se | 0 se zyada |
| Grade | List, default A | |
| Fault Notes | Text | |
| Weight (kg) | Ikhtiyari | Measured GSM nikalta hai (`than_weight_check`) |
| Split Method | By shift meters / Equal / Manual % | |
| Reason for a 0 share | Sirf Manual % | |
| Shares: Worker, Share % | Sirf Manual % | |

##### Dhyan wale fields
- **Meters**: roll ki napi hui lambai, pichle beam se buna hissa samet.
- **Grade** qeemat tay karta hai aur contract pay ho to rate bhi.
- **Previous beam / Meters from previous beam**: sirf jab roll khatam hue beam par shuru hua ho.
- **Split Method**: *By shift meters* (pichle doff ke baad likhe meters mein har weaver ka hissa), *Equal*, ya
  *Manual %*. 0% wale weaver ke liye reason chahiye.

#### 4. Buttons and Actions (buttons aur kaam)
Share grid sirf Manual % par dikhti hai. Har line ek worker aur percentage hai, than ke sath save hoti hai.

| Control | Natija |
|---|---|
| Save | Than banta hai, stock aur earnings post |
| Print label | Saved than ka label |
| Add line / Remove line | Sirf Manual % shares |
| Cancel entry | Than hata deta hai; baad mein istemal hua ho to inkaar |

#### 5. Step-by-Step Workflow (qadam ba qadam)
Loom chunen, Meters aur Grade likhen, share split dekhen, Save, Print label.

##### Walk-through [R]
1. Loom chunein. 2. Napay hue meters (25) likhein. 3. Grade A. 4. Shares parhein (Akram 100%). 5. Save karein aur
label print karein.

Save ke baad: Grey cloth +25 m, TH-… ke naam se; loom ka weft −4.88 Pounds.

#### 6. Business Logic (kaam ke rules)
- Kapra Grey cloth stock mein (than, quality, grade). Uska bana On loom bana se nikalta hai.
- Tana Daily Production post karta hai; Doffing sirf woh post karta hai jo pehle nahi hua.
- Beam par bache kapre (plus tolerance) se zyada refuse; sirf Owner confirm kar sakta hai.
- Warnings: Daily Production se zyada utara; GSM `gsm_alert_pct` se zyada alag; weaver record nahi.
- Split se contract earnings banti hain (contract pay on, rate card zaroori).

Runtime [R]: 25 m grade A → Grey cloth +25 m, On loom bana −4.88 Pounds, split `Akram 100%`.

#### 7. Calculations and Validations (hisaab aur checks)
##### Hisaab
| Value | Formula |
|---|---|
| Measured GSM | Weight kg × 1000 ÷ (meters × width inches × 0.0254) |
| Loom se nikla bana | Maujooda beam ke meters × fi meter bana Pounds |
| Maujooda beam ke meters | Meters − pichle beam ke meters |
| Har share | Shift meters se, barabar, ya likha percent (total 100) |

##### Saare checks (source: `Doffing.build`, `_crossed_from`, `_tana`)
| Check | Message |
|---|---|
| Pichle meters chhote hon | `prev_meters: must be less than the than's meters` |
| Pichla beam wohi ho jo pehle tha | `is not the beam this loom ran just before` |
| Quality, owner, order ek | `has a different quality, owner or order: doff it as its own than` |
| Naye beam par abhi than na ho | `the new beam already has a than, so this one does not cross` |
| Beam mein jitna hai us se zyada nahi | sirf Owner confirm kar sakta hai |
| Warnings | Daily Production se zyada doff; GSM `gsm_alert_pct` se zyada alag; `no weaver is recorded for this loom: nobody earns for this than` |

#### 8. Data Flow (data kahan jata hai)
Screen form → `DocumentService.save` (permission, switch, locks) → us type ka `build` (validation aur hisaab) → ek hi SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` server par sab kuch dobara check karta hai.

| Entry type | Server function | Server par likhi jane wali tables |
|---|---|---|
| `doffing` | `private.doc_doffing` `supabase/migrations/20270150000000_contract_earnings.sql:246` | `worker_line` (via `settle_earnings`) |

Than (view `than`), Grey cloth +, On loom − (sirf jo production ne post nahi kiya), On loom bana −, doffing par lene
ki setting ho to weft waste, weaver earnings.

#### 9. Technical Mapping (code se taluq)
`SPECS["doffing"]`, `DoffingPage`, `ui/label.py`; `services/ops/weaving.py` (`Doffing`, `_tana`),
`services/ops/earnings.py`; server `private.doc_doffing`; view `than`. Permission `operations.doffing`.

Line fields ka screen cell se table tak poora raasta: `Technical_Mapping.md` section 2a.

**Field se save hone wali value** (source se generate; dash ka matlab koi local view yeh key nahi parhta):

| Entry type | Screen field | Save hone wali key | Local view columns | Status |
|---|---|---|---|---|
| `doffing` | Date | `date` | - | Confirmed from source |
| `doffing` | Loom | `loom_id` | `than.loom_id` | Confirmed from source |
| `doffing` | Beam (two-beam loom) | `beam_id` | `than.beam_id` | Confirmed from source |
| `doffing` | Previous beam (than crosses a beam change) | `prev_beam_id` | `than.prev_beam_id` | Confirmed from source |
| `doffing` | Meters from previous beam | `prev_meters` | - | Confirmed from source |
| `doffing` | Meters | `meters` | `than.meters` | Confirmed from source |
| `doffing` | Grade | `grade` | `than.grade`, `than.grade` | Confirmed from source |
| `doffing` | Fault Notes | `fault_notes` | - | Confirmed from source |
| `doffing` | Weight (kg) | `weight_kg` | `than.weight_kg` | Confirmed from source |
| `doffing` | Split Method | `split_method` | - | Confirmed from source |
| `doffing` | Reason for a 0 share | `split_reason` | - | Confirmed from source |
| `doffing` | Worker (line) | `employee_id` | `worker_line.employee_id` | UI aur local DB: runtime par confirm. Server: sirf source, chalaya nahi |
| `doffing` | Share % (line) | `pct` | sirf `document.data`; `worker_line.quantity` aur `amount` tay karta hai | UI aur local DB: runtime par confirm. Server: sirf source, chalaya nahi |

#### 10. Module Dependencies (doosre modules se taluq)
Load, Daily Production meters, weavers, rate card leta hai. Than Cloth Stock, Sales, Processing ko; earnings Payroll ko.

#### 11. Error Handling (errors)
| Halat | Nateeja |
|---|---|
| Daily Production se zyada [R] | Popup `75.00 m doffed from beam BM-0101, but Daily Production has only 30.00 m` |
| Beam se zyada, Owner nahi [S] | `more than the cloth left on beam ... only the Owner can confirm it` |
| Previous meters bare [S] | `must be less than the than's meters` |
| Baad mein use hua than cancel [R] | `cannot change: already used by BT-001` |

#### 12. Edge Cases (khaas halaat)
| Edge case | Kya hota hai | Evidence |
|---|---|---|
| Roll do beams par | Meters dono loads mein bantte hain | [S] |
| Weight check off | Pehle ke weights mehfooz rehte hain | [S] |
| Production off | Lagay warp ko sirf Doffing post karta hai | [S] |
| Meters production se pehle hi paid | Sirf unpaid meters ki pay | [S] |

#### 13. Testing Scenarios (test ke tareeqe)
25 m utaren: stock +25. Production se zyada: popup. Manual % split jiska jor 100 ho. Do beam par phaila than.

#### 14. Known Issues (maloom masail)
`test_doffing_v3.py` ke teen tests 27-12-2026 ko uncommitted kaam ki nayi weaving warnings ki wajah se fail hue; is
documentation kaam mein theek nahi kiye. Than cost Cost Sheet tak khali rehti hai (PD-04).

#### 15. Change-Impact Analysis (badlao ka asar)
Than ki keys cloth stock, sales, processing, gatepass, label aur contract pay ko jati hain. Split badalne se ujrat
badalti hai.

#### 16. Verification Status (kya verify hua)
**Needs Verification [NV]. Abhi check nahi hua:** Label printer par print; crossed-beam aur manual split chala kar; kamai ki raqam; server upload. 27-12-2026 ko
`test_doffing_v3.py` ke teen tests nayi weaving warnings ki wajah se fail hue.

| Cheez | Haalat |
|---|---|
| Source parha | Haan [S] |
| Local database par chalaya | Ek weaver wala doff, warning, cancel inkaar [R] |
| Crossed beam, manual split, label printer, server | Verify nahi hua |
| Fully Verified | **Nahi** |

![Doffing ](screenshots/operations_doffing_0.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | loom_id |
| 9 | beam_id |
| 10 | prev_beam_id |
| 11 | prev_meters |
| 12 | meters |
| 13 | grade |
| 14 | fault_notes |
| 15 | weight_kg |
| 16 | split_method |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `doffing.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `doffing.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `doffing` (Inferred) |

##### `doffing.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `doffing.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `doffing.loom_id`

Urdu help (app se): لوم

|  |  |
|---|---|
| Maqsad | Loom number |
| Input type | ref |
| Source | Needs Verification (list: running_looms) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['loom_id']`, doc_type `doffing` (Inferred) |

##### `doffing.beam_id`

Urdu help (app se): بیم: سائز شدہ تانے والا بیلن

|  |  |
|---|---|
| Maqsad | Sized tana wala roller |
| Input type | ref |
| Source | Needs Verification (list: loom_beams) |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['beam_id']`, doc_type `doffing` (Inferred) |

##### `doffing.prev_beam_id`

Urdu help (app se): اگر تھان پچھلے بیم پر شروع ہوا تو وہ بیم

|  |  |
|---|---|
| Maqsad | Pehla beam, agar yeh than us par shuru hua tha |
| Input type | ref |
| Source | Needs Verification (list: previous_beams) |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['prev_beam_id']`, doc_type `doffing` (Inferred) |

##### `doffing.prev_meters`

Urdu help (app se): تھان کے وہ میٹر جو پچھلے بیم سے بنے

|  |  |
|---|---|
| Maqsad | Is than ke wo meters jo pehle beam se bane |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['prev_meters']`, doc_type `doffing` (Inferred) |

##### `doffing.meters`

Urdu help (app se): تھان کی ناپی ہوئی لمبائی، میٹر

|  |  |
|---|---|
| Maqsad | Than ki napi hui lambai, meters mein |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['meters']`, doc_type `doffing` (Inferred) |

##### `doffing.grade`

Urdu help (app se): کپڑے کا درجہ (گریڈ)

|  |  |
|---|---|
| Maqsad | Kapre ka quality grade |
| Input type | ref |
| Source | Needs Verification (list: list:grade) |
| Zaroori? | Yes |
| Default | grade_a |
| Editable | Needs Verification |
| Options | A, B, Rag, Fent |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['grade']`, doc_type `doffing` (Inferred) |

##### `doffing.fault_notes`

Urdu help (app se): کپڑے میں نظر آنے والے نقص

|  |  |
|---|---|
| Maqsad | Kapre mein nazar aaye faults |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['fault_notes']`, doc_type `doffing` (Inferred) |

##### `doffing.weight_kg`

Urdu help (app se): تھان کا وزن، کلوگرام

|  |  |
|---|---|
| Maqsad | Than ka wazan kg mein |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['weight_kg']`, doc_type `doffing` (Inferred) |

##### `doffing.measured_gsm`

Urdu help (app se): جی ایس ایم: ایک مربع میٹر کا وزن گرام میں

|  |  |
|---|---|
| Maqsad | Grams fi square meter |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `doffing.cost`

Urdu help (app se): اس تھان کی لاگت

|  |  |
|---|---|
| Maqsad | Is than ki cost |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Monthly cost sheet se |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `doffing.split_method`

Urdu help (app se): تھان کاریگروں میں کیسے بانٹا جائے

|  |  |
|---|---|
| Maqsad | Than weavers mein kaise taqseem hota hai |
| Input type | choice |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | By shift meters, Equal, Manual % |
| Formula | Pichle doff ke baad shift meters se, barabar, ya likha hua % |
| Kahan use hota hai | — |
| Database mapping | `document.data['split_method']`, doc_type `doffing` (Inferred) |

##### `doffing.shares`

Urdu help (app se): اس تھان میں ہر کاریگر کا حصہ، فیصد میں

|  |  |
|---|---|
| Maqsad | Is than mein har worker ka hissa, percent mein |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Total 100% hona chahiye |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `doffing.split_text`

Urdu help (app se): اس تھان کے لیے استعمال ہونے والے حصے

|  |  |
|---|---|
| Maqsad | Is than ke liye istemal shares |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `doffing.split_reason`

Urdu help (app se): کسی کاریگر کا حصہ 0 کیوں ہے

|  |  |
|---|---|
| Maqsad | Worker ka hissa 0 kyun hai |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['split_reason']`, doc_type `doffing` (Inferred) |

##### `doffing.employee_id`

Urdu help (app se): اس تھان میں حصہ دار کاریگر

|  |  |
|---|---|
| Maqsad | Worker jo is than mein hissedar hai |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `employee_id` (Inferred) |

##### `doffing.pct`

Urdu help (app se): تھان میں حصہ، فیصد

|  |  |
|---|---|
| Maqsad | Than ka hissa, percent mein |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `pct` (Inferred) |

### 4.9 Loom Status Board

**Kahan se kholen (Navigation path):** Operations → Loom Status Board · **Status:** In Progress

#### 1. Business Purpose (maqsad)
Har loom ek nazar mein dikhata hai aur record karta hai ke loom kab band hua, repair par gaya ya dobara chala.

##### Asal zindagi mein maqsad
Supervisor ko ek nazar mein dekhna hota hai kaunse looms chal rahe hain, kaunse khare hain aur kyun. Har rukawat
waqt aur wajah ke saath likhne se downtime napa ja sakta hai.

#### 2. UI Overview (screen ka taaruf)
Loom tiles ka board, buttons **Stopped**, **Repair**, **Running**, **Beam Transfer**, **Bana Issue to Loom**, aur
history ke sath status form.

![Board](screenshots/loom_status_data.png)

##### Board
Har loom ki ek tile us ke beam aur state ke saath; status buttons chuni hui tile par chalte hain; form aur history
board ke saath.

#### 3. Field-by-Field Explanation (har field)
| Field | Rules |
|---|---|
| Date | Sahi date |
| Time | HH:MM |
| Loom | Zaroori |
| State | Running, Stopped, Repair |
| Stop Reason | List se; Running par nahi |
| Notes | Text |

##### Dhyan wale fields
**Time** woh waqt hai jab badlao asal mein hua, HH:MM mein. Downtime isi se napa jata hai. **Stop Reason** Stopped
aur Repair ke liye zaroori hai, Running ke liye istemal nahi hota.

#### 4. Buttons and Actions (buttons aur kaam)
Line grid nahi. [S]

| Button | Asar |
|---|---|
| Stopped / Repair / Running | Chune loom ke liye us state ke saath status form |
| Beam Transfer | Loom ka transfer form |
| Bana Issue to Loom | Weft issue form |
| Save | Status record save |
| Cancel entry | Downtime hisaab se nikalta hai; record rehta hai |

#### 5. Step-by-Step Workflow (qadam ba qadam)
Loom tile chunen, Stopped, Repair ya Running dabayen, date, time aur reason dekhen, Save. Beam Transfer aur Bana Issue
chune hue loom ka form kholte hain.

##### Walk-through [R]
1. Loom tile par click. 2. **Repair** dabayein. 3. Date check, 09:30 likhein, "Power cut" chunein. 4. **Save**
(LS-0001).
5. Theek hone par **Running**, waqt likhein, Save: ab downtime minutes pakke ho gaye.

#### 6. Business Logic (kaam ke rules)
Stock ya paisa post nahi hota. Downtime Stopped ya Repair record se us loom ke agle record tak ginti hai. Repair wale
loom par beam nahi charh sakta (load ya transfer).

Runtime [R]: Repair record LS-0001, time 09:30, reason Power cut ke sath save hua.

#### 7. Calculations and Validations (hisaab aur checks)
| Hisaab ya check | Rule |
|---|---|
| Downtime | Stopped ya Repair record se loom ke agle record tak; tab tak "still open" |
| Time format | `time: enter the time as HH:MM` |
| State | Running, Stopped ya Repair |
| Reason | Running na ho to Stop Reason list se |

#### 8. Data Flow (data kahan jata hai)
Screen form → `DocumentService.save` (permission, switch, locks) → us type ka `build` (validation aur hisaab) → ek hi SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` server par sab kuch dobara check karta hai.

| Entry type | Server function | Server par likhi jane wali tables |
|---|---|---|
| `loom_state` | `private.doc_loom_state` `supabase/migrations/20270136000000_loom_status_form.sql:29` | koi nahi: sirf `document` row save hoti hai |

Sirf `document` row aur upload queue. Na stock, na paisa, na earnings.

#### 9. Technical Mapping (code se taluq)
`ui/pages/loom_board.py`, `loom_status.py`; `services/ops/weaving.py` (`LoomState`), `services/ops/queries.py`
(`loom_board`, `downtime`); server `private.doc_loom_state`. Permission `operations.loom_status`.

**Field se save hone wali value** (source se generate; dash ka matlab koi local view yeh key nahi parhta):

| Entry type | Screen field | Save hone wali key | Local view columns | Status |
|---|---|---|---|---|
| `loom_state` | Date | `date` | - | Confirmed from source |
| `loom_state` | Time | `time` | - | Confirmed from source |
| `loom_state` | Loom | `loom_id` | - | Confirmed from source |
| `loom_state` | Status | `state` | - | Confirmed from source |
| `loom_state` | Reason (not for Running) | `stop_reason` | - | Confirmed from source |
| `loom_state` | Notes | `notes` | - | Confirmed from source |

#### 10. Module Dependencies (doosre modules se taluq)
Looms, loads, stop reasons leta hai. Beam Loading, Beam Transfer, production warnings, downtime report par asar.

#### 11. Error Handling (errors)
| Halat | Nateeja |
|---|---|
| Time `9am` [R] | `time: enter the time as HH:MM` |
| Stopped/Repair bina reason [S] | `stop_reason must be one of ...` |

#### 12. Edge Cases (khaas halaat)
| Edge case | Kya hota hai | Evidence |
|---|---|---|
| Loom Repair mein | Us par load aur transfer refuse; production entry warning | [S] |
| Loom Stopped | Beam phir bhi load ho sakta hai | [S] |
| Purane build ka record bina time ya reason | Sync Conflicts mein | [S] |

#### 13. Testing Scenarios (test ke tareeqe)
Repair mark karke beam load (refuse); Running mark karke downtime minutes dekhen; khuli entry "still open" dikhaye.

#### 14. Known Issues (maloom masail)
Bohat looms aur do beams ke saath board tiles aankh se check nahi hui; history paged nahi (project status file).

#### 15. Change-Impact Analysis (badlao ka asar)
State ke naam beam rules, weaving checks aur server mein use hote hain; nayi state teeno mein jorni hogi.

#### 16. Verification Status (kya verify hua)
**Needs Verification [NV]. Abhi check nahi hua:** Zyada loom aur do beam ke sath tile layout; history paging (project status ke mutabiq nahi hai); server upload.

| Cheez | Haalat |
|---|---|
| Source parha | Haan [S] |
| Local database par chalaya | Repair record, ghalat time [R] |
| Bare scale par board layout, server | Verify nahi hua |
| Fully Verified | **Nahi** |

#### Tab: Board

![Loom Status Board Board](screenshots/operations_loom_status_0.png)

| No | Screen |
|---|---|
| 1 | Stopped |
| 2 | Repair |
| 3 | Running |
| 4 | Beam Transfer |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Beam Transfer | Needs Verification | Needs Verification |
| Repair | Needs Verification | Needs Verification |
| Running | Needs Verification | Needs Verification |
| Stopped | Needs Verification | Needs Verification |

#### Tab: Loom Status

![Loom Status Board Loom Status](screenshots/operations_loom_status_1.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | time |
| 9 | loom_id |
| 10 | state |
| 11 | stop_reason |
| 12 | notes |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `loom_state.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `loom_state.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `loom_state` (Inferred) |

##### `loom_state.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `loom_state.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `loom_state.loom_id`

Urdu help (app se): لوم

|  |  |
|---|---|
| Maqsad | Loom number |
| Input type | ref |
| Source | Needs Verification (list: looms) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['loom_id']`, doc_type `loom_state` (Inferred) |

##### `loom_state.state`

Urdu help (app se): لوم اس وقت کس حالت میں ہے

|  |  |
|---|---|
| Maqsad | Loom abhi kya kar raha hai |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Stopped, Repair, Running |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['state']`, doc_type `loom_state` (Inferred) |

##### `loom_state.time`

Urdu help (app se): حالت بدلنے کا وقت

|  |  |
|---|---|
| Maqsad | Status badalne ka waqt |
| Input type | time |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['time']`, doc_type `loom_state` (Inferred) |

##### `loom_state.stop_reason`

Urdu help (app se): لوم رکنے کی وجہ

|  |  |
|---|---|
| Maqsad | Loom band hone ki wajah |
| Input type | ref |
| Source | Needs Verification (list: list:stop_reason) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Warp break, Weft break, Beam change, Power cut, No weaver, Mechanical, Air pressure, Other |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['stop_reason']`, doc_type `loom_state` (Inferred) |

##### `loom_state.notes`

Urdu help (app se): کوئی بھی یادداشت جو رکھنی ہو

|  |  |
|---|---|
| Maqsad | Koi bhi note jo aap rakhna chahen |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['notes']`, doc_type `loom_state` (Inferred) |

### 4.10 Job Work Orders

**Kahan se kholen (Navigation path):** Operations → Job Work Orders · **Status:** In Progress

#### 1. Business Purpose (maqsad)
Us client ka order jo yarn khud deta hai aur bunai ki ujrat deta hai. Client ka yarn, beam, kapra aur wapsi sab is se
jurte hain.

##### Asal zindagi mein maqsad
Bohat bunai doosron ke liye hoti hai: client yarn bhejta hai, factory fee par bunti hai. Order muahida hai aur woh
folder jo client ka maal delivery ya wapsi tak hamare maal se alag rakhta hai.

#### 2. UI Overview (screen ka taaruf)
List aur form; saved order par **Return yarn to client** aata hai.

![Data ke sath](screenshots/job_work_orders_data.png)
![Detail View](screenshots/job_work_orders_detail.png)
![Dropdown](screenshots/job_work_orders_dropdown.png)
![Return yarn to client](screenshots/client_return_form.png)

##### Screen ke hisse
Status wali order list; order form; saved order par **Return yarn to client**.

#### 3. Field-by-Field Explanation (har field)
| Field | Kaise bharta hai | Rules |
|---|---|---|
| Date | Haath se | Sahi date |
| Client | Dropdown | Job Work Client |
| Quality | Dropdown | Zaroori |
| Meters Ordered | Haath se | 0 se zyada |
| Conversion Rate | Haath se | 0 ya zyada |
| Basis | Per pick per meter, per pick per yard, ya per meter; default setting se | |
| Allowed Wastage % | Haath se; khali = setting | 0 ya zyada |
| Processing by us allowed? | Checkbox | Off ho to Process Issue band |
| Closed | Checkbox | Sirf jab kuch baqi na ho |
| Notes | Text | |
| Return form: yarn lot, Pounds, reason | | Is order ka lot; Pounds stock se zyada nahi; reason zaroori |

##### Dhyan wale fields
- **Conversion Rate** aur **Basis** mil kar delivery bill tay karte hain. Per-pick rate quality ke PPI se zarb hota
  hai; per-meter nahi.
- **Allowed Wastage %** woh nuqsan hai jo client qabool karta hai.
- Client ka kapra print ya pack bhejne se pehle **Processing by us allowed?** tick hona chahiye.
- **Closed** sirf tab jab client ka kuch na bacha ho.

#### 4. Buttons and Actions (buttons aur kaam)
Line grid nahi. [S]

| Control | Natija |
|---|---|
| Save | Order banata ya badalta hai (istemal mein hote hue bhi) |
| Return yarn to client | Is order ka return form |
| Cancel entry | Doosri entries order istemal kar lein to inkaar |
| New | Khali form |

#### 5. Step-by-Step Workflow (qadam ba qadam)
Order banayen; Bora Entry se client yarn lein (Owner = Client, yeh order); sizing, bunai, doffing; Sales se delivery;
bacha yarn wapas; Closed tick.

##### Walk-through [R]
**Maqsad:** client ke liye 0.45 par 1,000 m bunna.

1. New; client aur quality, meters 1000, rate 0.45, basis. Save (JW-001).
2. Yarn aane par: Owner = Client aur is order ke saath Bora Entry.
3. Sizing ya beams, load, bunai, doff: sab client ka rehta hai.
4. Bill Job Work Delivery (Sales) se.
5. Bacha yarn wapas: order kholein, Return yarn to client, lot, Pounds, reason (100 Pounds se CYR-001 bana).
6. Kuch na bache to **Closed** tick.

#### 6. Business Logic (kaam ke rules)
Order khud koi stock ya paisa post nahi karta. Status Open, Partly delivered, Delivered ya Closed. Yarn ya kapra record
hone ke baad Client aur Quality nahi badalte. Use hone ke dauran bhi order edit ho sakta hai. Band karne ke liye client
ka yarn zero aur bina-delivery kapra zero ho. Band order mein kuch aur nahi jata.

Runtime [R]: order JW-001 (1000 m, 0.45); 500 Pounds client yarn bina bill aaya; close refuse; 100 Pounds wapas (CYR-001,
Tana store −100).

#### 7. Calculations and Validations (hisaab aur checks)
| Value ya check | Rule |
|---|---|
| Status | Closed; warna delivered meters order tak pohanchen to Delivered; Partly delivered; Open |
| Wastage default | Setting `wastage_pct` |
| Basis default | `pick_` + setting `pick_rate_unit` |
| Istemal ke baad client fix | `party_id: yarn or cloth is already recorded on this order` |
| Khali hone par hi band | `closed: the order still holds <n> lbs of the client's yarn and <m> m of cloth not delivered` |
| Return | `lot_id: choose a yarn lot of this Job Work Order`; `lbs: only <n> lbs of lot <no> are in store`; reason zaroori |

#### 8. Data Flow (data kahan jata hai)
Screen form → `DocumentService.save` (permission, switch, locks) → us type ka `build` (validation aur hisaab) → ek hi SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` server par sab kuch dobara check karta hai.

| Entry type | Server function | Server par likhi jane wali tables |
|---|---|---|
| `job_order` | `private.doc_job_order` `supabase/migrations/20270127000000_job_work_v3.sql:59` | koi nahi: sirf `document` row save hoti hai |
| `client_yarn_return` | `private.doc_client_yarn_return` `supabase/migrations/20270159000000_client_return_integrity.sql:60` | `stock_movement` (via `post_movement`) |

Order sirf apni `document` row save karta hai (view `job_order`). Return entry store se client ki malkiyat mein ek
stock movement bahar post karti hai.

#### 9. Technical Mapping (code se taluq)
`SPECS["job_order"]`, `JobOrderPage`, `ClientReturnPage`; `services/ops/weaving.py` (`JobOrder`),
`services/ops/client_return.py`; server `private.doc_job_order`, `doc_client_yarn_return`; view `job_order`.
Permission `operations.job_work_orders`; switch `job_work`.

**Field se save hone wali value** (source se generate; dash ka matlab koi local view yeh key nahi parhta):

| Entry type | Screen field | Save hone wali key | Local view columns | Status |
|---|---|---|---|---|
| `job_order` | Date | `date` | - | Confirmed from source |
| `job_order` | Client | `party_id` | - | Confirmed from source |
| `job_order` | Quality | `quality_id` | `job_order.quality_id` | Confirmed from source |
| `job_order` | Meters Ordered | `meters` | `job_order.meters` | Confirmed from source |
| `job_order` | Conversion Rate | `rate` | `job_order.rate` | Confirmed from source |
| `job_order` | Basis | `rate_basis` | - | Confirmed from source |
| `job_order` | Allowed Wastage % | `wastage_pct` | `job_order.wastage_pct` | Confirmed from source |
| `job_order` | Processing by us allowed? | `processing_allowed` | - | Confirmed from source |
| `job_order` | Closed | `closed` | - | Confirmed from source |
| `job_order` | Notes | `notes` | - | Confirmed from source |
| `client_yarn_return` | Date | `date` | - | Confirmed from source |
| `client_yarn_return` | Job Work Order | `order_id` | - | Confirmed from source |
| `client_yarn_return` | Lot | `lot_id` | - | Confirmed from source |
| `client_yarn_return` | Pounds Returned | `lbs` | - | Confirmed from source |
| `client_yarn_return` | Reason | `return_reason` | - | Confirmed from source |
| `client_yarn_return` | Vehicle No | `vehicle_no` | - | Confirmed from source |

#### 10. Module Dependencies (doosre modules se taluq)
Parties, Quality leta hai. Bora Entry, Sizing, Direct Beam Receipt, delivery aur Processing ise use karte hain.

#### 11. Error Handling (errors)
| Halat | Nateeja |
|---|---|
| Yarn baqi hote close [R] | `the order still holds 500.00 lbs of the client's yarn and 0 m of cloth not delivered` |
| Bina reason wapsi [R] | `return_reason: required` |
| Use ke baad client badalna [S] | `yarn or cloth is already recorded on this order` |
| Band order par entry [S] | `<order> is closed` |

#### 12. Edge Cases (khaas halaat)
| Edge case | Kya hota hai | Evidence |
|---|---|---|
| Processing allowed nahi | Is order ke kapre ka Process Issue refuse | [S] |
| Job work off | Order offer nahi hota; data mehfooz | [S] |
| Order closed | Baad ki entries jo is ka naam lein refuse | [S] |

#### 13. Testing Scenarios (test ke tareeqe)
Order banayen, yarn lein, close (refuse), yarn wapas, close, us par nayi Bora Entry (refuse).

#### 14. Known Issues (maloom masail)
Koi defect nahi mila. Har basis ki delivery billing Sales module mein likhi jayegi, abhi nahi likhi.

#### 15. Change-Impact Analysis (badlao ka asar)
Rate basis se job-work delivery ki billing chalti hai. `processing_allowed` processing rokta hai. Reconciliation queries
order ka naam lene wali har entry parhti hain.

#### 16. Verification Status (kya verify hua)
**Needs Verification [NV]. Abhi check nahi hua:** Har basis par delivery billing (Sales module); delivery ke baad status chala kar; server upload.

| Cheez | Haalat |
|---|---|
| Source parha | Haan [S] |
| Local database par chalaya | Order, client yarn andar, close inkaar, return [R] |
| Delivery ke status, server | Verify nahi hua |
| Fully Verified | **Nahi** |

![Job Work Orders ](screenshots/operations_job_work_orders_0.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | party_id |
| 9 | quality_id |
| 10 | meters |
| 11 | rate |
| 12 | rate_basis |
| 13 | wastage_pct |
| 14 | processing_allowed |
| 15 | closed |
| 16 | notes |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `job_order.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `job_order.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `job_order` (Inferred) |

##### `job_order.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `job_order.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `job_order.party_id`

Urdu help (app se): کپڑا بُنوانے والا گاہک

|  |  |
|---|---|
| Maqsad | Client jo kapra bunwana chahta hai |
| Input type | ref |
| Source | Needs Verification (list: clients) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['party_id']`, doc_type `job_order` (Inferred) |

##### `job_order.quality_id`

Urdu help (app se): کپڑے کی کوالٹی (ترکیب)

|  |  |
|---|---|
| Maqsad | Kapre ki quality (recipe) |
| Input type | ref |
| Source | Needs Verification (list: qualities) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['quality_id']`, doc_type `job_order` (Inferred) |

##### `job_order.meters`

Urdu help (app se): آرڈر کیا گیا کپڑا، میٹر

|  |  |
|---|---|
| Maqsad | Order kiya kapra, meters mein |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['meters']`, doc_type `job_order` (Inferred) |

##### `job_order.rate`

Urdu help (app se): گاہک سے طے شدہ بُنائی کی اجرت

|  |  |
|---|---|
| Maqsad | Client ke saath tay shuda weaving fee |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['rate']`, doc_type `job_order` (Inferred) |

##### `job_order.rate_basis`

Urdu help (app se): اجرت فی پک ہے یا فی میٹر

|  |  |
|---|---|
| Maqsad | Fee fi pick hai ya fi meter |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | setting_pick_rate_unit |
| Editable | Needs Verification |
| Options | Per pick per meter, Per pick per yard, Per meter |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['rate_basis']`, doc_type `job_order` (Inferred) |

##### `job_order.wastage_pct`

Urdu help (app se): گاہک کی طرف سے منظور شدہ دھاگے کا ضیاع

|  |  |
|---|---|
| Maqsad | Client kitni yarn wastage allow karta hai |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | setting_wastage_pct |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['wastage_pct']`, doc_type `job_order` (Inferred) |

##### `job_order.processing_allowed`

Urdu help (app se): کیا ہم اس گاہک کا کپڑا پرنٹ یا پیک کر سکتے ہیں

|  |  |
|---|---|
| Maqsad | Kya hum is client ka kapra print ya pack kar sakte hain |
| Input type | check |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['processing_allowed']`, doc_type `job_order` (Inferred) |

##### `job_order.closed`

Urdu help (app se): آرڈر مکمل ہونے پر نشان لگائیں

|  |  |
|---|---|
| Maqsad | Order khatam hone par tick karein |
| Input type | check |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['closed']`, doc_type `job_order` (Inferred) |

##### `job_order.notes`

Urdu help (app se): کوئی بھی یادداشت جو رکھنی ہو

|  |  |
|---|---|
| Maqsad | Koi bhi note jo aap rakhna chahen |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['notes']`, doc_type `job_order` (Inferred) |


## 5. Processing

**Saboot ke tags:** [R] aarzi database par chala kar dekha (`tools/docs_processing.py`), [S] source code mein parha,
[U] screen par dekha, [NV] Needs Verification.

#### Module ka taaruf
Processing grey kapre ko printed ya packed kapra banata hai, bahar ke processor par ya factory ke andar.

```mermaid
flowchart LR
  G[Grey thans] --> PI[Send for Processing] --> PR[Receive from Processing] --> PL[Printed or packed lots]
  G --> IP[In-house Packing] --> PK[Packed lots and fents]
  PL --> IP
  PK --> UP[Unpack / Re-process]
  PI -.still out.-> SP[Stock at Processors]
```

Save, edit, cancel aur sync Operations wale tareeqe se chalte hain. `processing` switch poora module chhupata hai;
`in_house_packing` sirf In-house Packing. [S]

<!-- module-extension -->

#### Is module ke submodules
| Submodule | Kis kaam ka | Kahan se leta hai | Kahan deta hai |
|---|---|---|---|
| Send for Processing | Kapra printer ya packer ko | Cloth Stock | Receive, Stock at Processors |
| Receive from Processing | Lots wapas, loss, bill, claim | Send for Processing | Cloth Stock, payables |
| In-house Packing | Factory mein pieces pack | Cloth Stock | Packed lots, wages |
| Unpack / Re-process | Packed maal kholna | Packed lots | Cloth Stock |
| Stock at Processors | Har processor ke paas kya hai | Send and Receive | Statement |

#### Kaun kya kar sakta hai (built-in roles)
| Owner | Manager | Accountant | Viewer |
|---|---|---|---|
| Add, view, edit, cancel | Add, view | View | View |

Is module ke har submenu par lagta hai (`domain/permissions.py`) [S]. Owner inhein badal sakta hai. Sirf Owner ki screens chalayi gayin [R].

#### Defect register (27-12-2026)

Open defects. Application code mein koi tabdeeli nahi ki gayi.

##### unpack

**Defect P1: processed lot number ke bajaye internal ID dikhta hai**

| Item | Tafseel |
|---|---|
| Actual behaviour | Summary row *Packed Lot* mein `b249d548-ce64-49ff-9cee-a65906ff8f24` jaisa ID; Lines tab ke *Sources* column mein `packed_lot_id: <ID>`. |
| Expected nateeja (matlooba nateeja, confirm shuda business rule nahi) | Dono jagah packed lot number, misaal PK-0001. |
| Dobara paida karne ke steps | 1. Unpack / Re-process: koi packed lot kholein aur save karein. 2. List mein entry par click karein. 3. Summary aur Lines parhein. |
| Jin views par asar | Unpack Detail View: Summary aur Lines. |
| User par asar | User un jaghon se nahi parh sakta ke kaunsa lot khola gaya. Summary mein *Lot no* row mein number bhi hai. Print / PDF: check nahi hua. |
| Technical wajah | `services/detail_service.py`: naam wali list `_NAMED` mein `processed_lot` nahi, is liye `_name` ID ko waise hi lautata hai. Line tabs mein nested value apni stored key (`packed_lot_id`, `printed_lot_id`) ke saath chhapti hai. |
| Source ka saboot | `services/detail_service.py` mein `_NAMED`, `_name`, `_text`, `_document`; `migrations/0055_opening_stock.sql` mein view `processed_lot`. |
| Database relationship | Stored ID (`lot_id`, `processed_lot_id`, ya `sources` ke andar `packed_lot_id` / `printed_lot_id`) `processed_lot.id` ki taraf ishara karta hai; number `processed_lot.lot_no` hai. |
| Code change chahiye | Haan, sirf display mein. Test ke taur par `processed_lot` memory mein list mein add kiya: Unpack, In-house Packing aur Stock Adjustment wale masle ghayab ho gaye. Is tabdeeli ke saath hidden-field rules test nahi hue. Koi file nahi badli. Line tab ke key naam phir bhi rahenge. |
| Verification status | [R] throwaway databases par Detail View banaya, working tree; Unpack last commit par bhi. [S] |

![P1](screenshots/unpack_detail.png)

##### inhouse_packing

**Defect P1: processed lot number ke bajaye internal ID dikhta hai**

| Item | Tafseel |
|---|---|
| Actual behaviour | Lines tab ke *Sources* column mein `printed_lot_id: <ID> · meters: 200`. |
| Expected nateeja (matlooba nateeja, confirm shuda business rule nahi) | Printed lot number, misaal PL-0001, parhne layak label ke saath. |
| Dobara paida karne ke steps | 1. In-house Packing: printed lot pack karke save karein. 2. Entry par click karein. 3. Lines tab kholein. |
| Jin views par asar | In-house Packing Detail View: Lines. |
| User par asar | Us column se packed lot ka source lot nahi parha ja sakta. Print / PDF: check nahi hua. |
| Technical wajah | `services/detail_service.py`: naam wali list `_NAMED` mein `processed_lot` nahi, is liye `_name` ID ko waise hi lautata hai. Line tabs mein nested value apni stored key (`packed_lot_id`, `printed_lot_id`) ke saath chhapti hai. |
| Source ka saboot | `services/detail_service.py` mein `_NAMED`, `_name`, `_text`, `_document`; `migrations/0055_opening_stock.sql` mein view `processed_lot`. |
| Database relationship | Stored ID (`lot_id`, `processed_lot_id`, ya `sources` ke andar `packed_lot_id` / `printed_lot_id`) `processed_lot.id` ki taraf ishara karta hai; number `processed_lot.lot_no` hai. |
| Code change chahiye | Haan, sirf display mein. Test ke taur par `processed_lot` memory mein list mein add kiya: Unpack, In-house Packing aur Stock Adjustment wale masle ghayab ho gaye. Is tabdeeli ke saath hidden-field rules test nahi hue. Koi file nahi badli. Line tab ke key naam phir bhi rahenge. |
| Verification status | [R] throwaway databases par Detail View banaya, working tree; Unpack last commit par bhi. [S] |

**Documented modules ke bahar bhi dekha [R]:** Sales Invoice, Lines, *Item* mein `grey|<ID>`; Dispatch Gatepass, Lines, *Item Waiting* mein `<ID>|packed_lot_id|<ID>`. Wajah check nahi hui. Sales abhi document nahi hua.

### 5.1 Send for Processing

**Kahan se kholen (Navigation path):** Processing → Send for Processing · **Status:** In Progress

#### 1. Business Purpose (maqsad)
Printer ya packer ko jane wala kapra record karta hai, taake pata rahe har processor ke paas kya hai aur charge kitna
banna chahiye.

##### Asal zindagi mein maqsad
Grey kapra printer ya packer ke paas jata hai. Wahan hote hue bhi woh factory (ya client) ki malkiyat rehta hai.
Record na ho to koi saabit nahi kar sakta ke processor ke paas kitna hai ya us ka bill kitna hona chahiye.

#### 2. UI Overview (screen ka taaruf)
Baayen list; daayen kapre ki grid wala form. Buttons **Pick cloth...** (tick-list popup "Pick cloth to send",
OK/Cancel), Add line, Remove line, Save, New, Cancel entry, aur saved entry par **Print challan**. Form ke neeche
"Grey stock before: N thans · after: N thans" likha aata hai.

![Data ke sath](screenshots/process_issue_data.png)
![Detail View](screenshots/process_issue_detail.png)
![Dropdown](screenshots/process_issue_dropdown.png)
![Pick cloth](screenshots/process_issue_pick_cloth.png)

##### Screen ke hisse
| Hissa | Kis kaam ka |
|---|---|
| Saved list | Issues, Open, Partly received ya Closed status ke saath |
| Header | Process, processor, design, rate, dates, transport |
| Cloth grid | Is lorry par thans ya printed lots |
| Totals line aur calculated rows | Meters, cost sent, expected charge, grey stock pehle aur baad |

#### 3. Field-by-Field Explanation (har field)
| Field | Kaise bharta hai | Rules | Kahan kaam aata hai |
|---|---|---|---|
| Date | Haath se | Kapra banne se pehle nahi | Ageing |
| Process | Dropdown | Zaroori | Allowed stages, loss %, charge basis, din |
| Processor | Dropdown | Processor role | Bill, stock kis ke paas |
| Design, Colour Way | Ikhtiyari | Design usi process ka ho | Lot ki pehchan |
| Output Spec (packing) | Ikhtiyari | Packing spec | Piece length |
| Rate | Haath se; khali = is party aur process ka aakhri rate, warna design ka standard rate | | Andazan charge |
| Charge Basis | Per meter sent / per meter received / per piece / Lump sum; default process se | | Bill |
| Expected Back | Ikhtiyari; khali = date + process ke normal din | Date se pehle nahi | Follow-up |
| Vehicle No, Driver, Notes | Haath se | Text | Challan |
| Than / Lot | Line dropdown | Stock mein ho, repeat nahi, ek owner | Stock |
| Meters (blank = all) | Line | Stock se zyada nahi; grey than poora jata hai | Stock |
| Stage, Grade | Khud | | Sirf dikhane ko |

Calculate hone wale: Thans, Printed Lots, Meters Sent, Cost Sent (Rs), Expected charge from / to.

##### Dhyan wale fields
- **Process** pehle chunein: yeh tay karta hai kaunsa cloth stage chuna ja sakta hai aur allowed loss kitna hai.
- **Rate** is processor aur process ke pichle rate se bharta hai. Check karein: receipt isi se bill banati hai.
- **Charge Basis** tay karta hai rate kis se zarb ho: bheje meters, mile meters, pieces, ya ek lump sum.
- Line ka **Meters** sab bhejne ke liye khali chhora ja sakta hai. Grey than hamesha poora jata hai.

#### 4. Buttons and Actions (buttons aur kaam)
Har than ya printed lot ki ek line `document.data.lines[]` mein. Sab lines ka owner ek hona chahiye.

| Button | Natija |
|---|---|
| Pick cloth... | Ek saath kai items tick karein; OK se lines banti hain |
| Add line / Remove line | Fi line ek cloth item |
| Save | Kapra At processor mein |
| Print challan | Delivery kaghaz, bina rate ya amount |
| Cancel entry | Kapra wapas; receipt ban chuki ho to inkaar |

#### 5. Step-by-Step Workflow (qadam ba qadam)
Process aur Processor chunen, Pick cloth ya lines, rate dekhen, Save, Print challan.

##### Walk-through [R]
1. New; Process, phir Processor chunein.
2. **Pick cloth...**, paanch thans tick, OK.
3. Rate 30 aur basis check; vehicle aur driver likhein.
4. Meters Sent 500 aur Expected charge 14,100 se 15,000 parhein.
5. Save, phir **Print challan**.

Save ke baad: Grey cloth −500 m; At processor +500 m; issue status Open; abhi kuch dena nahi.

#### 6. Business Logic (kaam ke rules)
- Stock Grey cloth ya Printed se **At processor** mein jata hai, processor aur issue ke sath.
- Andazan charge allowed loss se zero loss tak ki range hai. Per piece ke liye packing spec zaroori.
- Client ka kapra sirf tab jab us ka Job Work Order processing allow kare aur khula ho.
- Is processor ke paas `processing_alert_days` (15) se purana kapra ho to warning.
- Status: Open, Partly received, Closed. Paisa post nahi hota.

Runtime [R]: 100 m ke paanch than, rate 30 per meter received → Grey −500, At processor +500, andaza 14,100 se 15,000.

#### 7. Calculations and Validations (hisaab aur checks)
##### Hisaab
| Value | Formula |
|---|---|
| Meters Sent | Line meters ka jama |
| Cost Sent | Lines ki cloth cost ka jama; koi cost na maloom ho to khali |
| Expected charge to | Bina loss Rate × quantity |
| Expected charge from | Allowed loss ke baad Rate × quantity |
| Expected Back | Khali ho to Date + process ke normal din |

##### Saare checks (source: `ProcessIssue.build`)
| Check | Message |
|---|---|
| Design isi process ka | `design_id: is a design of another process` |
| Dates | `expected_back: is before the date sent`; `date: is before <no> was made` |
| Kapra chuna, ek baar | `lines: choose the cloth to send`; `item_id: is on the list twice` |
| Stage allowed | `<no>: this process does not take <stage> cloth` |
| Stock | `<no> is not in stock`; `meters: <no> has only <n> m` |
| Grey than poora | `<no> is sent whole: split the than first (Than Tools)` |
| Client ki ijazat | `<no>: its Job Work Order does not allow processing` |
| Ek owner | `lines: one entry sends the cloth of one owner` |
| Warning | `this processor still holds cloth older than <n> days: ...` |

#### 8. Data Flow (data kahan jata hai)
Screen form → `DocumentService.save` (permission, switch, locks) → us type ka `build` (validation aur hisaab) → ek hi SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` server par sab kuch dobara check karta hai.

| Entry type | Server function | Server par likhi jane wali tables |
|---|---|---|
| `process_issue` | `private.doc_process_issue` `supabase/migrations/20270160000000_processing.sql:65` | `stock_movement` (via `post_movement`) |

Har line ki do movements: Grey cloth ya Printed se bahar, At processor mein andar (processor aur issue ke tag ke
saath). Na bill, na ledger line.

#### 9. Technical Mapping (code se taluq)
`SPECS["process_issue"]`, `ProcessIssuePage`; `services/ops/processing.py` (`ProcessIssue`); server
`private.doc_process_issue`; tables `document`, `stock_movement`, `outbox`. Permission `processing.process_issue`.

Print challan verified [R]: PI-0001 ke PDF mein challan number, date, processor, process, design, paanch than quality,
grade aur meters ke sath, total 500, aur dastakhat ki lines hain. Rate ya raqam nahi.

**Field se save hone wali value** (source se generate; dash ka matlab koi local view yeh key nahi parhta):

| Entry type | Screen field | Save hone wali key | Local view columns | Status |
|---|---|---|---|---|
| `process_issue` | Date | `date` | - | Confirmed from source |
| `process_issue` | Process | `process_type_id` | - | Confirmed from source |
| `process_issue` | Processor | `party_id` | - | Confirmed from source |
| `process_issue` | Design | `design_id` | - | Confirmed from source |
| `process_issue` | Colour Way | `colour_way` | - | Confirmed from source |
| `process_issue` | Output Spec (packing) | `packing_spec_id` | - | Confirmed from source |
| `process_issue` | Rate | `rate` | - | Confirmed from source |
| `process_issue` | Charge Basis | `rate_basis` | - | Confirmed from source |
| `process_issue` | Expected Back | `expected_back` | - | Confirmed from source |
| `process_issue` | Vehicle No | `vehicle_no` | - | Confirmed from source |
| `process_issue` | Driver | `driver_name` | - | Confirmed from source |
| `process_issue` | Notes | `notes` | - | Confirmed from source |
| `process_issue` | Than / Lot (line) | `item_id` | - | Confirmed from source |
| `process_issue` | Meters (blank = all) (line) | `meters` | - | Confirmed from source |
| `process_issue` | Stage (line) | `stage` | - | Confirmed from source |
| `process_issue` | Grade (line) | `grade` | - | Confirmed from source |

#### 10. Module Dependencies (doosre modules se taluq)
Thans (Doffing), printed lots, Process Types, Designs, Packing Specs, Parties leta hai. Khula issue Receive from
Processing aur Stock at Processors ko deta hai.

#### 11. Error Handling (errors)
| Halat | Message |
|---|---|
| Koi line nahi | `lines: choose the cloth to send` |
| Than stock mein nahi | `item_id: TH-0001 is not in stock` |
| Grey than ka hissa | `TH-0006 is sent whole: split the than first (Than Tools)` |
| Wahi than do dafa | `item_id: is on the list twice` |
| Receipt ke baad cancel | `cannot change: already used by PR-P-0001, PR-P-0002` |

#### 12. Edge Cases (khaas halaat)
| Edge case | Kya hota hai | Evidence |
|---|---|---|
| Printed lot ka hissa bhejna | Ijazat | [S] |
| Ek owner ki mili-juli qualities | Ijazat; receipt poochhti hai kaunsi quality wapas aayi | [S] |
| PC ko rate nahi mila | Receipt par bill server nikalta hai | [S] |

#### 13. Testing Scenarios (test ke tareeqe)
Poore than bhejen; than ka hissa bhejne ki koshish; wahi than dobara; bina receipt issue cancel karke Grey stock dekhen.

#### 14. Known Issues (maloom masail)
Is screen mein koi defect nahi mila. Verify nahi: runtime par client cloth, kaghaz par printing.

#### 15. Change-Impact Analysis (badlao ka asar)
Receipts `lines`, `meters`, `rate`, `rate_basis`, `cost_sent`, `owner` parhti hain. Inhen badalne se loss, bill, claim,
lot cost aur server function par asar parta hai.

#### 16. Verification Status (kya verify hua)
**Needs Verification [NV]. Abhi check nahi hua:** Client kapre ke rules chala kar; asli printer par print; server upload; doosre roles screen par.

| Cheez | Haalat |
|---|---|
| Source parha | Haan [S] |
| Local database par chalaya | Bhejna, inkaar, cancel inkaar, challan PDF [R] |
| Server, doosre roles, asli printer | Verify nahi hua |
| Fully Verified | **Nahi** |

![Send for Processing ](screenshots/processing_process_issue_0.png)

| No | Screen |
|---|---|
| 1 | Add line |
| 2 | Remove line |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | process_type_id |
| 9 | party_id |
| 10 | design_id |
| 11 | colour_way |
| 12 | packing_spec_id |
| 13 | rate |
| 14 | rate_basis |
| 15 | expected_back |
| 16 | vehicle_no |
| 17 | driver_name |
| 18 | notes |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Add line | Grid mein ek khali line add karta hai. Grid ke neeche totals lines ke hisaab se badalte hain. | Only on Save |
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Pick cloth... | Needs Verification | Needs Verification |
| Print | List print karta hai. | No |
| Remove line | Selected line form se hata deta hai. | Only on Save |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `process_issue.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `process_issue.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `process_issue` (Inferred) |

##### `process_issue.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `process_issue.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `process_issue.process_type_id`

Urdu help (app se): کپڑا کس کام کے لیے بھیجا جا رہا ہے، مثلاً پرنٹنگ

|  |  |
|---|---|
| Maqsad | Process jis ke liye kapra bheja jata hai, maslan printing |
| Input type | ref |
| Source | Needs Verification (list: process_types) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Packing, Printing |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['process_type_id']`, doc_type `process_issue` (Inferred) |

##### `process_issue.party_id`

Urdu help (app se): پرنٹر یا پیکر جس کے پاس کپڑا جا رہا ہے

|  |  |
|---|---|
| Maqsad | Printer ya packer jis ke paas kapra jata hai |
| Input type | ref |
| Source | Needs Verification (list: processors) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['party_id']`, doc_type `process_issue` (Inferred) |

##### `process_issue.design_id`

Urdu help (app se): کون سا ڈیزائن پرنٹ ہوگا

|  |  |
|---|---|
| Maqsad | Print karne ka design ya print number |
| Input type | ref |
| Source | Needs Verification (list: designs) |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['design_id']`, doc_type `process_issue` (Inferred) |

##### `process_issue.colour_way`

Urdu help (app se): ڈیزائن کا رنگ

|  |  |
|---|---|
| Maqsad | Design ka colour way |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['colour_way']`, doc_type `process_issue` (Inferred) |

##### `process_issue.packing_spec_id`

Urdu help (app se): پیس کی لمبائی اور مطلوبہ پیکنگ

|  |  |
|---|---|
| Maqsad | Manga gaya piece length aur packing |
| Input type | ref |
| Source | Needs Verification (list: packing_specs) |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['packing_spec_id']`, doc_type `process_issue` (Inferred) |

##### `process_issue.item_id`

Urdu help (app se): بھیجا گیا تھان یا پرنٹ شدہ لاٹ

|  |  |
|---|---|
| Maqsad | Bheja gaya than ya printed lot |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `item_id` (Inferred) |

##### `process_issue.meters`

Urdu help (app se): بھیجے گئے میٹر؛ خالی ہو تو سارا اسٹاک جاتا ہے

|  |  |
|---|---|
| Maqsad | Bheje gaye meters; khali ho to stock mein jo hai sab |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | all_in_stock |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `meters` (Inferred) |

##### `process_issue.owner`

Urdu help (app se): کپڑا کس کا ہے: ہمارا یا جاب ورک گاہک کا

|  |  |
|---|---|
| Maqsad | Yeh kapra kis ka hai: hamara ya job-work client ka |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `process_issue.item_no`

Urdu help (app se): تھان یا لاٹ کا نمبر

|  |  |
|---|---|
| Maqsad | Than ya lot ka number |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `process_issue.stage`

Urdu help (app se): گرے یا پرنٹ شدہ کپڑا

|  |  |
|---|---|
| Maqsad | Grey ya printed kapra |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `stage` (Inferred) |

##### `process_issue.quality_id`

Urdu help (app se): کپڑے کی کوالٹی

|  |  |
|---|---|
| Maqsad | Kapre ki quality |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `process_issue.grade`

Urdu help (app se): کپڑے کا گریڈ

|  |  |
|---|---|
| Maqsad | Kapre ka grade |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `grade` (Inferred) |

##### `process_issue.cost`

Urdu help (app se): اس تھان یا لاٹ کی لاگت، اگر معلوم ہو

|  |  |
|---|---|
| Maqsad | Is than ya lot ki cost, jab maloom ho |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `process_issue.than_count`

Urdu help (app se): بھیجے گئے تھانوں کی تعداد

|  |  |
|---|---|
| Maqsad | Bheje gaye thans ki tadad |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | thans ki ginti |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `process_issue.lot_count`

Urdu help (app se): بھیجی گئی پرنٹ شدہ لاٹس کی تعداد

|  |  |
|---|---|
| Maqsad | Bheje gaye printed lots ki tadad |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | lots ki ginti |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `process_issue.cost_sent`

Urdu help (app se): بھیجے گئے سارے کپڑے کی لاگت؛ ہر چیز کی لاگت معلوم ہونے تک خالی

|  |  |
|---|---|
| Maqsad | Bheje gaye saare kapre ki cost; jab tak har item ki cost na ho khali |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | item costs ka total |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `process_issue.rate`

Urdu help (app se): طے شدہ پروسیسنگ ریٹ

|  |  |
|---|---|
| Maqsad | Tay shuda processing rate |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['rate']`, doc_type `process_issue` (Inferred) |

##### `process_issue.rate_basis`

Urdu help (app se): ریٹ کس حساب سے لگتا ہے

|  |  |
|---|---|
| Maqsad | Rate kis hisab se lagta hai |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | process_basis |
| Editable | Needs Verification |
| Options | Per meter received, Per meter sent, Per piece, Lump sum |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['rate_basis']`, doc_type `process_issue` (Inferred) |

##### `process_issue.expected_low`

Urdu help (app se): اجازت شدہ نقصان پر کم سے کم متوقع بل

|  |  |
|---|---|
| Maqsad | Allowed loss par kam se kam mutawaqqa charge |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | rate x allowed loss ke baad quantity |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `process_issue.expected_bill`

Urdu help (app se): بغیر نقصان کے زیادہ سے زیادہ متوقع بل

|  |  |
|---|---|
| Maqsad | Bina loss ke zyada se zyada charge |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | rate x quantity |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `process_issue.expected_back`

Urdu help (app se): کپڑا واپس آنے کی متوقع تاریخ

|  |  |
|---|---|
| Maqsad | Date jis tak kapra wapas aana chahiye |
| Input type | optional_date |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['expected_back']`, doc_type `process_issue` (Inferred) |

##### `process_issue.vehicle_no`

Urdu help (app se): کپڑا لے جانے والی گاڑی

|  |  |
|---|---|
| Maqsad | Kapra le jane wali gari |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['vehicle_no']`, doc_type `process_issue` (Inferred) |

##### `process_issue.driver_name`

Urdu help (app se): گاڑی کا ڈرائیور

|  |  |
|---|---|
| Maqsad | Gari ka driver |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['driver_name']`, doc_type `process_issue` (Inferred) |

##### `process_issue.notes`

Urdu help (app se): اس اندراج سے متعلق نوٹ

|  |  |
|---|---|
| Maqsad | Is entry ke bare mein koi note |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['notes']`, doc_type `process_issue` (Inferred) |

### 5.2 Receive from Processing

**Kahan se kholen (Navigation path):** Processing → Receive from Processing · **Status:** In Progress

#### 1. Business Purpose (maqsad)
Process hua kapra wapas leta hai, printed ya packed lot banata hai, processor ka charge aur loss ka claim record karta
hai.

##### Asal zindagi mein maqsad
Process hua kapra ek ya zyada lorry mein wapas aata hai: kuch achha, kuch rejected, kuch bina process, cut pieces
ke saath, aur jitna gaya tha us se chhota. Yeh entry is se bikne wale lots banati hai, loss naapti hai, aur
processor ka bill aur claim banati hai.

#### 2. UI Overview (screen ka taaruf)
List aur form; daayen Quality Info panel. Likhte waqt summary dikhati hai ke processor ke paas abhi kitna baqi hai.

![Data ke sath](screenshots/process_receipt_data.png)
![Detail View](screenshots/process_receipt_detail.png)
![Dropdown](screenshots/process_receipt_dropdown.png)

##### Screen ke hisse
| Hissa | Kis kaam ka |
|---|---|
| Saved list | Status wali receipts |
| Form, upar | Issue, quality, chaar quantities |
| Form, neeche | Close, claim, bill, due date, photo |
| Summary | Likhte waqt processor ke paas bacha |
| Quality Info panel | Aa rahi quality ki construction |

#### 3. Field-by-Field Explanation (har field)
| Field | Kaise bharta hai | Rules |
|---|---|---|
| Date | Haath se | Issue se pehle nahi |
| Against Issue | Khule issues ka dropdown | Zaroori, closed na ho |
| Quality | Dropdown | Zaroori jab ek se zyada quality baqi ho |
| Good Output, Rejected Output (m or pieces) | Haath se | Pieces wale process mein poore number |
| Returned Unprocessed (m) | Haath se | Baqi se zyada nahi |
| Fents / Cut Pieces (m) | Haath se | |
| Packing Spec (pieces) | Dropdown | Piece output ke liye zaroori |
| Close this issue | Checkbox | |
| Claim from processor | Checkbox | Sirf close par jab loss allowance se zyada ho |
| Claim Amount | Haath se; khali = zyada loss × kapre ki cost | Cost maloom na ho to likhna zaroori [R] |
| Processor Bill (blank = from rate), Bill No, Due Date, Notes | Haath se | Due date khali = party ke credit days |

Calculate hone wale: Meters Sent, Received Before, Still at Processor, Received Now, Meters Used, Length Loss, Loss %,
Bill from Rate, Processor Bill, Claim, Debit Note, Lot Cost per Meter aur per Unit. Photo lag sakti hai.

##### Har meter kahan jata hai
| Aap likhte hain | Matlab |
|---|---|
| Good Output | Bikne wala printed ya packed kapra |
| Rejected Output | Process hua magar kharab; `-B` wala apna lot |
| Returned Unprocessed | Jaisa gaya waisa wapas, apne thans ya lots mein |
| Fents / Cut Pieces | Chhote tukre; `-F` wala lot |
| Close this issue tick | Jo bacha woh loss |

#### 4. Buttons and Actions (buttons aur kaam)
Line grid nahi. [S]

| Control | Natija |
|---|---|
| Against Issue dropdown | Sirf open issues |
| Close this issue | Issue khatam; loss aur (default) bill |
| Claim from processor | Allowance se zyada loss ka Debit Note |
| Save | Post, ya approval chahiye to pending save |
| Cancel entry | Ulta; band issue ki pehli receipt locked |

#### 5. Step-by-Step Workflow (qadam ba qadam)
Issue chunen, jo wapas aaya likhen, aakhri lorry par Close tick, bill likhen, Save.

##### Walk-through [R]
**Pehli lorry:** New → issue chunein → Good 300 → Save. Lot PL-0001; abhi bill nahi.

**Aakhri lorry:** New → wohi issue → Good 174, Rejected 6 → **Close this issue** tick → loss 20 m (4%) aur bill
14,400 check → bill number likhein → Save.

**Claim ke saath:** loss allowance se zyada ho to **Claim from processor** tick; poochhe to amount likhein (doosre
run mein: 150 good, 10 returned, claim 500 → bill 4,500, DN-001).

#### 6. Business Logic (kaam ke rules)
- Output se lots bante hain: main `PL-` (printed) ya `PK-` (packed), rejected par `-B`, fents par `-F`.
- Loss = bheja − pehle aaya − ab aaya, sirf close par. Loss % bheje meters ka.
- Bill: setting `processing_bill_per` = `issue` (default) close par ek bill; `receipt` har dafa.
- Rate se bill charge basis ke mutabiq; alag likha bill warning deta hai.
- Claim = zyada loss × bheji cost per meter, ya likha hua; Debit Note banta hai.
- Lot cost = (kapre ki cost + charge − claim) ÷ nikle meters; kapre ki cost maloom na ho to khali.
- Baqi se zyada lene par warning; `over_receipt_allowance_pct` se zyada par kuch roles ko approval chahiye.
- Close wali receipt us issue ki pichli receipts lock karti hai.

Runtime [R]: 300 m good → lot PL-0001, abhi bill nahi. Phir 174 good, 6 rejected, close → loss 20 m (4%), bill 14,400.
Doosra issue: 150 good, 10 wapas, close, claim 500 → loss 20%, bill 4,500, DN-001.

Runtime [R], setting `receipt`: 40 m ki thori receipt par 1,200 ka bill foran. Manager ne 100 m ke muqable 150 m
liye: entry `pending` (`over_receipt`) save hui, koi stock post nahi hua.

#### 7. Calculations and Validations (hisaab aur checks)
##### Hisaab
| Value | Formula |
|---|---|
| Fi unit meters | Meters ke liye 1; packing spec se piece length, ya piece length × pieces per pack |
| Received Now | Good + rejected (meters mein) + returned + fents |
| Loss (close par) | Bheje meters − pehle mile − abhi mile |
| Loss % | Loss ÷ bheje meters × 100 |
| Claim (khali) | (Loss − bheja × allowed % ÷ 100) × bheje ka cost per meter |
| Lot cost per meter | (Cloth cost + charge − claim) ÷ bahar aaye meters |
| Due date (khali) | Date + processor ke credit days |

##### Saare checks (source: `ProcessReceipt.build`)
| Check | Message |
|---|---|
| Issue | `issue_id: choose an open issue`; `<no> is closed`; `date: is before <no> was sent` |
| Packing spec | `packing_spec_id: choose the packing spec: it says how long a piece is` |
| Units | `good: whole numbers only`; multi-unit off |
| Kuch likha ho | `good: enter what came back, or close the issue` |
| Quality | `choose which quality came back`; `was not sent on this issue` |
| Returned | `returned: only <n> m can come back unprocessed` |
| Loss minus na ho | `close: more came back than was sent: the loss cannot be negative` |
| Claim | `there is no loss above the allowance to claim`; `claim_amount: type the amount to claim` |
| Lot number | `good: lot <no> is already used` |
| Warnings | bache se zyada; loss allowed se upar; bill expected se alag; bill close par banta hai |

#### 8. Data Flow (data kahan jata hai)
Screen form → `DocumentService.save` (permission, switch, locks) → us type ka `build` (validation aur hisaab) → ek hi SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` server par sab kuch dobara check karta hai.

| Entry type | Server function | Server par likhi jane wali tables |
|---|---|---|
| `process_receipt` | `private.doc_process_receipt` `supabase/migrations/20270161000000_process_receipt.sql:84` | `bill` (via `post_bill`), `bill_allocation` (via `post_allocation`), `ledger_line` (via `post_ledger`), `stock_movement` (via `post_movement`) |

Stock: At processor −; printed ya packed lots +; wapas kapra apne source mein; loss ek movement ke tor par. Paisa:
processor bill aur ledger credit, claim ka Debit Note. Approval pending ho to kuch post nahi.

#### 9. Technical Mapping (code se taluq)
`SPECS["process_receipt"]`, `ProcessReceiptPage`; `services/ops/receipt.py` (`ProcessReceipt`, `issue_status`),
`services/approvals.py`; server `private.doc_process_receipt`; tables `document`, `stock_movement`, `bill`,
`ledger_line`; view `processed_lot`. Permission `processing.process_receipt`.

**Field se save hone wali value** (source se generate; dash ka matlab koi local view yeh key nahi parhta):

| Entry type | Screen field | Save hone wali key | Local view columns | Status |
|---|---|---|---|---|
| `process_receipt` | Date | `date` | - | Confirmed from source |
| `process_receipt` | Against Issue | `issue_id` | - | Confirmed from source |
| `process_receipt` | Quality | `quality_id` | `processed_lot.quality_id` | Confirmed from source |
| `process_receipt` | Good Output (m or pieces) | `good` | - | Confirmed from source |
| `process_receipt` | Rejected Output (m or pieces) | `rejected` | - | Confirmed from source |
| `process_receipt` | Returned Unprocessed (m) | `returned` | - | Confirmed from source |
| `process_receipt` | Fents / Cut Pieces (m) | `fents` | - | Confirmed from source |
| `process_receipt` | Packing Spec (pieces) | `packing_spec_id` | - | Confirmed from source |
| `process_receipt` | Close this issue | `close` | - | Confirmed from source |
| `process_receipt` | Claim from processor | `claim_loss` | - | Confirmed from source |
| `process_receipt` | Claim Amount | `claim_amount` | - | Confirmed from source |
| `process_receipt` | Processor Bill (blank = from rate) | `bill` | - | Confirmed from source |
| `process_receipt` | Bill No | `bill_no` | - | Confirmed from source |
| `process_receipt` | Due Date | `due_date` | - | Confirmed from source |
| `process_receipt` | Notes | `notes` | - | Confirmed from source |

#### 10. Module Dependencies (doosre modules se taluq)
Issue leta hai. Cloth Stock, Sales, In-house Packing ko lots; Payables ko bill; Party Ledger ko claim.

#### 11. Error Handling (errors)
| Halat | Message |
|---|---|
| Kuch nahi likha | `good: enter what came back, or close the issue` |
| Zyada wapsi | `returned: only 200.00 m can come back unprocessed` |
| Bina zyada loss claim | `there is no loss above the allowance to claim` |
| Claim bina raqam | `claim_amount: type the amount to claim` |
| Closed issue | `issue_id: PI-0002 is closed` |
| Zyada receipt | Popup `this is 50.00 m more than is still at the processor` |
| Zyada loss | Popup `loss is 25.00%, allowed 6.00%` |

#### 12. Edge Cases (khaas halaat)
| Edge case | Kya hota hai | Evidence |
|---|---|---|
| Haq na rakhne wale role ki over-receipt | Pending, stock nahi | [R] |
| Setting: bill per receipt | Har receipt par bill | [R] |
| Cloth cost na maloom | Lot cost khali; claim amount likhna zaroori | [R] |
| Kai lines mein wapas kapra | Aakhri line se pehle liya jata hai | [S] |
| PC ko rate nahi mila | Bill server par chhora jata hai | [S] |

#### 13. Testing Scenarios (test ke tareeqe)
Thori receipt phir close; rejected se `-B` lot; zyada loss par claim; close ke baad pehli receipt cancel (refuse).

#### 14. Known Issues (maloom masail)
Koi defect nahi mila. Verify nahi: screen par pending receipt approve ya reject karna.

#### 15. Change-Impact Analysis (badlao ka asar)
Loss, bill aur lot cost formulas Payables, sales margin, stock value aur processor statement par asar karte hain. Local
aur server code sath badlen.

#### 16. Verification Status (kya verify hua)
**Needs Verification [NV]. Abhi check nahi hua:** Pending entry ko screen par approve ya reject karna; piece aur multi-unit output; photo; client kapra; server upload.

| Cheez | Haalat |
|---|---|
| Source parha | Haan [S] |
| Local database par chalaya | Part aur final receipt, claim, per-receipt bill, pending [R] |
| Approval screen, piece units, server | Verify nahi hua |
| Fully Verified | **Nahi** |

![Receive from Processing ](screenshots/processing_process_receipt_0.png)

| No | Screen |
|---|---|
| 1 | Columns |
| 2 | Excel |
| 3 | PDF |
| 4 | Print |
| 5 | date |
| 6 | issue_id |
| 7 | quality_id |
| 8 | good |
| 9 | rejected |
| 10 | returned |
| 11 | fents |
| 12 | packing_spec_id |
| 13 | close |
| 14 | claim_loss |
| 15 | claim_amount |
| 16 | bill |
| 17 | bill_no |
| 18 | due_date |
| 19 | notes |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `process_receipt.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `process_receipt.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `process_receipt` (Inferred) |

##### `process_receipt.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `process_receipt.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `process_receipt.issue_id`

Urdu help (app se): وہ پروسیس ایشو جس کا کپڑا واپس آ رہا ہے

|  |  |
|---|---|
| Maqsad | Process Issue jis ka kapra wapas aa raha hai |
| Input type | ref |
| Source | Needs Verification (list: open_issues) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['issue_id']`, doc_type `process_receipt` (Inferred) |

##### `process_receipt.quality_id`

Urdu help (app se): کس کوالٹی کا کپڑا واپس آیا

|  |  |
|---|---|
| Maqsad | Kaunsi quality ka kapra wapas aaya |
| Input type | ref |
| Source | Needs Verification (list: issue_qualities) |
| Zaroori? | Yes |
| Default | from_issue |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['quality_id']`, doc_type `process_receipt` (Inferred) |

##### `process_receipt.packing_spec_id`

Urdu help (app se): مال کی پیس لمبائی اور پیکنگ

|  |  |
|---|---|
| Maqsad | Goods ki piece length aur packing |
| Input type | ref |
| Source | Needs Verification (list: packing_specs) |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['packing_spec_id']`, doc_type `process_receipt` (Inferred) |

##### `process_receipt.good`

Urdu help (app se): اچھی حالت میں ملا مال: میٹر یا پیس

|  |  |
|---|---|
| Maqsad | Theek halat mein mila processed maal: meters ya pieces |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['good']`, doc_type `process_receipt` (Inferred) |

##### `process_receipt.rejected`

Urdu help (app se): خراب نکلا مال: میٹر یا پیس

|  |  |
|---|---|
| Maqsad | Processed magar kharab maal: meters ya pieces |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['rejected']`, doc_type `process_receipt` (Inferred) |

##### `process_receipt.returned`

Urdu help (app se): بغیر کام کیے واپس آئے میٹر

|  |  |
|---|---|
| Maqsad | Bina process kiye wapas bheje gaye meters |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | zero |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['returned']`, doc_type `process_receipt` (Inferred) |

##### `process_receipt.fents`

Urdu help (app se): بچے ہوئے چھوٹے ٹکڑے، میٹر میں

|  |  |
|---|---|
| Maqsad | Bache hue chhote tukre, meters mein |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | zero |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['fents']`, doc_type `process_receipt` (Inferred) |

##### `process_receipt.close`

Urdu help (app se): جب مزید کچھ واپس نہیں آنا تو نشان لگائیں

|  |  |
|---|---|
| Maqsad | Jab aur kuch wapas nahi aana to tick karein |
| Input type | check |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['close']`, doc_type `process_receipt` (Inferred) |

##### `process_receipt.claim_loss`

Urdu help (app se): اجازت سے زیادہ نقصان کا کلیم پروسیسر پر کریں

|  |  |
|---|---|
| Maqsad | Allowance se zyada loss par processor ko charge karna |
| Input type | check |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['claim_loss']`, doc_type `process_receipt` (Inferred) |

##### `process_receipt.claim_amount`

Urdu help (app se): ڈیبٹ نوٹ کے ذریعے کلیم کی رقم

|  |  |
|---|---|
| Maqsad | Debit note se claim ki gayi raqam |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['claim_amount']`, doc_type `process_receipt` (Inferred) |

##### `process_receipt.bill`

Urdu help (app se): پروسیسر کے بل کی رقم

|  |  |
|---|---|
| Maqsad | Processor ke bill ki raqam |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['bill']`, doc_type `process_receipt` (Inferred) |

##### `process_receipt.bill_no`

Urdu help (app se): پروسیسر کے بل کا نمبر

|  |  |
|---|---|
| Maqsad | Processor ke bill par likha number |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['bill_no']`, doc_type `process_receipt` (Inferred) |

##### `process_receipt.due_date`

Urdu help (app se): بل کی ادائیگی کی تاریخ

|  |  |
|---|---|
| Maqsad | Date jab bill ada karna hai |
| Input type | optional_date |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['due_date']`, doc_type `process_receipt` (Inferred) |

##### `process_receipt.notes`

Urdu help (app se): اس اندراج سے متعلق نوٹ

|  |  |
|---|---|
| Maqsad | Is entry ke bare mein koi note |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['notes']`, doc_type `process_receipt` (Inferred) |

##### `process_receipt.party_id`

Urdu help (app se): پرنٹر یا پیکر جس سے مال آ رہا ہے

|  |  |
|---|---|
| Maqsad | Printer ya packer jis se maal aaya |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `process_receipt.process_type_id`

Urdu help (app se): کون سا کام ہوا

|  |  |
|---|---|
| Maqsad | Jo process hua |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `process_receipt.design_id`

Urdu help (app se): کون سا ڈیزائن پرنٹ ہوا

|  |  |
|---|---|
| Maqsad | Jo design print hua |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `process_receipt.colour_way`

Urdu help (app se): ڈیزائن کا رنگ

|  |  |
|---|---|
| Maqsad | Design ka colour way |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `process_receipt.owner`

Urdu help (app se): کپڑا کس کا ہے: ہمارا یا جاب ورک گاہک کا

|  |  |
|---|---|
| Maqsad | Yeh kapra kis ka hai: hamara ya job-work client ka |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `process_receipt.output_unit`

Urdu help (app se): مال کس یونٹ میں گنا جاتا ہے

|  |  |
|---|---|
| Maqsad | Unit jis mein output gina jata hai |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `process_receipt.meters_sent`

Urdu help (app se): ایشو پر بھیجے گئے میٹر

|  |  |
|---|---|
| Maqsad | Issue par bheje gaye meters |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `process_receipt.received_before`

Urdu help (app se): پہلی رسیدوں کے میٹر

|  |  |
|---|---|
| Maqsad | Pehle ki receipts ke meters |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | pehli receipts ka total |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `process_receipt.still_before`

Urdu help (app se): اس رسید سے پہلے پروسیسر کے پاس باقی میٹر

|  |  |
|---|---|
| Maqsad | Is receipt se pehle processor ke paas baqi meters |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | bheja - pehle mila |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `process_receipt.good_m`

Urdu help (app se): اچھا مال میٹر میں

|  |  |
|---|---|
| Maqsad | Theek output meters mein |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `process_receipt.rejected_m`

Urdu help (app se): خراب مال میٹر میں

|  |  |
|---|---|
| Maqsad | Reject output meters mein |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `process_receipt.meters_used`

Urdu help (app se): پیسوں میں لگے میٹر

|  |  |
|---|---|
| Maqsad | Pieces mein lage meters |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | pieces x piece length |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `process_receipt.received_total`

Urdu help (app se): اس رسید کے کل میٹر

|  |  |
|---|---|
| Maqsad | Is receipt ke saare khanon ke meters |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | chaaron khanon ka total |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `process_receipt.loss`

Urdu help (app se): ضائع ہوئے میٹر، ایشو بند ہونے پر

|  |  |
|---|---|
| Maqsad | Zaya hue meters, issue band hone par nikalte hain |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | bheja - theek - reject - wapas - fents |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `process_receipt.loss_pct`

Urdu help (app se): بھیجے گئے میٹر کے مقابلے میں نقصان فیصد

|  |  |
|---|---|
| Maqsad | Loss bheje gaye meters ke percent mein |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | loss / bheja x 100 |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `process_receipt.debit_note_no`

Urdu help (app se): کلیم کے لیے بنا ڈیبٹ نوٹ

|  |  |
|---|---|
| Maqsad | Claim ke liye bana debit note |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `process_receipt.expected_bill`

Urdu help (app se): ریٹ کے حساب سے بل

|  |  |
|---|---|
| Maqsad | Rate se nikla bill |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | rate x quantity |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `process_receipt.charge`

Urdu help (app se): لاگت میں شامل پروسیسنگ خرچ

|  |  |
|---|---|
| Maqsad | Cost mein gina gaya processing charge |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `process_receipt.cloth_cost`

Urdu help (app se): استعمال ہوئے کپڑے کی لاگت

|  |  |
|---|---|
| Maqsad | Istemal hue kapre ki cost |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `process_receipt.cost_per_unit`

Urdu help (app se): ایک میٹر یا پیس مال کی لاگت

|  |  |
|---|---|
| Maqsad | Output ke ek meter ya piece ki cost |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | (kapre ki cost + charge - claim) / output |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `process_receipt.cost_per_meter`

Urdu help (app se): ایک میٹر مال کی لاگت

|  |  |
|---|---|
| Maqsad | Ek meter output ki cost |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | (kapre ki cost + charge - claim) / output meters |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `process_receipt.issue_cost_per_unit`

Urdu help (app se): پورے بند ایشو کی فی یونٹ لاگت

|  |  |
|---|---|
| Maqsad | Poore band issue par fi unit cost |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `process_receipt.issue_cost_per_meter`

Urdu help (app se): پورے بند ایشو کی فی میٹر لاگت

|  |  |
|---|---|
| Maqsad | Poore band issue par fi meter cost |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

### 5.3 In-house Packing

**Kahan se kholen (Navigation path):** Processing → In-house Packing · **Status:** In Progress

#### 1. Business Purpose (maqsad)
Grey ya printed kapra factory mein pieces mein pack karta hai, aur packers ko per piece ujrat deta hai.

##### Asal zindagi mein maqsad
Factory ke apne packing wale kapre ko tay lambai ke pieces mein kaat-te hain. Yeh entry meters wale rolls ko pieces
mein gine jane wala stock banati hai aur wages ke liye har packer ka kaam likhti hai.

#### 2. UI Overview (screen ka taaruf)
List; kapre ki grid wala form; packer lines.

![Data ke sath](screenshots/inhouse_packing_data.png)
![Detail View](screenshots/inhouse_packing_detail.png)
![Dropdown](screenshots/inhouse_packing_dropdown.png)

##### Screen ke hisse
| Hissa | Kis kaam ka |
|---|---|
| Header | Date, packing spec, piece length, pieces, unit, fents, material |
| Cloth grid | Liye gaye thans ya printed lots |
| Packer grid | Kis ne kitne pieces pack kiye |
| Calculated rows | Liye aur istemal hue meters, loss, costs |

#### 3. Field-by-Field Explanation (har field)
| Field | Kaise bharta hai | Rules |
|---|---|---|
| Date | Haath se | Kapra banne se pehle nahi |
| Packing Spec | Ikhtiyari | Piece length aur pieces per pack bharta hai |
| Piece Length (m), Pieces per Pack | Haath se ya spec se | 0 se zyada |
| Pieces Packed | Haath se | Poora number |
| Count the Lot in | Pieces (default), packs, cartons, bales | Pieces ke ilawa ke liye `multi_unit_packed` switch; pieces se poore unit banen |
| Fents (m), Packing Material Cost, Carton / Bale Nos, Notes | Haath se | |
| Than / Lot, Meters (blank = all) | Line | Stock mein ho; grey than poora pack hota hai |
| Packer, Pieces | Line | Har worker ek dafa; total pieces se zyada nahi |

Calculate hone wale: Meters Taken, Meters Used, Loss, Cloth Cost, Lot Cost per Meter aur per Piece.

##### Dhyan wale fields
- **Piece Length** tay karti hai pieces ko kitna kapra chahiye. Spec se bharti hai.
- **Pieces Packed** pieces ki kul ginti hai, chahe lot cartons mein gina jaye.
- **Fents** kaam ke chhote sire hain; baqi jo kam ho woh loss.
- **Packer lines** sirf wages tay karti hain; stock nahi badaltin.

#### 4. Buttons and Actions (buttons aur kaam)
Kapre ki lines `document.data.lines[]`; sab ki quality, owner, design, colour way aur order ek ho. Packer lines
`packers[]` hain aur sirf kamai par asar karti hain.

| Button | Natija |
|---|---|
| Add line / Remove line (cloth) | Fi line ek cloth item |
| Add line / Remove line (packers) | Fi line ek worker |
| Save | Kapra bahar, packed lot aur fents andar, earnings |
| Cancel entry | Sab ulta, jab tak lot istemal na hua ho |

#### 5. Step-by-Step Workflow (qadam ba qadam)
Spec chunen, kapre ki lines, pieces aur fents likhen, packers jorein, Save.

##### Walk-through [R]
1. New; packing spec chunein (piece 2.5 m).
2. Printed lot ke 200 m ki cloth line.
3. Pieces 78, fents 4.
4. Packers aur un ke pieces.
5. Save karein. Printed −200; Packed +78 pieces; Fents +4; loss 1 m.

#### 6. Business Logic (kaam ke rules)
- Loss = liye meters − (pieces × piece length + fents). Minus nahi ho sakta.
- Cost per meter = (kapre ki cost + material) ÷ (packed meters + fents).
- `PK-` lot aur fents ka `-F` lot banta hai.
- Packer ki kamai = pieces × piece rate (`contract_pay` switch; piece-basis worker ke liye rate card zaroori).
- Kuch pieces kisi packer ko na diye hon to warning.

Runtime [R]: 200 m printed, 2.5 m ke 78 pieces, 4 m fents → Printed −200, Packed +78 pcs, Fents +4, loss 1 m.

#### 7. Calculations and Validations (hisaab aur checks)
##### Hisaab
| Value | Formula |
|---|---|
| Meters Used | Pieces × piece length + fents |
| Loss | Liye meters − istemal meters |
| Lot cost per meter | (Cloth cost + material) ÷ istemal meters |
| Lot cost per piece | Lot cost per meter × piece length |
| Packer earning | Pieces × piece rate |

##### Saare checks (source: `InhousePacking.build`)
| Check | Message |
|---|---|
| Poore number | `pieces: whole numbers only`; `packers: whole numbers only` |
| Poore units | `do not make whole <unit>: <n> pieces each` |
| Kuch pack hua | `pieces: enter the pieces packed or the fents` |
| Kapra kaafi | `the pieces and fents need more than the <n> m taken` |
| Unit | `output_unit: choose pieces, packs, cartons or bales`; multi-unit off; spec mein packs per carton ho |
| Cloth lines | chuni hui, do dafa nahi, stock mein, balance ke andar, grey than poora, client ki ijazat, ek quality, owner, design aur colour way |
| Packers | `a worker is listed twice`; pack se zyada pieces; `no rate for <name> ... add a rate in Contract Rate Card` |
| Warning | `<n> pieces are not given to any packer` |

#### 8. Data Flow (data kahan jata hai)
Screen form → `DocumentService.save` (permission, switch, locks) → us type ka `build` (validation aur hisaab) → ek hi SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` server par sab kuch dobara check karta hai.

| Entry type | Server function | Server par likhi jane wali tables |
|---|---|---|
| `inhouse_packing` | `private.doc_inhouse_packing` `supabase/migrations/20270162000000_inhouse_packing.sql:37` | `stock_movement` (via `post_movement`), `worker_line` (via `settle_earnings`) |

Grey ya Printed se kapra bahar, packed lot `PK-` aur fents lot `-F` andar, loss movement, packer earnings. Bill
nahi.

#### 9. Technical Mapping (code se taluq)
`SPECS["inhouse_packing"]`, `InhousePackingPage`; `services/ops/packing.py` (`InhousePacking`),
`services/ops/earnings.py`; server `private.doc_inhouse_packing`; view `processed_lot`. Permission
`processing.inhouse_packing`; switch `in_house_packing`.

**Field se save hone wali value** (source se generate; dash ka matlab koi local view yeh key nahi parhta):

| Entry type | Screen field | Save hone wali key | Local view columns | Status |
|---|---|---|---|---|
| `inhouse_packing` | Date | `date` | - | Confirmed from source |
| `inhouse_packing` | Packing Spec | `packing_spec_id` | - | Confirmed from source |
| `inhouse_packing` | Piece Length (m) | `piece_length_m` | - | Confirmed from source |
| `inhouse_packing` | Pieces per Pack | `pieces_per_pack` | - | Confirmed from source |
| `inhouse_packing` | Pieces Packed | `pieces` | - | Confirmed from source |
| `inhouse_packing` | Count the Lot in | `output_unit` | - | Confirmed from source |
| `inhouse_packing` | Fents (m) | `fents` | - | Confirmed from source |
| `inhouse_packing` | Packing Material Cost | `material_cost` | - | Confirmed from source |
| `inhouse_packing` | Carton / Bale Nos | `carton_nos` | - | Confirmed from source |
| `inhouse_packing` | Notes | `notes` | - | Confirmed from source |
| `inhouse_packing` | Than / Lot (line) | `item_id` | - | Confirmed from source |
| `inhouse_packing` | Meters (blank = all) (line) | `meters` | - | Confirmed from source |
| `inhouse_packing` | Stage (line) | `stage` | - | Confirmed from source |
| `inhouse_packing` | Grade (line) | `grade` | `processed_lot.grade` | Confirmed from source |

#### 10. Module Dependencies (doosre modules se taluq)
Kapre ke lots, Packing Specs, Employees, Rate Card leta hai. Sales aur Unpack ko packed lots; Payroll ko kamai.

#### 11. Error Handling (errors)
| Halat | Message |
|---|---|
| Pieces ke liye kapra kam | `the pieces and fents need more than the 10.00 m taken` |
| Kuch pack nahi | `pieces: enter the pieces packed or the fents` |
| Packers ke pieces zyada | `the packers have 9 pieces, only 4 were packed` |

#### 12. Edge Cases (khaas halaat)
| Edge case | Kya hota hai | Evidence |
|---|---|---|
| Sirf fents, pieces nahi | Ijazat | [S] |
| Contract pay off | Na earnings, na rate ki zaroorat | [S] |
| Salary wala packer | Piece rate zaroori nahi | [NV] |

#### 13. Testing Scenarios (test ke tareeqe)
Fents ke sath pack; meters se zyada; do quality (refuse); bina rate piece worker (refuse); cancel karke stock dekhen.

#### 14. Known Issues (maloom masail)
Neeche defect P1 baad mein mila. Verify nahi: runtime par multi-unit packing aur earning amounts.

**Defect P1: processed lot number ke bajaye internal ID dikhta hai**

| Item | Tafseel |
|---|---|
| Actual behaviour | Lines tab ke *Sources* column mein `printed_lot_id: <ID> · meters: 200`. |
| Expected nateeja (matlooba nateeja, confirm shuda business rule nahi) | Printed lot number, misaal PL-0001, parhne layak label ke saath. |
| Dobara paida karne ke steps | 1. In-house Packing: printed lot pack karke save karein. 2. Entry par click karein. 3. Lines tab kholein. |
| Jin views par asar | In-house Packing Detail View: Lines. |
| User par asar | Us column se packed lot ka source lot nahi parha ja sakta. Print / PDF: check nahi hua. |
| Technical wajah | `services/detail_service.py`: naam wali list `_NAMED` mein `processed_lot` nahi, is liye `_name` ID ko waise hi lautata hai. Line tabs mein nested value apni stored key (`packed_lot_id`, `printed_lot_id`) ke saath chhapti hai. |
| Source ka saboot | `services/detail_service.py` mein `_NAMED`, `_name`, `_text`, `_document`; `migrations/0055_opening_stock.sql` mein view `processed_lot`. |
| Database relationship | Stored ID (`lot_id`, `processed_lot_id`, ya `sources` ke andar `packed_lot_id` / `printed_lot_id`) `processed_lot.id` ki taraf ishara karta hai; number `processed_lot.lot_no` hai. |
| Code change chahiye | Haan, sirf display mein. Test ke taur par `processed_lot` memory mein list mein add kiya: Unpack, In-house Packing aur Stock Adjustment wale masle ghayab ho gaye. Is tabdeeli ke saath hidden-field rules test nahi hue. Koi file nahi badli. Line tab ke key naam phir bhi rahenge. |
| Verification status | [R] throwaway databases par Detail View banaya, working tree; Unpack last commit par bhi. [S] |

#### 15. Change-Impact Analysis (badlao ka asar)
Lot ke unit ya cost rules se Sales quantity, Unpack aur stock value par asar parta hai. Rate card se ujrat badalti hai.

#### 16. Verification Status (kya verify hua)
**Needs Verification [NV]. Abhi check nahi hua:** Multi-unit packing; kamai ki raqam; server upload.

| Cheez | Haalat |
|---|---|
| Source parha | Haan [S] |
| Local database par chalaya | Fents ke saath packing, inkaar [R] |
| Multi-unit, earning amounts, server | Verify nahi hua |
| Fully Verified | **Nahi** |

![In-house Packing ](screenshots/processing_inhouse_packing_0.png)

| No | Screen |
|---|---|
| 1 | Add line |
| 2 | Remove line |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | packing_spec_id |
| 9 | piece_length_m |
| 10 | pieces_per_pack |
| 11 | pieces |
| 12 | output_unit |
| 13 | fents |
| 14 | material_cost |
| 15 | carton_nos |
| 16 | notes |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Add line | Grid mein ek khali line add karta hai. Grid ke neeche totals lines ke hisaab se badalte hain. | Only on Save |
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Remove line | Selected line form se hata deta hai. | Only on Save |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `inhouse_packing.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `inhouse_packing.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `inhouse_packing` (Inferred) |

##### `inhouse_packing.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `inhouse_packing.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `inhouse_packing.item_id`

Urdu help (app se): پیک کرنے کے لیے پرنٹڈ لاٹ یا گرے تھان

|  |  |
|---|---|
| Maqsad | Pack karne wala printed lot ya grey than |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `item_id` (Inferred) |

##### `inhouse_packing.meters`

Urdu help (app se): اس میں سے لیے گئے میٹر

|  |  |
|---|---|
| Maqsad | Us se liye gaye meters |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | all_in_stock |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `meters` (Inferred) |

##### `inhouse_packing.packing_spec_id`

Urdu help (app se): پیس لمبائی اور فی پیک پیس

|  |  |
|---|---|
| Maqsad | Piece length aur fi pack pieces |
| Input type | ref |
| Source | Needs Verification (list: packing_specs) |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['packing_spec_id']`, doc_type `inhouse_packing` (Inferred) |

##### `inhouse_packing.piece_length_m`

Urdu help (app se): ایک پیس کی لمبائی میٹر میں

|  |  |
|---|---|
| Maqsad | Ek piece ki lambai meters mein |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | packing_spec |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['piece_length_m']`, doc_type `inhouse_packing` (Inferred) |

##### `inhouse_packing.pieces_per_pack`

Urdu help (app se): ایک پیک میں پیس

|  |  |
|---|---|
| Maqsad | Ek pack mein pieces |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | one |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['pieces_per_pack']`, doc_type `inhouse_packing` (Inferred) |

##### `inhouse_packing.pieces`

Urdu help (app se): کتنے پیس پیک ہوئے

|  |  |
|---|---|
| Maqsad | Pack hue pieces |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['pieces']`, doc_type `inhouse_packing` (Inferred) |

##### `inhouse_packing.output_unit`

Urdu help (app se): لاٹ کس یونٹ میں گنی جائے

|  |  |
|---|---|
| Maqsad | Unit jis mein lot gina jata hai |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | Pieces, Packs, Cartons, Bales |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['output_unit']`, doc_type `inhouse_packing` (Inferred) |

##### `inhouse_packing.pieces_per_unit`

Urdu help (app se): لاٹ کے ایک یونٹ میں پیس

|  |  |
|---|---|
| Maqsad | Lot ke ek unit mein pieces |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `inhouse_packing.fents`

Urdu help (app se): بچے ہوئے چھوٹے ٹکڑے، میٹر میں

|  |  |
|---|---|
| Maqsad | Bache hue chhote tukre, meters mein |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | zero |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['fents']`, doc_type `inhouse_packing` (Inferred) |

##### `inhouse_packing.material_cost`

Urdu help (app se): پولی بیگ، کارٹن اور لیبل کا خرچ

|  |  |
|---|---|
| Maqsad | Poly bags, cartons aur labels |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['material_cost']`, doc_type `inhouse_packing` (Inferred) |

##### `inhouse_packing.employee_id`

Urdu help (app se): کس مزدور نے کتنے پیس پیک کیے

|  |  |
|---|---|
| Maqsad | Pack karne wala worker, aur kitne pieces |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `inhouse_packing.carton_nos`

Urdu help (app se): کارٹن یا بیل نمبر

|  |  |
|---|---|
| Maqsad | Carton ya bale numbers |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['carton_nos']`, doc_type `inhouse_packing` (Inferred) |

##### `inhouse_packing.notes`

Urdu help (app se): کوئی بھی یادداشت جو رکھنی ہو

|  |  |
|---|---|
| Maqsad | Koi bhi note jo aap rakhna chahen |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['notes']`, doc_type `inhouse_packing` (Inferred) |

##### `inhouse_packing.item_no`

Urdu help (app se): تھان یا لاٹ کا نمبر

|  |  |
|---|---|
| Maqsad | Than ya lot ka number |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `inhouse_packing.stage`

Urdu help (app se): گرے یا پرنٹڈ کپڑا

|  |  |
|---|---|
| Maqsad | Grey ya printed kapra |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `stage` (Inferred) |

##### `inhouse_packing.quality_id`

Urdu help (app se): کپڑے کی کوالٹی (ترکیب)

|  |  |
|---|---|
| Maqsad | Kapre ki quality (recipe) |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `inhouse_packing.grade`

Urdu help (app se): کپڑے کا درجہ (گریڈ)

|  |  |
|---|---|
| Maqsad | Kapre ka quality grade |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `grade` (Inferred) |

##### `inhouse_packing.owner`

Urdu help (app se): مال کس کا ہے: ہمارا یا جاب ورک گاہک کا

|  |  |
|---|---|
| Maqsad | Maal kis ka hai: hamara apna ya job-work client ka |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `inhouse_packing.meters_used`

Urdu help (app se): پیسوں میں لگے میٹر

|  |  |
|---|---|
| Maqsad | Pieces mein lage meters |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | pieces x piece length |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `inhouse_packing.loss`

Urdu help (app se): پیکنگ میں ضائع کپڑا

|  |  |
|---|---|
| Maqsad | Packing mein zaya kapra |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | liye meters - lage meters - fents |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `inhouse_packing.cost`

Urdu help (app se): لیے گئے کپڑے کی لاگت

|  |  |
|---|---|
| Maqsad | Liye gaye kapre ki cost |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `inhouse_packing.cloth_cost`

Urdu help (app se): استعمال ہوئے کپڑے کی لاگت

|  |  |
|---|---|
| Maqsad | Istemal hue kapre ki cost |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | source costs ka total |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `inhouse_packing.cost_per_unit`

Urdu help (app se): ایک پیس کی لاگت

|  |  |
|---|---|
| Maqsad | Ek piece ki cost |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | fi meter cost x piece length |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `inhouse_packing.cost_per_meter`

Urdu help (app se): ایک پیک میٹر کی لاگت

|  |  |
|---|---|
| Maqsad | Ek meter packed ki cost |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | (kapra + material) / meters out |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

### 5.4 Unpack / Re-process

**Kahan se kholen (Navigation path):** Processing → Unpack / Re-process · **Status:** In Progress

#### 1. Business Purpose (maqsad)
Packed pieces dobara kholta hai, khula bechne ya doosri length mein pack karne ke liye.

##### Asal zindagi mein maqsad
Customer ko doosri piece length ya khula kapra chahiye. Packed pieces khole jate hain. Stock "pieces" se wapas
meters mein, ya naye packed lot mein jaye, aur asal rolls tak ka trace na toote.

#### 2. UI Overview (screen ka taaruf)
![Data ke sath](screenshots/unpack_data.png)
![Detail View](screenshots/unpack_detail.png)
![Dropdown](screenshots/unpack_dropdown.png)

##### Screen ke hisse
List; lot, ginti aur reason wala form; repack fields jo sirf **Pack again now** tick ho to matter karte hain; packer
lines.

#### 3. Field-by-Field Explanation (har field)
| Field | Kaise bharta hai | Rules |
|---|---|---|
| Date | Haath se | Lot banne se pehle nahi |
| Packed Lot | Dropdown | Zaroori |
| Pieces / Packs to Open | Haath se | Poora number, stock se zyada nahi |
| Reason | Haath se | Zaroori |
| Pack again now | Checkbox | |
| New Piece Length (m), New Pieces Packed, Fents (m), Packing Material Cost | Repack par | Khole gaye meters se zyada nahi |
| Notes; Packer, Pieces (sirf repack) | Haath se | |

Calculate hone wale: Meters Opened, Loss, Lot Cost per Meter aur per Piece.

##### Dhyan wale fields
- **Pieces / Packs to Open** lot ki unit mein hai.
- **Reason** lazmi hai aur history mein dikhta hai.
- **New Piece Length** aur **New Pieces Packed** khole hue meters mein samane chahiye.

#### 4. Buttons and Actions (buttons aur kaam)
Sirf packer lines, repack par.

| Button | Natija |
|---|---|
| Pack again now | Repack fields chalu |
| Add line / Remove line | Repack ke packers |
| Save | Kholna (aur repack) |
| Cancel entry | Asal lot bahaal, jab tak naya stock istemal na hua ho |

![Cancel entry reason prompt](screenshots/unpack_cancel_prompt.png)

#### 5. Step-by-Step Workflow (qadam ba qadam)
Lot, kitne kholne hain aur reason; chahen to Pack again now tick karke naye pieces; Save.

##### Walk-through [R]
**Sirf kholna:** lot chunein → 8 pieces → reason → Save. Packed −8, Printed +20 m (PL-0004).

**Kholna aur repack:** Pack again now bhi tick → length 2 m, pieces 9, fents 1 → Save. Loss 1 m.

#### 6. Business Logic (kaam ke rules)
- Bina repack: process hua kapra naya printed lot banta hai; grey se seedha pack hua kapra apne thans mein wapas.
- Repack: naya packed lot aur fents; farq loss hai.
- Contract pay on ho to packers ko dobara kamai.

Runtime [R]: PK-0001 ke 8 khole → Packed −8, Printed +20 m (PL-0004). 8 khol kar 2 m ke 9 pieces, 1 m fents →
Packed −8, +9, Fents +1, loss 1 m.

Runtime [R], grey se seedha pack hua kapra: 8 pieces kholne par Packed −8, Grey cloth +20 m than mein wapas.

#### 7. Calculations and Validations (hisaab aur checks)
##### Hisaab
| Value | Formula |
|---|---|
| Meters Opened | Units × lot ki fi unit meters |
| Loss | Khole meters − (naye pieces × nayi length + fents) |
| Naye lot ki cost | (Khole kapre ki cost + material) ÷ bahar aaye meters |

##### Saare checks (source: `Unpack.build`)
| Check | Message |
|---|---|
| Lot | `lot_id: choose a packed lot`; `date: is before <no> was made` |
| Ginti | `units: whole numbers only`; `<no> has only <n> <unit>` |
| Reason | `unpack_reason: required` |
| Repack | `pieces: enter the pieces packed or the fents`; `the pieces and fents need more than the <n> m opened` |
| Thans mein wapsi | `a than of this lot is no longer there`; `more meters than the lot took from its thans` |
| Lot number | `lot <no> is already used` |

#### 8. Data Flow (data kahan jata hai)
Screen form → `DocumentService.save` (permission, switch, locks) → us type ka `build` (validation aur hisaab) → ek hi SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` server par sab kuch dobara check karta hai.

| Entry type | Server function | Server par likhi jane wali tables |
|---|---|---|
| `unpack` | `private.doc_unpack` `supabase/migrations/20270163000000_unpack.sql:48` | `stock_movement` (via `post_movement`), `worker_line` (via `settle_earnings`) |

Packed −. Phir ya printed lot, ya source thans mein wapsi, ya naya packed lot, fents aur loss movement. Repack ho
aur contract pay on ho to earnings.

#### 9. Technical Mapping (code se taluq)
`SPECS["unpack"]`, `UnpackPage`; `services/ops/unpack.py` (`Unpack`); server `private.doc_unpack`; view
`processed_lot`. Permission `processing.unpack`.

Line fields ka screen cell se table tak poora raasta: `Technical_Mapping.md` section 2a.

**Field se save hone wali value** (source se generate; dash ka matlab koi local view yeh key nahi parhta):

| Entry type | Screen field | Save hone wali key | Local view columns | Status |
|---|---|---|---|---|
| `unpack` | Date | `date` | - | Confirmed from source |
| `unpack` | Packed Lot | `lot_id` | - | Confirmed from source |
| `unpack` | Pieces / Packs to Open | `units` | - | Confirmed from source |
| `unpack` | Reason | `unpack_reason` | - | Confirmed from source |
| `unpack` | Pack again now | `repack` | - | Confirmed from source |
| `unpack` | New Piece Length (m) | `piece_length_m` | - | Confirmed from source |
| `unpack` | New Pieces Packed | `pieces` | - | Confirmed from source |
| `unpack` | Fents (m) | `fents` | - | Confirmed from source |
| `unpack` | Packing Material Cost | `material_cost` | - | Confirmed from source |
| `unpack` | Notes | `notes` | - | Confirmed from source |
| `unpack` | Packer (repack only) (line) | `employee_id` | `worker_line.employee_id` | UI aur local DB: runtime par confirm. Server: sirf source, chalaya nahi |
| `unpack` | Pieces (line) | `pieces` | - | Confirmed from source |

#### 10. Module Dependencies (doosre modules se taluq)
Packed lots leta hai. Kapra Grey ya Printed stock mein wapas, ya naye packed lots.

#### 11. Error Handling (errors)
| Halat | Message |
|---|---|
| Reason nahi [R] | `unpack_reason: required` |
| Zyada [R] | `units: PK-0001 has only 78.00 pcs` |
| Repack ke liye kam [S] | `the pieces and fents need more than the 20 m opened` |

#### 12. Edge Cases (khaas halaat)
| Edge case | Kya hota hai | Evidence |
|---|---|---|
| Grey se seedha pack hua lot | Kapra apne thans mein wapas | [R] |
| Source than kahin aur istemal ho chuka | Refuse | [S] |
| Client ka lot | Client ka hi rehta hai | [S] |

#### 13. Testing Scenarios (test ke tareeqe)
Khula nikalen; chhoti length mein repack; stock se zyada kholen; cancel karke asal lot wapas dekhen.

#### 14. Known Issues (maloom masail)
Neeche defect P1 baad mein mila. Verify nahi: client ke lots.

**Defect P1: processed lot number ke bajaye internal ID dikhta hai**

| Item | Tafseel |
|---|---|
| Actual behaviour | Summary row *Packed Lot* mein `b249d548-ce64-49ff-9cee-a65906ff8f24` jaisa ID; Lines tab ke *Sources* column mein `packed_lot_id: <ID>`. |
| Expected nateeja (matlooba nateeja, confirm shuda business rule nahi) | Dono jagah packed lot number, misaal PK-0001. |
| Dobara paida karne ke steps | 1. Unpack / Re-process: koi packed lot kholein aur save karein. 2. List mein entry par click karein. 3. Summary aur Lines parhein. |
| Jin views par asar | Unpack Detail View: Summary aur Lines. |
| User par asar | User un jaghon se nahi parh sakta ke kaunsa lot khola gaya. Summary mein *Lot no* row mein number bhi hai. Print / PDF: check nahi hua. |
| Technical wajah | `services/detail_service.py`: naam wali list `_NAMED` mein `processed_lot` nahi, is liye `_name` ID ko waise hi lautata hai. Line tabs mein nested value apni stored key (`packed_lot_id`, `printed_lot_id`) ke saath chhapti hai. |
| Source ka saboot | `services/detail_service.py` mein `_NAMED`, `_name`, `_text`, `_document`; `migrations/0055_opening_stock.sql` mein view `processed_lot`. |
| Database relationship | Stored ID (`lot_id`, `processed_lot_id`, ya `sources` ke andar `packed_lot_id` / `printed_lot_id`) `processed_lot.id` ki taraf ishara karta hai; number `processed_lot.lot_no` hai. |
| Code change chahiye | Haan, sirf display mein. Test ke taur par `processed_lot` memory mein list mein add kiya: Unpack, In-house Packing aur Stock Adjustment wale masle ghayab ho gaye. Is tabdeeli ke saath hidden-field rules test nahi hue. Koi file nahi badli. Line tab ke key naam phir bhi rahenge. |
| Verification status | [R] throwaway databases par Detail View banaya, working tree; Unpack last commit par bhi. [S] |

![P1](screenshots/unpack_detail.png)

#### 15. Change-Impact Analysis (badlao ka asar)
Lot tracing (`source_thans`), stock aur ujrat par asar.

#### 16. Verification Status (kya verify hua)
**Needs Verification [NV]. Abhi check nahi hua:** Client ke lots; server upload.

| Cheez | Haalat |
|---|---|
| Source parha | Haan [S] |
| Local database par chalaya | Kholna, repack, grey wapsi, inkaar [R] |
| Client lots, server | Verify nahi hua |
| Fully Verified | **Nahi** |

![Unpack / Re-process ](screenshots/processing_unpack_0.png)

| No | Screen |
|---|---|
| 1 | Add line |
| 2 | Remove line |
| 3 | Save |
| 4 | New |
| 5 | Columns |
| 6 | Excel |
| 7 | PDF |
| 8 | Print |
| 9 | date |
| 10 | lot_id |
| 11 | units |
| 12 | unpack_reason |
| 13 | repack |
| 14 | piece_length_m |
| 15 | pieces |
| 16 | fents |
| 17 | material_cost |
| 18 | notes |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Add line | Grid mein ek khali line add karta hai. Grid ke neeche totals lines ke hisaab se badalte hain. | Only on Save |
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Remove line | Selected line form se hata deta hai. | Only on Save |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `unpack.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `unpack.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `unpack` (Inferred) |

##### `unpack.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `unpack.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `unpack.lot_id`

Urdu help (app se): کھولنے کے لیے پیک لاٹ

|  |  |
|---|---|
| Maqsad | Kholne wala packed lot |
| Input type | ref |
| Source | Needs Verification (list: packed_lots) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['lot_id']`, doc_type `unpack` (Inferred) |

##### `unpack.units`

Urdu help (app se): کتنے پیس یا پیک کھولنے ہیں

|  |  |
|---|---|
| Maqsad | Kitne pieces ya packs kholne hain |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['units']`, doc_type `unpack` (Inferred) |

##### `unpack.unpack_reason`

Urdu help (app se): مال کیوں کھولا جا رہا ہے

|  |  |
|---|---|
| Maqsad | Maal kyun khola ja raha hai |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['unpack_reason']`, doc_type `unpack` (Inferred) |

##### `unpack.repack`

Urdu help (app se): اسی اندراج میں دوبارہ پیک کریں

|  |  |
|---|---|
| Maqsad | Isi entry mein kapra dobara pack karein |
| Input type | check |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['repack']`, doc_type `unpack` (Inferred) |

##### `unpack.piece_length_m`

Urdu help (app se): نئے پیس کی لمبائی میٹر میں

|  |  |
|---|---|
| Maqsad | Naye piece ki lambai meters mein |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['piece_length_m']`, doc_type `unpack` (Inferred) |

##### `unpack.pieces`

Urdu help (app se): دوبارہ پیک ہوئے پیس

|  |  |
|---|---|
| Maqsad | Dobara pack hue pieces |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['pieces']`, doc_type `unpack` (Inferred) |

##### `unpack.fents`

Urdu help (app se): بچے ہوئے چھوٹے ٹکڑے، میٹر میں

|  |  |
|---|---|
| Maqsad | Bache hue chhote tukre, meters mein |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['fents']`, doc_type `unpack` (Inferred) |

##### `unpack.material_cost`

Urdu help (app se): پولی بیگ، کارٹن اور لیبل کا خرچ

|  |  |
|---|---|
| Maqsad | Poly bags, cartons aur labels |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['material_cost']`, doc_type `unpack` (Inferred) |

##### `unpack.employee_id`

Urdu help (app se): کس مزدور نے کتنے پیس پیک کیے

|  |  |
|---|---|
| Maqsad | Pack karne wala worker, aur kitne pieces |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `employee_id` (Inferred) |

##### `unpack.notes`

Urdu help (app se): اس اندراج سے متعلق نوٹ

|  |  |
|---|---|
| Maqsad | Is entry ke bare mein koi note |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['notes']`, doc_type `unpack` (Inferred) |

##### `unpack.lot_no`

Urdu help (app se): کھولی گئی لاٹ کا نمبر

|  |  |
|---|---|
| Maqsad | Khole gaye lot ka number |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `unpack.unit`

Urdu help (app se): لاٹ کا یونٹ

|  |  |
|---|---|
| Maqsad | Lot ka unit |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `unpack.meters`

Urdu help (app se): کھولے گئے مال کے میٹر

|  |  |
|---|---|
| Maqsad | Khole gaye units ka kapra |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `unpack.quality_id`

Urdu help (app se): کپڑے کی کوالٹی

|  |  |
|---|---|
| Maqsad | Kapre ki quality |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `unpack.owner`

Urdu help (app se): اپنا یا گاہک کا کپڑا

|  |  |
|---|---|
| Maqsad | Apna ya client ka kapra |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `unpack.loss`

Urdu help (app se): دوبارہ پیکنگ میں ضائع کپڑا

|  |  |
|---|---|
| Maqsad | Repacking mein zaya kapra |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `unpack.cost_per_unit`

Urdu help (app se): نئے پیس کی لاگت

|  |  |
|---|---|
| Maqsad | Ek naye piece ki cost |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `unpack.cost_per_meter`

Urdu help (app se): ایک میٹر کی لاگت

|  |  |
|---|---|
| Maqsad | Ek meter ki cost |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

### 5.5 Stock at Processors and Reconciliation

**Kahan se kholen (Navigation path):** Processing → Stock at Processors and Reconciliation · **Status:** In Progress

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

![Stock at Processors and Reconciliation ](screenshots/processing_processor_stock_0.png)

| No | Screen |
|---|---|
| 1 | Only cloth still out |
| 2 | Print statement |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| Only cloth still out | Needs Verification | Needs Verification |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Print statement | Needs Verification | Needs Verification |


## 6. Inventory

### Inventory: poora module ek kahani mein

Inventory module ek sawal ka jawab deta hai: **hamare paas kya hai, kahan hai, aur kis ka hai?**

App koi "current stock" number save nahi karta jise koi type karke badal sake. Operations, Processing, Sales ya
Inventory ki har entry **stock movements** likhti hai: plus ya minus quantity, kisi jagah par, kisi owner ke liye.
Stock screen un movements ka total hai (rule INV-01). Is liye agar koi figure ghalat lage to **Stock Movement
History** dikhati hai ke kis entry ne wo banaya.

Stock in **jagahon (places)** par ho sakta hai: Tana store, Bana store, At sizing, Beams ready, On loom, Bana on
looms, Grey cloth, At processor, Printed, Packed, Fents, Sold awaiting dispatch, Waste.

**Owner**: "Own", ya job work client. Client ka stock hamari building mein hai magar hamari property nahi.

#### Do qism ki screens
| Qism | Screens | Kaam |
|---|---|---|
| Views (read only) | Stock Summary, Yarn Stock, Beam Stock, Cloth Stock, Waste Stock, Stock Movement History | Figures dikhati hain; kuch nahi badalti |
| Entries (stock badalti hain) | Waste Disposal, Than Tools, Yarn Use Change, Stock Adjustment, Opening Stock | Entries save, edit aur cancel |

#### Kaunsi entry istemal karein
| Aap chahte hain | Istemal karein |
|---|---|
| Software shuru karte waqt maujooda stock dalna | Opening Stock |
| Waste nikalna ya dobara istemal karna | Waste Disposal |
| Than ka grade badalna, kaatna, ya rag mark karna | Than Tools |
| Tana yarn ko Bana mein, ya ulta, istemal karna | Yarn Use Change |
| Book ko physical count ke mutabiq theek karna | Stock Adjustment |

#### Kaun kya kar sakta hai (built-in roles)
| Screen | Owner | Manager | Accountant | Viewer |
|---|---|---|---|---|
| Read-only views | View | View | View | View |
| Than Tools, Yarn Use Change | Add, view, edit, cancel | Add, view | View | Access nahi |
| Stock Adjustment, Opening Stock | Add, view, edit, cancel | Access nahi | View | Access nahi |
| Waste Disposal | Add, view, edit, cancel | Add, view | Add, view, edit | View |

Source: `domain/permissions.py` [S]. Owner inhein badal sakta hai. Sirf Owner ki screens chalayi gayin; Stock
Adjustment aur Opening Stock par Manager ka inkaar runtime par confirm hua [R].

#### Evidence tags
[R] app ka code throw-away database par chala kar verify kiya (`tools/docs_inventory.py`); [S] source mein parha;
[U] screen par dekha; [NV] Needs Verification.

#### Is module ki findings, ek jagah
| # | Finding | Asar | Evidence |
|---|---|---|---|
| F1 | Saved Stock Adjustment edit karne par difference aaj ke stock se dobara calculate hota hai (PD-99) | Sirf alfaz badalne se bhi stock badal sakta hai | [R] |
| F2 | Disposal se becha gaya waste "Sold Pounds" column mein nahi aata | "Sold Pounds" 0 dikhata hai aur "Received Pounds" bechi hui quantity jitna kam | [R][S] |
| F3 | Opening yarn ka Yarn Stock mein koi column nahi | Balance sahi hai, magar columns ka jor us ke barabar nahi | [R][S] |
| F4 | Processed, split ya fent mark kiye gaye thans ka status "Adjusted out" aata hai | Status gumrah karta hai; meters sahi hain | [R][S] |
| F5 | Where-Is mein bina quality wali row aati hai aur waste Pounds "Sold Awaiting Dispatch" mein gine jate hain | Ek total mein Pounds, meters aur pieces mil jate hain | [R][U] |
| F6 | Opening Waste Owner = Client qabool karta hai magar waste Own book karta hai | Client ka waste hamara dikhta hai | [R][S] |
| F7 | Opening Stock mein do tabs ka number "3." hai | Sirf dikhawat | [U] |

Documentation ke dauran application ka koi behaviour nahi badla gaya.

<!-- module-extension -->

#### Defect register (27-12-2026 ka audit)

F1 se F7, P1 aur P2 open hain. Application code mein koi tabdeeli nahi ki gayi.

##### F1 (PD-99): purani Stock Adjustment edit karne se stock badalta hai

| Item | Tafseel |
|---|---|
| Defect ID | F1 / PD-99 |
| Module / submodule | Inventory / Stock Adjustment |
| Description | Purani adjustment ka edit save karne par difference aaj ke stock se dobara nikalta hai. |
| Dobara paida karne ke steps | 1. Adjustment save karein (system 275, counted 273). 2. Waste reuse se lot mein 5 Pounds daalein. 3. Adjustment kholein, sirf reason ka text badlein, Save. |
| Expected behaviour | Sirf alfaaz badlein; difference -2 hi rahe. |
| Actual behaviour | System 280 ho jata hai, difference -7, balance 273. Baad wale 5 Pounds nikal jate hain. |
| Business par asar | Sirf text theek karna khamoshi se stock badal sakta hai. |
| Data integrity par asar | Zyada: naye count ke baghair stock quantity badalti hai. |
| Jin modules par asar ho sakta hai | Saare stock views, Sizing, Production, sales availability, Stock at Processors |
| Known workaround | Purani adjustment edit na karein. Jab tak masla investigate aur hal na ho, nayi adjustment banayein. |
| Technical investigation | `StockAdjustment.build` (`services/ops/inventory.py`) har save par, edit par bhi, maujooda balance parhta hai aur counted - system nikalta hai. Dobara khula form bhi maujooda figures dikhata hai. |
| Verification status | Runtime par reproduce hua [R] |
| Business faisla chahiye | Haan: edit asal system quantity rakhe, dobara hisaab kare, ya block ho? |

##### F2: Disposal se bika waste Sold Pounds mein nahi

| Item | Tafseel |
|---|---|
| Defect ID | F2 |
| Module / submodule | Inventory / Waste (Waste Stock) |
| Description | Sell action se bika waste Sold Pounds column mein nahi gina jata. |
| Dobara paida karne ke steps | 1. 13.19 Pounds sizing waste ho. 2. 11 Pounds write off, reuse aur give away karein. 3. Sell action se 1 Pound bechein. 4. Waste Stock kholein. |
| Expected behaviour | Received 13.19, Sold 1.00, Disposed 11.00, Balance 1.19. |
| Actual behaviour | Received 12.19, Sold 0.00, Disposed 11.00, Balance 1.19. |
| Business par asar | Waste ki sale aur received waste kam dikhte hain. |
| Data integrity par asar | Balance sahi hai; report ke do columns ghalat. |
| Jin modules par asar ho sakta hai | Waste Stock, jo bhi waste ko Other Sales se milata ho |
| Known workaround | Unresolved. Koi verify shuda workaround nahi. |
| Technical investigation | `waste_by_source` (`services/inventory/stock.py`) sirf source `waste_sale` ginta hai; Disposal se hui sale source `sale` post karti hai, jo kisi column mein nahi. |
| Verification status | Runtime par reproduce [R] aur source mein parha [S] |
| Business faisla chahiye | Nahi: column mein sale shamil honi chahiye. |

##### F3: opening yarn ka Yarn Stock mein column nahi

| Item | Tafseel |
|---|---|
| Defect ID | F3 |
| Module / submodule | Inventory / Yarn Stock |
| Description | Opening Stock se aaya yarn balance mein hai magar kisi movement column mein nahi. |
| Dobara paida karne ke steps | 1. 200 Pounds ka opening yarn lot likhein. 2. Yarn Stock kholein. |
| Expected behaviour | Columns ka jama balance ke barabar ho. |
| Actual behaviour | Received 0.00, Balance 200. |
| Business par asar | Row apne columns se samajh nahi aati. |
| Data integrity par asar | Balance sahi hai; dikhawa adhoora. |
| Jin modules par asar ho sakta hai | Yarn Stock aur us ke exports |
| Known workaround | Unresolved. Koi verify shuda workaround nahi. Stock Movement History mein opening movement dikhti hai [R]. |
| Technical investigation | `yarn_stock` (`services/inventory/stock.py`) mein source `opening` ka column nahi, na `sale` ka (sale wala case nahi chalaya [NV]). |
| Verification status | Opening case reproduce [R]; sale case sirf source [S] |
| Business faisla chahiye | Haan: kaunsa column, ya naya? |

##### F4: process, split aur fent hue thans Adjusted out dikhte hain

| Item | Tafseel |
|---|---|
| Defect ID | F4 |
| Module / submodule | Inventory / Cloth Stock (By Item) |
| Description | Processing, split ya fent se grey stock chhorne wala than Adjusted out dikhta hai. |
| Dobara paida karne ke steps | 1. Than processing par bhej kar wapas lein, ya split karein, ya fent mark karein. 2. Cloth Stock, By Item kholein. |
| Expected behaviour | Status batae ke kya hua. |
| Actual behaviour | Koi adjustment na hone ke bawajood status Adjusted out (TH-0001, TH-0007, TH-0008). |
| Business par asar | Staff samajh sakta hai ke stock haath se write off hua. |
| Data integrity par asar | Meters sahi; status gumrah karta hai. |
| Jin modules par asar ho sakta hai | Cloth Stock, than tracing, exports |
| Known workaround | Unresolved. Koi verify shuda workaround nahi. Stock Movement History mein than ki movements asal wajah dikhati hain [R]. |
| Technical investigation | `than_status` (`services/inventory/stock.py`) processor par balance ho to At processor, phir Sold ya Delivered; baqi sab Adjusted out. |
| Verification status | Reproduce [R] aur source mein parha [S] |
| Business faisla chahiye | Haan: status ke naam kya hon. |

##### F5: Where-Is mein bika waste kapre ke saath mil jata hai

| Item | Tafseel |
|---|---|
| Defect ID | F5 |
| Module / submodule | Inventory / Cloth Stock (Where-Is) |
| Description | Bika hua magar dispatch na hua waste kapre ke table mein aata hai. |
| Dobara paida karne ke steps | 1. 1 Pound waste bechein, gatepass na banayein. 2. Cloth Stock, Where-Is kholein. |
| Expected behaviour | Sirf kapre ki quantities. |
| Actual behaviour | Khali quality wali row; Sold Awaiting Dispatch mein 1.00 (Pounds) jama. |
| Business par asar | Total ko kapra samajh kar parha nahi ja sakta. |
| Data integrity par asar | Stored data ghalat nahi; total mein units mil jate hain. |
| Jin modules par asar ho sakta hai | Where-Is view aur exports |
| Known workaround | Unresolved. Koi verify shuda workaround nahi. |
| Technical investigation | `where_is` (`services/inventory/cloth.py`) sold-awaiting-dispatch ki har movement leta hai; waste movements ki quality nahi hoti. |
| Verification status | Reproduce [R], screen par dekha [U] |
| Business faisla chahiye | Haan: waste wahan chhupayein ya alag dikhayein? |

##### F6: client ka opening waste Own ke naam book hota hai

| Item | Tafseel |
|---|---|
| Defect ID | F6 |
| Module / submodule | Inventory / Opening Stock (Waste) |
| Description | Waste tab Owner = Client qabool karta hai magar waste Own ke naam save hota hai. |
| Dobara paida karne ke steps | 1. Opening Stock, Waste tab. 2. Owner Client, client chunein. 3. Save. 4. Waste ka owner dekhein. |
| Expected behaviour | Waste client ka ho, ya choice refuse ho. |
| Actual behaviour | Stored owner own hai. |
| Business par asar | Client ka maal hamara dikhta hai aur bik sakta hai. |
| Data integrity par asar | Zyada: stock movement par ghalat owner. |
| Jin modules par asar ho sakta hai | Waste Stock, Disposal, Stock Summary, job work reconciliation |
| Known workaround | Unresolved. Koi verify shuda workaround nahi. |
| Technical investigation | `OpeningWaste.rows` (`services/ops/opening.py`) owner own set karta hai aur `p.movement` bina owner ke bulata hai. |
| Verification status | Reproduce [R] aur source mein parha [S] |
| Business faisla chahiye | Haan: client ka opening waste allow ho, ya choice hata di jaye? |

##### F7: Opening Stock ke do tabs par number 3

| Item | Tafseel |
|---|---|
| Defect ID | F7 |
| Module / submodule | Inventory / Opening Stock |
| Description | Grey Cloth aur Printed, Packed, Fents dono par number 3 hai. |
| Dobara paida karne ke steps | Opening Stock khol kar tab ke naam parhein. |
| Expected behaviour | Har tab ka apna number ho. |
| Actual behaviour | Do tabs 3 se shuru hote hain. |
| Business par asar | Training mein halki uljhan. |
| Data integrity par asar | Koi nahi. |
| Jin modules par asar ho sakta hai | Opening Stock screen |
| Known workaround | Unresolved. Koi verify shuda workaround nahi. Number nahi, tab ka naam istemal karein. |
| Technical investigation | `ui/pages/operations.py` mein dono tab labels 3 se shuru. |
| Verification status | Screen par [U] aur source mein [S] |
| Business faisla chahiye | Nahi. |

**Defect P1: processed lot number ke bajaye internal ID dikhta hai**

| Item | Tafseel |
|---|---|
| Actual behaviour | Summary row *Printed / Packed / Fent Lot* mein internal ID. |
| Expected nateeja (matlooba nateeja, confirm shuda business rule nahi) | Lot number, misaal PL-0001. |
| Dobara paida karne ke steps | 1. Stock Adjustment: Stock Place Printed, lot chunein, ginti aur reason likhein, save karein. 2. Entry par click karein. |
| Jin views par asar | Printed, packed ya fent lot ki Stock Adjustment Detail View: Summary. |
| User par asar | User nahi parh sakta ke kaunsa lot adjust hua. Parhne layak lot number wali row nahi mili. Print / PDF: check nahi hua. |
| Technical wajah | `services/detail_service.py`: naam wali list `_NAMED` mein `processed_lot` nahi, is liye `_name` ID ko waise hi lautata hai. Line tabs mein nested value apni stored key (`packed_lot_id`, `printed_lot_id`) ke saath chhapti hai. |
| Source ka saboot | `services/detail_service.py` mein `_NAMED`, `_name`, `_text`, `_document`; `migrations/0055_opening_stock.sql` mein view `processed_lot`. |
| Database relationship | Stored ID (`lot_id`, `processed_lot_id`, ya `sources` ke andar `packed_lot_id` / `printed_lot_id`) `processed_lot.id` ki taraf ishara karta hai; number `processed_lot.lot_no` hai. |
| Code change chahiye | Haan, sirf display mein. Test ke taur par `processed_lot` memory mein list mein add kiya: Unpack, In-house Packing aur Stock Adjustment wale masle ghayab ho gaye. Is tabdeeli ke saath hidden-field rules test nahi hue. Koi file nahi badli. Line tab ke key naam phir bhi rahenge. |
| Verification status | [R] throwaway databases par Detail View banaya, working tree; Unpack last commit par bhi. [S] |

**Defect P2: cancelled entry ke Effects tab mein internal IDs dikhte hain**

| Item | Tafseel |
|---|---|
| Actual behaviour | Entry cancel karne ke baad Effects tab, table *Stock movements*, column *Item* mein internal ID. |
| Expected nateeja (matlooba nateeja, confirm shuda business rule nahi) | Lot ya beam number, jaisa cancel se pehle. |
| Dobara paida karne ke steps | 1. Opening Stock: opening yarn ya beams save karein. 2. Entry cancel karein. 3. Dobara kholein, Effects tab. |
| Jin views par asar | Cancelled Opening Yarn aur Opening Beams Detail Views: Effects. |
| User par asar | Cancelled entry ki history lot ya beam number se nahi parhi ja sakti. Stock figures par asar nahi. |
| Technical wajah | Number aisi view se dhoonda jata hai jo cancelled entry ke lots ya beams nahi lautati, is liye `_name` ID lautata hai. |
| Source ka saboot | `services/detail_service.py` mein `_name` aur `_NAMED`; views `yarn_lot` aur `beam`. |
| Database relationship | `stock_movement.lot_id` / `beam_id` aisi rows ki taraf hain jo cancel ke baad `yarn_lot` / `beam` nahi lautatein. |
| Code change chahiye | Haan, display mein. Koi fix try nahi ki. |
| Verification status | [R] Bora Entry, Sizing Output, Direct Beam Receipt, Opening Yarn aur Opening Beams throwaway databases par, working tree. Cancelled Sizing Input, Unpack, In-house Packing aur Receive from Processing mein ID nahi dikha. Doosri entry types: test nahi hui. [S] |

### 6.1 Stock Summary

**Kahan se kholen (Navigation path):** Inventory → Stock Summary · **Status:** In Progress

#### 1. Business Purpose (maqsad)
Factory ka saara stock ek nazar mein: har stock jagah ke liye ek tile. Owner is se dekhta hai ke maal kahan atka
hua hai (maslan sizing par bohat yarn, ya processors ke paas bohat kapra).

#### 2. UI Overview (screen ka taaruf)
![Stock Summary](screenshots/inv_stock_summary.png)

#### 3. Field-by-Field Explanation (har field)
| Field | Kaise | Matlab |
|---|---|---|
| Owner | Dropdown, optional | All owners, Own, ya ek client |
| Up to | Date, optional | Us date ki position |

#### 4. Buttons and Actions (buttons aur kaam)
| Action | Natija |
|---|---|
| Filter badalna | Tiles dobara calculate hoti hain |
| Tile par double click | Stock Movement History us jagah ke saath khulti hai |
| Stock Value (Own) par mouse | Note batata hai kya gina gaya |

#### 5. Step-by-Step Workflow (qadam ba qadam)
**Aap kya karna chahte hain:** aaj ki, ya kisi purani date ki, stock position parhna.

**Shuru karne se pehle:** kuch type nahi karna. Figures pehle se save entries se aate hain.

1. **Inventory > Stock Summary** kholein. Har tile par naam, quantity aur unit hai.
2. **Owner** (optional). "All owners" hamara aur clients ka stock jorta hai. Sirf apni property ke liye "Own", ya
   "un ka kya kuch hamare paas hai?" ke liye client ka naam chunein.
3. **Up to** (optional date). Khali matlab abhi tak. Date dein to sirf us din tak ki movements ginti hain, maslan
   month end ki position.
4. Tile par double click karein. **Stock Movement History** us jagah tak mehdood khulti hai, taake dekh sakein kin
   entries ne figure banaya.

**Buttons:** Save, Add ya Delete nahi hai. Screen sirf parhti hai.

**Tiles kaise calculate hoti hain** [S]
- Tile us jagah ki movements ka total hai.
- *Ready Beams* do numbers dikhata hai: kitne beams, aur un ki kul lambai meters mein.
- *Beams on Looms* wo warp meters hain jo abhi bune nahi gaye.
- Processing wali tiles (Grey at Processors, Printed, Packed, Fents) sirf tab aati hain jab Processing feature on ho.
- Packed goods unit ke hisab se ginte hain; packs, cartons aur bales hon to alag tiles aati hain.
- *Waste* ki ek total tile hai aur har us waste source ki alag tile jis mein stock ho.
- *Stock Value (Own)* sirf us user ko dikhta hai jise cost dekhne ka haq ho. Yeh apna yarn lot rate par aur apna
  wo kapra hai jis ki cost maloom ho. Jab kuch stock ki cost na ho to tile par **(yarn only)** likha aata hai. Ise
  kam-az-kam samjhein, poori value nahi.

**Amli misaal** [R]: test entries se pehle screen par Tana 38 Pounds, Bana 295 Pounds, 1 ready beam, grey cloth 500 m,
waste 22.98 Pounds tha. Is chapter set ki Inventory entries (opening stock samet) ke baad Tana 258 Pounds, Bana 278 Pounds,
2 ready beams, grey cloth 476 m, waste 27.98 Pounds.

**Save ke baad:** kuch save nahi hota.

**Kuch ajeeb ho to:** negative tile laal hoti hai [S]; us ki movements khol kar wajah dhoondein.

#### 6. Business Logic (kaam ke rules)
Read only. `stock.summary()` `stock_movement_live` rows ko place ke hisab se jorta hai. Cancelled aur refused
entries nahi gini jatin.

#### 7. Calculations and Validations (hisaab aur checks)
| Value ya check | Rule |
|---|---|
| Tile ki quantity | Us jagah ki live movements ka jama, Owner aur Up to filter ke baad |
| Stock Value (Own) | Apna yarn lot rate par + apna kapra jis ki cost maloom ho |
| Minus wali tile | Laal dikhti hai |

#### 8. Data Flow (data kahan jata hai)
| Qadam | Kya hota hai |
|---|---|
| 1. Kholna ya filter | `SummaryPage` `stock.summary()` bulata hai |
| 2. Parhna | Sirf local SQLite view `stock_movement_live` |
| 3. Dikhana | Tiles banti hain; kuch likha ya upload nahi hota |

#### 9. Technical Mapping (code se taluq)
`ui/pages/stock_page.py` (`SummaryPage`), `services/inventory/stock.py` (`summary`, `_stock_value`,
`_cloth_value`), filters `services/inventory/filters.py`. Local read; koi server function nahi. Permission
`inventory.stock_summary`. Poori table: `Technical_Mapping.md`.

#### 10. Module Dependencies (doosre modules se taluq)
Stock hilane wali har entry par depend karta hai. Ghalat figure source entry mein, ya Stock Adjustment se, theek
hota hai, yahan kabhi nahi. Kisi entry ka movement post karne ka tareeqa badlein to yeh tiles badlengi.

#### 11. Error Handling (errors)
View haq na ho to screen nahi khulti. Cost haq na ho to value tile nahi milti.

#### 12. Edge Cases (khaas halaat)
| Edge case | Kya hota hai | Evidence |
|---|---|---|
| Jagah par stock nahi | Zero ya tile nahi | [S] |
| Kuch cost na maloom | Value tile yarn only kehti hai | [S] |
| Purani date | Sirf us date tak ki movements | [S] |

#### 13. Testing Scenarios (test ke tareeqe)
`tests/test_inventory.py` aur `tests/test_inventory_pages.py` baaqi Inventory test files ke saath pass hue (96
passed, 27-12-2026) [R].

#### 14. Known Issues (maloom masail)
Is screen ki koi khaas finding nahi. 1366-pixel screen par tiles door door hain [U].

#### 15. Change-Impact Analysis (badlao ka asar)
| Agar aap badlein | Yeh bhi check karein |
|---|---|
| Nayi stock jagah | Tiles, Movement History `PLACES`, adjustment places |
| Cost ke rules | Value tile aur kaun dekh sakta hai |

#### 16. Verification Status (kya verify hua)
**Needs Verification [NV]. Abhi check nahi hua:** Manager, Accountant aur Viewer ki screen; processing-off layout; bare data par speed.

| Cheez | Haalat |
|---|---|
| Source parha | Haan [S] |
| Local database par chalaya | Upar [R] wale hisse |
| Server, doosre roles, bara data | Verify nahi hua |
| Fully Verified | **Nahi** |

![Stock Summary ](screenshots/inventory_stock_summary_0.png)

### 6.2 Yarn Stock

**Kahan se kholen (Navigation path):** Inventory → Yarn Stock · **Status:** In Progress

#### 1. Business Purpose (maqsad)
Lot ba lot dikhata hai ke kitna yarn aaya, kahan gaya aur kitna bacha.

#### 2. UI Overview (screen ka taaruf)
![Yarn Stock](screenshots/inv_yarn_stock.png)

#### 3. Field-by-Field Explanation (har field)
| Field | Matlab |
|---|---|
| Owner | All, Own ya ek client |
| Lot | Ek lot |
| Count | Yarn count |
| Up to | Us date ki position |

#### 4. Buttons and Actions (buttons aur kaam)
| Action | Natija |
|---|---|
| Row par click ya Enter | Lot Detail View |
| Columns | Columns dikhana ya chhupana |
| Excel / PDF / Print | Dikhayi gayi list export |

#### 5. Step-by-Step Workflow (qadam ba qadam)
**Aap kya karna chahte hain:** "lot T-031 kitna bacha hai?" ya "kaunse lots purane hain?" ka jawab.

**Shuru karne se pehle:** lots Bora Entry, job work yarn receipt, ya Opening Stock se bante hain.

1. **Inventory > Yarn Stock** kholein. Har row ek lot hai.
2. **Owner**, **Lot**, **Count** (yarn count, maslan 30) aur **Up to** se list chhoti karein.
3. Row bayen se dayen parhein: *Received Pounds*, *Sent to Sizing*, *Returned* (sizing se wapas),
   *Issued to Looms*, *Purchase Return* (supplier ya client ko wapas), *Use Change* (Tana aur Bana ke darmiyan),
   *Adjusted* (count corrections), *Balance Pounds*.
4. Cost haq wale users ko *Rate per Pound* aur *Value* = balance × rate bhi dikhta hai.
5. *Days in Stock* lot ki date se aaj tak ke din hain.
6. Row par click karein to lot ka Detail View khulta hai.
7. **Search**, **Columns**, **Excel**, **PDF** aur **Print** dikhayi ja rahi list par kaam karte hain; data nahi
   badalte.

**Calculation** [S]: Balance = Tana aur Bana stores mein lot ki saari movements ka total. Sizing par para yarn is
balance mein nahi.

**Amli misaal** [R]: lot T-031 ko 500 Pounds mila, 500 sizing gaya, 38 wapas: balance 38. Lot B-032 ko 500 mila, 205
looms ko issue: balance 295.

**Saved data aur aage istemal:** screen kuch save nahi karti. Sizing Input, Daily Production aur Bana Issue inhi
balances se lete hain.

**Exceptions:** negative balance laal shade hota hai [S]. Jis lot ki cost nahi us ki value khali.

#### 6. Business Logic (kaam ke rules)
`stock.yarn_stock()` movements ko lot aur entry ki qism ke hisab se group karta hai. "Received" Bora,
beam-finished aur doffing returns, aur lot mein reuse hua waste jorta hai.

#### 7. Calculations and Validations (hisaab aur checks)
| Value ya check | Rule |
|---|---|
| Balance Pounds | Lot ki Tana aur Bana store movements ka jama |
| Value | Balance × rate per Pound (sirf cost ka haq ho) |
| Days in Stock | Aaj − lot ki date |

#### 8. Data Flow (data kahan jata hai)
| Qadam | Kya hota hai |
|---|---|
| 1. Filter | Owner, Lot, Count, Up to |
| 2. Parhna | `stock.yarn_stock()` movements ko lot aur source ke hisaab se jorta hai |
| 3. Dikhana | Har lot ki ek row; kuch likha nahi jata |

#### 9. Technical Mapping (code se taluq)
`stock_page.YARN`, `services/inventory/stock.py` (`yarn_stock`, `lot_cost`), view `stock_movement_live`, table
`yarn_lot`. Permission `inventory.yarn_stock`.

#### 10. Module Dependencies (doosre modules se taluq)
Bora Entry, Sizing Input aur Output, Daily Production, Bana Issue, Yarn Purchase Return, Yarn Use Change, Stock
Adjustment, Waste Disposal (Reuse), Opening Stock. Yarn movement ki nayi qism ko yahan column bhi dena hoga, warna
columns ka jor nahi milega (section 14 dekhein).

#### 11. Error Handling (errors)
Read only, is liye validation errors nahi.

#### 12. Edge Cases (khaas halaat)
| Edge case | Kya hota hai | Evidence |
|---|---|---|
| Opening lot | Column ke baghair balance (F3) | [R] |
| Lot mein reuse hua waste | Received mein gina jata hai | [R] |
| Minus balance | Row laal | [S] |

#### 13. Testing Scenarios (test ke tareeqe)
`tests/test_inventory.py` pass [R]. Neeche di findings ka koi test nahi.

#### 14. Known Issues (maloom masail)
**F3 [R][S]:** Opening Stock se aaya yarn *Balance* mein hai magar kisi column mein nahi. Lot OP-T1 ne Received
0.00 aur Balance 200 dikhaya. Isi code mein beche gaye yarn (source type `sale`) ka bhi column nahi [S]; yahan
yarn sale nahi chalayi gayi [NV].

**Yeh bhi [S]:** lot mein reuse hua waste *Received Pounds* mein gina jata hai. Lot B-032 ne 5 Pounds waste reuse ke
baad 505 dikhaya [R].

#### 15. Change-Impact Analysis (badlao ka asar)
| Agar aap badlein | Yeh bhi check karein |
|---|---|
| Yarn ki nayi movement | Us ka column add karein, warna columns balance ke barabar nahi honge |
| Lot costing | Value column, Stock Summary value tile |

#### 16. Verification Status (kya verify hua)
**Needs Verification [NV]. Abhi check nahi hua:** Yarn sale ke baad columns; screen par client lots; doosre roles ki screen; bari lists.

| Cheez | Haalat |
|---|---|
| Source parha | Haan [S] |
| Local database par chalaya | Upar [R] wale hisse |
| Server, doosre roles, bara data | Verify nahi hua |
| Fully Verified | **Nahi** |

![Yarn Stock ](screenshots/inventory_yarn_stock_0.png)

| No | Screen |
|---|---|
| 1 | Columns |
| 2 | Excel |
| 3 | PDF |
| 4 | Print |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |

#### Fields

##### `yarn_stock.lot_no`

Urdu help (app se): لاٹ: ایک بل سے آنے والے دھاگے کی کھیپ

|  |  |
|---|---|
| Maqsad | Ek bill se aaye yarn ka ek batch |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `yarn_stock.owner`

Urdu help (app se): مال کس کا ہے: ہمارا یا جاب ورک گاہک کا

|  |  |
|---|---|
| Maqsad | Maal kis ka hai: hamara apna ya job-work client ka |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `yarn_stock.yarn_type`

Urdu help (app se): دھاگے کی قسم (مٹیریل)

|  |  |
|---|---|
| Maqsad | Yarn ka material |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `yarn_stock.count`

Urdu help (app se): کاؤنٹ: دھاگے کی موٹائی؛ زیادہ کاؤنٹ = باریک دھاگہ

|  |  |
|---|---|
| Maqsad | Yarn ki motai; bara number = bareek |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `yarn_stock.use`

Urdu help (app se): دھاگہ تانے کے لیے ہے یا بانے کے لیے

|  |  |
|---|---|
| Maqsad | Yarn tana ke liye hai ya bana ke liye |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `yarn_stock.received`

Urdu help (app se): اس لاٹ میں آئے ہوئے پاؤنڈ

|  |  |
|---|---|
| Maqsad | Is lot mein aaye Pounds |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `yarn_stock.sent`

Urdu help (app se): سائزنگ کو بھیجے گئے پاؤنڈ

|  |  |
|---|---|
| Maqsad | Sizing bheje gaye Pounds |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `yarn_stock.returned`

Urdu help (app se): سائزنگ سے واپس آئے پاؤنڈ

|  |  |
|---|---|
| Maqsad | Sizing se wapas aaye Pounds |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `yarn_stock.issued`

Urdu help (app se): لومز کو دیے گئے پاؤنڈ

|  |  |
|---|---|
| Maqsad | Looms ko diye gaye Pounds |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `yarn_stock.purchase_return`

Urdu help (app se): سپلائر یا گاہک کو واپس دیا گیا دھاگہ، پاؤنڈ

|  |  |
|---|---|
| Maqsad | Supplier ya client ko wapas yarn, Pounds |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `yarn_stock.use_change`

Urdu help (app se): تانا اور بانا کے درمیان منتقل پاؤنڈ

|  |  |
|---|---|
| Maqsad | Tana aur Bana ke darmiyan shift hue Pounds |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `yarn_stock.adjusted`

Urdu help (app se): اسٹاک ایڈجسٹمنٹ سے بدلی گئی مقدار

|  |  |
|---|---|
| Maqsad | Stock adjustments se badli quantity |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `yarn_stock.balance`

Urdu help (app se): اس وقت اسٹاک میں پاؤنڈ

|  |  |
|---|---|
| Maqsad | Abhi stock mein Pounds |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | No |
| Options | Needs Verification |
| Formula | Stock movements ka total |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `yarn_stock.rate_per_lb`

Urdu help (app se): اس لاٹ کے ایک پاؤنڈ کی لاگت

|  |  |
|---|---|
| Maqsad | Is lot ke ek Pound ki cost |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `yarn_stock.value`

Urdu help (app se): بقایا اسٹاک کی قیمت

|  |  |
|---|---|
| Maqsad | Balance ki value |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | No |
| Options | Needs Verification |
| Formula | Balance Pounds × fi Pound rate |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `yarn_stock.days`

Urdu help (app se): کتنے دن سے اسٹاک میں ہے

|  |  |
|---|---|
| Maqsad | Stock mein kitne din se hai |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

### 6.3 Beam Stock

**Kahan se kholen (Navigation path):** Inventory → Beam Stock · **Status:** In Progress

#### 1. Business Purpose (maqsad)
Har beam, wo kahan hai, aur us mein kitna warp baqi hai. Is se tay hota hai ke kaunsa beam kis loom par chadhega.

#### 2. UI Overview (screen ka taaruf)
![Beam Stock](screenshots/inv_beam_stock.png)

#### 3. Field-by-Field Explanation (har field)
Owner, Lot, Quality, Count.

#### 4. Buttons and Actions (buttons aur kaam)
Row click Detail View kholta hai. Columns, Excel, PDF, Print aur Search dikhayi gayi list par.

#### 5. Step-by-Step Workflow (qadam ba qadam)
**Aap kya karna chahte hain:** zaroorat ki quality ka ready beam dhoondna, ya dekhna ke loom ka beam kitna chalega.

**Shuru karne se pehle:** beams Sizing Output, Direct Beam Receipt ya Opening Stock se aate hain.

1. **Inventory > Beam Stock** kholein. Har row ek beam hai.
2. **Owner**, **Lot**, **Quality** ya **Count** se filter karein. Date filter nahi: beam ka status hamesha abhi ka
   hota hai.
3. *Source* batata hai beam kaise aaya (Sizing Output ya Direct Receipt) aur *Entry* us entry ka number.
4. *Status*: **Ready** (intezar mein), **On loom** loom number ke saath, **Finished**.
5. *Meters of Tana Left*: Ready beam ki poori lambai; loaded beam ka jo movements ke baad bacha.
6. *Expected Cloth Left*: bache warp se quality ke warp crimp ke baad kitna kapra banna chahiye.
7. Row par click karein to beam ka Detail View.

**Calculation** [S]: expected cloth = formula `cloth_from_beam(meters left, tana crimp)`. Crimp quality se aata
hai; beam ki quality na ho to Settings se.

**Amli misaal** [R]: BM-0101 Finished, 0 m baqi. BM-0102 Ready, 1,080 m. OP-BM1 (opening) Ready, 900 m, source
"Direct Receipt", entry OPN-002.

**Saved data:** kuch save nahi. Beam Loading aur Daily Production yeh figures badalte hain.

**Exceptions:** *Beam Cost* har row mein khali hai. Code ise Cost Sheet se aane tak khali rakhta hai [S].

#### 6. Business Logic (kaam ke rules)
`stock.beam_stock()` table `beam`, `beam_load` ki open rows, aur place `on_loom` ki movements parhta hai. Finished
beams list mein rehte hain.

#### 7. Calculations and Validations (hisaab aur checks)
| Value ya check | Rule |
|---|---|
| Meters of Tana Left | Ready ki poori length; load ho to On loom movements ka jama |
| Expected Cloth Left | Bache meters ÷ (1 + tana crimp) |

#### 8. Data Flow (data kahan jata hai)
| Qadam | Kya hota hai |
|---|---|
| 1. Filter | Owner, Lot, Quality, Count |
| 2. Parhna | `stock.beam_stock()` `beam`, `beam_load` aur movements parhta hai |
| 3. Dikhana | Har beam ki ek row; kuch likha nahi jata |

#### 9. Technical Mapping (code se taluq)
`stock_page.BEAMS`, `services/inventory/stock.py` (`beam_stock`), tables `beam`, `beam_load`, `quality`,
`yarn_lot`, `loom`, `document`. Permission `inventory.beam_stock`.

#### 10. Module Dependencies (doosre modules se taluq)
Sizing Output, Direct Beam Receipt, Opening Beams, Beam Loading, Daily Production, Beam Finished, Doffing, Quality
master (crimp). Master mein crimp badalne se pehle se listed beams ka *Expected Cloth Left* badal jata hai.

#### 11. Error Handling (errors)
Read only.

#### 12. Edge Cases (khaas halaat)
| Edge case | Kya hota hai | Evidence |
|---|---|---|
| Finished beam | 0 m ke saath list mein | [R] |
| Opening beam | Source Direct Receipt dikhta hai | [R] |
| Quality ke baghair beam | Crimp Settings se | [S] |

#### 13. Testing Scenarios (test ke tareeqe)
`tests/test_inventory.py` aur `tests/test_inventory_pages.py` pass [R].

#### 14. Known Issues (maloom masail)
Opening beam ka source "Direct Receipt" aata hai [R]; is column mein "Opening" ka lafz nahi.

#### 15. Change-Impact Analysis (badlao ka asar)
| Agar aap badlein | Yeh bhi check karein |
|---|---|
| Quality ka tana crimp | Purane beams ka Expected Cloth Left badal jata hai |
| Beam statuses | Loading, board aur yeh filter |

#### 16. Verification Status (kya verify hua)
**Needs Verification [NV]. Abhi check nahi hua:** Screen par "On loom" row; client beams; Cost Sheet ke baad Beam Cost; bari lists.

| Cheez | Haalat |
|---|---|
| Source parha | Haan [S] |
| Local database par chalaya | Upar [R] wale hisse |
| Server, doosre roles, bara data | Verify nahi hua |
| Fully Verified | **Nahi** |

![Beam Stock ](screenshots/inventory_beam_stock_0.png)

| No | Screen |
|---|---|
| 1 | Columns |
| 2 | Excel |
| 3 | PDF |
| 4 | Print |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |

#### Fields

##### `beam_stock.beam_no`

Urdu help (app se): بیم: سائز شدہ تانے والا بیلن

|  |  |
|---|---|
| Maqsad | Sized tana wala roller |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `beam_stock.owner`

Urdu help (app se): مال کس کا ہے: ہمارا یا جاب ورک گاہک کا

|  |  |
|---|---|
| Maqsad | Maal kis ka hai: hamara apna ya job-work client ka |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `beam_stock.quality`

Urdu help (app se): کپڑے کی کوالٹی (ترکیب)

|  |  |
|---|---|
| Maqsad | Kapre ki quality (recipe) |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `beam_stock.lot_no`

Urdu help (app se): بیم میں استعمال ہوئے دھاگے کے لاٹ

|  |  |
|---|---|
| Maqsad | Beam mein laga yarn lot |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `beam_stock.source`

Urdu help (app se): سائزنگ سے بنا یا تیار وصول ہوا

|  |  |
|---|---|
| Maqsad | Sizing se bana ya tayyar mila |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `beam_stock.sizing_output`

Urdu help (app se): جس اندراج سے بیم آیا

|  |  |
|---|---|
| Maqsad | Entry jo beam layi |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `beam_stock.length`

Urdu help (app se): بیم پر تانے کی لمبائی، میٹر میں

|  |  |
|---|---|
| Maqsad | Beam par tana lambai, meters mein |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `beam_stock.status`

Urdu help (app se): بیم کہاں ہے: گودام، لوم پر یا ختم

|  |  |
|---|---|
| Maqsad | Beam kahan hai: store, loom par ya khatam |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `beam_stock.meters_left`

Urdu help (app se): بیم پر باقی تانا، میٹر

|  |  |
|---|---|
| Maqsad | Beam par abhi tana, meters mein |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | No |
| Options | Needs Verification |
| Formula | Beam Length − bune meters × (1 + Tana Crimp) |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `beam_stock.expected_cloth`

Urdu help (app se): باقی تانے سے متوقع کپڑا

|  |  |
|---|---|
| Maqsad | Baqi tana se banne wala kapra |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | No |
| Options | Needs Verification |
| Formula | Baqi tana ÷ (1 + Tana Crimp) |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `beam_stock.beam_cost`

Urdu help (app se): بیم کی لاگت

|  |  |
|---|---|
| Maqsad | Beam ki cost |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | No |
| Options | Needs Verification |
| Formula | Monthly cost sheet se |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

### 6.4 Cloth Stock

**Kahan se kholen (Navigation path):** Inventory → Cloth Stock · **Status:** In Progress

#### 1. Business Purpose (maqsad)
Kapre wala saara stock: grey cloth, printed cloth, packed goods, fents (rag aur tukre), aur ek table jo dikhati
hai har quality kahan hai.

#### 2. UI Overview (screen ka taaruf)
![Grey by quality](screenshots/inv_grey_cloth_stock.png)
![Printed](screenshots/inv_grey_cloth_stock_printed.png)
![Packed](screenshots/inv_grey_cloth_stock_packed.png)
![Fents](screenshots/inv_grey_cloth_stock_fents.png)
![Where-Is](screenshots/inv_grey_cloth_stock_where_is.png)

#### 3. Field-by-Field Explanation (har field)
Owner, Quality, Up to (date).

#### 4. Buttons and Actions (buttons aur kaam)
| Action | Natija |
|---|---|
| Tabs | Grey, Printed, Packed, Fents, Where-Is |
| By Quality ya Where-Is row par double click | Us quality ki Movement History |
| Than par click (By Item) | Than Detail View |
| Columns / Excel / PDF / Print / Search | Dikhayi gayi list par |

#### 5. Step-by-Step Workflow (qadam ba qadam)
**Aap kya karna chahte hain:** buyer ko jawab dena ("A grade ke kitne meter free hain?") ya client ka kapra
dhoondna.

**Shuru karne se pehle:** grey cloth Doffing ya Opening Stock se; printed aur packed goods Processing se aate hain.

**Grey cloth**
1. **Inventory > Cloth Stock** kholein. **Grey** tab **By Quality** par khulta hai: har quality, grade aur owner ki
   ek row, thans ki tadad aur kul meters ke saath.
2. Row par double click karein to us ki movements.
3. **By Item** kholein to har than ki row: banate waqt ke meters, loom, beam, doffing date, days in stock aur
   status.
4. Than par click karein to Detail View.

**Printed, Packed, Fents** (sirf jab Processing on ho)
1. Har tab mein **By Quality** (lots, quantity, unit) aur **By Item** (har processed lot ki row, source, banne ki
   date, din aur status ke saath).

**Where-Is**
1. Har quality aur owner ki ek row. Columns safar ke hisab se: *Grey in Factory*, *Grey at Printers*, *Printed in
   Factory*, *Printed at Packers*, *Packed (pcs)*, *Fents*, *Sold Awaiting Dispatch*.
2. Misaal: client poochhta hai un ka kapra kahan hai. **Owner** mein client chunein aur ek row parhein.

**Filters:** Owner, Quality, Up to.

**Calculation** [S]: By Quality Grey cloth ki movements ke meters jorta hai; than count mein sirf wo thans jin mein
meters baqi hain.

**Amli misaal** [R]: ek than ko B grade karne ke baad screen ne grade A: 5 thans, 376 m; grade B: 1 than, 100 m;
total 476 m dikhaya.

**Than status** [S]: *In stock*, *Returned*, *At processor*, *Sold*, *Delivered*, *Adjusted out*. "Adjusted out"
par bharosa karne se pehle section 14 dekhein.

**Saved data:** kuch save nahi. Sales, Processing aur Job Work Delivery inhi balances se lete hain.

**Exceptions:** grey cloth ki *Value* khali hai: than cost Cost Sheet se aani hai [S].

#### 6. Business Logic (kaam ke rules)
`stock.grey_cloth_by_quality`, `stock.grey_cloth_by_than` with `than_status`; processed stages ke liye
`cloth.by_quality`, `cloth.by_item`, `cloth.where_is`.

#### 7. Calculations and Validations (hisaab aur checks)
| Value ya check | Rule |
|---|---|
| By Quality meters | Quality, grade, owner ke hisaab se Grey cloth movements ka jama |
| Than ki ginti | Sirf meters wale thans |
| Where-Is columns | Har quality aur owner ke har processing stage ka balance |

#### 8. Data Flow (data kahan jata hai)
| Qadam | Kya hota hai |
|---|---|
| 1. Tab aur filter | Owner, Quality, Up to |
| 2. Parhna | `stock.py` aur `cloth.py` thans, lots aur movements parhte hain |
| 3. Dikhana | Tables; double click se history; kuch likha nahi jata |

#### 9. Technical Mapping (code se taluq)
`stock_page.CLOTH_BY_QUALITY`, `CLOTH_BY_THAN`, `PRINTED_VIEWS`, `PACKED_VIEWS`, `FENT_VIEWS`, `WHERE_IS`;
`services/inventory/stock.py`, `services/inventory/cloth.py`. Saare tabs ki ek permission:
`inventory.grey_cloth_stock`.

#### 10. Module Dependencies (doosre modules se taluq)
Doffing, Than Tools, Processing (saari entries), Sales Invoice, Sales Return, Dispatch Gatepass, Job Work
Delivery, Stock Adjustment, Opening Stock.

#### 11. Error Handling (errors)
Read only. Processing feature off ho to Printed, Packed aur Fents tabs nahi dikhte [S].

#### 12. Edge Cases (khaas halaat)
| Edge case | Kya hota hai | Evidence |
|---|---|---|
| Process, split ya fent hua than | Adjusted out dikhta hai (F4) | [R] |
| Bika hua waste | Where-Is mein bina quality ki row (F5) | [R] |
| Processing off | Sirf grey views | [S] |

#### 13. Testing Scenarios (test ke tareeqe)
`tests/test_inventory.py`, `test_inventory_pages.py`, `test_stock_movements.py` pass [R].

#### 14. Known Issues (maloom masail)
**F4 [R][S]:** processing par bheja aur wapas aaya than (TH-0001), split kiya gaya than (TH-0007) aur fent mark
kiya gaya than (TH-0008) sab ka status **Adjusted out** aata hai. In par koi adjustment nahi hua. Status code
sirf sale, delivery aur adjustment movements dhoondta hai, aur kuch na mile to "Adjusted out" likhta hai.

**F5 [R][U]:** 1 Pound waste bech kar, dispatch se pehle, **Where-Is** mein khali quality wali row aayi, aur *Sold
Awaiting Dispatch* total 1.00 tha, jo kapre ki table mein waste ke Pounds hain.

#### 15. Change-Impact Analysis (badlao ka asar)
| Agar aap badlein | Yeh bhi check karein |
|---|---|
| Kapra lene wali nayi movement | `than_status`, warna than Adjusted out dikhega |
| Grades | By Quality grouping, sales pickers |

#### 16. Verification Status (kya verify hua)
**Needs Verification [NV]. Abhi check nahi hua:** Processed lots ke By Item tabs aur client cloth ka Where-Is screen par; Sold aur Delivered status; bari lists.

| Cheez | Haalat |
|---|---|
| Source parha | Haan [S] |
| Local database par chalaya | Upar [R] wale hisse |
| Server, doosre roles, bara data | Verify nahi hua |
| Fully Verified | **Nahi** |

#### Tab: Grey

![Cloth Stock Grey](screenshots/inventory_grey_cloth_stock_0.png)

| No | Screen |
|---|---|
| 1 | Columns |
| 2 | Excel |
| 3 | PDF |
| 4 | Print |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |

#### Fields

##### `grey_cloth_stock.quality`

Urdu help (app se): کپڑے کی کوالٹی (ترکیب)

|  |  |
|---|---|
| Maqsad | Kapre ki quality (recipe) |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.grade`

Urdu help (app se): کپڑے کا درجہ (گریڈ)

|  |  |
|---|---|
| Maqsad | Kapre ka quality grade |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.owner`

Urdu help (app se): مال کس کا ہے: ہمارا یا جاب ورک گاہک کا

|  |  |
|---|---|
| Maqsad | Maal kis ka hai: hamara apna ya job-work client ka |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.thans`

Urdu help (app se): اسٹاک میں تھانوں کی تعداد

|  |  |
|---|---|
| Maqsad | Stock mein thans ki tadad |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.meters`

Urdu help (app se): اسٹاک میں میٹر

|  |  |
|---|---|
| Maqsad | Stock mein meters |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.value`

Urdu help (app se): اس کپڑے کی قیمت

|  |  |
|---|---|
| Maqsad | Is kapre ki value |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | No |
| Options | Needs Verification |
| Formula | Monthly cost sheet se |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.than_no`

Urdu help (app se): تھان: کورے کپڑے کا رول

|  |  |
|---|---|
| Maqsad | Grey kapre ka roll |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.loom_no`

Urdu help (app se): لوم کا نمبر

|  |  |
|---|---|
| Maqsad | Loom ka number |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.beam_no`

Urdu help (app se): بیم: سائز شدہ تانے والا بیلن

|  |  |
|---|---|
| Maqsad | Sized tana wala roller |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.doffed_on`

Urdu help (app se): تھان لوم سے اترنے کی تاریخ

|  |  |
|---|---|
| Maqsad | Date jab than loom se kata |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.days`

Urdu help (app se): کتنے دن سے اسٹاک میں ہے

|  |  |
|---|---|
| Maqsad | Stock mein kitne din se hai |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.status`

Urdu help (app se): تھان ابھی اسٹاک میں ہے یا نہیں

|  |  |
|---|---|
| Maqsad | Than abhi stock mein hai ya nahi |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.design`

Urdu help (app se): پرنٹ ڈیزائن

|  |  |
|---|---|
| Maqsad | Printed design |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.lots`

Urdu help (app se): لاٹوں کی تعداد

|  |  |
|---|---|
| Maqsad | Lots ki tadad |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.quantity`

Urdu help (app se): اسٹاک میں مقدار

|  |  |
|---|---|
| Maqsad | Stock mein quantity |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.unit`

Urdu help (app se): میٹر، پیس یا پیک

|  |  |
|---|---|
| Maqsad | Meters, pieces ya packs |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.item_no`

Urdu help (app se): لاٹ نمبر

|  |  |
|---|---|
| Maqsad | Lot number |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.source`

Urdu help (app se): کس اندراج سے بنا

|  |  |
|---|---|
| Maqsad | Entry jis ne isay banaya |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.made_on`

Urdu help (app se): بننے کی تاریخ

|  |  |
|---|---|
| Maqsad | Banne ki date |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.grey`

Urdu help (app se): فیکٹری میں گرے کپڑا

|  |  |
|---|---|
| Maqsad | Factory mein grey kapra |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.grey_out`

Urdu help (app se): پرنٹر کے پاس گرے کپڑا

|  |  |
|---|---|
| Maqsad | Printers ke paas grey kapra |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.printed`

Urdu help (app se): فیکٹری میں پرنٹڈ کپڑا

|  |  |
|---|---|
| Maqsad | Factory mein printed kapra |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.printed_out`

Urdu help (app se): پیکر کے پاس پرنٹڈ کپڑا

|  |  |
|---|---|
| Maqsad | Packers ke paas printed kapra |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.packed`

Urdu help (app se): پیک پیس

|  |  |
|---|---|
| Maqsad | Packed pieces |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.fents`

Urdu help (app se): چھوٹے ٹکڑے میٹر میں

|  |  |
|---|---|
| Maqsad | Chhoti lambaiyan meters mein |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `grey_cloth_stock.sold`

Urdu help (app se): بک گیا مگر روانہ نہیں ہوا

|  |  |
|---|---|
| Maqsad | Bik chuka, dispatch nahi hua |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

#### Tab: Printed

![Cloth Stock Printed](screenshots/inventory_grey_cloth_stock_1.png)

| No | Screen |
|---|---|
| 1 | Columns |
| 2 | Excel |
| 3 | PDF |
| 4 | Print |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |

#### Tab: Packed

![Cloth Stock Packed](screenshots/inventory_grey_cloth_stock_2.png)

| No | Screen |
|---|---|
| 1 | Columns |
| 2 | Excel |
| 3 | PDF |
| 4 | Print |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |

#### Tab: Fents

![Cloth Stock Fents](screenshots/inventory_grey_cloth_stock_3.png)

| No | Screen |
|---|---|
| 1 | Columns |
| 2 | Excel |
| 3 | PDF |
| 4 | Print |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |

#### Tab: Where-Is

![Cloth Stock Where-Is](screenshots/inventory_grey_cloth_stock_4.png)

| No | Screen |
|---|---|
| 1 | Columns |
| 2 | Excel |
| 3 | PDF |
| 4 | Print |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |

### 6.5 Waste Stock and Waste Disposal

**Kahan se kholen (Navigation path):** Inventory → Waste Stock and Waste Disposal · **Status:** In Progress

#### 1. Business Purpose (maqsad)
Waste yarn aur kapre ka wazan aur qeemat hoti hai. Yeh screen dikhati hai kitna waste para hai, aur record karti
hai ke us ka kya hua: bika, dobara istemal hua, de diya gaya, client ko wapas gaya, ya write off hua.

#### 2. UI Overview (screen ka taaruf)
![Waste Stock](screenshots/inv_waste.png)
![Disposal](screenshots/inv_waste_disposal.png)

#### 3. Field-by-Field Explanation (har field)
| Field | Kaise | Rules |
|---|---|---|
| Date | Manual | |
| Waste Type | Dropdown | Required |
| Owner | Dropdown | Default Own |
| Quantity (Pounds) | Manual | 0 se zyada, stock se zyada nahi |
| Action | Dropdown | Default Write off |
| Receiver or Buyer | Dropdown | Sell, Give away, Return to client par zaroori (return mein owner se) |
| Rate per Pound (Sell) | Manual | Sell par zaroori, 0 se zyada |
| Reuse into Lot | Dropdown | Reuse par zaroori; apna Bana lot |
| Reason | Manual | Give away aur Write off par zaroori |
| Notes | Manual | Optional |

#### 4. Buttons and Actions (buttons aur kaam)
Save, New, Cancel entry, Columns, Excel, PDF, Print, Search, From, To, Party, Status [U].

#### 5. Step-by-Step Workflow (qadam ba qadam)
**Waste kahan se aata hai:** Sizing, Daily Production (bana waste), khatam beams (beam ends), processing loss,
than cuts, Opening Stock. Is screen par waste andar type nahi karte.

**A. Waste dekhna (tab Waste Stock)**
Chhe rows, har source ki ek: Sizing, Bana, Beam ends, Loom sweep, Processing loss, Cloth cut / rag. Columns:
*Received Pounds*, *Sold Pounds*, *Disposed Pounds*, *Adjusted*, *Balance Pounds*. Filters: Owner, Up to. Row par double click
se waste movements (saare sources) [S].

**B. Waste nikalna (tab Disposal)**

*Aap kya karna chahte hain:* ek waste type ka kuch wazan stock se nikalna aur wajah record karna.

*Shuru karne se pehle:* waste type, kis ka waste hai, wazan, aur sale ke liye buyer aur rate.

1. **Date** — jis din waste gaya. Aaj ki date se shuru.
2. **Waste Type** — chhe sources mein se ek. Zaroori, kyun ke har source ka apna balance hai.
3. **Owner** — Own, ya client. Client ka waste hamara nahi: sirf wapas ya write off ho sakta hai.
4. **Quantity (Pounds)** — us owner ke us type ke stock se zyada nahi.
5. **Action** — tay karta hai ke aur kya poocha jayega:

| Action | Aur kya chahiye | Save par kya hota hai |
|---|---|---|
| Write off | Reason | Waste kam. Bas |
| Sell | Receiver or Buyer, Rate per Pound | Is entry ke saath **Other Sale** banti hai; wohi stock hilati aur bill banati hai |
| Reuse | Reuse into Lot (apna Bana lot) | Waste kam; Bana lot utna zyada |
| Give away | Receiver or Buyer, Reason | Waste kam |
| Return to client | Owner = wo client | Client waste kam; client receiver |

6. **Notes** — free text.
7. **Save** dabayein. **New** agli entry ke liye form saaf karta hai. Saved entry edit karne se pehle **Reason for
   change** likhein, ya **Cancel entry** istemal karein.

**Add line:** lines nahi hain; ek entry ek waste type.

**Data kahan jata hai:** entry ko number milta hai (WD-001). Movements us type ke sab se purane waste se pehle
likhi jati hain, is liye har ek apna lot ya beam rakhta hai [S]. Sale Other Sale, us ka bill aur party ledger bhi
likhti hai; Dispatch Gatepass tak wazan "Sold awaiting dispatch" mein rehta hai.

**Amli misalein** [R] (13.19 Pounds sizing waste stock mein):
- 5 Pounds write off, reason "Spoiled" → WD-001, waste −5.
- 5 Pounds lot B-032 mein reuse → WD-002, waste −5, Bana store +5.
- 1 Pound 40 par sell → WD-003, Other Sale OS-001, bill 40.00, waste −1, sold awaiting dispatch +1.
- 1 Pound give away, "Charity" → WD-004, waste −1.

**Cancel** [R]: reuse aur sale wali entry cancel ho gayi; cancel movements ulta karta hai.

**Exceptions** [R]: stock se zyada: *"Pounds: only 13.19 Pounds of this waste are in stock"*. Reason ke baghair write
off: *"disposal_reason: required"*.

**Jab Waste tracking off ho** (Feature Control): naya waste banane wali entry hi use foran write off karti hai [S].

#### 6. Business Logic (kaam ke rules)
Purane version ki **Waste Sale** entry band hai (*"Waste Sale is switched off in Feature Control"* [R]); saved
entries parhi ja sakti hain. Ab bechna yahan Sell se, ya Other Sales mein hota hai.

#### 7. Calculations and Validations (hisaab aur checks)
| Value ya check | Rule |
|---|---|
| Har source aur owner ka balance | Waste movements ka jama |
| Kis tarteeb se nikalta hai | Us type ka sab se purana waste pehle |
| Sale amount | Pounds × rate per Pound |
| Quantity check | `lbs: only <n> lbs of this waste are in stock` |

#### 8. Data Flow (data kahan jata hai)
Screen form → `DocumentService.save` (permission, switch, locks) → us type ka `build` (validation aur hisaab) → ek hi SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` server par sab kuch dobara check karta hai.

| Entry type | Server function | Server par likhi jane wali tables |
|---|---|---|
| `waste_disposal` | `private.doc_waste_disposal` `supabase/migrations/20270166000000_waste_disposal.sql:20` | `stock_movement` (via `post_movement`) |

#### 9. Technical Mapping (code se taluq)
`SPECS["waste_disposal"]`, `WasteDisposalPage`; `services/ops/waste.py` (`WasteDisposal`, `write_off_new`);
`DocumentService._sell_waste`; server `private.doc_waste_disposal`. Permission `inventory.waste`.

**Field se save hone wali value** (source se generate; dash ka matlab koi local view yeh key nahi parhta):

| Entry type | Screen field | Save hone wali key | Local view columns | Status |
|---|---|---|---|---|
| `waste_disposal` | Date | `date` | - | Confirmed from source |
| `waste_disposal` | Waste Type | `waste_source` | - | Confirmed from source |
| `waste_disposal` | Owner | `owner` | - | Confirmed from source |
| `waste_disposal` | Quantity (Pounds) | `lbs` | - | Confirmed from source |
| `waste_disposal` | Action | `action` | - | Confirmed from source |
| `waste_disposal` | Receiver or Buyer | `party_id` | - | Confirmed from source |
| `waste_disposal` | Rate per Pound (Sell) | `rate` | - | Confirmed from source |
| `waste_disposal` | Reuse into Lot | `reuse_lot_id` | - | Confirmed from source |
| `waste_disposal` | Reason | `disposal_reason` | - | Confirmed from source |
| `waste_disposal` | Notes | `notes` | - | Confirmed from source |

#### 10. Module Dependencies (doosre modules se taluq)
Sell ke liye Other Sales feature aur Other Sales add karne ka haq chahiye. Buyer credit limit se upar ho to entry
kehti hai sale Other Sales mein karein [S]. Reuse Yarn Stock badalta hai.

#### 11. Error Handling (errors)
| Message | Wajah |
|---|---|
| only … Pounds of this waste are in stock | Wazan us type aur owner ke balance se zyada |
| disposal_reason: required | Reason ke baghair Write off ya Give away |
| a client's waste can only be returned or written off | Client owner ke saath Sell, Reuse ya Give away |
| choose whose waste goes back | Owner Own ke saath Return to client |
| choose a bana lot of our own | Ghalat lot mein Reuse |

#### 12. Edge Cases (khaas halaat)
| Edge case | Kya hota hai | Evidence |
|---|---|---|
| Client ka waste | Sirf wapsi ya write off | [S] |
| Sell se bika | Sold Pounds mein nahi gina (F2) | [R] |
| Waste tracking off | Naya waste apni entry hi write off karti hai | [S] |

#### 13. Testing Scenarios (test ke tareeqe)
`tests/test_ops_inventory.py`, `tests/test_accept_iv.py` pass [R].

#### 14. Known Issues (maloom masail)
**F2 [R][S]:** Sell se bika waste *Sold Pounds* mein nahi gina jata, jo sirf purani Waste Sale entry ginta hai. 1 Pound
bechne ke baad sizing ne Received 12.19 (asal 13.19), Sold 0.00, Disposed 11.00, Balance 1.19 dikhaya. Balance
sahi hai; pehle do columns nahi.

#### 15. Change-Impact Analysis (badlao ka asar)
| Agar aap badlein | Yeh bhi check karein |
|---|---|
| Naya waste source | Waste Stock ki chhe rows, form list, adjustment list (abhi teen types) |
| Sell ka raasta | Other Sales, bills, gatepass, Sold Pounds column |

#### 16. Verification Status (kya verify hua)
**Needs Verification [NV]. Abhi check nahi hua:** Client waste return runtime par; Sell entry ka server upload; credit-limit message; printing.

| Cheez | Haalat |
|---|---|
| Source parha | Haan [S] |
| Local database par chalaya | Upar [R] wale hisse |
| Server, doosre roles, bara data | Verify nahi hua |
| Fully Verified | **Nahi** |

#### Tab: Waste Stock

![Waste Stock and Waste Disposal Waste Stock](screenshots/inventory_waste_0.png)

| No | Screen |
|---|---|
| 1 | Columns |
| 2 | Excel |
| 3 | PDF |
| 4 | Print |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |

#### Tab: Disposal

![Waste Stock and Waste Disposal Disposal](screenshots/inventory_waste_1.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | waste_source |
| 9 | owner |
| 10 | lbs |
| 11 | action |
| 12 | party_id |
| 13 | rate |
| 14 | reuse_lot_id |
| 15 | disposal_reason |
| 16 | notes |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `waste_disposal.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `waste_disposal.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `waste_disposal` (Inferred) |

##### `waste_disposal.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `waste_disposal.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `waste_disposal.waste_source`

Urdu help (app se): ضائع مال کی قسم

|  |  |
|---|---|
| Maqsad | Waste ki qism |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Sizing, Bana, Beam ends, Loom sweep, Processing loss, Cloth cut / rag |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['waste_source']`, doc_type `waste_disposal` (Inferred) |

##### `waste_disposal.owner`

Urdu help (app se): ہمارا ویسٹ یا گاہک کا

|  |  |
|---|---|
| Maqsad | Hamara waste ya client ka |
| Input type | ref |
| Source | Needs Verification (list: waste_owners) |
| Zaroori? | Yes |
| Default | own |
| Editable | Needs Verification |
| Options | Own |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['owner']`, doc_type `waste_disposal` (Inferred) |

##### `waste_disposal.lbs`

Urdu help (app se): کتنا وزن نکالا

|  |  |
|---|---|
| Maqsad | Nikala gaya wazan |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['lbs']`, doc_type `waste_disposal` (Inferred) |

##### `waste_disposal.action`

Urdu help (app se): اس کے ساتھ کیا کیا جائے

|  |  |
|---|---|
| Maqsad | Us ke saath kya kiya |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Write off, Sell, Reuse, Give away, Return to client |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['action']`, doc_type `waste_disposal` (Inferred) |

##### `waste_disposal.party_id`

Urdu help (app se): کس کو دیا

|  |  |
|---|---|
| Maqsad | Kise milta hai |
| Input type | ref |
| Source | Needs Verification (list: parties) |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['party_id']`, doc_type `waste_disposal` (Inferred) |

##### `waste_disposal.rate`

Urdu help (app se): بیچنے پر فی پاؤنڈ قیمت

|  |  |
|---|---|
| Maqsad | Waste bechne par fi Pound qeemat |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['rate']`, doc_type `waste_disposal` (Inferred) |

##### `waste_disposal.reuse_lot_id`

Urdu help (app se): کس بانا لاٹ میں ڈالا

|  |  |
|---|---|
| Maqsad | Bana lot jis mein jata hai |
| Input type | ref |
| Source | Needs Verification (list: own_bana_lots) |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['reuse_lot_id']`, doc_type `waste_disposal` (Inferred) |

##### `waste_disposal.disposal_reason`

Urdu help (app se): وجہ

|  |  |
|---|---|
| Maqsad | Kyun |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['disposal_reason']`, doc_type `waste_disposal` (Inferred) |

##### `waste_disposal.notes`

Urdu help (app se): اس اندراج سے متعلق نوٹ

|  |  |
|---|---|
| Maqsad | Is entry ke bare mein koi note |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['notes']`, doc_type `waste_disposal` (Inferred) |

### 6.6 Than Tools

**Kahan se kholen (Navigation path):** Inventory → Than Tools · **Status:** In Progress

#### 1. Business Purpose (maqsad)
Doffing ke baad than ko naya grade chahiye ho sakta hai, tukron mein katna par sakta hai, ya itna kharab ho ke
fent (rag) ban jaye. Than Tools yeh record karta hai taake stock, grade aur history sahi rahein.

#### 2. UI Overview (screen ka taaruf)
![Than Tools](screenshots/inv_than_tools.png)
![Saved split](screenshots/inv_than_tools_entry.png)
![Detail View](screenshots/inv_than_tools_detail.png)
![Dropdown](screenshots/inv_than_tools_dropdown.png)

#### 3. Field-by-Field Explanation (har field)
| Field | Kaise | Rules |
|---|---|---|
| Date | Manual | Than se pehle nahi |
| Tool | Dropdown | Default Regrade |
| Than | Dropdown | Required, stock mein |
| New Grade (regrade) | Dropdown (grade list) | Regrade par required |
| Cut Loss (split) | Manual | Default 0 |
| Reason | Manual | Required |
| Piece Meters (split) | Grid | Do ya zyada, har ek 0 se upar |

Sirf dikhaye jate hain: Meters, Grade Before.

#### 4. Buttons and Actions (buttons aur kaam)
Add line, Remove line, Save, New, Cancel entry, aur list ke tools [U].

#### 5. Step-by-Step Workflow (qadam ba qadam)
**Aap kya karna chahte hain:** hamare grey cloth stock ke ek than ko badalna.

**Shuru karne se pehle:** than number, wajah, aur split ke liye har tukre ki napi hui lambai aur katne mein zaya
lambai.

1. **Date** — than banne se pehle ki nahi.
2. **Tool** — Regrade, Split, ya Mark as Fent / Rag.
3. **Than** — list stock wale thans dikhati hai. Bahar bheja gaya than nahi badal sakta.
4. **Reason** — har tool ke liye zaroori, kyun ke grade aur lambai price par asar dalte hain.

**Regrade**
5. **New Grade** — maujooda grade se alag.
6. **Save.** Meters purane grade se nikal kar naye mein jate hain. Contract pay on ho aur aap pay dekh sakte hon
   to dono grade rates ka farq har weaver ki earnings mein jura ya ghataya jata hai, doffing date ke rates par [S].

**Split**
5. Har tukre ke liye **Add line** dabayein aur *Piece Meters (split)* mein meters likhein. **Remove line** ghalat
   row hatata hai. Grid ke neeche total jurta hai.
6. **Cut Loss** — katne mein zaya meters; na ho to 0.
7. Tukre + cut loss bilkul than ke meters ke barabar hon.
8. **Save.** Purana than nikalta hai; naye thans bante hain, *TH-0007-1*, *TH-0007-2*, wohi quality, grade, loom,
   beam aur doffing date. Cost per meter har tukre par jati hai.

**Mark as Fent / Rag**
5. **Save.** Saare baqi meters grey cloth se nikal kar fent lot *TH-0008-F* (grade "Fent") ban jate hain.

**Saved data:** entry number TT-001 waghera. Naye tukre Cloth Stock mein aate hain aur process, sell ya adjust ho
sakte hain.

**Amli misalein** [R]:
- TH-0006 (100 m) A se B regrade, "Reed mark" → −100 A, +100 B.
- TH-0007 (100 m) ko 60 aur 38 mein split, cut loss 2, "Hole" → −100, +60, +38. 2 m stock se gaye.
- TH-0008 fent → grey cloth −100, fents +100.

**Exceptions** [R]
- *"pieces: pieces and cut loss must add up to 100.00 m"*
- *"pieces: a split makes two or more pieces"*
- *"new_grade: is the grade it already has"*
- *"than_id: TH-0001 is not in stock"*
- Aisa split cancel karna jis ka tukra baad mein istemal hua: *"cannot change: already used by TT-004"*. Pehle
  baad wali entry cancel karein.

Ghair istemal shuda regrade aur fent ka cancel qabool hua [R].

#### 6. Business Logic (kaam ke rules)
Har tool ka movement source type: `regrade` ya `split` (fent `regrade` ke tor par post hota hai, is liye History
fent ke liye "Regrade" dikhati hai [R]). Split tukre ke apne weaver shares nahi, is liye tukre ka baad mein
regrade earnings nahi badalta.

#### 7. Calculations and Validations (hisaab aur checks)
| Value ya check | Rule |
|---|---|
| Split ka jama | Pieces + cut loss = stock ke meters |
| Piece ki cost | Than cost per meter × piece meters |
| Regrade pay | Naye grade ki pay − purane ki, doffing date ke rates par |
| Checks | `choose a than`; `is before <no> was made`; `is not in stock`; `is the grade it already has`; `a split makes two or more pieces` |

#### 8. Data Flow (data kahan jata hai)
Screen form → `DocumentService.save` (permission, switch, locks) → us type ka `build` (validation aur hisaab) → ek hi SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` server par sab kuch dobara check karta hai.

| Entry type | Server function | Server par likhi jane wali tables |
|---|---|---|
| `than_tool` | `private.doc_than_tool` `supabase/migrations/20270167000000_than_tools.sql:93` | `stock_movement` (via `post_movement`), `worker_line` (via `settle_earnings`) |

#### 9. Technical Mapping (code se taluq)
`SPECS["than_tool"]`, `ThanToolPage`; `services/ops/than_tools.py` (`ThanTool`, `_regrade_pay`); server
`private.doc_than_tool`. Permission `inventory.than_tools`.

**Field se save hone wali value** (source se generate; dash ka matlab koi local view yeh key nahi parhta):

| Entry type | Screen field | Save hone wali key | Local view columns | Status |
|---|---|---|---|---|
| `than_tool` | Date | `date` | - | Confirmed from source |
| `than_tool` | Tool | `tool` | - | Confirmed from source |
| `than_tool` | Than | `than_id` | - | Confirmed from source |
| `than_tool` | New Grade (regrade) | `new_grade` | `than.g`, `than.g` | Confirmed from source |
| `than_tool` | Cut Loss (split) | `cut_loss` | - | Confirmed from source |
| `than_tool` | Reason | `tool_reason` | - | Confirmed from source |
| `than_tool` | Piece Meters (split) (line) | `meters` | `than.meters` | Confirmed from source |

#### 10. Module Dependencies (doosre modules se taluq)
Doffing (thans banata hai), Contract pay, Cloth Stock, Processing, Sales. Tukra kahin istemal ho jaye to split lock
ho jata hai.

#### 11. Error Handling (errors)
Section 5 dekhein.

#### 12. Edge Cases (khaas halaat)
| Edge case | Kya hota hai | Evidence |
|---|---|---|
| Than ka hissa bahar | Sirf stock mein bache meters par amal | [S] |
| Split piece ka regrade | Earnings nahi badaltin: us ke shares nahi | [S] |
| Piece baad mein istemal | Split cancel nahi hota | [R] |

#### 13. Testing Scenarios (test ke tareeqe)
`tests/test_ops_inventory.py`, `tests/test_accept_iv.py` pass [R].

#### 14. Known Issues (maloom masail)
**F4 [R]:** split ya fent ke purane than ka status Cloth Stock mein "Adjusted out" aata hai.

#### 15. Change-Impact Analysis (badlao ka asar)
| Agar aap badlein | Yeh bhi check karein |
|---|---|
| Piece numbering | Labels, sales pickers, history |
| Grade pay rules | Contract Rate Card, Worker Ledger |

#### 16. Verification Status (kya verify hua)
**Needs Verification [NV]. Abhi check nahi hua:** Contract pay ke saath regrade par earning amounts, screen par; tukron ke labels print; server upload.

| Cheez | Haalat |
|---|---|
| Source parha | Haan [S] |
| Local database par chalaya | Upar [R] wale hisse |
| Server, doosre roles, bara data | Verify nahi hua |
| Fully Verified | **Nahi** |

![Than Tools ](screenshots/inventory_than_tools_0.png)

| No | Screen |
|---|---|
| 1 | Add line |
| 2 | Remove line |
| 3 | Save |
| 4 | New |
| 5 | Columns |
| 6 | Excel |
| 7 | PDF |
| 8 | Print |
| 9 | date |
| 10 | tool |
| 11 | than_id |
| 12 | new_grade |
| 13 | cut_loss |
| 14 | tool_reason |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Add line | Grid mein ek khali line add karta hai. Grid ke neeche totals lines ke hisaab se badalte hain. | Only on Save |
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Remove line | Selected line form se hata deta hai. | Only on Save |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `than_tool.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `than_tool.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `than_tool` (Inferred) |

##### `than_tool.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `than_tool.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `than_tool.tool`

Urdu help (app se): گریڈ بدلیں، کاٹیں یا فینٹ بنائیں

|  |  |
|---|---|
| Maqsad | Regrade, split ya fent mark karna |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Regrade, Split, Mark as Fent / Rag |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['tool']`, doc_type `than_tool` (Inferred) |

##### `than_tool.than_id`

Urdu help (app se): اسٹاک میں موجود تھان

|  |  |
|---|---|
| Maqsad | Stock wala than |
| Input type | ref |
| Source | Needs Verification (list: stock_thans) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['than_id']`, doc_type `than_tool` (Inferred) |

##### `than_tool.new_grade`

Urdu help (app se): دوبارہ جانچ کے بعد گریڈ

|  |  |
|---|---|
| Maqsad | Dobara inspection ke baad grade |
| Input type | ref |
| Source | Needs Verification (list: list:grade) |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | A, B, Rag, Fent |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['new_grade']`, doc_type `than_tool` (Inferred) |

##### `than_tool.meters`

Urdu help (app se): تھان کے میٹر

|  |  |
|---|---|
| Maqsad | Than ke meters |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `meters` (Inferred) |

##### `than_tool.cut_loss`

Urdu help (app se): کٹائی میں ضائع میٹر

|  |  |
|---|---|
| Maqsad | Katne mein zaya meters |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['cut_loss']`, doc_type `than_tool` (Inferred) |

##### `than_tool.tool_reason`

Urdu help (app se): وجہ

|  |  |
|---|---|
| Maqsad | Kyun |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['tool_reason']`, doc_type `than_tool` (Inferred) |

##### `than_tool.than_no`

Urdu help (app se): تھان نمبر

|  |  |
|---|---|
| Maqsad | Than number |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `than_tool.old_grade`

Urdu help (app se): پہلے کا گریڈ

|  |  |
|---|---|
| Maqsad | Pehle ka grade |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

### 6.7 Yarn Use Change

**Kahan se kholen (Navigation path):** Inventory → Yarn Use Change · **Status:** In Progress

#### 1. Business Purpose (maqsad)
Lot warp (Tana) ya weft (Bana) ke liye khareeda jata hai. Kabhi factory ko us ka kuch hissa doosre kaam mein lena
parta hai. Yeh entry wazan dono stores ke darmiyan le jati hai aur lot ki pehchan aur owner wohi rakhti hai.

#### 2. UI Overview (screen ka taaruf)
![Yarn Use Change](screenshots/inv_yarn_use_change.png)
![Saved entry](screenshots/inv_yarn_use_change_entry.png)
![Detail View](screenshots/inv_yarn_use_change_detail.png)
![Dropdown](screenshots/inv_yarn_use_change_dropdown.png)

#### 3. Field-by-Field Explanation (har field)
| Field | Kaise | Rules |
|---|---|---|
| Date | Manual | |
| Lot | Dropdown | Required |
| Move to | Dropdown | Default Tana store |
| Quantity (Pounds) | Manual | 0 se upar, "from" store se zyada nahi |
| Reason | Manual | Required |

#### 4. Buttons and Actions (buttons aur kaam)
Save, New, Cancel entry, aur list ke tools [U].

#### 5. Step-by-Step Workflow (qadam ba qadam)
**Aap kya karna chahte hain:** lot ka kuch yarn doosre store ke liye dastiyab karna.

**Shuru karne se pehle:** lot number, wazan aur wajah.

1. **Date.**
2. **Lot** — lot chunein.
3. **Move to** — Tana store ya Bana store. "From" store doosra hota hai, is liye poocha nahi jata.
4. **Quantity (Pounds)** — "from" store mein lot ke balance se zyada nahi.
5. **Reason** — zaroori, kyun ke warp aur weft yarn hamesha adal badal nahi ho sakte.
6. **Save.**

**Save ke baad:** number YU-001; do movements: purane store mein minus, naye mein plus. Ab lot wahan chuna ja
sakta hai jahan naye store ke lots istemal hote hain (maslan Tana mein gaya Bana lot sizing ja sakta hai) [S].
Yarn Stock ka *Use Change* column dono stores ka net asar dikhata hai.

**Amli misaal** [R]: B-032 ke 20 Pounds Tana mein, "Short of warp" → Bana store −20, Tana store +20.

**Exceptions** [R]
- *"change_reason: required"*
- *"Pounds: only 295.00 Pounds of this lot are in the Bana store"*

**Edit ya cancel:** entry kholein; reason dein; Save, ya Cancel entry. Ghair istemal shuda move ka cancel qabool
hua [R]. Moved yarn istemal ho chuka ho to app se inkaar ki tawaqqo hai [NV].

**Add line:** nahi; har entry ka ek lot.

#### 6. Business Logic (kaam ke rules)
Owner aur owner party lot se aate hain, is liye client yarn client ka hi rehta hai. Entry lot ko naye store mein
qabil-e-istemal bhi banati hai (`used_as`).

#### 7. Calculations and Validations (hisaab aur checks)
| Value ya check | Rule |
|---|---|
| Had | From store mein lot ke balance se zyada nahi |
| From store | Hamesha Move to ke ilawa wali |
| Checks | `change_reason: required`; `lbs: only <n> lbs of this lot are in the <use> store` |

#### 8. Data Flow (data kahan jata hai)
Screen form → `DocumentService.save` (permission, switch, locks) → us type ka `build` (validation aur hisaab) → ek hi SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` server par sab kuch dobara check karta hai.

| Entry type | Server function | Server par likhi jane wali tables |
|---|---|---|
| `use_change` | `private.doc_use_change` `supabase/migrations/20270167000000_than_tools.sql:54` | `stock_movement` (via `post_movement`) |

#### 9. Technical Mapping (code se taluq)
`SPECS["use_change"]`, `UseChangePage`; `services/ops/than_tools.py` (`UseChange`); server
`private.doc_use_change`. Permission `inventory.yarn_use_change`.

**Field se save hone wali value** (source se generate; dash ka matlab koi local view yeh key nahi parhta):

| Entry type | Screen field | Save hone wali key | Local view columns | Status |
|---|---|---|---|---|
| `use_change` | Date | `date` | - | Confirmed from source |
| `use_change` | Lot | `lot_id` | - | Confirmed from source |
| `use_change` | Move to | `to_use` | - | Confirmed from source |
| `use_change` | Quantity (Pounds) | `lbs` | - | Confirmed from source |
| `use_change` | Reason | `change_reason` | - | Confirmed from source |

#### 10. Module Dependencies (doosre modules se taluq)
Yarn Stock, Sizing Input, Daily Production, Bana Issue, Waste reuse, Stock Adjustment.

#### 11. Error Handling (errors)
Section 5 dekhein.

#### 12. Edge Cases (khaas halaat)
| Edge case | Kya hota hai | Evidence |
|---|---|---|
| Client ka lot | Client ka hi rehta hai | [S] |
| Move hua yarn istemal ho chuka | Cancel refuse hona chahiye | [NV] |

#### 13. Testing Scenarios (test ke tareeqe)
`tests/test_ops_inventory.py` pass [R].

#### 14. Known Issues (maloom masail)
Koi nahi.

#### 15. Change-Impact Analysis (badlao ka asar)
| Agar aap badlein | Yeh bhi check karein |
|---|---|
| Lot istemal ke rules (`used_as`) | Sizing aur bana lot ki lists, waste reuse, adjustment |

#### 16. Verification Status (kya verify hua)
**Needs Verification [NV]. Abhi check nahi hua:** Moved yarn istemal hone ke baad cancel; client lot; server upload.

| Cheez | Haalat |
|---|---|
| Source parha | Haan [S] |
| Local database par chalaya | Upar [R] wale hisse |
| Server, doosre roles, bara data | Verify nahi hua |
| Fully Verified | **Nahi** |

![Yarn Use Change ](screenshots/inventory_yarn_use_change_0.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | lot_id |
| 9 | to_use |
| 10 | lbs |
| 11 | change_reason |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `use_change.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `use_change.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `use_change` (Inferred) |

##### `use_change.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `use_change.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `use_change.lot_id`

Urdu help (app se): دھاگے کی لاٹ

|  |  |
|---|---|
| Maqsad | Yarn lot |
| Input type | ref |
| Source | Needs Verification (list: all_lots) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['lot_id']`, doc_type `use_change` (Inferred) |

##### `use_change.to_use`

Urdu help (app se): کس اسٹور میں جائے

|  |  |
|---|---|
| Maqsad | Store jahan jata hai |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Tana store, Bana store |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['to_use']`, doc_type `use_change` (Inferred) |

##### `use_change.lbs`

Urdu help (app se): کتنا وزن منتقل ہوا

|  |  |
|---|---|
| Maqsad | Shift kiya gaya wazan |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['lbs']`, doc_type `use_change` (Inferred) |

##### `use_change.change_reason`

Urdu help (app se): وجہ

|  |  |
|---|---|
| Maqsad | Kyun |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['change_reason']`, doc_type `use_change` (Inferred) |

##### `use_change.from_use`

Urdu help (app se): کس اسٹور سے آیا

|  |  |
|---|---|
| Maqsad | Store jahan se aata hai |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

### 6.8 Stock Adjustment

**Kahan se kholen (Navigation path):** Inventory → Stock Adjustment · **Status:** In Progress

#### 1. Business Purpose (maqsad)
Jab physical count book se alag ho, Owner book theek karta hai aur wajah record karta hai.

#### 2. UI Overview (screen ka taaruf)
![Stock Adjustment](screenshots/inv_stock_adjustment.png)
![Saved entry](screenshots/inv_stock_adjustment_entry.png)
![Detail View](screenshots/inv_stock_adjustment_detail.png)
![Dropdown](screenshots/inv_stock_adjustment_dropdown.png)

#### 3. Field-by-Field Explanation (har field)
| Field | Kaise | Rules |
|---|---|---|
| Date | Manual | |
| Stock Place | Dropdown | Default Tana store |
| Lot / Than / Waste Source / Processed Lot / Issue + Item | Dropdown | Place ke mutabiq |
| Counted Quantity | Manual | System se alag honi chahiye |
| Reason | Manual | Required |
| System Quantity, Difference | Calculated | |

#### 4. Buttons and Actions (buttons aur kaam)
Save, New, Cancel entry, aur list ke tools [U].

#### 5. Step-by-Step Workflow (qadam ba qadam)
**Aap kya karna chahte hain:** book ko apne count ke barabar karna, farq chhupaye baghair.

**Shuru karne se pehle:** item ginein ya tolein. Wajah maloom ho. Pehle us din ki saari entries save karein, warna
farq mein wo bhi shamil hongi.

1. **Date.**
2. **Stock Place** — Tana store, Bana store, Grey cloth, Waste, Printed, Packed, Fents, ya At processor. Phir form
   sirf us jagah ka item poochhta hai:

| Place | Kaunsa item |
|---|---|
| Tana ya Bana store | Lot |
| Grey cloth | Than |
| Waste | Waste Source (Sizing, Bana, Beam ends) |
| Printed, Packed, Fents | Printed / Packed / Fent Lot |
| At processor | Processing Issue, aur Than / Lot Sent |

3. **Counted Quantity** — jo aap ne paaya. Poora total likhein, farq **nahi**.
4. Form **System Quantity** aur **Difference** = counted − system dikhata hai. Save se pehle check karein.
5. **Reason** — zaroori.
6. **Save.** Number ADJ-001. Farq ki ek movement likhi jati hai. Waste kam ho to sab se purana waste pehle ghatta
   hai.

**Save ke baad:** har stock view mein farq shamil; Movement History source "Adjustment" dikhati hai. Koi paisa,
bill ya ledger entry nahi banti [S].

**Amli misalein** [R]
- Bana lot B-032, system 275, counted 273, "Year-end count" → difference −2.
- Than TH-0009, system 100 m, counted 98, "Re-measured" → difference −2 m.

**Exceptions** [R]
- *"adjust_reason: required"*
- *"counted: is the same as the system quantity; nothing to adjust"*
- *"lot_id: is not a lot of this store"*
- Manager: *"Your role cannot add Stock Adjustment"*

**Edit: pehle yeh parhein (F1).** Saved adjustment kholne par System Quantity aur Difference **aaj ke** stock se
calculate hote hain, saved values se nahi. Edit save karne par naya difference post hota hai. Misaal [R]: ADJ-001
difference −2 ke saath save hua. Baad mein lot mein 5 Pounds reuse hue. Sirf reason ke alfaz edit karne par system
280, difference −7 save hua, aur balance 273 ho gaya: baad wale 5 Pounds edit ne hata diye. Purana count theek karne
ke liye edit ke bajaye **nayi** adjustment banayein.

**Cancel** adjustment ulta karta hai; runtime par qabool hua [R].

#### 6. Business Logic (kaam ke rules)
System quantity bilkul usi item ka, usi jagah, usi owner ka balance hai. Item ka owner wohi rehta hai.

#### 7. Calculations and Validations (hisaab aur checks)
| Value ya check | Rule |
|---|---|
| Difference | Counted − system quantity |
| System quantity | Us item, jagah aur owner ka balance, save ke waqt |
| Waste ki kami | Sab se purane waste se pehle |
| Checks | `adjust_reason: required`; `is the same as the system quantity`; `is not a lot of this store`; `was not sent on that issue` |

#### 8. Data Flow (data kahan jata hai)
Screen form → `DocumentService.save` (permission, switch, locks) → us type ka `build` (validation aur hisaab) → ek hi SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` server par sab kuch dobara check karta hai.

| Entry type | Server function | Server par likhi jane wali tables |
|---|---|---|
| `stock_adjustment` | `private.doc_stock_adjustment` `supabase/migrations/20270168000000_adjust_places.sql:10` | `stock_movement` (via `post_movement`) |

#### 9. Technical Mapping (code se taluq)
`SPECS["stock_adjustment"]`, `StockAdjustmentPage`; `services/ops/inventory.py` (`StockAdjustment`); server
`private.doc_stock_adjustment`. Permission `inventory.stock_adjustment`.

**Field se save hone wali value** (source se generate; dash ka matlab koi local view yeh key nahi parhta):

| Entry type | Screen field | Save hone wali key | Local view columns | Status |
|---|---|---|---|---|
| `stock_adjustment` | Date | `date` | - | Confirmed from source |
| `stock_adjustment` | Stock Place | `place` | - | Confirmed from source |
| `stock_adjustment` | Lot | `lot_id` | - | Confirmed from source |
| `stock_adjustment` | Than | `than_id` | - | Confirmed from source |
| `stock_adjustment` | Waste Source | `waste_source` | - | Confirmed from source |
| `stock_adjustment` | Printed / Packed / Fent Lot | `processed_lot_id` | - | Confirmed from source |
| `stock_adjustment` | Processing Issue | `issue_id` | - | Confirmed from source |
| `stock_adjustment` | Than / Lot Sent | `item_id` | - | Confirmed from source |
| `stock_adjustment` | Counted Quantity | `counted` | - | Confirmed from source |
| `stock_adjustment` | Reason | `adjust_reason` | - | Confirmed from source |

#### 10. Module Dependencies (doosre modules se taluq)
Saare stock views, sales availability, processor statements (place At processor).

#### 11. Error Handling (errors)
Section 5 dekhein.

#### 12. Edge Cases (khaas halaat)
| Edge case | Kya hota hai | Evidence |
|---|---|---|
| Purani entry edit karna | Difference aaj ke stock se dobara (F1, PD-99) | [R] |
| Owner nahi | Refuse | [R] |
| Counted aur system barabar | Refuse | [R] |

#### 13. Testing Scenarios (test ke tareeqe)
`tests/test_ops_inventory.py`, `tests/test_inventory_reconciliation.py` pass [R]. Baad ki movements ke baad edit
ka koi test nahi.

#### 14. Known Issues (maloom masail)
**F1 [R]**, open question PD-99 ke tor par record. Edit asal difference rakhe ya nahi, yeh business faisla hai.
[NV]

**Defect P1: processed lot number ke bajaye internal ID dikhta hai**

| Item | Tafseel |
|---|---|
| Actual behaviour | Summary row *Printed / Packed / Fent Lot* mein internal ID. |
| Expected nateeja (matlooba nateeja, confirm shuda business rule nahi) | Lot number, misaal PL-0001. |
| Dobara paida karne ke steps | 1. Stock Adjustment: Stock Place Printed, lot chunein, ginti aur reason likhein, save karein. 2. Entry par click karein. |
| Jin views par asar | Printed, packed ya fent lot ki Stock Adjustment Detail View: Summary. |
| User par asar | User nahi parh sakta ke kaunsa lot adjust hua. Parhne layak lot number wali row nahi mili. Print / PDF: check nahi hua. |
| Technical wajah | `services/detail_service.py`: naam wali list `_NAMED` mein `processed_lot` nahi, is liye `_name` ID ko waise hi lautata hai. Line tabs mein nested value apni stored key (`packed_lot_id`, `printed_lot_id`) ke saath chhapti hai. |
| Source ka saboot | `services/detail_service.py` mein `_NAMED`, `_name`, `_text`, `_document`; `migrations/0055_opening_stock.sql` mein view `processed_lot`. |
| Database relationship | Stored ID (`lot_id`, `processed_lot_id`, ya `sources` ke andar `packed_lot_id` / `printed_lot_id`) `processed_lot.id` ki taraf ishara karta hai; number `processed_lot.lot_no` hai. |
| Code change chahiye | Haan, sirf display mein. Test ke taur par `processed_lot` memory mein list mein add kiya: Unpack, In-house Packing aur Stock Adjustment wale masle ghayab ho gaye. Is tabdeeli ke saath hidden-field rules test nahi hue. Koi file nahi badli. Line tab ke key naam phir bhi rahenge. |
| Verification status | [R] throwaway databases par Detail View banaya, working tree; Unpack last commit par bhi. [S] |

#### 15. Change-Impact Analysis (badlao ka asar)
| Agar aap badlein | Yeh bhi check karein |
|---|---|
| Nayi stock jagah | Place list, system quantity filters, server function |
| Edit ka behaviour | Pehle business faisla chahiye (PD-99) |

#### 16. Verification Status (kya verify hua)
**Needs Verification [NV]. Abhi check nahi hua:** At processor, printed, packed, fents aur waste adjustments screen par; isi edit par server ka behaviour; server
upload.

| Cheez | Haalat |
|---|---|
| Source parha | Haan [S] |
| Local database par chalaya | Upar [R] wale hisse |
| Server, doosre roles, bara data | Verify nahi hua |
| Fully Verified | **Nahi** |

![Stock Adjustment ](screenshots/inventory_stock_adjustment_0.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | place |
| 9 | lot_id |
| 10 | counted |
| 11 | adjust_reason |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `stock_adjustment.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `stock_adjustment.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `stock_adjustment` (Inferred) |

##### `stock_adjustment.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `stock_adjustment.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `stock_adjustment.place`

Urdu help (app se): جس گودام یا مرحلے کا اسٹاک گنا گیا

|  |  |
|---|---|
| Maqsad | Store ya stage jahan stock gina gaya |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | tana_store |
| Editable | Needs Verification |
| Options | Tana store, Bana store, Grey cloth, Waste, Printed, Packed, Fents, At processor |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['place']`, doc_type `stock_adjustment` (Inferred) |

##### `stock_adjustment.lot_id`

Urdu help (app se): لاٹ: ایک بل سے آنے والے دھاگے کی کھیپ

|  |  |
|---|---|
| Maqsad | Ek bill se aaye yarn ka ek batch |
| Input type | ref |
| Source | Needs Verification (list: all_lots) |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['lot_id']`, doc_type `stock_adjustment` (Inferred) |

##### `stock_adjustment.than_id`

Urdu help (app se): تھان: کورے کپڑے کا رول

|  |  |
|---|---|
| Maqsad | Grey kapre ka roll |
| Input type | ref |
| Source | Needs Verification (list: all_thans) |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['than_id']`, doc_type `stock_adjustment` (Inferred) |

##### `stock_adjustment.waste_source`

Urdu help (app se): گنے گئے ویسٹ کی قسم

|  |  |
|---|---|
| Maqsad | Gine gaye waste ki qism |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | Sizing, Bana, Beam ends |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['waste_source']`, doc_type `stock_adjustment` (Inferred) |

##### `stock_adjustment.processed_lot_id`

Urdu help (app se): پرنٹڈ، پیک یا فینٹ لاٹ

|  |  |
|---|---|
| Maqsad | Printed, packed ya fent lot |
| Input type | ref |
| Source | Needs Verification (list: processed_lots) |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['processed_lot_id']`, doc_type `stock_adjustment` (Inferred) |

##### `stock_adjustment.issue_id`

Urdu help (app se): کس ایشو پر کپڑا باہر ہے

|  |  |
|---|---|
| Maqsad | Issue jis par kapra bahar hai |
| Input type | ref |
| Source | Needs Verification (list: open_issues) |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['issue_id']`, doc_type `stock_adjustment` (Inferred) |

##### `stock_adjustment.item_id`

Urdu help (app se): اس ایشو کا تھان یا لاٹ

|  |  |
|---|---|
| Maqsad | Us issue ka than ya lot |
| Input type | ref |
| Source | Needs Verification (list: issue_items) |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['item_id']`, doc_type `stock_adjustment` (Inferred) |

##### `stock_adjustment.counted`

Urdu help (app se): گنتی میں ملی مقدار

|  |  |
|---|---|
| Maqsad | Ginti se mili quantity |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['counted']`, doc_type `stock_adjustment` (Inferred) |

##### `stock_adjustment.adjust_reason`

Urdu help (app se): فرق کی وجہ

|  |  |
|---|---|
| Maqsad | Ginti mein farq kyun hai |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['adjust_reason']`, doc_type `stock_adjustment` (Inferred) |

##### `stock_adjustment.system`

Urdu help (app se): ایپ کے مطابق موجودہ مقدار

|  |  |
|---|---|
| Maqsad | Quantity jo app abhi dikhati hai |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Stock movements ka total |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `stock_adjustment.difference`

Urdu help (app se): اضافہ یا کمی جو درج ہوگی

|  |  |
|---|---|
| Maqsad | Post hone wala izafa ya kami |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Counted − System |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

### 6.9 Opening Stock

**Kahan se kholen (Navigation path):** Inventory → Opening Stock · **Status:** In Progress

#### 1. Business Purpose (maqsad)
Software shuru karte din factory ke paas pehle se yarn, beams aur kapra hota hai. Opening Stock inhein dalta hai
taake baad ki entries in se le sakein. Yeh sirf Owner karta hai.

#### 2. UI Overview (screen ka taaruf)
![Yarn](screenshots/inv_opening_stock.png)
![Beams](screenshots/inv_opening_stock_2__beams.png)
![Grey cloth](screenshots/inv_opening_stock_3__grey_cloth.png)
![Printed, packed, fents](screenshots/inv_opening_stock_3__printed__packed__fents.png)
![Waste](screenshots/inv_opening_stock_4__waste.png)
![Parties](screenshots/inv_opening_stock_5__parties_and_bills.png)
![Cash and bank](screenshots/inv_opening_stock_6__cash_and_bank.png)
![Workers](screenshots/inv_opening_stock_7__workers.png)

#### 3. Field-by-Field Explanation (har field)
| Tab | Header | Line columns |
|---|---|---|
| Yarn | Date, Owner, Client | Lot No, Yarn Type, Count, Tana / Bana, Pounds, Cost / Pound |
| Beams | Date, Owner, Client, Quality | Beam No, Ends, Meters Left, Weight, Count |
| Grey Cloth | Date, Owner, Client, Quality | Than No, Meters, Grade, Cost / m |
| Printed, Packed, Fents | Date, Owner, Client, Quality, Kind, Piece Length | Lot No, Quantity, Colour Way, Grade, Cost / Unit |
| Waste | Date, Owner, Client, Waste Source, Quantity | koi nahi |

#### 4. Buttons and Actions (buttons aur kaam)
Add line, Remove line, Save, New, Cancel entry, aur list ke tools [U].

#### 5. Step-by-Step Workflow (qadam ba qadam)
**Aap kya karna chahte hain:** ek chune hue din ki position, ek baar, dalna.

**Shuru karne se pehle:** start date tay karein. Sab ginein aur tolein. Lot, beam aur than numbers, grades aur
costs paas rakhein. Masters mein pehle clients, parties aur qualities banayein.

**Har tab mein:** **Date**; **Owner** Own ya Client (phir **Client** chunein). Har tab apni entry save karta hai,
number OPN-001 waghera.

**1. Yarn** — har lot ke liye **Add line**: *Lot No* (naya, pehle istemal na hua), *Yarn Type*, *Count*,
*Tana / Bana*, *Pounds*, *Cost / Pound* (maloom na ho to 0). Save: har lot banta hai aur wazan apne store mein jata hai.

**2. Beams** — **Quality** ek baar chunein, phir har beam ki ek line: *Beam No*, *Ends*, *Meters Left*, *Weight*,
*Count*. Save: har beam Ready. Loom par charha hua beam yahan dalein aur phir Beam Loading se load karein.

**3. Grey Cloth** — **Quality** chunein, phir har than ki line: *Than No*, *Meters*, *Grade*, *Cost / m*.

**3. Printed, Packed, Fents** — **Quality** aur **Kind** chunein, phir har lot ki line: *Lot No*, *Quantity*
(meters, ya packed ke liye pieces), *Colour Way*, *Grade* (fents hamesha "Fent"), *Cost / Unit*. Packed goods ke
liye **Piece Length (m)** se baad mein unpack ho sakta hai.

**4. Waste** — **Waste Source** (Sizing, Bana, Beam ends) aur **Quantity (Pounds)**. Lines nahi.

**5, 6, 7** — yeh tabs sirf batate hain ke paise ke openings kahan type karne hain: party par, cash ya bank account
par, employee par. Open bills apni dates ke saath Finance mein dalte hain.

**Khatam hone par:** Settings mein **opening stock closed** on karein. Koi month lock hone par khud bhi band ho
jata hai [S].

**Amli misalein** [R]: yarn OP-T1 200 Pounds Tana 300 par → OPN-001; beam OP-BM1 900 m → OPN-002; than OP-TH1 80 m →
OPN-003; packed lot OP-PK1 20 pcs, piece 2.5 m → OPN-004; bana waste 15 Pounds → OPN-005.

**Exceptions** [R]
- *"lines: add at least one line"*
- *"lot_no: OP-T1 is already used"*
- Manager: *"Your role cannot add Opening Yarn"*
- Band hone ke baad: *"opening stock is closed"* [S]

**Cancel:** ghair istemal shuda opening yarn entry ka cancel qabool hua [R].

**Data kahan jata hai:** source "Opening" wali movements aur aam lots, beams aur thans, har module ke liye
istemal ke qabil.

#### 6. Business Logic (kaam ke rules)
Koi bill, ledger ya cash entry nahi banti. Cost 0 ka matlab "cost maloom nahi"; aisa stock value mein nahi gina
jata.

#### 7. Calculations and Validations (hisaab aur checks)
| Value ya check | Rule |
|---|---|
| Kaun | `Only the Owner enters opening stock` |
| Kab | Koi month locked na ho aur `opening_stock_closed` off |
| Numbers | Lot, beam, than number naye hon |
| Lines | `add at least one line` |
| Cost 0 | Matlab na maloom; value mein nahi |

#### 8. Data Flow (data kahan jata hai)
Screen form → `DocumentService.save` (permission, switch, locks) → us type ka `build` (validation aur hisaab) → ek hi SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` server par sab kuch dobara check karta hai.

| Entry type | Server function | Server par likhi jane wali tables |
|---|---|---|
| `opening_yarn` | `private.doc_opening` `supabase/migrations/20270170000000_opening_stock.sql:63` | `stock_movement` (via `post_movement`) |
| `opening_beams` | `private.doc_opening` `supabase/migrations/20270170000000_opening_stock.sql:63` | `stock_movement` (via `post_movement`) |
| `opening_than` | `private.doc_opening` `supabase/migrations/20270170000000_opening_stock.sql:63` | `stock_movement` (via `post_movement`) |
| `opening_lot` | `private.doc_opening` `supabase/migrations/20270170000000_opening_stock.sql:63` | `stock_movement` (via `post_movement`) |
| `opening_waste` | `private.doc_opening` `supabase/migrations/20270170000000_opening_stock.sql:63` | `stock_movement` (via `post_movement`) |

#### 9. Technical Mapping (code se taluq)
`OpeningStockPage`; `services/ops/opening.py` (`OpeningYarn`, `OpeningBeams`, `OpeningThans`, `OpeningLots`,
`OpeningWaste`); server `private.doc_opening`. Permission `inventory.opening_stock`.

Line fields ka screen cell se table tak poora raasta: `Technical_Mapping.md` section 2a.

**Field se save hone wali value** (source se generate; dash ka matlab koi local view yeh key nahi parhta):

| Entry type | Screen field | Save hone wali key | Local view columns | Status |
|---|---|---|---|---|
| `opening_yarn` | Date | `date` | - | Confirmed from source |
| `opening_yarn` | Owner | `owner` | `yarn_lot.owner` | Confirmed from source |
| `opening_yarn` | Client | `party_id` | - | Confirmed from source |
| `opening_yarn` | Lot No (line) | `lot_no` | `yarn_lot.lot_no` | Confirmed from source |
| `opening_yarn` | Yarn Type (line) | `yarn_type` | `yarn_lot.yarn_type` | Confirmed from source |
| `opening_yarn` | Count (line) | `count` | `yarn_lot.count` | Confirmed from source |
| `opening_yarn` | Tana / Bana (line) | `use` | `yarn_lot.use` | Confirmed from source |
| `opening_yarn` | Pounds (line) | `total_lbs` | `yarn_lot.total_lbs` | Confirmed from source |
| `opening_yarn` | Cost / Pound (line) | `cost_per_lb` | `yarn_lot.cost_per_lb` | Confirmed from source |
| `opening_beams` | Date | `date` | - | Confirmed from source |
| `opening_beams` | Owner | `owner` | `beam.owner` | Confirmed from source |
| `opening_beams` | Client | `party_id` | - | Confirmed from source |
| `opening_beams` | Quality | `quality_id` | `beam.quality_id` | Confirmed from source |
| `opening_beams` | Beam No (line) | `beam_no` | `beam.beam_no` (view) | UI aur local DB: runtime par confirm. Server: sirf source, chalaya nahi |
| `opening_beams` | Ends (line) | `ends` | `beam.ends` (view) | UI aur local DB: runtime par confirm. Server: sirf source, chalaya nahi |
| `opening_beams` | Meters Left (line) | `length` | `beam.length` (view) | UI aur local DB: runtime par confirm. Server: sirf source, chalaya nahi |
| `opening_beams` | Weight (line) | `weight` | `beam.weight` (view) | UI aur local DB: runtime par confirm. Server: sirf source, chalaya nahi |
| `opening_beams` | Count (line) | `count` | `beam.count` | Confirmed from source |
| `opening_than` | Date | `date` | - | Confirmed from source |
| `opening_than` | Owner | `owner` | `than.owner` | Confirmed from source |
| `opening_than` | Client | `party_id` | - | Confirmed from source |
| `opening_than` | Quality | `quality_id` | `than.quality_id` | Confirmed from source |
| `opening_than` | Than No (line) | `than_no` | - | Confirmed from source |
| `opening_than` | Meters (line) | `meters` | `than.meters` | Confirmed from source |
| `opening_than` | Grade (line) | `grade` | `than.grade`, `than.grade` | Confirmed from source |
| `opening_than` | Cost / m (line) | `cost_per_m` | - | Confirmed from source |
| `opening_lot` | Date | `date` | - | Confirmed from source |
| `opening_lot` | Owner | `owner` | `processed_lot.owner` | Confirmed from source |
| `opening_lot` | Client | `party_id` | - | Confirmed from source |
| `opening_lot` | Quality | `quality_id` | `processed_lot.quality_id` | Confirmed from source |
| `opening_lot` | Kind | `kind` | `processed_lot.kind` | Confirmed from source |
| `opening_lot` | Piece Length (m), packed | `piece_length_m` | - | Confirmed from source |
| `opening_lot` | Lot No (line) | `lot_no` | `processed_lot.lot_no` | Confirmed from source |
| `opening_lot` | Quantity (line) | `quantity` | `processed_lot.quantity` | Confirmed from source |
| `opening_lot` | Colour Way (line) | `colour_way` | `processed_lot.colour_way` | Confirmed from source |
| `opening_lot` | Grade (line) | `grade` | `processed_lot.grade` | Confirmed from source |
| `opening_lot` | Cost / Unit (line) | `cost_per_unit` | `processed_lot.cost_per_unit` | Confirmed from source |
| `opening_waste` | Date | `date` | - | Confirmed from source |
| `opening_waste` | Owner | `owner` | - | Confirmed from source |
| `opening_waste` | Client | `party_id` | - | Confirmed from source |
| `opening_waste` | Waste Source | `waste_source` | - | Confirmed from source |
| `opening_waste` | Quantity (Pounds) | `lbs` | - | Confirmed from source |

#### 10. Module Dependencies (doosre modules se taluq)
Masters (quality, parties), Month Lock, Settings. Istemal ho chuki opening entry cancel nahi honi chahiye [NV].

#### 11. Error Handling (errors)
Section 5 dekhein.

#### 12. Edge Cases (khaas halaat)
| Edge case | Kya hota hai | Evidence |
|---|---|---|
| Opening waste Owner = Client | Own ke naam book (F6) | [R] |
| Beam pehle se loom par | Yahan likhein, phir Beam Loading | [S] |
| Ghalat entry istemal ho chuki | Cancel refuse hona chahiye | [NV] |

#### 13. Testing Scenarios (test ke tareeqe)
`tests/test_ops_inventory.py`, `tests/test_accept_iv.py` pass [R].

#### 14. Known Issues (maloom masail)
- **F6 [R][S]:** Waste tab par Owner = Client qabool hota hai magar waste **Own** book hota hai.
- **F3 [R]:** opening yarn ka Yarn Stock mein column nahi.
- **F7 [U]:** do tabs ka number "3." hai.

**Defect P2: cancelled entry ke Effects tab mein internal IDs dikhte hain**

| Item | Tafseel |
|---|---|
| Actual behaviour | Entry cancel karne ke baad Effects tab, table *Stock movements*, column *Item* mein internal ID. |
| Expected nateeja (matlooba nateeja, confirm shuda business rule nahi) | Lot ya beam number, jaisa cancel se pehle. |
| Dobara paida karne ke steps | 1. Opening Stock: opening yarn ya beams save karein. 2. Entry cancel karein. 3. Dobara kholein, Effects tab. |
| Jin views par asar | Cancelled Opening Yarn aur Opening Beams Detail Views: Effects. |
| User par asar | Cancelled entry ki history lot ya beam number se nahi parhi ja sakti. Stock figures par asar nahi. |
| Technical wajah | Number aisi view se dhoonda jata hai jo cancelled entry ke lots ya beams nahi lautati, is liye `_name` ID lautata hai. |
| Source ka saboot | `services/detail_service.py` mein `_name` aur `_NAMED`; views `yarn_lot` aur `beam`. |
| Database relationship | `stock_movement.lot_id` / `beam_id` aisi rows ki taraf hain jo cancel ke baad `yarn_lot` / `beam` nahi lautatein. |
| Code change chahiye | Haan, display mein. Koi fix try nahi ki. |
| Verification status | [R] Bora Entry, Sizing Output, Direct Beam Receipt, Opening Yarn aur Opening Beams throwaway databases par, working tree. Cancelled Sizing Input, Unpack, In-house Packing aur Receive from Processing mein ID nahi dikha. Doosri entry types: test nahi hui. [S] |

#### 15. Change-Impact Analysis (badlao ka asar)
| Agar aap badlein | Yeh bhi check karein |
|---|---|
| Lots, beams, thans ka naya field | Us ka opening tab aur server function |
| Band hone ke rules | Month Lock aur Settings |

#### 16. Verification Status (kya verify hua)
**Needs Verification [NV]. Abhi check nahi hua:** Istemal ke baad cancel; clients ke opening beams aur lots; server upload; screen par closing setting.

| Cheez | Haalat |
|---|---|
| Source parha | Haan [S] |
| Local database par chalaya | Upar [R] wale hisse |
| Server, doosre roles, bara data | Verify nahi hua |
| Fully Verified | **Nahi** |

#### Tab: 1. Yarn

![Opening Stock 1. Yarn](screenshots/inventory_opening_stock_0.png)

| No | Screen |
|---|---|
| 1 | Add line |
| 2 | Remove line |
| 3 | Save |
| 4 | New |
| 5 | Columns |
| 6 | Excel |
| 7 | PDF |
| 8 | Print |
| 9 | date |
| 10 | owner |
| 11 | party_id |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Add line | Grid mein ek khali line add karta hai. Grid ke neeche totals lines ke hisaab se badalte hain. | Only on Save |
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Remove line | Selected line form se hata deta hai. | Only on Save |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `opening_yarn.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `opening_yarn.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `opening_yarn` (Inferred) |

##### `opening_yarn.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `opening_yarn.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `opening_yarn.owner`

Urdu help (app se): اپنا مال یا کلائنٹ کا

|  |  |
|---|---|
| Maqsad | Apna stock ya client ka |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | own |
| Editable | Needs Verification |
| Options | Own, Client |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['owner']`, doc_type `opening_yarn` (Inferred) |

##### `opening_yarn.party_id`

Urdu help (app se): کلائنٹ، اگر اس کا مال ہے

|  |  |
|---|---|
| Maqsad | Client, un ke stock ke liye |
| Input type | ref |
| Source | Needs Verification (list: parties) |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['party_id']`, doc_type `opening_yarn` (Inferred) |

##### `opening_yarn.use`

Urdu help (app se): تانا یا بانا

|  |  |
|---|---|
| Maqsad | Tana ya Bana |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `use` (Inferred) |

##### `opening_yarn.lot_no`

Urdu help (app se): لاٹ نمبر

|  |  |
|---|---|
| Maqsad | Lot number |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `lot_no` (Inferred) |

##### `opening_yarn.yarn_type`

Urdu help (app se): دھاگے کی قسم

|  |  |
|---|---|
| Maqsad | Yarn ki qism |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `yarn_type` (Inferred) |

##### `opening_yarn.count`

Urdu help (app se): دھاگے کا کاؤنٹ

|  |  |
|---|---|
| Maqsad | Yarn count |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `count` (Inferred) |

##### `opening_yarn.total_lbs`

Urdu help (app se): اسٹاک میں وزن

|  |  |
|---|---|
| Maqsad | Stock mein wazan |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `total_lbs` (Inferred) |

##### `opening_yarn.cost_per_lb`

Urdu help (app se): ایک پاؤنڈ کی لاگت

|  |  |
|---|---|
| Maqsad | Ek Pound ki cost |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `cost_per_lb` (Inferred) |

#### Tab: 2. Beams

![Opening Stock 2. Beams](screenshots/inventory_opening_stock_1.png)

| No | Screen |
|---|---|
| 1 | Add line |
| 2 | Remove line |
| 3 | Save |
| 4 | New |
| 5 | Columns |
| 6 | Excel |
| 7 | PDF |
| 8 | Print |
| 9 | date |
| 10 | owner |
| 11 | party_id |
| 12 | quality_id |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Add line | Grid mein ek khali line add karta hai. Grid ke neeche totals lines ke hisaab se badalte hain. | Only on Save |
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Remove line | Selected line form se hata deta hai. | Only on Save |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `opening_beams.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `opening_beams.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `opening_beams` (Inferred) |

##### `opening_beams.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `opening_beams.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `opening_beams.owner`

Urdu help (app se): اپنا مال یا کلائنٹ کا

|  |  |
|---|---|
| Maqsad | Apna stock ya client ka |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | own |
| Editable | Needs Verification |
| Options | Own, Client |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['owner']`, doc_type `opening_beams` (Inferred) |

##### `opening_beams.party_id`

Urdu help (app se): کلائنٹ، اگر اس کا مال ہے

|  |  |
|---|---|
| Maqsad | Client, un ke stock ke liye |
| Input type | ref |
| Source | Needs Verification (list: parties) |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['party_id']`, doc_type `opening_beams` (Inferred) |

##### `opening_beams.quality_id`

Urdu help (app se): کپڑے کی کوالٹی

|  |  |
|---|---|
| Maqsad | Kapre ki quality |
| Input type | ref |
| Source | Needs Verification (list: qualities) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['quality_id']`, doc_type `opening_beams` (Inferred) |

##### `opening_beams.beam_no`

Urdu help (app se): بیم نمبر

|  |  |
|---|---|
| Maqsad | Beam number |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `beam_no` (Inferred) |

##### `opening_beams.ends`

Urdu help (app se): بیم کے تار

|  |  |
|---|---|
| Maqsad | Beam par ends |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `ends` (Inferred) |

##### `opening_beams.length`

Urdu help (app se): بیم پر باقی میٹر

|  |  |
|---|---|
| Maqsad | Beam par baqi meters |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `length` (Inferred) |

##### `opening_beams.weight`

Urdu help (app se): بیم کا وزن

|  |  |
|---|---|
| Maqsad | Beam ka wazan |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `weight` (Inferred) |

##### `opening_beams.count`

Urdu help (app se): دھاگے کا کاؤنٹ

|  |  |
|---|---|
| Maqsad | Yarn count |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `count` (Inferred) |

#### Tab: 3. Grey Cloth

![Opening Stock 3. Grey Cloth](screenshots/inventory_opening_stock_2.png)

| No | Screen |
|---|---|
| 1 | Add line |
| 2 | Remove line |
| 3 | Save |
| 4 | New |
| 5 | Columns |
| 6 | Excel |
| 7 | PDF |
| 8 | Print |
| 9 | date |
| 10 | owner |
| 11 | party_id |
| 12 | quality_id |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Add line | Grid mein ek khali line add karta hai. Grid ke neeche totals lines ke hisaab se badalte hain. | Only on Save |
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Remove line | Selected line form se hata deta hai. | Only on Save |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `opening_than.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `opening_than.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `opening_than` (Inferred) |

##### `opening_than.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `opening_than.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `opening_than.owner`

Urdu help (app se): اپنا مال یا کلائنٹ کا

|  |  |
|---|---|
| Maqsad | Apna stock ya client ka |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | own |
| Editable | Needs Verification |
| Options | Own, Client |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['owner']`, doc_type `opening_than` (Inferred) |

##### `opening_than.party_id`

Urdu help (app se): کلائنٹ، اگر اس کا مال ہے

|  |  |
|---|---|
| Maqsad | Client, un ke stock ke liye |
| Input type | ref |
| Source | Needs Verification (list: parties) |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['party_id']`, doc_type `opening_than` (Inferred) |

##### `opening_than.quality_id`

Urdu help (app se): کپڑے کی کوالٹی

|  |  |
|---|---|
| Maqsad | Kapre ki quality |
| Input type | ref |
| Source | Needs Verification (list: qualities) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['quality_id']`, doc_type `opening_than` (Inferred) |

##### `opening_than.than_no`

Urdu help (app se): تھان نمبر

|  |  |
|---|---|
| Maqsad | Than number |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `than_no` (Inferred) |

##### `opening_than.meters`

Urdu help (app se): تھان کے میٹر

|  |  |
|---|---|
| Maqsad | Than ke meters |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `meters` (Inferred) |

##### `opening_than.grade`

Urdu help (app se): گریڈ

|  |  |
|---|---|
| Maqsad | Grade |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `grade` (Inferred) |

##### `opening_than.cost_per_m`

Urdu help (app se): ایک میٹر کی لاگت

|  |  |
|---|---|
| Maqsad | Ek meter ki cost |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `cost_per_m` (Inferred) |

#### Tab: 3. Printed, Packed, Fents

![Opening Stock 3. Printed, Packed, Fents](screenshots/inventory_opening_stock_3.png)

| No | Screen |
|---|---|
| 1 | Add line |
| 2 | Remove line |
| 3 | Save |
| 4 | New |
| 5 | Columns |
| 6 | Excel |
| 7 | PDF |
| 8 | Print |
| 9 | date |
| 10 | owner |
| 11 | party_id |
| 12 | quality_id |
| 13 | kind |
| 14 | piece_length_m |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Add line | Grid mein ek khali line add karta hai. Grid ke neeche totals lines ke hisaab se badalte hain. | Only on Save |
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Remove line | Selected line form se hata deta hai. | Only on Save |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `opening_lot.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `opening_lot.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `opening_lot` (Inferred) |

##### `opening_lot.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `opening_lot.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `opening_lot.owner`

Urdu help (app se): اپنا مال یا کلائنٹ کا

|  |  |
|---|---|
| Maqsad | Apna stock ya client ka |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | own |
| Editable | Needs Verification |
| Options | Own, Client |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['owner']`, doc_type `opening_lot` (Inferred) |

##### `opening_lot.party_id`

Urdu help (app se): کلائنٹ، اگر اس کا مال ہے

|  |  |
|---|---|
| Maqsad | Client, un ke stock ke liye |
| Input type | ref |
| Source | Needs Verification (list: parties) |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['party_id']`, doc_type `opening_lot` (Inferred) |

##### `opening_lot.quality_id`

Urdu help (app se): کپڑے کی کوالٹی

|  |  |
|---|---|
| Maqsad | Kapre ki quality |
| Input type | ref |
| Source | Needs Verification (list: qualities) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['quality_id']`, doc_type `opening_lot` (Inferred) |

##### `opening_lot.kind`

Urdu help (app se): پرنٹڈ، پیک یا فینٹ

|  |  |
|---|---|
| Maqsad | Printed, packed ya fent |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Printed, Packed, Fents |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['kind']`, doc_type `opening_lot` (Inferred) |

##### `opening_lot.piece_length_m`

Urdu help (app se): ایک پیس میں میٹر، پیک مال کھولنے کے لیے

|  |  |
|---|---|
| Maqsad | Ek piece ke meters, un packed goods ke liye jo baad mein khul sakte hain |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['piece_length_m']`, doc_type `opening_lot` (Inferred) |

##### `opening_lot.lot_no`

Urdu help (app se): لاٹ نمبر

|  |  |
|---|---|
| Maqsad | Lot number |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `lot_no` (Inferred) |

##### `opening_lot.quantity`

Urdu help (app se): اسٹاک میں مقدار

|  |  |
|---|---|
| Maqsad | Stock mein quantity |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `quantity` (Inferred) |

##### `opening_lot.colour_way`

Urdu help (app se): رنگ

|  |  |
|---|---|
| Maqsad | Colour way |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `colour_way` (Inferred) |

##### `opening_lot.grade`

Urdu help (app se): گریڈ

|  |  |
|---|---|
| Maqsad | Grade |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `grade` (Inferred) |

##### `opening_lot.cost_per_unit`

Urdu help (app se): ایک یونٹ کی لاگت

|  |  |
|---|---|
| Maqsad | Ek unit ki cost |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `cost_per_unit` (Inferred) |

#### Tab: 4. Waste

![Opening Stock 4. Waste](screenshots/inventory_opening_stock_4.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | owner |
| 9 | party_id |
| 10 | waste_source |
| 11 | lbs |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `opening_waste.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `opening_waste.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `opening_waste` (Inferred) |

##### `opening_waste.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `opening_waste.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `opening_waste.owner`

Urdu help (app se): اپنا مال یا کلائنٹ کا

|  |  |
|---|---|
| Maqsad | Apna stock ya client ka |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | own |
| Editable | Needs Verification |
| Options | Own, Client |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['owner']`, doc_type `opening_waste` (Inferred) |

##### `opening_waste.party_id`

Urdu help (app se): کلائنٹ، اگر اس کا مال ہے

|  |  |
|---|---|
| Maqsad | Client, un ke stock ke liye |
| Input type | ref |
| Source | Needs Verification (list: parties) |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['party_id']`, doc_type `opening_waste` (Inferred) |

##### `opening_waste.waste_source`

Urdu help (app se): ضائع مال کی قسم

|  |  |
|---|---|
| Maqsad | Waste ki qism |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Sizing, Bana, Beam ends |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['waste_source']`, doc_type `opening_waste` (Inferred) |

##### `opening_waste.lbs`

Urdu help (app se): اسٹاک میں وزن

|  |  |
|---|---|
| Maqsad | Stock mein wazan |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['lbs']`, doc_type `opening_waste` (Inferred) |

#### Tab: 5. Parties and Bills

![Opening Stock 5. Parties and Bills](screenshots/inventory_opening_stock_5.png)

#### Tab: 6. Cash and Bank

![Opening Stock 6. Cash and Bank](screenshots/inventory_opening_stock_6.png)

#### Tab: 7. Workers

![Opening Stock 7. Workers](screenshots/inventory_opening_stock_7.png)

### 6.10 Stock Movement History

**Kahan se kholen (Navigation path):** Inventory → Stock Movement History · **Status:** In Progress

#### 1. Business Purpose (maqsad)
Har stock figure ka saboot: har plus aur minus, kab, kahan, kis entry se aur kis ne.

#### 2. UI Overview (screen ka taaruf)
![Movement History](screenshots/inv_movement_history.png)

#### 3. Field-by-Field Explanation (har field)
Owner, Lot, Quality, Count, From, Up to.

#### 4. Buttons and Actions (buttons aur kaam)
Row click ya Enter source entry kholta hai. Search, Columns, Excel, PDF, Print screen par load rows par kaam karte
hain; export mein saari filtered rows aati hain ya nahi, yeh [NV] hai.

#### 5. Step-by-Step Workflow (qadam ba qadam)
**Aap kya karna chahte hain:** balance ki wajah samajhna ("yeh lot 2 Pounds kam kyun hai?").

**Shuru karne se pehle:** lot, quality ya date ka arsa maloom ho.

1. **Inventory > Stock Movement History** kholein. Nayi movements upar; movements ki tadad dikhti hai.
2. **Owner**, **Lot**, **Quality**, **Count**, **From**, **Up to** se filter karein. Kisi aur stock view ki tile ya
   row par double click se bhi yahan aa sakte hain; filter badalne par wo had khatam ho jati hai [S].
3. Row parhein: *Date*, *Place*, *Lot / Beam / Than*, *Quality*, *Owner*, *+ / − Quantity*, *Unit*, *Source* (entry
   ki qism), *Reference No*, *User*.
4. Row par click karein to banane wali entry khulti hai. Role ijazat de to wahan edit ya cancel kar sakte hain.
5. Edit ya cancel ka reversal source ke baad "(reversal)" ke saath dikhta hai. Kuch delete nahi hota.

**Amli misaal** [R]: opening entries ke baad sab se nayi rows Waste +15 (OPN-005), Packed +20 (OPN-004), Grey
cloth +80 (OPN-003), Beams ready +1 (OPN-002), Tana store +200 (OPN-001) thin.

**Saved data:** kuch nahi.

**Exceptions:** bari history scroll ke saath 500 rows ek waqt mein load hoti hai [S].

#### 6. Business Logic (kaam ke rules)
`stock.movements()` `stock_movement_live` ko date, phir time ke hisab se parhta hai, naya pehle. Edit purani
movement ka reversal aur nayi movement ki soorat mein dikhta hai.

#### 7. Calculations and Validations (hisaab aur checks)
| Value ya check | Rule |
|---|---|
| Tarteeb | Sab se nayi date aur time pehle |
| + / − Quantity | Post hui movement apne nishan ke saath |
| Reversal | Edit ya cancel ulti row add karta hai |

#### 8. Data Flow (data kahan jata hai)
| Qadam | Kya hota hai |
|---|---|
| 1. Filter | Owner, Lot, Quality, Count, From, Up to |
| 2. Parhna | `stock.movements()` `stock_movement_live` se ek dafa 500 rows |
| 3. Source kholna | Row click us entry ko kholta hai jis ne post kiya |

#### 9. Technical Mapping (code se taluq)
`stock_page.MOVEMENTS`, `services/inventory/stock.py` (`movements`, `PLACES`, `SOURCES`),
`StockFilter.movement_sql(history=True)`. Permission `inventory.movement_history`.

#### 10. Module Dependencies (doosre modules se taluq)
Har stock posting. Entry ki nayi qism ko `SOURCES` list mein naam chahiye, warna internal code dikhega.

#### 11. Error Handling (errors)
Read only.

#### 12. Edge Cases (khaas halaat)
| Edge case | Kya hota hai | Evidence |
|---|---|---|
| Fent entry | Regrade ke naam se | [R] |
| Waste sale | Sale ke naam se | [R] |
| User sync na hua | Naam ki jagah identifier | [R] |

#### 13. Testing Scenarios (test ke tareeqe)
`tests/test_stock_movements.py` pass [R].

#### 14. Known Issues (maloom masail)
"Mark as Fent" entry source "Regrade" ke saath listed hoti hai [R]. Waste sale source "Sale" ke saath [R].

#### 15. Change-Impact Analysis (badlao ka asar)
| Agar aap badlein | Yeh bhi check karein |
|---|---|
| Stock post karne wali nayi entry | `SOURCES` list, warna code dikhega |
| Movement ke columns | Har stock view aur export |

#### 16. Verification Status (kya verify hua)
**Needs Verification [NV]. Abhi check nahi hua:** Bohat lambi filtered history ka export; bare data par speed; server sync ke baad user names (test user apne
identifier se dikhta hai).

| Cheez | Haalat |
|---|---|
| Source parha | Haan [S] |
| Local database par chalaya | Upar [R] wale hisse |
| Server, doosre roles, bara data | Verify nahi hua |
| Fully Verified | **Nahi** |

![Stock Movement History ](screenshots/inventory_movement_history_0.png)

| No | Screen |
|---|---|
| 1 | Columns |
| 2 | Excel |
| 3 | PDF |
| 4 | Print |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |

#### Fields

##### `movement_history.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `movement_history.place`

Urdu help (app se): جس گودام یا مرحلے میں تبدیلی ہوئی

|  |  |
|---|---|
| Maqsad | Store ya stage jo badli |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `movement_history.item`

Urdu help (app se): لاٹ، بیم یا تھان جو منتقل ہوا

|  |  |
|---|---|
| Maqsad | Lot, beam ya than jo hila |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `movement_history.quality`

Urdu help (app se): کپڑے کی کوالٹی (ترکیب)

|  |  |
|---|---|
| Maqsad | Kapre ki quality (recipe) |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `movement_history.owner`

Urdu help (app se): مال کس کا ہے: ہمارا یا جاب ورک گاہک کا

|  |  |
|---|---|
| Maqsad | Maal kis ka hai: hamara apna ya job-work client ka |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `movement_history.quantity`

Urdu help (app se): جمع آمد ہے، منفی اخراج

|  |  |
|---|---|
| Maqsad | Plus andar aaya, minus bahar gaya |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `movement_history.unit`

Urdu help (app se): مقدار کی اکائی

|  |  |
|---|---|
| Maqsad | Quantity ka unit |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `movement_history.source`

Urdu help (app se): کس قسم کے اندراج سے منتقلی ہوئی

|  |  |
|---|---|
| Maqsad | Entry ki qism jis ne hilaya |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `movement_history.reference`

Urdu help (app se): اس اندراج کا نمبر

|  |  |
|---|---|
| Maqsad | Us entry ka number |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `movement_history.user`

Urdu help (app se): اندراج کرنے والا صارف

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |


## 7. Sales

### 7.1 Sales Invoice

**Kahan se kholen (Navigation path):** Sales → Sales Invoice · **Status:** Technical Verification Pending

![Sales Invoice ](screenshots/sales_invoice_0.png)

| No | Screen |
|---|---|
| 1 | Add line |
| 2 | Remove line |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | party_id |
| 9 | delivery_address |
| 10 | discount |
| 11 | freight |
| 12 | other_charges |
| 13 | received_now |
| 14 | received_into |
| 15 | override_reason |
| 16 | vehicle_no |
| 17 | driver_name |
| 18 | notes |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Add line | Grid mein ek khali line add karta hai. Grid ke neeche totals lines ke hisaab se badalte hain. | Only on Save |
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Remove line | Selected line form se hata deta hai. | Only on Save |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |
| Save, buyer collects now | Needs Verification | Needs Verification |

#### Fields

##### `sales_invoice.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `sales_invoice.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `sales_invoice` (Inferred) |

##### `sales_invoice.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `sales_invoice.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `sales_invoice.party_id`

Urdu help (app se): خریدار

|  |  |
|---|---|
| Maqsad | Who buys |
| Input type | ref |
| Source | Needs Verification (list: parties) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['party_id']`, doc_type `sales_invoice` (Inferred) |

##### `sales_invoice.delivery_address`

Urdu help (app se): مال کہاں جائے گا

|  |  |
|---|---|
| Maqsad | Where the goods go |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['delivery_address']`, doc_type `sales_invoice` (Inferred) |

##### `sales_invoice.item`

Urdu help (app se): کیا بیچا یا بھیجا جا رہا ہے

|  |  |
|---|---|
| Maqsad | What is sold or moved |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `item` (Inferred) |

##### `sales_invoice.quantity`

Urdu help (app se): مقدار؛ خالی ہو تو سارا

|  |  |
|---|---|
| Maqsad | How much; empty means all of it |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `quantity` (Inferred) |

##### `sales_invoice.rate`

Urdu help (app se): ایک یونٹ کی قیمت

|  |  |
|---|---|
| Maqsad | Price of one unit |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `rate` (Inferred) |

##### `sales_invoice.amount`

Urdu help (app se): مقدار ضرب ریٹ

|  |  |
|---|---|
| Maqsad | Quantity times rate |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `amount` (Inferred) |

##### `sales_invoice.subtotal`

Urdu help (app se): لائنوں کا جمع

|  |  |
|---|---|
| Maqsad | Sum of the lines |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `sales_invoice.discount`

Urdu help (app se): رقم سے رعایت

|  |  |
|---|---|
| Maqsad | Taken off the amount |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['discount']`, doc_type `sales_invoice` (Inferred) |

##### `sales_invoice.freight`

Urdu help (app se): کرایہ

|  |  |
|---|---|
| Maqsad | Freight charged |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['freight']`, doc_type `sales_invoice` (Inferred) |

##### `sales_invoice.other_charges`

Urdu help (app se): دیگر اخراجات

|  |  |
|---|---|
| Maqsad | Other charges |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['other_charges']`, doc_type `sales_invoice` (Inferred) |

##### `sales_invoice.tax`

Urdu help (app se): سیلز ٹیکس

|  |  |
|---|---|
| Maqsad | Sales tax |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `sales_invoice.total`

Urdu help (app se): خریدار کی کل رقم

|  |  |
|---|---|
| Maqsad | Receivable from the buyer |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `sales_invoice.received_now`

Urdu help (app se): اسی وقت وصول رقم

|  |  |
|---|---|
| Maqsad | Money received with this sale |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['received_now']`, doc_type `sales_invoice` (Inferred) |

##### `sales_invoice.received_into`

Urdu help (app se): رقم کس کھاتے میں گئی

|  |  |
|---|---|
| Maqsad | Account the money goes into |
| Input type | ref |
| Source | Needs Verification (list: accounts) |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['received_into']`, doc_type `sales_invoice` (Inferred) |

##### `sales_invoice.credit_days`

Urdu help (app se): ادائیگی کے دن

|  |  |
|---|---|
| Maqsad | Days to pay |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `sales_invoice.due_date`

Urdu help (app se): آخری تاریخ

|  |  |
|---|---|
| Maqsad | Pay by |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `sales_invoice.override_reason`

Urdu help (app se): ادھار کی حد کیوں پار کی

|  |  |
|---|---|
| Maqsad | Why the credit limit is passed |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['override_reason']`, doc_type `sales_invoice` (Inferred) |

##### `sales_invoice.cost_of_goods`

Urdu help (app se): مال کی لاگت

|  |  |
|---|---|
| Maqsad | What the goods cost us |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `sales_invoice.gross_profit`

Urdu help (app se): منافع

|  |  |
|---|---|
| Maqsad | Amount less discount and cost |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `sales_invoice.cost_note`

Urdu help (app se): لاگت حتمی ہے یا عارضی

|  |  |
|---|---|
| Maqsad | Whether the cost is final or still provisional |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `sales_invoice.vehicle_no`

Urdu help (app se): گاڑی نمبر

|  |  |
|---|---|
| Maqsad | Vehicle number |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['vehicle_no']`, doc_type `sales_invoice` (Inferred) |

##### `sales_invoice.driver_name`

Urdu help (app se): ڈرائیور

|  |  |
|---|---|
| Maqsad | Driver |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['driver_name']`, doc_type `sales_invoice` (Inferred) |

##### `sales_invoice.notes`

Urdu help (app se): نوٹ

|  |  |
|---|---|
| Maqsad | Notes |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['notes']`, doc_type `sales_invoice` (Inferred) |

### 7.2 Dispatch Gatepass

**Kahan se kholen (Navigation path):** Sales → Dispatch Gatepass · **Status:** Technical Verification Pending

#### Tab: Gatepass

![Dispatch Gatepass Gatepass](screenshots/sales_dispatch_gatepass_0.png)

| No | Screen |
|---|---|
| 1 | Add line |
| 2 | Remove line |
| 3 | Save |
| 4 | New |
| 5 | Columns |
| 6 | Excel |
| 7 | PDF |
| 8 | Print |
| 9 | date |
| 10 | vehicle_no |
| 11 | driver_name |
| 12 | driver_phone |
| 13 | driver_cnic |
| 14 | transporter |
| 15 | bilty_no |
| 16 | packages |
| 17 | loaded_by |
| 18 | checked_by |
| 19 | notes |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Add line | Grid mein ek khali line add karta hai. Grid ke neeche totals lines ke hisaab se badalte hain. | Only on Save |
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Remove line | Selected line form se hata deta hai. | Only on Save |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `dispatch_gatepass.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `dispatch_gatepass.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `dispatch_gatepass` (Inferred) |

##### `dispatch_gatepass.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `dispatch_gatepass.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `dispatch_gatepass.vehicle_no`

Urdu help (app se): گاڑی نمبر

|  |  |
|---|---|
| Maqsad | Vehicle number |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['vehicle_no']`, doc_type `dispatch_gatepass` (Inferred) |

##### `dispatch_gatepass.driver_name`

Urdu help (app se): ڈرائیور

|  |  |
|---|---|
| Maqsad | Driver |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['driver_name']`, doc_type `dispatch_gatepass` (Inferred) |

##### `dispatch_gatepass.driver_phone`

Urdu help (app se): ڈرائیور کا فون

|  |  |
|---|---|
| Maqsad | Driver phone |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['driver_phone']`, doc_type `dispatch_gatepass` (Inferred) |

##### `dispatch_gatepass.driver_cnic`

Urdu help (app se): ڈرائیور کا شناختی کارڈ

|  |  |
|---|---|
| Maqsad | Driver CNIC |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['driver_cnic']`, doc_type `dispatch_gatepass` (Inferred) |

##### `dispatch_gatepass.transporter`

Urdu help (app se): ٹرانسپورٹ کمپنی

|  |  |
|---|---|
| Maqsad | Transport company |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['transporter']`, doc_type `dispatch_gatepass` (Inferred) |

##### `dispatch_gatepass.bilty_no`

Urdu help (app se): بلٹی نمبر

|  |  |
|---|---|
| Maqsad | Bilty number |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['bilty_no']`, doc_type `dispatch_gatepass` (Inferred) |

##### `dispatch_gatepass.packages`

Urdu help (app se): پیکٹوں کی تعداد

|  |  |
|---|---|
| Maqsad | Number of packages |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['packages']`, doc_type `dispatch_gatepass` (Inferred) |

##### `dispatch_gatepass.loaded_by`

Urdu help (app se): کس نے لوڈ کیا

|  |  |
|---|---|
| Maqsad | Who loaded |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['loaded_by']`, doc_type `dispatch_gatepass` (Inferred) |

##### `dispatch_gatepass.checked_by`

Urdu help (app se): کس نے چیک کیا

|  |  |
|---|---|
| Maqsad | Who checked |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['checked_by']`, doc_type `dispatch_gatepass` (Inferred) |

##### `dispatch_gatepass.item`

Urdu help (app se): کیا بیچا یا بھیجا جا رہا ہے

|  |  |
|---|---|
| Maqsad | What is sold or moved |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `item` (Inferred) |

##### `dispatch_gatepass.quantity`

Urdu help (app se): مقدار؛ خالی ہو تو سارا

|  |  |
|---|---|
| Maqsad | How much; empty means all of it |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `quantity` (Inferred) |

##### `dispatch_gatepass.notes`

Urdu help (app se): نوٹ

|  |  |
|---|---|
| Maqsad | Notes |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['notes']`, doc_type `dispatch_gatepass` (Inferred) |

#### Tab: Left Gate

![Dispatch Gatepass Left Gate](screenshots/sales_dispatch_gatepass_1.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | gatepass_id |
| 9 | left_time |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `gate_left.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `gate_left.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `gate_left` (Inferred) |

##### `gate_left.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `gate_left.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `gate_left.gatepass_id`

Urdu help (app se): جو گیٹ پاس نکلا

|  |  |
|---|---|
| Maqsad | Gatepass that left |
| Input type | ref |
| Source | Needs Verification (list: open_gatepasses) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['gatepass_id']`, doc_type `gate_left` (Inferred) |

##### `gate_left.left_time`

Urdu help (app se): گاڑی نکلنے کا وقت

|  |  |
|---|---|
| Maqsad | Time the vehicle left |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['left_time']`, doc_type `gate_left` (Inferred) |

### 7.3 Gatepass Register

**Kahan se kholen (Navigation path):** Sales → Gatepass Register · **Status:** Technical Verification Pending

![Gatepass Register ](screenshots/sales_gatepass_register_0.png)

| No | Screen |
|---|---|
| 1 | Not yet left the gate |
| 2 | Old gatepasses |
| 3 | Print |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Not yet left the gate | Needs Verification | Needs Verification |
| Old gatepasses | Needs Verification | Needs Verification |
| Print | List print karta hai. | No |

### 7.4 Sales Return

**Kahan se kholen (Navigation path):** Sales → Sales Return · **Status:** Technical Verification Pending

![Sales Return ](screenshots/sales_return_0.png)

| No | Screen |
|---|---|
| 1 | Add line |
| 2 | Remove line |
| 3 | Save |
| 4 | New |
| 5 | Columns |
| 6 | Excel |
| 7 | PDF |
| 8 | Print |
| 9 | date |
| 10 | return_reason |
| 11 | settle |
| 12 | account_id |
| 13 | notes |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Add line | Grid mein ek khali line add karta hai. Grid ke neeche totals lines ke hisaab se badalte hain. | Only on Save |
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Remove line | Selected line form se hata deta hai. | Only on Save |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `sales_return.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `sales_return.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `sales_return` (Inferred) |

##### `sales_return.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `sales_return.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `sales_return.return_reason`

Urdu help (app se): واپسی کی وجہ

|  |  |
|---|---|
| Maqsad | Why it came back |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Weaving fault, Print fault, Short length, Wrong item, Other |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['return_reason']`, doc_type `sales_return` (Inferred) |

##### `sales_return.item`

Urdu help (app se): کیا بیچا یا بھیجا جا رہا ہے

|  |  |
|---|---|
| Maqsad | What is sold or moved |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `item` (Inferred) |

##### `sales_return.quantity`

Urdu help (app se): مقدار؛ خالی ہو تو سارا

|  |  |
|---|---|
| Maqsad | How much; empty means all of it |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `quantity` (Inferred) |

##### `sales_return.return_grade`

Urdu help (app se): واپسی پر گریڈ

|  |  |
|---|---|
| Maqsad | Grade as it came back |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `return_grade` (Inferred) |

##### `sales_return.amount`

Urdu help (app se): مقدار ضرب ریٹ

|  |  |
|---|---|
| Maqsad | Quantity times rate |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `sales_return.settle`

Urdu help (app se): ایڈوانس رکھیں یا واپس کریں

|  |  |
|---|---|
| Maqsad | Keep as advance or pay back |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | Keep as advance, Refund |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['settle']`, doc_type `sales_return` (Inferred) |

##### `sales_return.account_id`

Urdu help (app se): واپسی کس کھاتے سے

|  |  |
|---|---|
| Maqsad | Account the refund comes from |
| Input type | ref |
| Source | Needs Verification (list: accounts) |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['account_id']`, doc_type `sales_return` (Inferred) |

##### `sales_return.invoice_no`

Urdu help (app se): بل نمبر

|  |  |
|---|---|
| Maqsad | Invoice number |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `sales_return.total`

Urdu help (app se): خریدار کی کل رقم

|  |  |
|---|---|
| Maqsad | Receivable from the buyer |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `sales_return.refund`

Urdu help (app se): واپس دی گئی رقم

|  |  |
|---|---|
| Maqsad | Money paid back |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `sales_return.notes`

Urdu help (app se): نوٹ

|  |  |
|---|---|
| Maqsad | Notes |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['notes']`, doc_type `sales_return` (Inferred) |

##### `sales_return.party_id`

Urdu help (app se): خریدار

|  |  |
|---|---|
| Maqsad | Who buys |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

### 7.5 Job Work Delivery and Conversion Bill

**Kahan se kholen (Navigation path):** Sales → Job Work Delivery and Conversion Bill · **Status:** Technical Verification Pending

![Job Work Delivery and Conversion Bill ](screenshots/sales_job_work_delivery_0.png)

| No | Screen |
|---|---|
| 1 | Add line |
| 2 | Remove line |
| 3 | Save |
| 4 | New |
| 5 | Columns |
| 6 | Excel |
| 7 | PDF |
| 8 | Print |
| 9 | date |
| 10 | order_id |
| 11 | processing_charges |
| 12 | credit_days |
| 13 | vehicle_no |
| 14 | notes |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Add line | Grid mein ek khali line add karta hai. Grid ke neeche totals lines ke hisaab se badalte hain. | Only on Save |
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Remove line | Selected line form se hata deta hai. | Only on Save |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `job_work_delivery.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `job_work_delivery.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `job_work_delivery` (Inferred) |

##### `job_work_delivery.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `job_work_delivery.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `job_work_delivery.order_id`

Urdu help (app se): جاب ورک آرڈر جس کا یہ اندراج ہے

|  |  |
|---|---|
| Maqsad | Job Work Order jis se yeh entry juri hai |
| Input type | ref |
| Source | Needs Verification (list: open_job_orders) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['order_id']`, doc_type `job_work_delivery` (Inferred) |

##### `job_work_delivery.party_id`

Urdu help (app se): کپڑا وصول کرنے والا گاہک

|  |  |
|---|---|
| Maqsad | Client receiving the cloth |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `job_work_delivery.quality_id`

Urdu help (app se): کپڑے کی کوالٹی (ترکیب)

|  |  |
|---|---|
| Maqsad | Kapre ki quality (recipe) |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `job_work_delivery.than_id`

Urdu help (app se): جو تھان دیا جا رہا ہے

|  |  |
|---|---|
| Maqsad | Than being delivered |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `than_id` (Inferred) |

##### `job_work_delivery.meters`

Urdu help (app se): دیے گئے میٹر

|  |  |
|---|---|
| Maqsad | Meters delivered |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `meters` (Inferred) |

##### `job_work_delivery.ppi`

Urdu help (app se): بل میں استعمال ہونے والے فی انچ پک

|  |  |
|---|---|
| Maqsad | Picks per inch used for the bill |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `job_work_delivery.picks`

Urdu help (app se): بل والے پک

|  |  |
|---|---|
| Maqsad | Picks charged |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Meters × PPI (× 1.0936 if the rate is per yard) |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `job_work_delivery.rate`

Urdu help (app se): آرڈر والی بُنائی کی اجرت

|  |  |
|---|---|
| Maqsad | Weaving fee from the order |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `job_work_delivery.rate_basis`

Urdu help (app se): اجرت فی پک ہے یا فی میٹر

|  |  |
|---|---|
| Maqsad | Fee fi pick hai ya fi meter |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `job_work_delivery.processing_charges`

Urdu help (app se): پرنٹنگ یا پیکنگ کے اخراجات

|  |  |
|---|---|
| Maqsad | Printing or packing charges added |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['processing_charges']`, doc_type `job_work_delivery` (Inferred) |

##### `job_work_delivery.tax`

Urdu help (app se): بُنائی کے بل پر سیلز ٹیکس

|  |  |
|---|---|
| Maqsad | Sales tax on the conversion bill |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `job_work_delivery.amount`

Urdu help (app se): کنورژن بل کی رقم

|  |  |
|---|---|
| Maqsad | Conversion bill amount |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | From meters and the order's rate, on the order's basis |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `job_work_delivery.credit_days`

Urdu help (app se): گاہک کو ادائیگی کی مہلت، دن

|  |  |
|---|---|
| Maqsad | Days the client has to pay |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | party_credit_days |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['credit_days']`, doc_type `job_work_delivery` (Inferred) |

##### `job_work_delivery.due_date`

Urdu help (app se): ادائیگی کی آخری تاریخ

|  |  |
|---|---|
| Maqsad | Ada karne ki aakhri date |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Bill date jama credit days |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `job_work_delivery.vehicle_no`

Urdu help (app se): مال لانے یا لے جانے والی گاڑی کا نمبر

|  |  |
|---|---|
| Maqsad | Maal laane wali gari ka number |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['vehicle_no']`, doc_type `job_work_delivery` (Inferred) |

##### `job_work_delivery.notes`

Urdu help (app se): کوئی بھی یادداشت جو رکھنی ہو

|  |  |
|---|---|
| Maqsad | Koi bhi note jo aap rakhna chahen |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['notes']`, doc_type `job_work_delivery` (Inferred) |

##### `job_work_delivery.gatepass_no`

Urdu help (app se): گیٹ پاس: فروخت شدہ مال کے گاڑی میں فیکٹری سے نکلنے کا ریکارڈ

|  |  |
|---|---|
| Maqsad | Factory se gari mein bahar jane wale beche maal ka record |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

### 7.6 Other Sales

**Kahan se kholen (Navigation path):** Sales → Other Sales · **Status:** Technical Verification Pending

![Other Sales ](screenshots/sales_other_sales_0.png)

| No | Screen |
|---|---|
| 1 | Add line |
| 2 | Remove line |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | party_id |
| 9 | delivery_address |
| 10 | discount |
| 11 | freight |
| 12 | other_charges |
| 13 | received_now |
| 14 | received_into |
| 15 | override_reason |
| 16 | vehicle_no |
| 17 | driver_name |
| 18 | notes |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Add line | Grid mein ek khali line add karta hai. Grid ke neeche totals lines ke hisaab se badalte hain. | Only on Save |
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Remove line | Selected line form se hata deta hai. | Only on Save |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `other_sale.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `other_sale.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `other_sale` (Inferred) |

##### `other_sale.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `other_sale.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `other_sale.party_id`

Urdu help (app se): خریدار

|  |  |
|---|---|
| Maqsad | Who buys |
| Input type | ref |
| Source | Needs Verification (list: parties) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['party_id']`, doc_type `other_sale` (Inferred) |

##### `other_sale.delivery_address`

Urdu help (app se): مال کہاں جائے گا

|  |  |
|---|---|
| Maqsad | Where the goods go |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['delivery_address']`, doc_type `other_sale` (Inferred) |

##### `other_sale.item`

Urdu help (app se): کیا بیچا یا بھیجا جا رہا ہے

|  |  |
|---|---|
| Maqsad | What is sold or moved |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `item` (Inferred) |

##### `other_sale.quantity`

Urdu help (app se): مقدار؛ خالی ہو تو سارا

|  |  |
|---|---|
| Maqsad | How much; empty means all of it |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `quantity` (Inferred) |

##### `other_sale.rate`

Urdu help (app se): ایک یونٹ کی قیمت

|  |  |
|---|---|
| Maqsad | Price of one unit |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `rate` (Inferred) |

##### `other_sale.amount`

Urdu help (app se): مقدار ضرب ریٹ

|  |  |
|---|---|
| Maqsad | Quantity times rate |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `amount` (Inferred) |

##### `other_sale.subtotal`

Urdu help (app se): لائنوں کا جمع

|  |  |
|---|---|
| Maqsad | Sum of the lines |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `other_sale.discount`

Urdu help (app se): رقم سے رعایت

|  |  |
|---|---|
| Maqsad | Taken off the amount |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['discount']`, doc_type `other_sale` (Inferred) |

##### `other_sale.freight`

Urdu help (app se): کرایہ

|  |  |
|---|---|
| Maqsad | Freight charged |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['freight']`, doc_type `other_sale` (Inferred) |

##### `other_sale.other_charges`

Urdu help (app se): دیگر اخراجات

|  |  |
|---|---|
| Maqsad | Other charges |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['other_charges']`, doc_type `other_sale` (Inferred) |

##### `other_sale.tax`

Urdu help (app se): سیلز ٹیکس

|  |  |
|---|---|
| Maqsad | Sales tax |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `other_sale.total`

Urdu help (app se): خریدار کی کل رقم

|  |  |
|---|---|
| Maqsad | Receivable from the buyer |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `other_sale.received_now`

Urdu help (app se): اسی وقت وصول رقم

|  |  |
|---|---|
| Maqsad | Money received with this sale |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['received_now']`, doc_type `other_sale` (Inferred) |

##### `other_sale.received_into`

Urdu help (app se): رقم کس کھاتے میں گئی

|  |  |
|---|---|
| Maqsad | Account the money goes into |
| Input type | ref |
| Source | Needs Verification (list: accounts) |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['received_into']`, doc_type `other_sale` (Inferred) |

##### `other_sale.credit_days`

Urdu help (app se): ادائیگی کے دن

|  |  |
|---|---|
| Maqsad | Days to pay |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `other_sale.due_date`

Urdu help (app se): آخری تاریخ

|  |  |
|---|---|
| Maqsad | Pay by |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `other_sale.override_reason`

Urdu help (app se): ادھار کی حد کیوں پار کی

|  |  |
|---|---|
| Maqsad | Why the credit limit is passed |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['override_reason']`, doc_type `other_sale` (Inferred) |

##### `other_sale.cost_of_goods`

Urdu help (app se): مال کی لاگت

|  |  |
|---|---|
| Maqsad | What the goods cost us |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `other_sale.gross_profit`

Urdu help (app se): منافع

|  |  |
|---|---|
| Maqsad | Amount less discount and cost |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `other_sale.cost_note`

Urdu help (app se): لاگت حتمی ہے یا عارضی

|  |  |
|---|---|
| Maqsad | Whether the cost is final or still provisional |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `other_sale.vehicle_no`

Urdu help (app se): گاڑی نمبر

|  |  |
|---|---|
| Maqsad | Vehicle number |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['vehicle_no']`, doc_type `other_sale` (Inferred) |

##### `other_sale.driver_name`

Urdu help (app se): ڈرائیور

|  |  |
|---|---|
| Maqsad | Driver |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['driver_name']`, doc_type `other_sale` (Inferred) |

##### `other_sale.notes`

Urdu help (app se): نوٹ

|  |  |
|---|---|
| Maqsad | Notes |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['notes']`, doc_type `other_sale` (Inferred) |


## 8. Finance

### 8.1 Payables

**Kahan se kholen (Navigation path):** Finance → Payables · **Status:** Technical Verification Pending

#### Tab: Payables

![Payables Payables](screenshots/finance_payables_0.png)

| No | Screen |
|---|---|
| 1 | Pay |
| 2 | Columns |
| 3 | Excel |
| 4 | PDF |
| 5 | Print |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Pay | Needs Verification | Needs Verification |
| Print | List print karta hai. | No |

#### Fields

##### `payables.bill_no`

Urdu help (app se): بل: ہم نے دینا ہے؛ انوائس: انہوں نے دینا ہے

|  |  |
|---|---|
| Maqsad | Payable / receivable |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `payables.party_name`

Urdu help (app se): پارٹی کا نام

|  |  |
|---|---|
| Maqsad | Name of the party |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `payables.bill_date`

Urdu help (app se): بل کی تاریخ

|  |  |
|---|---|
| Maqsad | Date of the bill |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `payables.due_date`

Urdu help (app se): ادائیگی کی آخری تاریخ

|  |  |
|---|---|
| Maqsad | Ada karne ki aakhri date |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | No |
| Options | Needs Verification |
| Formula | Bill date jama credit days |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `payables.total`

Urdu help (app se): بل کی رقم

|  |  |
|---|---|
| Maqsad | Amount of the bill |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `payables.paid`

Urdu help (app se): اس بل پر ادا شدہ رقم

|  |  |
|---|---|
| Maqsad | Already paid on this bill |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `payables.balance`

Urdu help (app se): باقی ادا کرنی ہے

|  |  |
|---|---|
| Maqsad | Still to pay |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | No |
| Options | Needs Verification |
| Formula | Bill total − payments set against it |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `payables.days_overdue`

Urdu help (app se): آخری تاریخ کے بعد کے دن

|  |  |
|---|---|
| Maqsad | Days past the due date |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `payables.status`

Urdu help (app se): بل باقی ہے، کچھ ادا ہوا ہے یا پورا ادا ہو چکا

|  |  |
|---|---|
| Maqsad | Whether the bill is unpaid, partly paid or paid |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

#### Tab: Purchase Bills

![Payables Purchase Bills](screenshots/finance_payables_1.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | for_month |
| 9 | party_id |
| 10 | supplier_invoice_no |
| 11 | head_id |
| 12 | description |
| 13 | amount |
| 14 | credit_days |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `purchase_bill.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `purchase_bill.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `purchase_bill` (Inferred) |

##### `purchase_bill.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `purchase_bill.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `purchase_bill.party_id`

Urdu help (app se): بل دینے والا سپلائر

|  |  |
|---|---|
| Maqsad | Supplier of the bill |
| Input type | ref |
| Source | Needs Verification (list: suppliers) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['party_id']`, doc_type `purchase_bill` (Inferred) |

##### `purchase_bill.for_month`

Urdu help (app se): یہ خرچ کس مہینے کی لاگت میں آئے گا

|  |  |
|---|---|
| Maqsad | Month whose cost this belongs to |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['for_month']`, doc_type `purchase_bill` (Inferred) |

##### `purchase_bill.supplier_invoice_no`

Urdu help (app se): سپلائر کے بل کا نمبر

|  |  |
|---|---|
| Maqsad | Supplier's own bill number |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['supplier_invoice_no']`, doc_type `purchase_bill` (Inferred) |

##### `purchase_bill.head_id`

Urdu help (app se): خرچ کی مد

|  |  |
|---|---|
| Maqsad | Expense head |
| Input type | ref |
| Source | Needs Verification (list: expense_heads) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Bad debts – workers, Bank charges, Electricity, Gas, Generator diesel, Loading / unloading labour, Office and stationery, Other, Packing material, Rent, Repairs and spare parts, Staff salaries, Starch / chemicals, Taxes and fees, Tea and mess, Telephone and internet, Transport and freight, Weaver wages |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['head_id']`, doc_type `purchase_bill` (Inferred) |

##### `purchase_bill.description`

Urdu help (app se): کیا خریدا گیا

|  |  |
|---|---|
| Maqsad | What was bought |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['description']`, doc_type `purchase_bill` (Inferred) |

##### `purchase_bill.amount`

Urdu help (app se): اس اندراج کی رقم

|  |  |
|---|---|
| Maqsad | Money of this entry |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['amount']`, doc_type `purchase_bill` (Inferred) |

##### `purchase_bill.credit_days`

Urdu help (app se): ادائیگی کے دن

|  |  |
|---|---|
| Maqsad | Days allowed to pay |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | party_credit_days |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['credit_days']`, doc_type `purchase_bill` (Inferred) |

##### `purchase_bill.due_date`

Urdu help (app se): تاریخ جمع ادھار کے دن

|  |  |
|---|---|
| Maqsad | Date plus credit days |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

### 8.2 Payment Invoices

**Kahan se kholen (Navigation path):** Finance → Payment Invoices · **Status:** In Progress

**Switch:** Feature Control → Payment authorization. Shuru mein band hota hai. Band ho to yeh screen nazar nahi aati aur payments pehle ki tarah save hoti hain.

**Maqsad:** bina ijazat koi paisa company se bahar na jaye: tankhwah, advance, reimbursement, supplier, contractor, sizing, processing, packing, job work aur transport ki payments, account se diye gaye kharche, aur customer refund. Aane wale paise par koi asar nahi.

**Tareeqa**

1. **New** dabayein. Tareekh, recipient type, recipient, category, raqam, maqsad aur payment method likhein.
2. **Save** dabayein. Status **Pending Verification** hota hai. **Save as draft** se entry aap ke paas rehti hai.
3. Owner ke dastakhat ke liye: **Print**, kaghaz par sign karwayein, phir **Attach signed copy** aur submit confirm karein. Status **Awaiting Approval** hota hai.
4. Faisla Payment Approval screen par hota hai. Manager ya Owner bina signed kaghaz ke bhi approve kar sakta hai.
5. **Approved** ke baad paisa usi purani screen par likhein (Make Payment, Daily Expenses, Advances and Loans, Pay Worker, Final Settlement ya Sales Return). Raqam aur recipient milna zaroori hai. Phir invoice **Paid** dikhti hai.

**Status:** Draft, Pending Verification, Awaiting Signed Invoice, Awaiting Approval, Approved, Rejected, Paid, Cancelled.

**Rules**

- Invoice sirf print ya faisle se pehle badli ja sakti hai. Approved invoice badalni ho to cancel karke nayi banayein.
- Sirf photo upload karne se approval nahi hota.
- Banana, print aur upload bina internet ke chalta hai. Approval ke liye internet zaroori hai.
- Isi recipient, raqam aur category ki doosri khuli invoice par confirm poochha jata hai.

| Category | Kis se ada hoti hai |
| --- | --- |
| Supplier payment, Contractor payment, Other | Make Payment |
| Advance | Advances and Loans |
| Salary | Pay Worker ya Final Settlement |
| Expense, Reimbursement | Daily Expenses, account se |
| Refund | Refund wali Sales Return |

![Payment Invoices ](screenshots/finance_payment_invoices_0.png)

| No | Screen |
|---|---|
| 1 | View signed copy |
| 2 | New |
| 3 | Edit |
| 4 | Print |
| 5 | Attach signed copy |
| 6 | Cancel invoice |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Attach signed copy | Signed invoice ki photo ya scan lagata aur submit karta hai. | Changes |
| Cancel invoice | Ada na hui invoice cancel karta hai. Reason zaroori hai. | Changes |
| Edit | Print ya faisle se pehle chuni hui invoice badalta hai. | Changes |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| Print | List print karta hai. | No |
| View signed copy | Upload ki hui signed invoice kholta hai. | No |

### 8.3 Payment Approval

**Kahan se kholen (Navigation path):** Finance → Payment Approval · **Status:** In Progress

**Switch:** Feature Control → Payment authorization. **Haq:** Payment Approval (shuru mein sirf Owner; Owner doosre role ko de sakta hai).

List **Waiting for a decision** wali entries par khulti hai. Faisle ke liye internet zaroori hai.

| Action | Kya karta hai |
| --- | --- |
| View signed copy | Upload ki hui signed invoice kholta hai. |
| Approve signed invoice | **Owner Signature** ke taur par approve. Pehle signed copy kholein. |
| Approve Payment | **Direct Digital Approval**. Tasveer ki zaroorat nahi. |
| Reject | Wajah likhna zaroori hai. |
| Request new copy | Wajah zaroori. Invoice saaf tasveer ka intezar karti hai. |

- Accountant (ya Accountant se copy kiya role) Approve Payment nahi kar sakta aur apni entry ka faisla nahi kar sakta.
- Approval payment nahi hai: paisa baad mein likha jata hai.
- Invoice mein likha rehta hai kis ne kya aur kab kiya.

![Payment Approval ](screenshots/finance_payment_approval_0.png)

| No | Screen |
|---|---|
| 1 | View signed copy |
| 2 | Approve signed invoice |
| 3 | Approve Payment |
| 4 | Reject |
| 5 | Request new copy |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Approve Payment | Bina signed kaghaz approve (Direct Digital Approval), confirm ke baad. | Changes |
| Approve signed invoice | Signed copy dekhne ke baad approve (Owner Signature). | Changes |
| Reject | Request na-manzoor karta hai. Reason zaroori hai. | Changes |
| Request new copy | Saaf signed copy ke liye wapas bhejta hai. Reason zaroori hai. | Changes |
| View signed copy | Upload ki hui signed invoice kholta hai. | No |

### 8.4 Make Payment

**Kahan se kholen (Navigation path):** Finance → Make Payment · **Status:** Technical Verification Pending

![Make Payment ](screenshots/finance_make_payment_0.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | party_id |
| 9 | amount |
| 10 | account_id |
| 11 | mode |
| 12 | cheque_no |
| 13 | cheque_date |
| 14 | reference |
| 15 | notes |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `payment.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `payment.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `payment` (Inferred) |

##### `payment.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `payment.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `payment.party_id`

Urdu help (app se): جس پارٹی کو ادائیگی ہو رہی ہے

|  |  |
|---|---|
| Maqsad | Party being paid |
| Input type | ref |
| Source | Needs Verification (list: parties) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['party_id']`, doc_type `payment` (Inferred) |

##### `payment.amount`

Urdu help (app se): ادا کی جانے والی رقم

|  |  |
|---|---|
| Maqsad | Money being paid |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['amount']`, doc_type `payment` (Inferred) |

##### `payment.account_id`

Urdu help (app se): جس نقد یا بینک کھاتے سے ادائیگی ہو

|  |  |
|---|---|
| Maqsad | Cash or bank account that pays |
| Input type | ref |
| Source | Needs Verification (list: accounts) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['account_id']`, doc_type `payment` (Inferred) |

##### `payment.mode`

Urdu help (app se): طریقہ ادائیگی: نقد، بینک ٹرانسفر یا چیک

|  |  |
|---|---|
| Maqsad | How it is paid: cash, bank transfer or cheque |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | account_type |
| Editable | Needs Verification |
| Options | Cash, Bank transfer, Cheque, Online |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['mode']`, doc_type `payment` (Inferred) |

##### `payment.cheque_no`

Urdu help (app se): چیک پر لکھا نمبر

|  |  |
|---|---|
| Maqsad | Number printed on the cheque |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['cheque_no']`, doc_type `payment` (Inferred) |

##### `payment.cheque_date`

Urdu help (app se): چیک پر لکھی تاریخ

|  |  |
|---|---|
| Maqsad | Date written on the cheque |
| Input type | optional_date |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['cheque_date']`, doc_type `payment` (Inferred) |

##### `payment.reference`

Urdu help (app se): بینک یا رسید کا حوالہ

|  |  |
|---|---|
| Maqsad | Bank or slip reference |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['reference']`, doc_type `payment` (Inferred) |

##### `payment.notes`

Urdu help (app se): کوئی بھی یادداشت جو رکھنی ہو

|  |  |
|---|---|
| Maqsad | Koi bhi note jo aap rakhna chahen |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['notes']`, doc_type `payment` (Inferred) |

##### `payment.allocated`

Urdu help (app se): ادائیگی کا وہ حصہ جو اس بل میں لگا

|  |  |
|---|---|
| Maqsad | Part of the payment set against this bill |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `payment.advance`

Urdu help (app se): کسی بل میں نہ لگی رقم؛ اگلے بلوں میں استعمال ہوگی

|  |  |
|---|---|
| Maqsad | Money not set against any bill; used on later bills |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Amount paid − amount allocated |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `payment.bill_no`

Urdu help (app se): بل: ہم نے دینا ہے؛ انوائس: انہوں نے دینا ہے

|  |  |
|---|---|
| Maqsad | Payable / receivable |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `bill_no` (Inferred) |

##### `payment.bill_date`

Urdu help (app se): بل کی تاریخ

|  |  |
|---|---|
| Maqsad | Date of the bill |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `bill_date` (Inferred) |

##### `payment.balance`

Urdu help (app se): اس بل پر باقی رقم

|  |  |
|---|---|
| Maqsad | Still unpaid on this bill |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Bill total − payments set against it |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `balance` (Inferred) |

### 8.5 Receivables

**Kahan se kholen (Navigation path):** Finance → Receivables · **Status:** Technical Verification Pending

#### Tab: Receivables

![Receivables Receivables](screenshots/finance_receivables_0.png)

| No | Screen |
|---|---|
| 1 | Columns |
| 2 | Excel |
| 3 | PDF |
| 4 | Print |
| 5 | Receive |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Receive | Needs Verification | Needs Verification |

#### Fields

##### `receivables.bill_no`

Urdu help (app se): بل نمبر

|  |  |
|---|---|
| Maqsad | Invoice number |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `receivables.party_name`

Urdu help (app se): پارٹی

|  |  |
|---|---|
| Maqsad | Party |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `receivables.bill_date`

Urdu help (app se): بل کی تاریخ

|  |  |
|---|---|
| Maqsad | Date of the invoice |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `receivables.due_date`

Urdu help (app se): ادائیگی کی آخری تاریخ

|  |  |
|---|---|
| Maqsad | Last day to pay |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `receivables.total`

Urdu help (app se): بل کی کل رقم

|  |  |
|---|---|
| Maqsad | Invoice total |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `receivables.received`

Urdu help (app se): وصول شدہ رقم

|  |  |
|---|---|
| Maqsad | Money received |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `receivables.balance`

Urdu help (app se): باقی رقم

|  |  |
|---|---|
| Maqsad | Still unpaid |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `receivables.days_overdue`

Urdu help (app se): آخری تاریخ کے بعد دن

|  |  |
|---|---|
| Maqsad | Days past the due date |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `receivables.status`

Urdu help (app se): ادا، جزوی یا باقی

|  |  |
|---|---|
| Maqsad | Paid, partly paid or unpaid |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `receivables.credit_limit`

Urdu help (app se): کریڈٹ حد

|  |  |
|---|---|
| Maqsad | Highest receivable allowed |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `receivables.limit_used`

Urdu help (app se): حد کا استعمال شدہ حصہ

|  |  |
|---|---|
| Maqsad | Share of the limit used |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

### 8.6 Receive Payment

**Kahan se kholen (Navigation path):** Finance → Receive Payment · **Status:** Technical Verification Pending

![Receive Payment ](screenshots/finance_receive_payment_0.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | party_id |
| 9 | amount |
| 10 | account_id |
| 11 | mode |
| 12 | cheque_no |
| 13 | cheque_date |
| 14 | cheque_bank |
| 15 | reference |
| 16 | notes |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `receipt.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `receipt.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `receipt` (Inferred) |

##### `receipt.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `receipt.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `receipt.party_id`

Urdu help (app se): رقم دینے والی پارٹی

|  |  |
|---|---|
| Maqsad | Party who pays |
| Input type | ref |
| Source | Needs Verification (list: parties) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['party_id']`, doc_type `receipt` (Inferred) |

##### `receipt.amount`

Urdu help (app se): اس اندراج کی رقم

|  |  |
|---|---|
| Maqsad | Money of this entry |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['amount']`, doc_type `receipt` (Inferred) |

##### `receipt.account_id`

Urdu help (app se): رقم کس کھاتے میں آئی

|  |  |
|---|---|
| Maqsad | Account the money goes into |
| Input type | ref |
| Source | Needs Verification (list: accounts) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['account_id']`, doc_type `receipt` (Inferred) |

##### `receipt.mode`

Urdu help (app se): نقد، بینک ٹرانسفر، چیک یا آن لائن

|  |  |
|---|---|
| Maqsad | Cash, bank transfer, cheque or online |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | account_type |
| Editable | Needs Verification |
| Options | From account, Cash, Bank transfer, Cheque, Online |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['mode']`, doc_type `receipt` (Inferred) |

##### `receipt.cheque_no`

Urdu help (app se): چیک پر لکھا نمبر

|  |  |
|---|---|
| Maqsad | Number printed on the cheque |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['cheque_no']`, doc_type `receipt` (Inferred) |

##### `receipt.cheque_date`

Urdu help (app se): چیک پر لکھی تاریخ

|  |  |
|---|---|
| Maqsad | Date written on the cheque |
| Input type | optional_date |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['cheque_date']`, doc_type `receipt` (Inferred) |

##### `receipt.cheque_bank`

Urdu help (app se): چیک کا بینک

|  |  |
|---|---|
| Maqsad | Bank of the cheque |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['cheque_bank']`, doc_type `receipt` (Inferred) |

##### `receipt.reference`

Urdu help (app se): بینک یا رسید کا حوالہ

|  |  |
|---|---|
| Maqsad | Bank or slip reference |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['reference']`, doc_type `receipt` (Inferred) |

##### `receipt.notes`

Urdu help (app se): نوٹ

|  |  |
|---|---|
| Maqsad | Notes |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['notes']`, doc_type `receipt` (Inferred) |

##### `receipt.allocated`

Urdu help (app se): وہ حصہ جو اس بل میں لگا

|  |  |
|---|---|
| Maqsad | Part set against this invoice |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `receipt.advance`

Urdu help (app se): ایڈوانس رکھی گئی رقم

|  |  |
|---|---|
| Maqsad | Money kept as advance |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `receipt.bill_no`

Urdu help (app se): بل نمبر

|  |  |
|---|---|
| Maqsad | Invoice number |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `bill_no` (Inferred) |

##### `receipt.bill_date`

Urdu help (app se): بل کی تاریخ

|  |  |
|---|---|
| Maqsad | Date of the invoice |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `bill_date` (Inferred) |

##### `receipt.balance`

Urdu help (app se): باقی رقم

|  |  |
|---|---|
| Maqsad | Still unpaid |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `balance` (Inferred) |

### 8.7 Party Ledger

**Kahan se kholen (Navigation path):** Finance → Party Ledger · **Status:** Technical Verification Pending

#### Tab: Statement

![Party Ledger Statement](screenshots/finance_party_ledger_0.png)

| No | Screen |
|---|---|
| 1 | Columns |
| 2 | Excel |
| 3 | PDF |
| 4 | Print |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |

#### Fields

##### `party_ledger.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Date of the line |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `party_ledger.type`

Urdu help (app se): اندراج کی قسم

|  |  |
|---|---|
| Maqsad | Kind of line |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `party_ledger.reference`

Urdu help (app se): اندراج کا نمبر

|  |  |
|---|---|
| Maqsad | Number of the entry |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `party_ledger.description`

Urdu help (app se): رقم کس چیز کی ہے

|  |  |
|---|---|
| Maqsad | What the line is for |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `party_ledger.debit`

Urdu help (app se): ڈیبٹ

|  |  |
|---|---|
| Maqsad | Receivable goes up, or we paid |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `party_ledger.credit`

Urdu help (app se): کریڈٹ

|  |  |
|---|---|
| Maqsad | Payable goes up, or they paid |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `party_ledger.balance`

Urdu help (app se): چلتا ہوا بقایا

|  |  |
|---|---|
| Maqsad | Running balance |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `party_ledger.dr_cr`

Urdu help (app se): کون کس کا دیندار ہے

|  |  |
|---|---|
| Maqsad | Receivable or payable |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

#### Tab: Manual Entry

![Party Ledger Manual Entry](screenshots/finance_party_ledger_1.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | party_id |
| 9 | side |
| 10 | amount |
| 11 | entry_reason |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `ledger_entry.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `ledger_entry.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `ledger_entry` (Inferred) |

##### `ledger_entry.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `ledger_entry.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `ledger_entry.party_id`

Urdu help (app se): پارٹی

|  |  |
|---|---|
| Maqsad | The party |
| Input type | ref |
| Source | Needs Verification (list: parties) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['party_id']`, doc_type `ledger_entry` (Inferred) |

##### `ledger_entry.side`

Urdu help (app se): ڈیبٹ سے ان کا ادھار بڑھتا ہے، کریڈٹ سے گھٹتا ہے

|  |  |
|---|---|
| Maqsad | Debit raises the receivable, credit lowers it |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Debit, Credit |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['side']`, doc_type `ledger_entry` (Inferred) |

##### `ledger_entry.amount`

Urdu help (app se): اس اندراج کی رقم

|  |  |
|---|---|
| Maqsad | Money of this entry |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['amount']`, doc_type `ledger_entry` (Inferred) |

##### `ledger_entry.entry_reason`

Urdu help (app se): تصحیح کی وجہ

|  |  |
|---|---|
| Maqsad | Why the correction is made |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['entry_reason']`, doc_type `ledger_entry` (Inferred) |

### 8.8 Cheque Register

**Kahan se kholen (Navigation path):** Finance → Cheque Register · **Status:** Technical Verification Pending

#### Tab: Cheques

![Cheque Register Cheques](screenshots/finance_cheque_register_0.png)

| No | Screen |
|---|---|
| 1 | Columns |
| 2 | Excel |
| 3 | PDF |
| 4 | Print |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |

#### Fields

##### `cheque_register.cheque_no`

Urdu help (app se): چیک نمبر

|  |  |
|---|---|
| Maqsad | Number on the cheque |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `cheque_register.direction`

Urdu help (app se): وصول شدہ یا جاری کردہ

|  |  |
|---|---|
| Maqsad | Received or issued |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `cheque_register.party_name`

Urdu help (app se): پارٹی

|  |  |
|---|---|
| Maqsad | Party |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `cheque_register.bank`

Urdu help (app se): بینک

|  |  |
|---|---|
| Maqsad | Bank |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `cheque_register.amount`

Urdu help (app se): چیک کی رقم

|  |  |
|---|---|
| Maqsad | Cheque amount |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `cheque_register.cheque_date`

Urdu help (app se): چیک کی تاریخ

|  |  |
|---|---|
| Maqsad | Date on the cheque |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `cheque_register.status`

Urdu help (app se): چیک کی حالت

|  |  |
|---|---|
| Maqsad | Where the cheque stands |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `cheque_register.status_date`

Urdu help (app se): حالت کب بدلی

|  |  |
|---|---|
| Maqsad | When the status was set |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `cheque_register.deposited_to`

Urdu help (app se): کس کھاتے میں گیا

|  |  |
|---|---|
| Maqsad | Account it went to |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `cheque_register.days_left`

Urdu help (app se): چیک کی تاریخ میں باقی دن

|  |  |
|---|---|
| Maqsad | Days to the cheque date |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

#### Tab: Change Status

![Cheque Register Change Status](screenshots/finance_cheque_register_1.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | cheque_id |
| 9 | status |
| 10 | account_id |
| 11 | bounce_charge |
| 12 | notes |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `cheque_status.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `cheque_status.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `cheque_status` (Inferred) |

##### `cheque_status.status`

Urdu help (app se): چیک کا کیا ہوا

|  |  |
|---|---|
| Maqsad | What happened to the cheque |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Deposited, Cleared, Bounced, Cancelled |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['status']`, doc_type `cheque_status` (Inferred) |

##### `cheque_status.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `cheque_status.cheque_id`

Urdu help (app se): چیک

|  |  |
|---|---|
| Maqsad | The cheque |
| Input type | ref |
| Source | Needs Verification (list: cheques) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['cheque_id']`, doc_type `cheque_status` (Inferred) |

##### `cheque_status.account_id`

Urdu help (app se): کس کھاتے میں جمع ہوا

|  |  |
|---|---|
| Maqsad | Account it was deposited to |
| Input type | ref |
| Source | Needs Verification (list: accounts) |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['account_id']`, doc_type `cheque_status` (Inferred) |

##### `cheque_status.bounce_charge`

Urdu help (app se): باؤنس چیک کا چارج

|  |  |
|---|---|
| Maqsad | Charge for a bounced cheque |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['bounce_charge']`, doc_type `cheque_status` (Inferred) |

##### `cheque_status.notes`

Urdu help (app se): نوٹ

|  |  |
|---|---|
| Maqsad | Notes |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['notes']`, doc_type `cheque_status` (Inferred) |

##### `cheque_status.cheque_no`

Urdu help (app se): چیک نمبر

|  |  |
|---|---|
| Maqsad | Cheque number |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `cheque_status.amount`

Urdu help (app se): چیک کی رقم

|  |  |
|---|---|
| Maqsad | Cheque amount |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `cheque_status.party_id`

Urdu help (app se): چیک والی پارٹی

|  |  |
|---|---|
| Maqsad | Party of the cheque |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

### 8.9 Cash and Bank Book

**Kahan se kholen (Navigation path):** Finance → Cash and Bank Book · **Status:** Technical Verification Pending

#### Tab: Book

![Cash and Bank Book Book](screenshots/finance_cash_bank_book_0.png)

| No | Screen |
|---|---|
| 1 | Columns |
| 2 | Excel |
| 3 | PDF |
| 4 | Print |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |

#### Tab: Account Transfer

![Cash and Bank Book Account Transfer](screenshots/finance_cash_bank_book_1.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | account_id |
| 9 | to_account_id |
| 10 | amount |
| 11 | notes |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `account_transfer.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `account_transfer.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `account_transfer` (Inferred) |

##### `account_transfer.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `account_transfer.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `account_transfer.account_id`

Urdu help (app se): جس کھاتے سے رقم نکلی

|  |  |
|---|---|
| Maqsad | Account the money leaves |
| Input type | ref |
| Source | Needs Verification (list: accounts) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['account_id']`, doc_type `account_transfer` (Inferred) |

##### `account_transfer.to_account_id`

Urdu help (app se): جس کھاتے میں رقم گئی

|  |  |
|---|---|
| Maqsad | Account the money enters |
| Input type | ref |
| Source | Needs Verification (list: accounts) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['to_account_id']`, doc_type `account_transfer` (Inferred) |

##### `account_transfer.amount`

Urdu help (app se): اس اندراج کی رقم

|  |  |
|---|---|
| Maqsad | Money of this entry |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['amount']`, doc_type `account_transfer` (Inferred) |

##### `account_transfer.notes`

Urdu help (app se): نوٹ

|  |  |
|---|---|
| Maqsad | Notes |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['notes']`, doc_type `account_transfer` (Inferred) |

#### Tab: Daily Cash Closing

![Cash and Bank Book Daily Cash Closing](screenshots/finance_cash_bank_book_2.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | account_id |
| 9 | counted |
| 10 | notes |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `cash_closing.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `cash_closing.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `cash_closing` (Inferred) |

##### `cash_closing.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `cash_closing.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `cash_closing.account_id`

Urdu help (app se): جس کھاتے کی گنتی ہو رہی ہے

|  |  |
|---|---|
| Maqsad | Account being counted |
| Input type | ref |
| Source | Needs Verification (list: accounts) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['account_id']`, doc_type `cash_closing` (Inferred) |

##### `cash_closing.counted`

Urdu help (app se): گنی گئی نقد رقم

|  |  |
|---|---|
| Maqsad | Cash actually counted |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['counted']`, doc_type `cash_closing` (Inferred) |

##### `cash_closing.notes`

Urdu help (app se): نوٹ

|  |  |
|---|---|
| Maqsad | Notes |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['notes']`, doc_type `cash_closing` (Inferred) |

##### `cash_closing.expected`

Urdu help (app se): کھاتے کے مطابق بقایا

|  |  |
|---|---|
| Maqsad | Balance the books show |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `cash_closing.difference`

Urdu help (app se): گنتی اور کھاتے کا فرق

|  |  |
|---|---|
| Maqsad | Counted minus expected |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

### 8.10 Daily Expenses

**Kahan se kholen (Navigation path):** Finance → Daily Expenses · **Status:** Technical Verification Pending

![Daily Expenses ](screenshots/finance_daily_expenses_0.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | for_month |
| 9 | head_id |
| 10 | description |
| 11 | paid_to |
| 12 | amount |
| 13 | paid_from |
| 14 | party_id |
| 15 | credit_days |
| 16 | loom_id |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `expense.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `expense.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `expense` (Inferred) |

##### `expense.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `expense.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `expense.head_id`

Urdu help (app se): خرچ کی مد

|  |  |
|---|---|
| Maqsad | Expense head |
| Input type | ref |
| Source | Needs Verification (list: expense_heads) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Bad debts – workers, Bank charges, Electricity, Gas, Generator diesel, Loading / unloading labour, Office and stationery, Other, Packing material, Rent, Repairs and spare parts, Staff salaries, Starch / chemicals, Taxes and fees, Tea and mess, Telephone and internet, Transport and freight, Weaver wages |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['head_id']`, doc_type `expense` (Inferred) |

##### `expense.for_month`

Urdu help (app se): یہ خرچ کس مہینے کی لاگت میں آئے گا

|  |  |
|---|---|
| Maqsad | Month whose cost this belongs to |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['for_month']`, doc_type `expense` (Inferred) |

##### `expense.description`

Urdu help (app se): خرچ کس چیز کا ہے

|  |  |
|---|---|
| Maqsad | What it was for |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['description']`, doc_type `expense` (Inferred) |

##### `expense.paid_to`

Urdu help (app se): رقم کس کو دی

|  |  |
|---|---|
| Maqsad | Who was paid |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['paid_to']`, doc_type `expense` (Inferred) |

##### `expense.amount`

Urdu help (app se): اس اندراج کی رقم

|  |  |
|---|---|
| Maqsad | Money of this entry |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['amount']`, doc_type `expense` (Inferred) |

##### `expense.paid_from`

Urdu help (app se): ادائیگی کس کھاتے سے؛ خالی = ادھار

|  |  |
|---|---|
| Maqsad | Account that pays; blank means on credit |
| Input type | ref |
| Source | Needs Verification (list: accounts) |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['paid_from']`, doc_type `expense` (Inferred) |

##### `expense.party_id`

Urdu help (app se): ادھار کی صورت میں پارٹی

|  |  |
|---|---|
| Maqsad | Party the amount is payable to, when on credit |
| Input type | ref |
| Source | Needs Verification (list: parties) |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['party_id']`, doc_type `expense` (Inferred) |

##### `expense.credit_days`

Urdu help (app se): ادائیگی کے دن

|  |  |
|---|---|
| Maqsad | Days allowed to pay |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | party_credit_days |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['credit_days']`, doc_type `expense` (Inferred) |

##### `expense.due_date`

Urdu help (app se): تاریخ جمع ادھار کے دن

|  |  |
|---|---|
| Maqsad | Date plus credit days |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `expense.loom_id`

Urdu help (app se): کس لوم کا خرچ

|  |  |
|---|---|
| Maqsad | Loom the cost is for |
| Input type | ref |
| Source | Needs Verification (list: looms) |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['loom_id']`, doc_type `expense` (Inferred) |

### 8.11 Monthly Cost Sheet

**Kahan se kholen (Navigation path):** Finance → Monthly Cost Sheet · **Status:** Technical Verification Pending

![Monthly Cost Sheet ](screenshots/finance_cost_sheet_0.png)

| No | Screen |
|---|---|
| 1 | Lock month |
| 2 | Columns |
| 3 | Excel |
| 4 | PDF |
| 5 | Print |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| Lock month | Needs Verification | Needs Verification |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |

#### Fields

##### `cost_sheet.line`

Urdu help (app se): لاگت کی مد

|  |  |
|---|---|
| Maqsad | Cost line |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `cost_sheet.amount`

Urdu help (app se): مہینے کی رقم

|  |  |
|---|---|
| Maqsad | Rupees of the month |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `cost_sheet.per_meter`

Urdu help (app se): فی میٹر لاگت

|  |  |
|---|---|
| Maqsad | Ek meter ki cost |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `cost_sheet.share`

Urdu help (app se): کل میں حصہ

|  |  |
|---|---|
| Maqsad | Share of the total |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |


## 9. Workers and Payroll

### 9.1 Employees

**Kahan se kholen (Navigation path):** Workers and Payroll → Employees · **Status:** Technical Verification Pending

![Employees ](screenshots/masters_employees_0.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | name |
| 8 | father_name |
| 9 | cnic |
| 10 | phone |
| 11 | address |
| 12 | job |
| 13 | pay_type |
| 14 | pay_cycle |
| 15 | joining_date |
| 16 | leaving_date |
| 17 | opening_balance |
| 18 | opening_date |
| 19 | linked_user_id |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `employee.name`

Urdu help (app se): کاریگر کا نام

|  |  |
|---|---|
| Maqsad | Worker's name |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `employee.name` |

##### `employee.job`

Urdu help (app se): ملازم کا کام

|  |  |
|---|---|
| Maqsad | Work the employee does |
| Input type | list |
| Source | Needs Verification (list: job) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Weaver, Fitter, Supervisor, Guard, Store Keeper, Manager, Accountant, Helper, Other, Packer, Driver |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `employee.job` |

##### `employee.default_looms`

Urdu help (app se): یہ کاریگر کن لوموں اور شفٹوں پر کام کرتا ہے، لوم اسکرین پر طے ہوتا ہے

|  |  |
|---|---|
| Maqsad | Looms and shifts this worker runs, set on the Looms screen |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `employee.active`

Urdu help (app se): نئے اندراج میں استعمال بند کرنے کے لیے نشان ہٹائیں

|  |  |
|---|---|
| Maqsad | Untick to stop using it in new entries |
| Input type | bool |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `employee.active` |

##### `employee.pay_type`

Urdu help (app se): مقررہ تنخواہ یا کام کے حساب سے

|  |  |
|---|---|
| Maqsad | Fixed salary or paid by work |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Salary, Contract |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `employee.pay_type` |

##### `employee.father_name`

Urdu help (app se): والد کا نام

|  |  |
|---|---|
| Maqsad | Father's name |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `employee.father_name` |

##### `employee.cnic`

Urdu help (app se): قومی شناختی کارڈ نمبر

|  |  |
|---|---|
| Maqsad | National identity card number |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `employee.cnic` |

##### `employee.phone`

Urdu help (app se): فون نمبر

|  |  |
|---|---|
| Maqsad | Phone number |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `employee.phone` |

##### `employee.address`

Urdu help (app se): پتہ

|  |  |
|---|---|
| Maqsad | Postal address |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `employee.address` |

##### `employee.rate`

Urdu help (app se): ماہانہ تنخواہ

|  |  |
|---|---|
| Maqsad | Monthly salary |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `employee.working_days`

Urdu help (app se): پوری تنخواہ کے لیے مہینے کے دن

|  |  |
|---|---|
| Maqsad | Days in a full month of salary |
| Input type | int |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `employee.ot_factor`

Urdu help (app se): اوور ٹائم کی اجرت کتنے گنا ہو

|  |  |
|---|---|
| Maqsad | Multiplier for overtime pay |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `employee.contract_basis`

Urdu help (app se): ٹھیکے والے کاریگر کو کس حساب سے اجرت ملتی ہے

|  |  |
|---|---|
| Maqsad | What a contract worker is paid for |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | Per meter of cloth, Per piece packed, Per beam fitted, Per day |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `employee.rate_override`

Urdu help (app se): ریٹ کارڈ کے بجائے اس کاریگر کا خاص ریٹ

|  |  |
|---|---|
| Maqsad | A special rate for this worker instead of the rate card |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `employee.pay_cycle`

Urdu help (app se): اس کاریگر کو عام طور پر کب ادائیگی ہوتی ہے

|  |  |
|---|---|
| Maqsad | How often this worker is normally paid |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | Weekly, Fortnightly, Monthly, On demand |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `employee.effective_date`

Urdu help (app se): نئی تنخواہ یا ادائیگی کی قسم کس تاریخ سے شروع ہو

|  |  |
|---|---|
| Maqsad | Date the new pay type or salary starts |
| Input type | date |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `employee.joining_date`

Urdu help (app se): ملازمت شروع کرنے کی تاریخ

|  |  |
|---|---|
| Maqsad | Date the employee joined |
| Input type | date |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `employee.joining_date` |

##### `employee.leaving_date`

Urdu help (app se): ملازمت چھوڑنے کی تاریخ

|  |  |
|---|---|
| Maqsad | Date the employee left |
| Input type | date |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `employee.leaving_date` |

##### `employee.opening_balance`

Urdu help (app se): شروع کے دن واجب اجرت (+) یا باقی ایڈوانس (-)

|  |  |
|---|---|
| Maqsad | Wages payable (+) or advance receivable (-) on go-live day |
| Input type | signed |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `employee.opening_date`

Urdu help (app se): ابتدائی بیلنس کی تاریخ

|  |  |
|---|---|
| Maqsad | Date of the opening balance |
| Input type | date |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `employee.opening_reason`

Urdu help (app se): ابتدائی بیلنس بدلنے کی وجہ

|  |  |
|---|---|
| Maqsad | Why the opening balance was changed |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `employee.linked_user_id`

Urdu help (app se): اس ملازم کا ایپ لاگ اِن

|  |  |
|---|---|
| Maqsad | App login of this employee |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `employee.linked_user_id` |

##### `employee.current_balance`

Urdu help (app se): اس وقت کاریگر کا ہمارے ذمے بقایا؛ منفی ہو تو کاریگر نے دینا ہے

|  |  |
|---|---|
| Maqsad | Payable to the worker now; below zero is receivable from the worker |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `employee.pay_history`

Urdu help (app se): ادائیگی کی قسم یا تنخواہ کی ہر تبدیلی تاریخ کے ساتھ

|  |  |
|---|---|
| Maqsad | Every change of pay type or salary with its date |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

### 9.2 Contract Rate Card

**Kahan se kholen (Navigation path):** Workers and Payroll → Contract Rate Card · **Status:** Technical Verification Pending

![Contract Rate Card ](screenshots/payroll_rate_card_0.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | job |
| 8 | basis |
| 9 | quality_id |
| 10 | grade |
| 11 | loom_type |
| 12 | rate |
| 13 | effective_from |
| 14 | effective_to |
| 15 | notes |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `rate_card.job`

Urdu help (app se): یہ ریٹ کس کام کے لیے ہے

|  |  |
|---|---|
| Maqsad | Kind of work the rate is for |
| Input type | list |
| Source | Needs Verification (list: job) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Weaver, Fitter, Supervisor, Guard, Store Keeper, Manager, Accountant, Helper, Other, Packer, Driver |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `rate_card.job` |

##### `rate_card.basis`

Urdu help (app se): اجرت فی میٹر، فی پیس، فی بیم یا فی دن

|  |  |
|---|---|
| Maqsad | Paid per meter, piece, beam or day |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Per meter of cloth, Per piece packed, Per beam fitted, Per day |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `rate_card.basis` |

##### `rate_card.quality_id`

Urdu help (app se): ریٹ کس کوالٹی کے لیے ہے؛ خالی ہو تو سب کے لیے

|  |  |
|---|---|
| Maqsad | Cloth quality the rate is for; blank means all |
| Input type | ref |
| Source | Needs Verification (list: quality) |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | All qualities |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `rate_card.quality_id` |

##### `rate_card.grade`

Urdu help (app se): ریٹ کس گریڈ کے لیے ہے؛ خالی ہو تو سب کے لیے

|  |  |
|---|---|
| Maqsad | Cloth grade the rate is for; blank means all |
| Input type | list |
| Source | Needs Verification (list: grade) |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | All grades, A, B, Rag, Fent |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `rate_card.grade` |

##### `rate_card.loom_type`

Urdu help (app se): ریٹ کس قسم کے لوم کے لیے ہے؛ خالی ہو تو سب کے لیے

|  |  |
|---|---|
| Maqsad | Loom type the rate is for; blank means all |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | All, Normal Power Loom, Automatic Loom, Air Jet |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `rate_card.loom_type` |

##### `rate_card.rate`

Urdu help (app se): ایک میٹر، پیس، بیم یا دن کی اجرت روپے میں

|  |  |
|---|---|
| Maqsad | Rupees for one meter, piece, beam or day |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `rate_card.rate` |

##### `rate_card.effective_from`

Urdu help (app se): ریٹ کس تاریخ سے لاگو ہو

|  |  |
|---|---|
| Maqsad | First day the rate applies |
| Input type | date |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `rate_card.effective_from` |

##### `rate_card.effective_to`

Urdu help (app se): ریٹ کا آخری دن؛ خالی ہو تو کوئی حد نہیں

|  |  |
|---|---|
| Maqsad | Last day the rate applies; blank means no end |
| Input type | date |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `rate_card.effective_to` |

##### `rate_card.notes`

Urdu help (app se): اس ریٹ کے بارے میں کوئی نوٹ

|  |  |
|---|---|
| Maqsad | Any remark about this rate |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `rate_card.notes` |

##### `rate_card.active`

Urdu help (app se): نئے اندراج میں استعمال بند کرنے کے لیے نشان ہٹائیں

|  |  |
|---|---|
| Maqsad | Untick to stop using it in new entries |
| Input type | bool |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `rate_card.active` |

### 9.3 Attendance

**Kahan se kholen (Navigation path):** Workers and Payroll → Attendance · **Status:** Technical Verification Pending

![Attendance ](screenshots/payroll_attendance_0.png)

| No | Screen |
|---|---|
| 1 | Add line |
| 2 | Remove line |
| 3 | Save |
| 4 | New |
| 5 | Columns |
| 6 | Excel |
| 7 | PDF |
| 8 | Print |
| 9 | date |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Add line | Grid mein ek khali line add karta hai. Grid ke neeche totals lines ke hisaab se badalte hain. | Only on Save |
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Remove line | Selected line form se hata deta hai. | Only on Save |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `attendance.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `attendance.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `attendance` (Inferred) |

##### `attendance.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `attendance.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `attendance.employee_id`

Urdu help (app se): جس کاریگر کی حاضری ہے

|  |  |
|---|---|
| Maqsad | Worker whose attendance this is |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `employee_id` (Inferred) |

##### `attendance.attendance_status`

Urdu help (app se): حاضر، غیر حاضر، رخصت، آدھا دن یا چھٹی

|  |  |
|---|---|
| Maqsad | Present, absent, leave, half day or holiday |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | present |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `attendance_status` (Inferred) |

##### `attendance.in_time`

Urdu help (app se): کاریگر کے آنے کا وقت (اختیاری)

|  |  |
|---|---|
| Maqsad | Time the worker came in (optional) |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `in_time` (Inferred) |

##### `attendance.out_time`

Urdu help (app se): کاریگر کے جانے کا وقت (اختیاری)

|  |  |
|---|---|
| Maqsad | Time the worker left (optional) |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `out_time` (Inferred) |

##### `attendance.ot_hours`

Urdu help (app se): اس دن کے اوور ٹائم گھنٹے

|  |  |
|---|---|
| Maqsad | Overtime hours worked that day |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `ot_hours` (Inferred) |

### 9.4 Contract Earnings

**Kahan se kholen (Navigation path):** Workers and Payroll → Contract Earnings · **Status:** Technical Verification Pending

#### Tab: Earnings

![Contract Earnings Earnings](screenshots/payroll_earnings_0.png)

| No | Screen |
|---|---|
| 1 | Columns |
| 2 | Excel |
| 3 | PDF |
| 4 | Print |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |

#### Tab: Earning Adjustment

![Contract Earnings Earning Adjustment](screenshots/payroll_earnings_1.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | employee_id |
| 9 | amount |
| 10 | adjust_reason |
| 11 | linked_id |
| 12 | notes |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `earning_adjustment.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `earning_adjustment.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `earning_adjustment` (Inferred) |

##### `earning_adjustment.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `earning_adjustment.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `earning_adjustment.employee_id`

Urdu help (app se): جس کاریگر کی کمائی درست کی جا رہی ہے

|  |  |
|---|---|
| Maqsad | Worker whose earnings are corrected |
| Input type | ref |
| Source | Needs Verification (list: employees) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['employee_id']`, doc_type `earning_adjustment` (Inferred) |

##### `earning_adjustment.amount`

Urdu help (app se): رقم جو بڑھائی (+) یا گھٹائی (−) جائے

|  |  |
|---|---|
| Maqsad | Rupees added (+) or taken back (−) |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['amount']`, doc_type `earning_adjustment` (Inferred) |

##### `earning_adjustment.adjust_reason`

Urdu help (app se): کمائی میں تبدیلی کی وجہ

|  |  |
|---|---|
| Maqsad | Why the earning is adjusted |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['adjust_reason']`, doc_type `earning_adjustment` (Inferred) |

##### `earning_adjustment.linked_id`

Urdu help (app se): یہ تبدیلی جس اندراج سے متعلق ہے

|  |  |
|---|---|
| Maqsad | Entry this adjustment is about, if any |
| Input type | ref |
| Source | Needs Verification (list: earning_entries) |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['linked_id']`, doc_type `earning_adjustment` (Inferred) |

##### `earning_adjustment.notes`

Urdu help (app se): کوئی بھی یادداشت جو رکھنی ہو

|  |  |
|---|---|
| Maqsad | Koi bhi note jo aap rakhna chahen |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['notes']`, doc_type `earning_adjustment` (Inferred) |

### 9.5 Advances and Loans

**Kahan se kholen (Navigation path):** Workers and Payroll → Advances and Loans · **Status:** Technical Verification Pending

#### Tab: Advance / Loan

![Advances and Loans Advance / Loan](screenshots/payroll_advances_0.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | employee_id |
| 9 | advance_type |
| 10 | amount |
| 11 | paid_from |
| 12 | recovery_plan |
| 13 | instalment |
| 14 | notes |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `advance.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `advance.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `advance` (Inferred) |

##### `advance.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `advance.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `advance.employee_id`

Urdu help (app se): جس کاریگر کو رقم دی جا رہی ہے

|  |  |
|---|---|
| Maqsad | Worker who receives the money |
| Input type | ref |
| Source | Needs Verification (list: employees) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['employee_id']`, doc_type `advance` (Inferred) |

##### `advance.advance_type`

Urdu help (app se): آنے والی اجرت کے بدلے ایڈوانس، یا قسطوں میں واپس ہونے والا قرض

|  |  |
|---|---|
| Maqsad | Advance against coming pay, or a larger loan repaid in instalments |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | advance |
| Editable | Needs Verification |
| Options | Advance, Loan |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['advance_type']`, doc_type `advance` (Inferred) |

##### `advance.amount`

Urdu help (app se): دی گئی رقم

|  |  |
|---|---|
| Maqsad | Money given |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['amount']`, doc_type `advance` (Inferred) |

##### `advance.paid_from`

Urdu help (app se): کیش یا بینک کھاتہ جس سے رقم نکلتی ہے

|  |  |
|---|---|
| Maqsad | Cash or bank account the money leaves |
| Input type | ref |
| Source | Needs Verification (list: accounts) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['paid_from']`, doc_type `advance` (Inferred) |

##### `advance.recovery_plan`

Urdu help (app se): رقم اجرت سے کیسے واپس لی جائے گی

|  |  |
|---|---|
| Maqsad | How the money is taken back from pay |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | by_type |
| Editable | Needs Verification |
| Options | Full at next pay, Fixed instalment per pay, Manual |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['recovery_plan']`, doc_type `advance` (Inferred) |

##### `advance.instalment`

Urdu help (app se): ہر ادائیگی پر واپس لی جانے والی رقم

|  |  |
|---|---|
| Maqsad | Amount taken back at each pay |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['instalment']`, doc_type `advance` (Inferred) |

##### `advance.notes`

Urdu help (app se): رقم دینے کی وجہ

|  |  |
|---|---|
| Maqsad | Why the money was given |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['notes']`, doc_type `advance` (Inferred) |

##### `advance.recovered`

Urdu help (app se): اجرت سے واپس لی جا چکی رقم

|  |  |
|---|---|
| Maqsad | Already taken back from pay |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `advance.outstanding`

Urdu help (app se): کاریگر کے ذمے باقی رقم

|  |  |
|---|---|
| Maqsad | Still receivable from the worker |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

#### Tab: Outstanding

![Advances and Loans Outstanding](screenshots/payroll_advances_1.png)

| No | Screen |
|---|---|
| 1 | Columns |
| 2 | Excel |
| 3 | PDF |
| 4 | Print |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |

#### Tab: Write-off

![Advances and Loans Write-off](screenshots/payroll_advances_2.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | date |
| 8 | advance_id |
| 9 | write_off_reason |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `advance_write_off.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `advance_write_off.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `advance_write_off` (Inferred) |

##### `advance_write_off.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `advance_write_off.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `advance_write_off.advance_id`

Urdu help (app se): وہ ایڈوانس جو وصول نہیں ہوگا

|  |  |
|---|---|
| Maqsad | Advance that will not be recovered |
| Input type | ref |
| Source | Needs Verification (list: advances) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['advance_id']`, doc_type `advance_write_off` (Inferred) |

##### `advance_write_off.write_off_reason`

Urdu help (app se): معاف کرنے کی وجہ

|  |  |
|---|---|
| Maqsad | Why it is written off |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['write_off_reason']`, doc_type `advance_write_off` (Inferred) |

##### `advance_write_off.advance_no`

Urdu help (app se): ایڈوانس کا نمبر

|  |  |
|---|---|
| Maqsad | Number of the advance |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `advance_write_off.employee_id`

Urdu help (app se): جس کاریگر کے ذمے تھا

|  |  |
|---|---|
| Maqsad | Worker it was receivable from |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `advance_write_off.amount`

Urdu help (app se): معاف کی گئی رقم

|  |  |
|---|---|
| Maqsad | Money written off |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `advance_write_off.expense_head`

Urdu help (app se): خرچے کی مد جس میں نقصان جاتا ہے

|  |  |
|---|---|
| Maqsad | Expense head the loss goes to |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

### 9.6 Salary Sheet

**Kahan se kholen (Navigation path):** Workers and Payroll → Salary Sheet · **Status:** Technical Verification Pending

![Salary Sheet ](screenshots/payroll_salary_sheet_0.png)

| No | Screen |
|---|---|
| 1 | Add line |
| 2 | Remove line |
| 3 | Post Sheet |
| 4 | New |
| 5 | Create Salary Sheet |
| 6 | Columns |
| 7 | Excel |
| 8 | PDF |
| 9 | Print |
| 10 | month |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Add line | Grid mein ek khali line add karta hai. Grid ke neeche totals lines ke hisaab se badalte hain. | Only on Save |
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Create Salary Sheet | Needs Verification | Needs Verification |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Post Sheet | Needs Verification | Needs Verification |
| Print | List print karta hai. | No |
| Remove line | Selected line form se hata deta hai. | Only on Save |

#### Fields

##### `salary_sheet.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `salary_sheet.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `salary_sheet.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `salary_sheet.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `salary_sheet.month`

Urdu help (app se): تنخواہ کس مہینے کی ہے

|  |  |
|---|---|
| Maqsad | Month the salary is for |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | Dec 2026, Nov 2026, Oct 2026, Sep 2026, Aug 2026, Jul 2026, Jun 2026, May 2026, Apr 2026, Mar 2026, Feb 2026, Jan 2026, Dec 2025, Nov 2025, Oct 2025, Sep 2025, Aug 2025, Jul 2025, Jun 2025, May 2025, Apr 2025, Mar 2025, Feb 2025, Jan 2025 |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['month']`, doc_type `salary_sheet` (Inferred) |

##### `salary_sheet.employee_id`

Urdu help (app se): اس قطار کا تنخواہ دار کارکن

|  |  |
|---|---|
| Maqsad | Salary worker of this row |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `employee_id` (Inferred) |

##### `salary_sheet.days_present`

Urdu help (app se): کام کے دن؛ حاضری سے یا خود لکھیں

|  |  |
|---|---|
| Maqsad | Days worked; from Attendance, or typed |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `days_present` (Inferred) |

##### `salary_sheet.ot_hours`

Urdu help (app se): مہینے کے اوور ٹائم گھنٹے

|  |  |
|---|---|
| Maqsad | Overtime hours of the month |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `ot_hours` (Inferred) |

##### `salary_sheet.advance_deduction`

Urdu help (app se): اس تنخواہ سے کاٹا گیا ایڈوانس؛ خود نہ لکھیں تو واپسی کے طریقے کے مطابق

|  |  |
|---|---|
| Maqsad | Advance taken back from this salary; follows the recovery plan unless typed |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `advance_deduction` (Inferred) |

##### `salary_sheet.deduction_reason`

Urdu help (app se): دوسری کٹوتی کی وجہ

|  |  |
|---|---|
| Maqsad | Why the other amount is cut |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `deduction_reason` (Inferred) |

##### `salary_sheet.working_days`

Urdu help (app se): پوری تنخواہ کے لیے مہینے کے دن

|  |  |
|---|---|
| Maqsad | Days in a full month of salary |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | From the worker or Settings |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `working_days` (Inferred) |

##### `salary_sheet.ot_factor`

Urdu help (app se): اوور ٹائم کے لیے فی گھنٹہ ریٹ اس سے ضرب ہوتا ہے

|  |  |
|---|---|
| Maqsad | Multiplies the hourly rate for overtime |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | From the worker or Settings |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `salary_sheet.monthly_salary`

Urdu help (app se): اس مہینے کی تنخواہ، بیچ میں بدلی ہو تو دنوں کے حساب سے

|  |  |
|---|---|
| Maqsad | Salary valid in the month, pro-rata if it changed |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Average salary of the days on salary |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `monthly_salary` (Inferred) |

##### `salary_sheet.earned_salary`

Urdu help (app se): حاضری کے دنوں کی کمائی ہوئی تنخواہ

|  |  |
|---|---|
| Maqsad | Salary earned for the days present |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Monthly Salary × Days Present ÷ Working Days |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `earned_salary` (Inferred) |

##### `salary_sheet.ot_amount`

Urdu help (app se): اوور ٹائم کی رقم

|  |  |
|---|---|
| Maqsad | Money for overtime |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Hours × (Salary ÷ Working Days ÷ 8) × OT factor |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `ot_amount` (Inferred) |

##### `salary_sheet.bonus`

Urdu help (app se): اس مہینے دی گئی اضافی رقم

|  |  |
|---|---|
| Maqsad | Extra amount given this month |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `bonus` (Inferred) |

##### `salary_sheet.gross`

Urdu help (app se): اس مہینے کی کل کمائی؛ کارکن کے کھاتے میں جاتی ہے

|  |  |
|---|---|
| Maqsad | Everything earned this month; posted to the Worker Ledger |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Earned + Overtime + Bonus |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `gross` (Inferred) |

##### `salary_sheet.advance_outstanding`

Urdu help (app se): ابھی باقی ایڈوانس اور قرض

|  |  |
|---|---|
| Maqsad | Advances and loans still receivable |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Σ advance − recovered − written off |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `advance_outstanding` (Inferred) |

##### `salary_sheet.other_deduction`

Urdu help (app se): کوئی اور کٹوتی، وجہ کے ساتھ

|  |  |
|---|---|
| Maqsad | Any other amount cut, with a reason |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `other_deduction` (Inferred) |

##### `salary_sheet.net`

Urdu help (app se): ادا کرنے والی تنخواہ

|  |  |
|---|---|
| Maqsad | Salary to hand over |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Gross − Advance Deduction − Other Deduction |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `net` (Inferred) |

##### `salary_sheet.total_gross`

Urdu help (app se): تمام قطاروں کی کل کمائی

|  |  |
|---|---|
| Maqsad | Gross of all rows |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Σ Gross |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `salary_sheet.total_net`

Urdu help (app se): تمام قطاروں کی خالص تنخواہ

|  |  |
|---|---|
| Maqsad | Net salary of all rows |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Σ Net Salary |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

### 9.7 Contract Pay Sheet

**Kahan se kholen (Navigation path):** Workers and Payroll → Contract Pay Sheet · **Status:** Technical Verification Pending

![Contract Pay Sheet ](screenshots/payroll_contract_sheet_0.png)

| No | Screen |
|---|---|
| 1 | Add line |
| 2 | Remove line |
| 3 | Post Sheet |
| 4 | New |
| 5 | Create Pay Sheet |
| 6 | Columns |
| 7 | Excel |
| 8 | PDF |
| 9 | Print |
| 10 | date |
| 11 | period_from |
| 12 | period_to |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Add line | Grid mein ek khali line add karta hai. Grid ke neeche totals lines ke hisaab se badalte hain. | Only on Save |
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Create Pay Sheet | Needs Verification | Needs Verification |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Post Sheet | Needs Verification | Needs Verification |
| Print | List print karta hai. | No |
| Remove line | Selected line form se hata deta hai. | Only on Save |

#### Fields

##### `contract_sheet.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `contract_sheet.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `contract_sheet` (Inferred) |

##### `contract_sheet.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `contract_sheet.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `contract_sheet.period_from`

Urdu help (app se): ادائیگی کی مدت کا پہلا دن

|  |  |
|---|---|
| Maqsad | First day of the pay period |
| Input type | date |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['period_from']`, doc_type `contract_sheet` (Inferred) |

##### `contract_sheet.period_to`

Urdu help (app se): ادائیگی کی مدت کا آخری دن

|  |  |
|---|---|
| Maqsad | Last day of the pay period |
| Input type | date |
| Source | Calculate hota hai |
| Zaroori? | Yes |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Not after the sheet date |
| Kahan use hota hai | — |
| Database mapping | `document.data['period_to']`, doc_type `contract_sheet` (Inferred) |

##### `contract_sheet.employee_id`

Urdu help (app se): اس قطار کا ٹھیکے والا کارکن

|  |  |
|---|---|
| Maqsad | Contract worker of this row |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `employee_id` (Inferred) |

##### `contract_sheet.detail`

Urdu help (app se): اس مدت میں کوالٹی اور گریڈ کے حساب سے کپڑا، بیم اور دن

|  |  |
|---|---|
| Maqsad | Cloth woven by quality and grade, beams and days of the period |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `detail` (Inferred) |

##### `contract_sheet.deduction_reason`

Urdu help (app se): دوسری کٹوتی کی وجہ

|  |  |
|---|---|
| Maqsad | Why the other amount is cut |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `deduction_reason` (Inferred) |

##### `contract_sheet.earnings`

Urdu help (app se): اس مدت کی کمائی

|  |  |
|---|---|
| Maqsad | Earned in the period |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Σ earning lines |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `earnings` (Inferred) |

##### `contract_sheet.adjustments`

Urdu help (app se): اس مدت کی درستیاں اور بونس، + یا −

|  |  |
|---|---|
| Maqsad | Corrections and bonuses of the period, + or − |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `adjustments` (Inferred) |

##### `contract_sheet.earlier`

Urdu help (app se): پہلے کا باقی، جو ادا ہو چکا وہ کم کر کے

|  |  |
|---|---|
| Maqsad | Payable from before, less anything already paid |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `earlier` (Inferred) |

##### `contract_sheet.advance_outstanding`

Urdu help (app se): ابھی باقی ایڈوانس اور قرض

|  |  |
|---|---|
| Maqsad | Advances and loans still receivable |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Σ advance − recovered − written off |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `advance_outstanding` (Inferred) |

##### `contract_sheet.advance_deduction`

Urdu help (app se): ابھی کاٹا جانے والا ایڈوانس؛ خود نہ لکھیں تو واپسی کے طریقے کے مطابق

|  |  |
|---|---|
| Maqsad | Advance taken back now; follows the recovery plan unless typed |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `advance_deduction` (Inferred) |

##### `contract_sheet.other_deduction`

Urdu help (app se): کوئی اور کٹوتی، وجہ کے ساتھ

|  |  |
|---|---|
| Maqsad | Any other amount cut, with a reason |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `other_deduction` (Inferred) |

##### `contract_sheet.net`

Urdu help (app se): کٹوتی کے بعد کارکن کی رقم

|  |  |
|---|---|
| Maqsad | Payable to the worker after deductions |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Earnings + Adjustments + Earlier − Deductions |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `net` (Inferred) |

##### `contract_sheet.pay_now`

Urdu help (app se): ابھی دینے والی رقم

|  |  |
|---|---|
| Maqsad | Money to hand over now |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Not above Net Payable |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `pay_now` (Inferred) |

##### `contract_sheet.carry`

Urdu help (app se): بعد کے لیے باقی

|  |  |
|---|---|
| Maqsad | Left for later |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Net Payable − Pay Now |
| Kahan use hota hai | — |
| Database mapping | `document.data` lines `carry` (Inferred) |

##### `contract_sheet.total_earnings`

Urdu help (app se): تمام قطاروں کی کمائی

|  |  |
|---|---|
| Maqsad | Earnings of all rows |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Σ Earnings |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `contract_sheet.total_net`

Urdu help (app se): تمام قطاروں کی قابلِ ادائیگی رقم

|  |  |
|---|---|
| Maqsad | Net payable of all rows |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Σ Net Payable |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `contract_sheet.total_pay_now`

Urdu help (app se): پوری شیٹ کی ادا کرنے والی رقم

|  |  |
|---|---|
| Maqsad | Money to hand over for the sheet |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Σ Pay Now |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

### 9.8 Pay Worker

**Kahan se kholen (Navigation path):** Workers and Payroll → Pay Worker · **Status:** Technical Verification Pending

![Pay Worker ](screenshots/payroll_pay_worker_0.png)

| No | Screen |
|---|---|
| 1 | Pay |
| 2 | New |
| 3 | Final Settlement |
| 4 | Columns |
| 5 | Excel |
| 6 | PDF |
| 7 | Print |
| 8 | date |
| 9 | employee_id |
| 10 | paid_from |
| 11 | amount |
| 12 | other_deduction |
| 13 | deduction_reason |
| 14 | notes |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| Final Settlement | Needs Verification | Needs Verification |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Pay | Needs Verification | Needs Verification |
| Print | List print karta hai. | No |

#### Fields

##### `pay_worker.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `pay_worker.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `pay_worker` (Inferred) |

##### `pay_worker.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `pay_worker.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `pay_worker.employee_id`

Urdu help (app se): جس کاریگر کو ادائیگی ہو رہی ہے

|  |  |
|---|---|
| Maqsad | Worker being paid |
| Input type | ref |
| Source | Needs Verification (list: employees) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['employee_id']`, doc_type `pay_worker` (Inferred) |

##### `pay_worker.paid_from`

Urdu help (app se): نقد یا بینک کھاتہ جس سے رقم جاتی ہے

|  |  |
|---|---|
| Maqsad | Cash or bank account the money leaves |
| Input type | ref |
| Source | Needs Verification (list: accounts) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['paid_from']`, doc_type `pay_worker` (Inferred) |

##### `pay_worker.notes`

Urdu help (app se): اس ادائیگی کے بارے میں یادداشت

|  |  |
|---|---|
| Maqsad | Anything to remember about this payment |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['notes']`, doc_type `pay_worker` (Inferred) |

##### `pay_worker.deduction_reason`

Urdu help (app se): کٹوتی کی وجہ

|  |  |
|---|---|
| Maqsad | Why it is deducted |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['deduction_reason']`, doc_type `pay_worker` (Inferred) |

##### `pay_worker.sheet_id`

Urdu help (app se): وہ تنخواہ شیٹ جس کی ادائیگی پہلے ہو

|  |  |
|---|---|
| Maqsad | Pay sheet paid first, if any |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `pay_worker.amount`

Urdu help (app se): دی جانے والی رقم۔ خالی = پوری واجب رقم۔ کم دیں تو باقی واجب رہے گا، زیادہ دیں تو ایڈوانس بنے گا

|  |  |
|---|---|
| Maqsad | Money handed over. Blank = the whole net payable. Less: the rest stays payable. More: kept as advance |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['amount']`, doc_type `pay_worker` (Inferred) |

##### `pay_worker.other_deduction`

Urdu help (app se): ادائیگی سے پہلے وجہ کے ساتھ کاٹی گئی رقم

|  |  |
|---|---|
| Maqsad | Taken off before paying, with a reason |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['other_deduction']`, doc_type `pay_worker` (Inferred) |

##### `pay_worker.unpaid`

Urdu help (app se): کمائی ہوئی مگر ابھی نہ دی گئی رقم، ایڈوانس کاٹنے سے پہلے

|  |  |
|---|---|
| Maqsad | Earned and not yet paid, before advances are taken off |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `pay_worker.advance_outstanding`

Urdu help (app se): ایڈوانس اور قرض جو ابھی وصول نہیں ہوئے

|  |  |
|---|---|
| Maqsad | Advances and loans not yet recovered |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `pay_worker.net_payable`

Urdu help (app se): ابھی کاریگر کو واجب رقم؛ اگر وہ مقروض ہو تو صفر

|  |  |
|---|---|
| Maqsad | Payable to the worker now; nothing if receivable |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `pay_worker.advance_recovered`

Urdu help (app se): اس ادائیگی سے وصول ہونے والے ایڈوانس، پرانے پہلے

|  |  |
|---|---|
| Maqsad | Advances this payment takes back, oldest first |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `pay_worker.new_advance`

Urdu help (app se): واجب سے زیادہ دی گئی رقم: نیا ایڈوانس بنتا ہے

|  |  |
|---|---|
| Maqsad | Paid above what was unpaid: becomes a new advance |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `pay_worker.balance_after`

Urdu help (app se): ادائیگی کے بعد کاریگر کا حساب؛ منفی = کاریگر مقروض

|  |  |
|---|---|
| Maqsad | Worker's balance after this payment; minus = receivable from the worker |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

### 9.9 Worker Ledger

**Kahan se kholen (Navigation path):** Workers and Payroll → Worker Ledger · **Status:** Technical Verification Pending

![Worker Ledger ](screenshots/payroll_worker_ledger_0.png)

| No | Screen |
|---|---|
| 1 | Print khata |
| 2 | Columns |
| 3 | Excel |
| 4 | PDF |
| 5 | Print |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Print khata | Needs Verification | Needs Verification |

#### Fields

##### `worker_ledger.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Date of the line |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `worker_ledger.type`

Urdu help (app se): کمائی، پیشگی، ادائیگی وغیرہ

|  |  |
|---|---|
| Maqsad | Earned, advance, paid and so on |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `worker_ledger.reference`

Urdu help (app se): اندراج کا نمبر؛ کھولنے کے لیے کلک کریں

|  |  |
|---|---|
| Maqsad | Number of the entry; click to open it |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `worker_ledger.description`

Urdu help (app se): رقم کس چیز کی ہے

|  |  |
|---|---|
| Maqsad | What the line is for |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `worker_ledger.earned`

Urdu help (app se): کاریگر کے حق میں رقم

|  |  |
|---|---|
| Maqsad | Money added for the worker |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `worker_ledger.paid`

Urdu help (app se): کاریگر کو دی گئی یا کاٹی گئی رقم

|  |  |
|---|---|
| Maqsad | Money given to or taken from the worker |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `worker_ledger.balance`

Urdu help (app se): چلتا ہوا بقایا

|  |  |
|---|---|
| Maqsad | Running balance |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `worker_ledger.dr_cr`

Urdu help (app se): کون کس کا دیندار ہے

|  |  |
|---|---|
| Maqsad | Receivable or payable |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |


## 10. Masters

### 10.1 Parties

**Kahan se kholen (Navigation path):** Masters → Parties · **Status:** Technical Verification Pending

![Parties ](screenshots/masters_parties_0.png)

| No | Screen |
|---|---|
| 1 | Columns |
| 2 | Excel |
| 3 | PDF |
| 4 | Print |
| 5 | party_name |
| 6 | party_type |
| 7 | roles |
| 8 | contact_person |
| 9 | phone |
| 10 | address |
| 11 | delivery_addresses |
| 12 | city |
| 13 | ntn |
| 14 | strn |
| 15 | cnic |
| 16 | opening_balance |
| 17 | opening_side |
| 18 | opening_date |
| 19 | credit_limit |
| 20 | credit_days |
| 21 | over_limit_action |
| 22 | overdue_block_days |
| 23 | default_rate |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `party.party_name`

Urdu help (app se): پارٹی کا نام

|  |  |
|---|---|
| Maqsad | Name of the party |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `party.party_name` |

##### `party.party_type`

Urdu help (app se): کمپنی یا فرد

|  |  |
|---|---|
| Maqsad | Company or person |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | company |
| Editable | Needs Verification |
| Options | Company, Person |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `party.party_type` |

##### `party.roles`

Urdu help (app se): ان سے ہمارا کام: سپلائر، خریدار، سائزنگ وغیرہ

|  |  |
|---|---|
| Maqsad | What we do with them: supplier, buyer, sizing and so on |
| Input type | multi |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `party.roles` |

##### `party.contact_person`

Urdu help (app se): رابطے کا آدمی

|  |  |
|---|---|
| Maqsad | Person to talk to |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `party.contact_person` |

##### `party.phone`

Urdu help (app se): فون نمبر

|  |  |
|---|---|
| Maqsad | Phone number |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `party.phone` |

##### `party.address`

Urdu help (app se): پتہ

|  |  |
|---|---|
| Maqsad | Postal address |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `party.address` |

##### `party.city`

Urdu help (app se): شہر

|  |  |
|---|---|
| Maqsad | City |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `party.city` |

##### `party.ntn`

Urdu help (app se): نیشنل ٹیکس نمبر (این ٹی این)

|  |  |
|---|---|
| Maqsad | National Tax Number |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `party.ntn` |

##### `party.strn`

Urdu help (app se): سیلز ٹیکس رجسٹریشن نمبر

|  |  |
|---|---|
| Maqsad | Sales Tax Registration Number |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `party.strn` |

##### `party.cnic`

Urdu help (app se): قومی شناختی کارڈ نمبر

|  |  |
|---|---|
| Maqsad | National identity card number |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `party.cnic` |

##### `party.opening_balance`

Urdu help (app se): پارٹی درج کرتے وقت کا بقایا

|  |  |
|---|---|
| Maqsad | Receivable or payable when the party was added |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `party.opening_balance` |

##### `party.opening_side`

Urdu help (app se): انہوں نے دینا ہے یا ہم نے

|  |  |
|---|---|
| Maqsad | Receivable or payable |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | Receivable, Payable |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `party.opening_side` |

##### `party.opening_date`

Urdu help (app se): ابتدائی بیلنس کس تاریخ کا ہے

|  |  |
|---|---|
| Maqsad | Date the opening balance is as of |
| Input type | date |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `party.opening_date` |

##### `party.opening_reason`

Urdu help (app se): ابتدائی بیلنس بدلنے کی وجہ

|  |  |
|---|---|
| Maqsad | Why the opening balance was changed |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `party.credit_limit`

Urdu help (app se): کریڈٹ حد / دن: زیادہ سے زیادہ ادھار؛ ادائیگی کے دن

|  |  |
|---|---|
| Maqsad | Highest receivable or payable; days to pay |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `party.credit_limit` |

##### `party.credit_days`

Urdu help (app se): کریڈٹ حد / دن: زیادہ سے زیادہ ادھار؛ ادائیگی کے دن

|  |  |
|---|---|
| Maqsad | Highest receivable or payable; days to pay |
| Input type | int |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `party.credit_days` |

##### `party.over_limit_action`

Urdu help (app se): کریڈٹ حد پار ہونے پر وارننگ یا روک

|  |  |
|---|---|
| Maqsad | Warn or block when the credit limit is crossed |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | Warn, Block |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `party.over_limit_action` |

##### `party.overdue_block_days`

Urdu help (app se): بل اتنے دنوں سے زیادہ لیٹ ہو تو نئی فروخت روک دیں

|  |  |
|---|---|
| Maqsad | Block new sales if a bill is overdue more than this many days |
| Input type | int |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `party.overdue_block_days` |

##### `party.default_rate`

Urdu help (app se): اس پارٹی کا فی بیم سائزنگ کا معمول کا ریٹ

|  |  |
|---|---|
| Maqsad | Usual sizing rate per beam with this party |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `party.default_rate` |

##### `party.rate_grey_m`

Urdu help (app se): کورے کپڑے کا فی میٹر معمول کا فروخت ریٹ

|  |  |
|---|---|
| Maqsad | Usual sale rate of one meter of grey cloth |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `party.rate_grey_m` |

##### `party.rate_printed_m`

Urdu help (app se): پرنٹڈ کپڑے کا فی میٹر معمول کا فروخت ریٹ

|  |  |
|---|---|
| Maqsad | Usual sale rate of one meter of printed cloth |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `party.rate_printed_m` |

##### `party.rate_packed_m`

Urdu help (app se): پیکڈ کپڑے کا فی میٹر معمول کا فروخت ریٹ

|  |  |
|---|---|
| Maqsad | Usual sale rate of one meter of packed cloth |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `party.rate_packed_m` |

##### `party.rate_printing_m`

Urdu help (app se): پرنٹنگ کا فی میٹر معمول کا ریٹ

|  |  |
|---|---|
| Maqsad | Usual printing charge per meter |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `party.rate_printing_m` |

##### `party.rate_packing_pc`

Urdu help (app se): پیکنگ کا فی پیس معمول کا ریٹ

|  |  |
|---|---|
| Maqsad | Usual packing charge per piece |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `party.rate_packing_pc` |

##### `party.rate_conversion_pick`

Urdu help (app se): جاب ورک کی فی پک معمول کی فیس

|  |  |
|---|---|
| Maqsad | Usual job-work fee per pick |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `party.rate_conversion_pick` |

##### `party.delivery_addresses`

Urdu help (app se): جہاں اس پارٹی کو مال پہنچایا جاتا ہے، ہر سطر میں ایک پتہ

|  |  |
|---|---|
| Maqsad | Places where this party takes delivery, one address per line |
| Input type | lines |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `party.delivery_addresses` |

##### `party.cloth_held`

Urdu help (app se): اس پروسیسر کے پاس اس وقت پڑا کپڑا، میٹر میں

|  |  |
|---|---|
| Maqsad | Meters of cloth now lying with this processor |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Sum of stock movements at this processor |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `party.active`

Urdu help (app se): نئے اندراج میں استعمال بند کرنے کے لیے نشان ہٹائیں

|  |  |
|---|---|
| Maqsad | Untick to stop using it in new entries |
| Input type | bool |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `party.active` |

### 10.2 Quality Master

**Kahan se kholen (Navigation path):** Masters → Quality Master · **Status:** Technical Verification Pending

![Quality Master ](screenshots/masters_qualities_0.png)

| No | Screen |
|---|---|
| 1 | Columns |
| 2 | Excel |
| 3 | PDF |
| 4 | Print |
| 5 | quality_name |
| 6 | tana_count |
| 7 | tana_yarn_type |
| 8 | bana_count |
| 9 | bana_yarn_type |
| 10 | epi |
| 11 | ppi |
| 12 | width_in |
| 13 | weave |
| 14 | tana_crimp_pct |
| 15 | bana_crimp_pct |
| 16 | wastage_pct |
| 17 | reed_count |
| 18 | ends_per_dent |
| 19 | selvedge_ends |
| 20 | than_length |
| 21 | sale_rate |
| 22 | rate_printed |
| 23 | rate_packed |
| 24 | conversion_rate |
| 25 | total_ends |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `quality.quality_name`

Urdu help (app se): کپڑے کی ترکیب، مارکیٹ کے انداز میں

|  |  |
|---|---|
| Maqsad | Full recipe in the market format |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `quality.quality_name` |

##### `quality.tana_count`

Urdu help (app se): تانے کے دھاگے کی موٹائی۔ کاؤنٹ جتنا زیادہ، دھاگہ اتنا باریک

|  |  |
|---|---|
| Maqsad | Thickness of the warp yarn. Higher count = finer, thinner yarn |
| Input type | number |
| Source | Haath se |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `quality.tana_count` |

##### `quality.tana_yarn_type`

Urdu help (app se): تانے کے دھاگے کی قسم

|  |  |
|---|---|
| Maqsad | Material of the warp yarn |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Cotton, PC, Polyester, Other |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `quality.tana_yarn_type` |

##### `quality.bana_count`

Urdu help (app se): بانے کے دھاگے کی موٹائی

|  |  |
|---|---|
| Maqsad | Thickness of the weft yarn |
| Input type | number |
| Source | Haath se |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `quality.bana_count` |

##### `quality.bana_yarn_type`

Urdu help (app se): بانے کے دھاگے کی قسم

|  |  |
|---|---|
| Maqsad | Material of the weft yarn |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Cotton, PC, Polyester, Other |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `quality.bana_yarn_type` |

##### `quality.epi`

Urdu help (app se): کپڑے کی چوڑائی کے ایک انچ میں تانے کے کتنے دھاگے ہیں

|  |  |
|---|---|
| Maqsad | Number of tana threads side by side in one inch of cloth width |
| Input type | number |
| Source | Haath se |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `quality.epi` |

##### `quality.ppi`

Urdu help (app se): کپڑے کی لمبائی میں ایک انچ کے اندر بانا کے کتنے دھاگے (پک) بُنے گئے ہیں۔ زیادہ پک کا مطلب ہے بھاری اور گھنا کپڑا، اور ایک میٹر بُننے میں زیادہ وقت۔

|  |  |
|---|---|
| Maqsad | How many bana (weft) threads are packed into one inch of cloth along its length. More picks = heavier, closer cloth, and the loom takes longer to weave a meter. |
| Input type | number |
| Source | Haath se |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | picks for pay, meters from counter, bana per meter |
| Database mapping | `quality.ppi` |

##### `quality.width_in`

Urdu help (app se): تیار کورے کپڑے کا پنا (چوڑائی) انچ میں

|  |  |
|---|---|
| Maqsad | Width of the finished grey cloth, in inches |
| Input type | number |
| Source | Haath se |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `quality.width_in` |

##### `quality.weave`

Urdu help (app se): بُنائی کا انداز، جس طرح تانا اور بانا ایک دوسرے کو کراس کرتے ہیں

|  |  |
|---|---|
| Maqsad | Pattern in which tana and bana cross |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Plain, Twill, Satin, Dobby, Other |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `quality.weave` |

##### `quality.tana_crimp_pct`

Urdu help (app se): بُنائی میں دھاگہ اوپر نیچے ہونے کی وجہ سے تانے کی اضافی لمبائی۔ بیم کی لمبائی کپڑے سے زیادہ ہوتی ہے

|  |  |
|---|---|
| Maqsad | Extra tana length used because threads go up and down in weaving; beam length is longer than cloth length |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | setting_tana_crimp_pct |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `quality.tana_crimp_pct` |

##### `quality.bana_crimp_pct`

Urdu help (app se): بانے کی اضافی لمبائی۔ لوم پر کپڑا تیار کپڑے سے زیادہ چوڑا ہوتا ہے

|  |  |
|---|---|
| Maqsad | Extra bana length; cloth on the loom (reed width) is wider than finished cloth |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | setting_bana_crimp_pct |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `quality.bana_crimp_pct` |

##### `quality.wastage_pct`

Urdu help (app se): سائزنگ اور بُنائی میں دھاگے کا عام ضیاع

|  |  |
|---|---|
| Maqsad | Normal yarn loss in sizing and weaving |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | setting_wastage_pct |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `quality.wastage_pct` |

##### `quality.sale_rate`

Urdu help (app se): کورے، پرنٹڈ اور پیکڈ مال کا معیاری ریٹ

|  |  |
|---|---|
| Maqsad | Default price per meter (grey, printed) and per piece (packed) |
| Input type | number |
| Source | Haath se |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `quality.sale_rate` |

##### `quality.reed_count`

Urdu help (app se): ریڈ (کنگھی) کے ایک انچ میں کتنے خانے (ڈینٹ) ہیں

|  |  |
|---|---|
| Maqsad | Number of dents (gaps) per inch in the reed (the comb on the loom that spaces the tana) |
| Input type | number |
| Source | Haath se |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `quality.reed_count` |

##### `quality.ends_per_dent`

Urdu help (app se): ہر خانے میں تانے کے کتنے دھاگے ڈالے گئے ہیں

|  |  |
|---|---|
| Maqsad | Tana threads passed through each dent |
| Input type | int |
| Source | Haath se |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `quality.ends_per_dent` |

##### `quality.selvedge_ends`

Urdu help (app se): دونوں کناروں (کنی) پر مضبوطی کے لیے اضافی دھاگے

|  |  |
|---|---|
| Maqsad | Extra tana threads at both edges (kinara) to make strong edges |
| Input type | int |
| Source | Haath se |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `quality.selvedge_ends` |

##### `quality.than_length`

Urdu help (app se): ایک تھان کی معیاری لمبائی

|  |  |
|---|---|
| Maqsad | Normal length of one roll |
| Input type | number |
| Source | Haath se |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `quality.than_length` |

##### `quality.rate_printed`

Urdu help (app se): پرنٹڈ مال کا معیاری ریٹ فی میٹر

|  |  |
|---|---|
| Maqsad | Default price per meter of printed cloth |
| Input type | number |
| Source | Haath se |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `quality.rate_printed` |

##### `quality.rate_packed`

Urdu help (app se): پیکڈ مال کا معیاری ریٹ فی پیس

|  |  |
|---|---|
| Maqsad | Default price per piece of packed cloth |
| Input type | number |
| Source | Haath se |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `quality.rate_packed` |

##### `quality.conversion_rate`

Urdu help (app se): جاب ورک (کنورژن) کی فیس فی پک

|  |  |
|---|---|
| Maqsad | Default job-work fee per pick |
| Input type | number |
| Source | Haath se |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `quality.conversion_rate` |

##### `quality.quality_code`

Urdu help (app se): کپڑے کی اس قسم کا مختصر کوڈ

|  |  |
|---|---|
| Maqsad | Short code for this cloth recipe |
| Input type | Auto-no. |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `quality.quality_code` |

##### `quality.total_ends`

Urdu help (app se): بیم پر تانے کے کل دھاگے

|  |  |
|---|---|
| Maqsad | All tana threads across the beam |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | EPI × Width + Selvedge |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `quality.reed_width`

Urdu help (app se): ریڈ پر تانے کی چوڑائی

|  |  |
|---|---|
| Maqsad | Width of the tana in the reed, before the cloth narrows |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Width × (1 + Bana Crimp) |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `quality.tana_lbs_m`

Urdu help (app se): ایک میٹر کپڑے میں تانے کا وزن (پاؤنڈ)

|  |  |
|---|---|
| Maqsad | Weight of tana yarn in one meter of cloth |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Ends × 1.0936 × (1 + Tana Crimp) ÷ (840 × Tana Count) |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `quality.bana_lbs_m`

Urdu help (app se): ایک میٹر کپڑے میں بانے کا وزن (پاؤنڈ)

|  |  |
|---|---|
| Maqsad | Weight of bana yarn in one meter of cloth |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | PPI × 39.37 × Reed Width ÷ 36 ÷ (840 × Bana Count) |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `quality.yarn_lbs_m`

Urdu help (app se): ایک میٹر کے لیے کل دھاگہ، ضیاع سمیت

|  |  |
|---|---|
| Maqsad | Total yarn to buy for one meter |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | (Tana + Bana Pounds/m) × (1 + Wastage) |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `quality.picks_per_m`

Urdu help (app se): ایک میٹر میں کل پک

|  |  |
|---|---|
| Maqsad | Picks in one meter; used for pick-based pay and conversion bills |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | PPI × 39.37 |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `quality.gsm`

Urdu help (app se): ایک مربع میٹر کپڑے کا وزن گرام میں

|  |  |
|---|---|
| Maqsad | Weight of one square meter of cloth in grams |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | (Tana + Bana Pounds/m) × 453.59 ÷ (Width × 0.0254) |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `quality.expected_m_day`

Urdu help (app se): ایک لوم ایک دن میں کتنے میٹر بنا سکتی ہے

|  |  |
|---|---|
| Maqsad | Meters one loom can weave in a day, per loom type |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | RPM × 60 × 24 × target efficiency ÷ picks per meter |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `quality.contract_rate`

Urdu help (app se): بُنکر کا فی میٹر ریٹ

|  |  |
|---|---|
| Maqsad | Weaver rate per meter for each grade |
| Input type | Linked (Rate Card) |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `quality.latest_cost`

Urdu help (app se): کاسٹ شیٹ کے مطابق ایک میٹر کی تازہ ترین لاگت

|  |  |
|---|---|
| Maqsad | Latest cost of one meter, from the Cost Sheet |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | From the Cost Sheet |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `quality.active`

Urdu help (app se): نئے اندراج میں استعمال بند کرنے کے لیے نشان ہٹائیں

|  |  |
|---|---|
| Maqsad | Untick to stop using it in new entries |
| Input type | bool |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `quality.active` |

### 10.3 Looms

**Kahan se kholen (Navigation path):** Masters → Looms · **Status:** Technical Verification Pending

![Looms ](screenshots/masters_looms_0.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | loom_no |
| 8 | loom_type |
| 9 | width_in |
| 10 | double_beam |
| 11 | rpm |
| 12 | hall |
| 13 | weavers |
| 14 | efficiency_target |
| 15 | preview_quality |
| 16 | max_m_hour |
| 17 | expected_m_day |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `loom.loom_no`

Urdu help (app se): لوم کا نمبر

|  |  |
|---|---|
| Maqsad | Loom ka number |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `loom.loom_no` |

##### `loom.loom_type`

Urdu help (app se): لوم کی قسم

|  |  |
|---|---|
| Maqsad | Kind of loom |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Normal Power Loom, Automatic Loom, Air Jet |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `loom.loom_type` |

##### `loom.width_in`

Urdu help (app se): لوم زیادہ سے زیادہ کتنے انچ چوڑا بُن سکتا ہے

|  |  |
|---|---|
| Maqsad | Widest cloth the loom can weave, in inches |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `loom.width_in` |

##### `loom.double_beam`

Urdu help (app se): لوم پر دو بیم چلتے ہوں تو نشان لگائیں

|  |  |
|---|---|
| Maqsad | Tick if the loom runs two beams |
| Input type | bool |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `loom.double_beam` |

##### `loom.double_beam_text`

Urdu help (app se): کیا لوم پر دو بیم چلتے ہیں

|  |  |
|---|---|
| Maqsad | Whether the loom runs two beams |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `loom.rpm`

Urdu help (app se): لوم ایک منٹ میں کتنے پک ڈالتا ہے

|  |  |
|---|---|
| Maqsad | Picks the loom throws per minute |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `loom.rpm` |

##### `loom.hall`

Urdu help (app se): لوم کس ہال یا شیڈ میں ہے

|  |  |
|---|---|
| Maqsad | Hall or shed where the loom stands |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `loom.hall` |

##### `loom.weavers`

Urdu help (app se): ہر شفٹ کا معمول کا کاریگر

|  |  |
|---|---|
| Maqsad | Usual weaver of each shift |
| Input type | weavers |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `loom.weavers` |

##### `loom.weaver_names`

Urdu help (app se): معمول کے کاریگروں کے نام

|  |  |
|---|---|
| Maqsad | Names of the usual weavers |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `loom.default_weaver_id`

Urdu help (app se): پرانی ایک کاریگر والی ترتیب؛ شفٹ وار کاریگر استعمال کریں

|  |  |
|---|---|
| Maqsad | Old single weaver setting; use Weavers by Shift |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `loom.default_weaver_id` |

##### `loom.efficiency_target`

Urdu help (app se): اس لوم کا ہدف ایفیشنسی

|  |  |
|---|---|
| Maqsad | Efficiency we aim for on this loom |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `loom.efficiency_target` |

##### `loom.active`

Urdu help (app se): نئے اندراج میں استعمال بند کرنے کے لیے نشان ہٹائیں

|  |  |
|---|---|
| Maqsad | Untick to stop using it in new entries |
| Input type | bool |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `loom.active` |

### 10.4 Process Types and Designs

**Kahan se kholen (Navigation path):** Masters → Process Types and Designs · **Status:** Technical Verification Pending

#### Tab: Process Types

![Process Types and Designs Process Types](screenshots/masters_process_types_0.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | name |
| 8 | input_stages |
| 9 | output_stage |
| 10 | output_unit |
| 11 | allowed_loss_pct |
| 12 | normal_days |
| 13 | charge_basis |
| 14 | bill_on |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `process_type.name`

Urdu help (app se): کام کا نام، جیسے پرنٹنگ

|  |  |
|---|---|
| Maqsad | Name of the work done outside or in-house, such as Printing |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `process_type.name` |

##### `process_type.input_stages`

Urdu help (app se): اس کام کے لیے کس حالت کا کپڑا بھیجا جا سکتا ہے

|  |  |
|---|---|
| Maqsad | Kinds of cloth that may be sent for this work |
| Input type | multi |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `process_type.input_stages` |

##### `process_type.output_stage`

Urdu help (app se): اس کام کے بعد کپڑا کس حالت میں آتا ہے

|  |  |
|---|---|
| Maqsad | What the cloth becomes after this work |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `process_type.output_stage` |

##### `process_type.output_unit`

Urdu help (app se): تیار مال کس اکائی میں واپس آتا ہے

|  |  |
|---|---|
| Maqsad | Unit in which the finished goods come back |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | m, pcs, pack, carton, bale |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `process_type.output_unit` |

##### `process_type.allowed_loss_pct`

Urdu help (app se): بھیجے گئے مال کے مقابلے میں قابل قبول کمی، فیصد

|  |  |
|---|---|
| Maqsad | Loss that is accepted, as a percentage of what was sent |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `process_type.allowed_loss_pct` |

##### `process_type.normal_days`

Urdu help (app se): کام میں عام طور پر لگنے والے دن

|  |  |
|---|---|
| Maqsad | Days the work normally takes |
| Input type | int |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `process_type.normal_days` |

##### `process_type.charge_basis`

Urdu help (app se): پروسیسر کام کی اجرت کس حساب سے لیتا ہے

|  |  |
|---|---|
| Maqsad | How the processor charges for the work |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Per meter received, Per meter sent, Per piece, Lump sum |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `process_type.charge_basis` |

##### `process_type.bill_on`

Urdu help (app se): بل مال بھیجتے وقت بنے یا واپس آنے پر

|  |  |
|---|---|
| Maqsad | Whether a bill is made when cloth is sent or when it comes back |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Receipt, Issue |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `process_type.bill_on` |

##### `process_type.active`

Urdu help (app se): نئے اندراج میں استعمال بند کرنے کے لیے نشان ہٹائیں

|  |  |
|---|---|
| Maqsad | Untick to stop using it in new entries |
| Input type | bool |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `process_type.active` |

#### Tab: Designs

![Process Types and Designs Designs](screenshots/masters_process_types_1.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | design_no |
| 8 | name |
| 9 | process_type_id |
| 10 | colour_ways |
| 11 | standard_rate |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `design.design_no`

Urdu help (app se): ڈیزائن یا پرنٹ نمبر

|  |  |
|---|---|
| Maqsad | Design or print number |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `design.design_no` |

##### `design.name`

Urdu help (app se): ڈیزائن کا نام

|  |  |
|---|---|
| Maqsad | Name of the design |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `design.name` |

##### `design.process_type_id`

Urdu help (app se): یہ ڈیزائن کس کام سے متعلق ہے

|  |  |
|---|---|
| Maqsad | Work this design belongs to |
| Input type | ref |
| Source | Needs Verification (list: process_type) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Packing, Printing |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `design.process_type_id` |

##### `design.colour_ways`

Urdu help (app se): ڈیزائن کن رنگوں میں بنتا ہے، ہر سطر میں ایک

|  |  |
|---|---|
| Maqsad | Colours this design is made in, one per line |
| Input type | lines |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `design.colour_ways` |

##### `design.standard_rate`

Urdu help (app se): اس ڈیزائن کا معمول کا ریٹ

|  |  |
|---|---|
| Maqsad | Usual rate for this design |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `design.standard_rate` |

##### `design.active`

Urdu help (app se): نئے اندراج میں استعمال بند کرنے کے لیے نشان ہٹائیں

|  |  |
|---|---|
| Maqsad | Untick to stop using it in new entries |
| Input type | bool |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `design.active` |

#### Tab: Packing Specs

![Process Types and Designs Packing Specs](screenshots/masters_process_types_2.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | name |
| 8 | piece_length_m |
| 9 | pieces_per_pack |
| 10 | packs_per_carton |
| 11 | material_cost_per_piece |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `packing_spec.name`

Urdu help (app se): پیکنگ کے اس طریقے کا نام

|  |  |
|---|---|
| Maqsad | Name of this way of packing |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `packing_spec.name` |

##### `packing_spec.piece_length_m`

Urdu help (app se): ایک پیک شدہ پیس کی لمبائی، میٹر میں

|  |  |
|---|---|
| Maqsad | Length of one packed piece in meters |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `packing_spec.piece_length_m` |

##### `packing_spec.pieces_per_pack`

Urdu help (app se): ایک پیک میں پیس کی تعداد

|  |  |
|---|---|
| Maqsad | Ek pack mein pieces |
| Input type | int |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `packing_spec.pieces_per_pack` |

##### `packing_spec.packs_per_carton`

Urdu help (app se): ایک کارٹن میں پیک کی تعداد

|  |  |
|---|---|
| Maqsad | Packs in one carton |
| Input type | int |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `packing_spec.packs_per_carton` |

##### `packing_spec.material_cost_per_piece`

Urdu help (app se): ایک پیس پر لگنے والے پیکنگ سامان کی لاگت

|  |  |
|---|---|
| Maqsad | Cost of packing material used on one piece |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `packing_spec.material_cost_per_piece` |

##### `packing_spec.active`

Urdu help (app se): نئے اندراج میں استعمال بند کرنے کے لیے نشان ہٹائیں

|  |  |
|---|---|
| Maqsad | Untick to stop using it in new entries |
| Input type | bool |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `packing_spec.active` |

### 10.5 Expense Heads

**Kahan se kholen (Navigation path):** Masters → Expense Heads · **Status:** Technical Verification Pending

![Expense Heads ](screenshots/masters_expense_heads_0.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | name |
| 8 | cost_group |
| 9 | include_in_cost |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `expense_head.name`

Urdu help (app se): خرچ کی مد کا نام

|  |  |
|---|---|
| Maqsad | Name of the expense head |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `expense_head.name` |

##### `expense_head.cost_group`

Urdu help (app se): مقررہ یا بدلنے والا خرچ

|  |  |
|---|---|
| Maqsad | Fixed or variable cost |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Fixed, Variable |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `expense_head.cost_group` |

##### `expense_head.include_in_cost`

Urdu help (app se): یہ خرچ فی میٹر لاگت میں شامل کریں

|  |  |
|---|---|
| Maqsad | Count this expense in cost per meter |
| Input type | bool |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `expense_head.include_in_cost` |

##### `expense_head.active`

Urdu help (app se): نئے اندراج میں استعمال بند کرنے کے لیے نشان ہٹائیں

|  |  |
|---|---|
| Maqsad | Untick to stop using it in new entries |
| Input type | bool |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `expense_head.active` |

### 10.6 Cash and Bank Accounts

**Kahan se kholen (Navigation path):** Masters → Cash and Bank Accounts · **Status:** Technical Verification Pending

![Cash and Bank Accounts ](screenshots/masters_accounts_0.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | name |
| 8 | type |
| 9 | bank |
| 10 | account_no |
| 11 | iban |
| 12 | opening_balance |
| 13 | opening_date |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `account.name`

Urdu help (app se): نقد یا بینک کھاتے کا نام

|  |  |
|---|---|
| Maqsad | Name of the cash or bank account |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `account.name` |

##### `account.type`

Urdu help (app se): نقد یا بینک

|  |  |
|---|---|
| Maqsad | Cash or bank |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Cash, Bank, Mobile wallet |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `account.type` |

##### `account.bank`

Urdu help (app se): بینک کا نام

|  |  |
|---|---|
| Maqsad | Bank name |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `account.bank` |

##### `account.account_no`

Urdu help (app se): بینک اکاؤنٹ نمبر

|  |  |
|---|---|
| Maqsad | Bank account number |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `account.account_no` |

##### `account.iban`

Urdu help (app se): بین الاقوامی اکاؤنٹ نمبر (آئی بی اے این)

|  |  |
|---|---|
| Maqsad | International bank account number (IBAN) |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `account.iban` |

##### `account.opening_balance`

Urdu help (app se): شروع میں کھاتے میں موجود رقم

|  |  |
|---|---|
| Maqsad | Money in the account at the start |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | zero |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `account.opening_balance` |

##### `account.opening_date`

Urdu help (app se): ابتدائی بیلنس کس تاریخ کا ہے

|  |  |
|---|---|
| Maqsad | Date the opening balance is as of |
| Input type | date |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `account.opening_date` |

##### `account.active`

Urdu help (app se): نئے اندراج میں استعمال بند کرنے کے لیے نشان ہٹائیں

|  |  |
|---|---|
| Maqsad | Untick to stop using it in new entries |
| Input type | bool |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `account.active` |

### 10.7 Lists

**Kahan se kholen (Navigation path):** Masters → Lists · **Status:** Technical Verification Pending

![Lists ](screenshots/masters_lists_0.png)

| No | Screen |
|---|---|
| 1 | Save |
| 2 | New |
| 3 | Columns |
| 4 | Excel |
| 5 | PDF |
| 6 | Print |
| 7 | kind |
| 8 | name |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| New | Nayi entry ke liye form khali karta hai. Jo save nahi hua woh chala jata hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

#### Fields

##### `list_item.kind`

Urdu help (app se): یہ کس فہرست کا حصہ ہے

|  |  |
|---|---|
| Maqsad | Which list this item belongs to |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | Shift, Stop Reason, Grade, Yarn Type, Unit, Waste Type, Job |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `list_item.kind` |

##### `list_item.code`

Urdu help (app se): مختصر کوڈ

|  |  |
|---|---|
| Maqsad | Short code |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `list_item.code` |

##### `list_item.name`

Urdu help (app se): نام

|  |  |
|---|---|
| Maqsad | Name |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `list_item.name` |

##### `list_item.hours`

Urdu help (app se): شفٹ کے گھنٹے

|  |  |
|---|---|
| Maqsad | Length of the shift in hours |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `list_item.hours` |

##### `list_item.sale_rate_pct`

Urdu help (app se): گریڈ اے کے مقابلے میں فروخت ریٹ، فیصد

|  |  |
|---|---|
| Maqsad | Grade's sale price as a percentage of grade A |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `list_item.sale_rate_pct` |

##### `list_item.disposal_action`

Urdu help (app se): اس ویسٹ کو نمٹانے کا معمول کا طریقہ

|  |  |
|---|---|
| Maqsad | Usual way to dispose of this waste |
| Input type | choice |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | Sell, Reuse, Give away, Write off, Return to client |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `list_item.disposal_action` |

##### `list_item.active`

Urdu help (app se): نئے اندراج میں استعمال بند کرنے کے لیے نشان ہٹائیں

|  |  |
|---|---|
| Maqsad | Untick to stop using it in new entries |
| Input type | bool |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `list_item.active` |


## 11. Reports

### 11.1 Production

**Kahan se kholen (Navigation path):** Reports → Production · **Status:** Technical Verification Pending

![Production ](screenshots/reports_production_0.png)

| No | Screen |
|---|---|
| 1 | Show |
| 2 | Columns |
| 3 | Excel |
| 4 | PDF |
| 5 | Print |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Show | Needs Verification | Needs Verification |

### 11.2 Stock

**Kahan se kholen (Navigation path):** Reports → Stock · **Status:** Technical Verification Pending

![Stock ](screenshots/reports_stock_0.png)

| No | Screen |
|---|---|
| 1 | Show |
| 2 | Columns |
| 3 | Excel |
| 4 | PDF |
| 5 | Print |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Show | Needs Verification | Needs Verification |

### 11.3 Wastage

**Kahan se kholen (Navigation path):** Reports → Wastage · **Status:** Technical Verification Pending

![Wastage ](screenshots/reports_wastage_0.png)

| No | Screen |
|---|---|
| 1 | Show |
| 2 | Columns |
| 3 | Excel |
| 4 | PDF |
| 5 | Print |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Show | Needs Verification | Needs Verification |

### 11.4 Processing

**Kahan se kholen (Navigation path):** Reports → Processing · **Status:** Technical Verification Pending

![Processing ](screenshots/reports_processing_0.png)

| No | Screen |
|---|---|
| 1 | Show |
| 2 | Columns |
| 3 | Excel |
| 4 | PDF |
| 5 | Print |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Show | Needs Verification | Needs Verification |

### 11.5 Finance

**Kahan se kholen (Navigation path):** Reports → Finance · **Status:** Technical Verification Pending

![Finance ](screenshots/reports_finance_0.png)

| No | Screen |
|---|---|
| 1 | Show |
| 2 | Columns |
| 3 | Excel |
| 4 | PDF |
| 5 | Print |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Show | Needs Verification | Needs Verification |

### 11.6 Payroll

**Kahan se kholen (Navigation path):** Reports → Payroll · **Status:** Technical Verification Pending

![Payroll ](screenshots/reports_payroll_0.png)

| No | Screen |
|---|---|
| 1 | Show |
| 2 | Columns |
| 3 | Excel |
| 4 | PDF |
| 5 | Print |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Show | Needs Verification | Needs Verification |

### 11.7 Cost and Profit

**Kahan se kholen (Navigation path):** Reports → Cost and Profit · **Status:** Technical Verification Pending

![Cost and Profit ](screenshots/reports_cost_profit_0.png)

| No | Screen |
|---|---|
| 1 | Show |
| 2 | Columns |
| 3 | Excel |
| 4 | PDF |
| 5 | Print |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Show | Needs Verification | Needs Verification |


## 12. Admin

### 12.1 Users

**Kahan se kholen (Navigation path):** Admin → Users · **Status:** Technical Verification Pending

![Users ](screenshots/admin_users_0.png)

| No | Screen |
|---|---|
| 1 | Columns |
| 2 | Excel |
| 3 | PDF |
| 4 | Print |
| 5 | Change role |
| 6 | Deactivate |
| 7 | Refresh |
| 8 | Save employee and language |
| 9 | Reset password |
| 10 | The sign-in already exists (made in the Supabase dashboard) |
| 11 | Add user |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Add user | Needs Verification | Needs Verification |
| Change role | Needs Verification | Needs Verification |
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Deactivate | Selected master record ko inactive (ya dobara active) karta hai. Kuch delete nahi hota. | Changes |
| Excel | List ko .xlsx file mein export karta hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Refresh | Needs Verification | Needs Verification |
| Reset password | Needs Verification | Needs Verification |
| Save employee and language | Needs Verification | Needs Verification |
| The sign-in already exists (made in the Supabase dashboard) | Needs Verification | Needs Verification |

### 12.2 Roles and Permissions

**Kahan se kholen (Navigation path):** Admin → Roles and Permissions · **Status:** Technical Verification Pending

![Roles and Permissions ](screenshots/admin_roles_0.png)

| No | Screen |
|---|---|
| 1 | Copy this role |
| 2 | Override credit limit |
| 3 | See costs and profit |
| 4 | See salaries and pay rates |
| 5 | Approve large expenses |
| 6 | Lock a month |
| 7 | Approve large advances |
| 8 | Manage Feature Control |
| 9 | Manage Field Visibility |
| 10 | Edit Field Help |
| 11 | Save permissions |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Approve large advances | Needs Verification | Needs Verification |
| Approve large expenses | Needs Verification | Needs Verification |
| Copy this role | Needs Verification | Needs Verification |
| Edit Field Help | Needs Verification | Needs Verification |
| Lock a month | Needs Verification | Needs Verification |
| Manage Feature Control | Needs Verification | Needs Verification |
| Manage Field Visibility | Needs Verification | Needs Verification |
| Override credit limit | Needs Verification | Needs Verification |
| Save permissions | Needs Verification | Needs Verification |
| See costs and profit | Needs Verification | Needs Verification |
| See salaries and pay rates | Needs Verification | Needs Verification |

### 12.3 Field Visibility

**Kahan se kholen (Navigation path):** Admin → Field Visibility · **Status:** Technical Verification Pending

![Field Visibility ](screenshots/admin_field_visibility_0.png)

| No | Screen |
|---|---|
| 1 | Copy from role |
| 2 | Reset |
| 3 | Preview |
| 4 | Save |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Copy from role | Needs Verification | Needs Verification |
| Preview | Needs Verification | Needs Verification |
| Reset | Needs Verification | Needs Verification |
| Save | Form check hota hai, phir entry save hoti hai. Kabhi 'Save anyway?' warning aati hai. Fail ho to form ke neeche wajah likhi aati hai aur kuch save nahi hota. | Creates or changes |

### 12.4 Feature Control

**Kahan se kholen (Navigation path):** Admin → Feature Control · **Status:** Technical Verification Pending

![Feature Control ](screenshots/admin_feature_control_0.png)

| No | Screen |
|---|---|
| 1 | Turn off |
| 2 | Check |
| 3 | Turn off |
| 4 | Check |
| 5 | Turn off |
| 6 | Check |
| 7 | Turn off |
| 8 | Check |
| 9 | Turn off |
| 10 | Check |
| 11 | Turn off |
| 12 | Check |
| 13 | Turn off |
| 14 | Check |
| 15 | Turn off |
| 16 | Check |
| 17 | Turn off |
| 18 | Check |
| 19 | Turn off |
| 20 | Check |
| 21 | Turn off |
| 22 | Check |
| 23 | Turn off |
| 24 | Check |
| 25 | Turn off |
| 26 | Check |
| 27 | Turn off |
| 28 | Check |
| 29 | Turn on |
| 30 | Check |
| 31 | Turn on |
| 32 | Check |
| 33 | Turn on |
| 34 | Check |
| 35 | Turn on |
| 36 | Check |
| 37 | Turn on |
| 38 | Check |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Check | Needs Verification | Needs Verification |
| Turn off | Needs Verification | Needs Verification |
| Turn on | Needs Verification | Needs Verification |

### 12.5 Field Help

**Kahan se kholen (Navigation path):** Admin → Field Help · **Status:** Technical Verification Pending

![Field Help ](screenshots/admin_field_help_0.png)

| No | Screen |
|---|---|
| 1 | Missing help |
| 2 | Edit |
| 3 | History |
| 4 | Reset to default |
| 5 | Import |
| 6 | Columns |
| 7 | Excel |
| 8 | PDF |
| 9 | Print |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Edit | Print ya faisle se pehle chuni hui invoice badalta hai. | Changes |
| Excel | List ko .xlsx file mein export karta hai. | No |
| History | Needs Verification | Needs Verification |
| Import | Needs Verification | Needs Verification |
| Missing help | Needs Verification | Needs Verification |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Reset to default | Needs Verification | Needs Verification |

### 12.6 Audit Log

**Kahan se kholen (Navigation path):** Admin → Audit Log · **Status:** Technical Verification Pending

![Audit Log ](screenshots/admin_audit_log_0.png)

| No | Screen |
|---|---|
| 1 | Show |
| 2 | Columns |
| 3 | Excel |
| 4 | PDF |
| 5 | Print |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |
| Show | Needs Verification | Needs Verification |

### 12.7 Integrity Check

**Kahan se kholen (Navigation path):** Admin → Integrity Check · **Status:** Technical Verification Pending

![Integrity Check ](screenshots/admin_integrity_check_0.png)

| No | Screen |
|---|---|
| 1 | Check this PC |
| 2 | Check on the server |
| 3 | Latest server result |
| 4 | Columns |
| 5 | Excel |
| 6 | PDF |
| 7 | Print |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Check on the server | Needs Verification | Needs Verification |
| Check this PC | Needs Verification | Needs Verification |
| Columns | List ke kaun se columns dikhen, woh chunta hai. Restart ke baad yaad nahi rehta. | No |
| Excel | List ko .xlsx file mein export karta hai. | No |
| Latest server result | Needs Verification | Needs Verification |
| PDF | List ko PDF file mein export karta hai. | No |
| Print | List print karta hai. | No |

### 12.8 Settings

**Kahan se kholen (Navigation path):** Admin → Settings · **Status:** Technical Verification Pending

#### Tab: Factory

![Settings Factory](screenshots/admin_settings_0.png)

| No | Screen |
|---|---|
| 1 | Choose image |
| 2 | Remove |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Choose image | Needs Verification | Needs Verification |
| Remove | Needs Verification | Needs Verification |

#### Tab: Yarn and weaving

![Settings Yarn and weaving](screenshots/admin_settings_1.png)

#### Tab: Workers

![Settings Workers](screenshots/admin_settings_2.png)

#### Tab: Sales, processing and money

![Settings Sales, processing and money](screenshots/admin_settings_3.png)

#### Tab: Display, access and PCs

![Settings Display, access and PCs](screenshots/admin_settings_4.png)

#### Tab: Number series

![Settings Number series](screenshots/admin_settings_5.png)

#### Tab: Backup

![Settings Backup](screenshots/admin_settings_6.png)

| No | Screen |
|---|---|
| 1 | Save backup settings |
| 2 | Back up now |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Back up now | Needs Verification | Needs Verification |
| Save backup settings | Needs Verification | Needs Verification |

#### Tab: This PC

![Settings This PC](screenshots/admin_settings_7.png)

| No | Screen |
|---|---|
| 1 | Save PC code |

#### Buttons aur actions

| Action | Kya karta hai | Data badalta hai |
|---|---|---|
| Save PC code | Needs Verification | Needs Verification |


## A. Fields: other screens, views and reports

#### bana_issue

##### `bana_issue.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `bana_issue.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `bana_issue` (Inferred) |

##### `bana_issue.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `bana_issue.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `bana_issue.loom_id`

Urdu help (app se): جس لوم کو بانا دیا گیا

|  |  |
|---|---|
| Maqsad | Loom jise bana milta hai |
| Input type | ref |
| Source | Needs Verification (list: running_looms) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['loom_id']`, doc_type `bana_issue` (Inferred) |

##### `bana_issue.beam_id`

Urdu help (app se): دو بیم والے لوم پر کون سا بیم

|  |  |
|---|---|
| Maqsad | Do-beam loom par kaunsa beam |
| Input type | ref |
| Source | Needs Verification (list: loom_beams) |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['beam_id']`, doc_type `bana_issue` (Inferred) |

##### `bana_issue.bana_lot_id`

Urdu help (app se): لوم کو دیا گیا بانے کا لاٹ

|  |  |
|---|---|
| Maqsad | Loom ko diya gaya bana yarn lot |
| Input type | ref |
| Source | Needs Verification (list: bana_lots) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['bana_lot_id']`, doc_type `bana_issue` (Inferred) |

##### `bana_issue.bana_lbs`

Urdu help (app se): لوم کو دیا گیا بانا، پاؤنڈ

|  |  |
|---|---|
| Maqsad | Loom ko diya gaya bana yarn, Pounds mein |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['bana_lbs']`, doc_type `bana_issue` (Inferred) |

#### beam_finish

##### `beam_finish.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | No |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `beam_finish.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | No |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `beam_finish.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | No |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `beam_finish.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | No |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `beam_finish.load_id`

Urdu help (app se): جو لوڈ شدہ بیم ختم ہو رہا ہے

|  |  |
|---|---|
| Maqsad | Khatam ki ja rahi beam loading |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `beam_finish.meters_left`

Urdu help (app se): بیم پر بچا ہوا تانا، میٹر میں

|  |  |
|---|---|
| Maqsad | Beam par baqi tana, meters mein |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `beam_finish.beam_end`

Urdu help (app se): بچے دھاگے کا کیا کریں: ضیاع یا دوبارہ استعمال

|  |  |
|---|---|
| Maqsad | Baqi yarn ka kya karein: waste ya reuse |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `beam_finish.last_than_crosses`

Urdu help (app se): آخری تھان اگلے بیم کے ساتھ اترے گا

|  |  |
|---|---|
| Maqsad | Aakhri than agle beam ke saath katega |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

#### beam_transfer

##### `beam_transfer.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `beam_transfer.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `beam_transfer` (Inferred) |

##### `beam_transfer.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `beam_transfer.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `beam_transfer.loom_id`

Urdu help (app se): جس لوم پر بیم اس وقت لگا ہے

|  |  |
|---|---|
| Maqsad | Beam abhi jis loom par hai |
| Input type | ref |
| Source | Needs Verification (list: running_looms) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['loom_id']`, doc_type `beam_transfer` (Inferred) |

##### `beam_transfer.beam_id`

Urdu help (app se): دو بیم والے لوم پر کون سا بیم

|  |  |
|---|---|
| Maqsad | Do-beam loom par kaunsa beam |
| Input type | ref |
| Source | Needs Verification (list: loom_beams) |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['beam_id']`, doc_type `beam_transfer` (Inferred) |

##### `beam_transfer.to_loom_id`

Urdu help (app se): بیم جس لوم پر منتقل ہوگا

|  |  |
|---|---|
| Maqsad | Loom jahan beam ja raha hai |
| Input type | ref |
| Source | Needs Verification (list: free_looms) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['to_loom_id']`, doc_type `beam_transfer` (Inferred) |

##### `beam_transfer.meters_left`

Urdu help (app se): منتقلی کے وقت بیم پر بچا تانا، میٹر

|  |  |
|---|---|
| Maqsad | Shift karte waqt beam par baqi tana |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `beam_transfer.move_reason`

Urdu help (app se): بیم منتقل کرنے کی وجہ

|  |  |
|---|---|
| Maqsad | Beam shift karne ki wajah |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['move_reason']`, doc_type `beam_transfer` (Inferred) |

#### cash_book

##### `cash_book.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Date of the line |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `cash_book.source`

Urdu help (app se): ادائیگی، وصولی، خرچ وغیرہ

|  |  |
|---|---|
| Maqsad | Payment, receipt, expense and so on |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `cash_book.reference`

Urdu help (app se): اندراج کا نمبر

|  |  |
|---|---|
| Maqsad | Number of the entry |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `cash_book.party_head`

Urdu help (app se): پارٹی، مد یا کاریگر

|  |  |
|---|---|
| Maqsad | Party, head or worker |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `cash_book.money_in`

Urdu help (app se): آئی ہوئی رقم

|  |  |
|---|---|
| Maqsad | Money received |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `cash_book.money_out`

Urdu help (app se): گئی ہوئی رقم

|  |  |
|---|---|
| Maqsad | Money paid |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `cash_book.balance`

Urdu help (app se): اس کے بعد بقایا

|  |  |
|---|---|
| Maqsad | Balance after the line |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

#### client_yarn_return

##### `client_yarn_return.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `client_yarn_return.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `client_yarn_return` (Inferred) |

##### `client_yarn_return.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `client_yarn_return.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `client_yarn_return.order_id`

Urdu help (app se): وہ جاب ورک آرڈر جس کے لیے دھاگہ آیا تھا

|  |  |
|---|---|
| Maqsad | Job Work Order jis ke liye yarn aaya tha |
| Input type | ref |
| Source | Needs Verification (list: job_orders) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['order_id']`, doc_type `client_yarn_return` (Inferred) |

##### `client_yarn_return.party_id`

Urdu help (app se): وہ گاہک جسے دھاگہ واپس جا رہا ہے

|  |  |
|---|---|
| Maqsad | Client jise yarn wapas jata hai |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `client_yarn_return.lot_id`

Urdu help (app se): گاہک کے دھاگے کی جو لاٹ واپس ہو رہی ہے

|  |  |
|---|---|
| Maqsad | Client ka yarn lot jo wapas ho raha hai |
| Input type | ref |
| Source | Needs Verification (list: client_lots) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['lot_id']`, doc_type `client_yarn_return` (Inferred) |

##### `client_yarn_return.lbs`

Urdu help (app se): واپس کیا گیا وزن (پاؤنڈ)

|  |  |
|---|---|
| Maqsad | Wapas kiya gaya wazan pounds mein |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['lbs']`, doc_type `client_yarn_return` (Inferred) |

##### `client_yarn_return.return_reason`

Urdu help (app se): دھاگہ واپس کرنے کی وجہ

|  |  |
|---|---|
| Maqsad | Yarn wapas jane ki wajah |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['return_reason']`, doc_type `client_yarn_return` (Inferred) |

##### `client_yarn_return.vehicle_no`

Urdu help (app se): دھاگہ لے جانے والی گاڑی

|  |  |
|---|---|
| Maqsad | Gari jo yarn le jati hai |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['vehicle_no']`, doc_type `client_yarn_return` (Inferred) |

#### dashboard

##### `dashboard.they_owe`

Urdu help (app se): خریداروں سے وصول کرنا ہے

|  |  |
|---|---|
| Maqsad | Total receivable |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `dashboard.we_owe`

Urdu help (app se): ہم نے پارٹیوں کو دینا ہے

|  |  |
|---|---|
| Maqsad | Total payable to parties |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `dashboard.due_this_week`

Urdu help (app se): سات دن میں ادا ہونے والے بل

|  |  |
|---|---|
| Maqsad | Bills to pay in 7 days |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `dashboard.overdue_buyers`

Urdu help (app se): آخری تاریخ گزرے بل

|  |  |
|---|---|
| Maqsad | Invoices past their due date |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `dashboard.cash_in_hand`

Urdu help (app se): نقد رقم

|  |  |
|---|---|
| Maqsad | Money in cash accounts |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `dashboard.bank_balance`

Urdu help (app se): بینک میں رقم

|  |  |
|---|---|
| Maqsad | Money in banks and wallets |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `dashboard.pending_cheques`

Urdu help (app se): وصول شدہ چیک جو کلیئر نہیں ہوئے

|  |  |
|---|---|
| Maqsad | Received cheques not cleared |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `dashboard.over_limit`

Urdu help (app se): کریڈٹ حد سے اوپر خریدار

|  |  |
|---|---|
| Maqsad | Buyers above their credit limit |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `dashboard.sales_month`

Urdu help (app se): اس مہینے کی فروخت

|  |  |
|---|---|
| Maqsad | Sales less returns this month |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `dashboard.expenses_month`

Urdu help (app se): خرچ، تنخواہ اور ٹھیکے کی اجرت

|  |  |
|---|---|
| Maqsad | Expenses, salaries and contract earnings |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `dashboard.meters_month`

Urdu help (app se): اس مہینے اتارے گئے میٹر

|  |  |
|---|---|
| Maqsad | Meters doffed this month |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `dashboard.cost_per_meter`

Urdu help (app se): اب تک فی میٹر لاگت

|  |  |
|---|---|
| Maqsad | Rough cost of one meter so far |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `dashboard.where_is`

Urdu help (app se): ہر مرحلے پر کپڑا

|  |  |
|---|---|
| Maqsad | Cloth at each stage |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `dashboard.too_long`

Urdu help (app se): پروسیسر کے پاس زیادہ دن سے کپڑا

|  |  |
|---|---|
| Maqsad | Cloth at processors beyond the alert days |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `dashboard.owed_workers`

Urdu help (app se): کاریگروں کو دینا ہے

|  |  |
|---|---|
| Maqsad | Net payable to workers |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `dashboard.advances_out`

Urdu help (app se): کاریگروں سے وصول کرنا ہے

|  |  |
|---|---|
| Maqsad | Total receivable from workers |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `dashboard.pending_boras`

Urdu help (app se): دھاگے والی لاٹیں

|  |  |
|---|---|
| Maqsad | Yarn lots with stock |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `dashboard.pending_sizings`

Urdu help (app se): سائزنگ جو پوری واپس نہیں آئی

|  |  |
|---|---|
| Maqsad | Sizing orders not fully back |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `dashboard.looms`

Urdu help (app se): لوموں کی حالت

|  |  |
|---|---|
| Maqsad | Looms by status |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `dashboard.unsold`

Urdu help (app se): پرانا نہ بکا کپڑا

|  |  |
|---|---|
| Maqsad | Cloth older than the set days |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `dashboard.awaiting_dispatch`

Urdu help (app se): بکا ہوا جو ابھی نہیں نکلا

|  |  |
|---|---|
| Maqsad | Sold and not yet left |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `dashboard.pending_exits`

Urdu help (app se): گیٹ پاس جو ابھی نہیں نکلے

|  |  |
|---|---|
| Maqsad | Gatepasses not yet left |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `dashboard.integrity_alerts`

Urdu help (app se): حساب جو نہیں ملتا

|  |  |
|---|---|
| Maqsad | Balances that do not add up |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `dashboard.approvals`

Urdu help (app se): منظوری کی منتظر درخواستیں

|  |  |
|---|---|
| Maqsad | Requests waiting for approval |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

#### debit_note

##### `debit_note.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | No |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `debit_note.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | No |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `debit_note.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | No |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `debit_note.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | No |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `debit_note.party_id`

Urdu help (app se): جس پارٹی پر کلیم ہے

|  |  |
|---|---|
| Maqsad | Party jis par claim hai |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `debit_note.amount`

Urdu help (app se): پارٹی سے کلیم کی گئی رقم

|  |  |
|---|---|
| Maqsad | Party se claim ki gayi raqam |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `debit_note.bill_id`

Urdu help (app se): جس بل سے کلیم کم ہوگا

|  |  |
|---|---|
| Maqsad | Bill jo claim se kam hota hai |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `debit_note.notes`

Urdu help (app se): کوئی بھی یادداشت جو رکھنی ہو

|  |  |
|---|---|
| Maqsad | Koi bhi note jo aap rakhna chahen |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

#### final_settlement

##### `final_settlement.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `final_settlement.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `final_settlement` (Inferred) |

##### `final_settlement.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `final_settlement.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `final_settlement.employee_id`

Urdu help (app se): جانے والا کاریگر

|  |  |
|---|---|
| Maqsad | Worker who is leaving |
| Input type | ref |
| Source | Needs Verification (list: employees) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['employee_id']`, doc_type `final_settlement` (Inferred) |

##### `final_settlement.paid_from`

Urdu help (app se): جس کھاتے سے رقم دی یا جمع ہو گی

|  |  |
|---|---|
| Maqsad | Account the money is paid from or received into |
| Input type | ref |
| Source | Needs Verification (list: accounts) |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['paid_from']`, doc_type `final_settlement` (Inferred) |

##### `final_settlement.notes`

Urdu help (app se): حساب سے متعلق نوٹ

|  |  |
|---|---|
| Maqsad | Note on the settlement |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['notes']`, doc_type `final_settlement` (Inferred) |

##### `final_settlement.month`

Urdu help (app se): جس مہینے کی تنخواہ کا حساب ہوا

|  |  |
|---|---|
| Maqsad | Salary month settled |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `final_settlement.working_days`

Urdu help (app se): مہینے کے کام کے دن

|  |  |
|---|---|
| Maqsad | Working days of a month |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `final_settlement.days_present`

Urdu help (app se): جانے کی تاریخ تک کام کے دن

|  |  |
|---|---|
| Maqsad | Days worked up to the leaving date |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['days_present']`, doc_type `final_settlement` (Inferred) |

##### `final_settlement.ot_hours`

Urdu help (app se): اوور ٹائم کے گھنٹے جن کی ادائیگی باقی ہے

|  |  |
|---|---|
| Maqsad | Overtime hours not yet paid |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['ot_hours']`, doc_type `final_settlement` (Inferred) |

##### `final_settlement.deduction_reason`

Urdu help (app se): کٹوتی کی وجہ

|  |  |
|---|---|
| Maqsad | Why money is deducted |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['deduction_reason']`, doc_type `final_settlement` (Inferred) |

##### `final_settlement.write_off`

Urdu help (app se): کاریگر کا باقی قرض مالک معاف کرے

|  |  |
|---|---|
| Maqsad | Owner writes off what is still receivable from the worker |
| Input type | check |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['write_off']`, doc_type `final_settlement` (Inferred) |

##### `final_settlement.write_off_reason`

Urdu help (app se): معاف کرنے کی وجہ

|  |  |
|---|---|
| Maqsad | Why it is written off |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['write_off_reason']`, doc_type `final_settlement` (Inferred) |

##### `final_settlement.monthly_salary`

Urdu help (app se): پورے مہینے کی تنخواہ

|  |  |
|---|---|
| Maqsad | Salary of a full month |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `final_settlement.earned_salary`

Urdu help (app se): جانے کی تاریخ تک کی تنخواہ

|  |  |
|---|---|
| Maqsad | Salary up to the leaving date |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `final_settlement.ot_amount`

Urdu help (app se): اوور ٹائم کی رقم

|  |  |
|---|---|
| Maqsad | Money for the overtime |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `final_settlement.bonus`

Urdu help (app se): جاتے وقت دی جانے والی اضافی رقم

|  |  |
|---|---|
| Maqsad | Extra money given on leaving |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['bonus']`, doc_type `final_settlement` (Inferred) |

##### `final_settlement.gross`

Urdu help (app se): تنخواہ، اوور ٹائم اور بونس ملا کر

|  |  |
|---|---|
| Maqsad | Salary, overtime and bonus together |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `final_settlement.other_deduction`

Urdu help (app se): وجہ کے ساتھ کاٹی گئی رقم

|  |  |
|---|---|
| Maqsad | Money taken off, with a reason |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['other_deduction']`, doc_type `final_settlement` (Inferred) |

##### `final_settlement.balance_before`

Urdu help (app se): اس اندراج سے پہلے کھاتے کا بقایا؛ منفی = کاریگر دیندار

|  |  |
|---|---|
| Maqsad | Ledger balance before this entry; minus = receivable from worker |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `final_settlement.advance_outstanding`

Urdu help (app se): پیشگی جو ابھی واپس نہیں ہوئی

|  |  |
|---|---|
| Maqsad | Advances not yet recovered |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `final_settlement.amount`

Urdu help (app se): اب کاریگر کو دی جانے والی رقم

|  |  |
|---|---|
| Maqsad | Money paid to the worker now |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `final_settlement.received`

Urdu help (app se): کاریگر جو رقم نقد واپس کرے

|  |  |
|---|---|
| Maqsad | Cash the worker pays back |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['received']`, doc_type `final_settlement` (Inferred) |

##### `final_settlement.written_off_amount`

Urdu help (app se): معاف کی گئی رقم

|  |  |
|---|---|
| Maqsad | Money forgiven |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `final_settlement.expense_head`

Urdu help (app se): معافی کی رقم کا خرچ کھاتہ

|  |  |
|---|---|
| Maqsad | Expense head that carries a write-off |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `final_settlement.balance_after`

Urdu help (app se): حساب کے بعد بقایا؛ 0 = حساب ختم

|  |  |
|---|---|
| Maqsad | Balance left after settling; 0 = closed |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

#### month_lock

##### `month_lock.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | No |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `month_lock.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | No |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `month_lock.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | No |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `month_lock.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | No |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `month_lock.month`

Urdu help (app se): لاک یا ان لاک کرنے کا مہینہ

|  |  |
|---|---|
| Maqsad | Month to lock or unlock |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `month_lock.locked`

Urdu help (app se): نشان = مہینے میں کوئی تبدیلی نہیں

|  |  |
|---|---|
| Maqsad | Ticked = no more changes in the month |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `month_lock.cost_per_meter`

Urdu help (app se): لاک کے وقت کورے کپڑے کی فی میٹر لاگت

|  |  |
|---|---|
| Maqsad | Grey cost per meter at the lock |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `month_lock.notes`

Urdu help (app se): نوٹ

|  |  |
|---|---|
| Maqsad | Notes |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

#### waste_sale

##### `waste_sale.doc_no`

Urdu help (app se): اس اندراج کا نمبر، ایپ خود دیتی ہے

|  |  |
|---|---|
| Maqsad | Is entry ka number, app khud deti hai |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `waste_sale.date`

Urdu help (app se): اندراج کی تاریخ

|  |  |
|---|---|
| Maqsad | Entry ki date |
| Input type | date |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['date']`, doc_type `waste_sale` (Inferred) |

##### `waste_sale.status`

Urdu help (app se): اندراج برقرار ہے یا منسوخ

|  |  |
|---|---|
| Maqsad | Entry active hai ya cancel ho chuki |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `waste_sale.created_by`

Urdu help (app se): جس صارف نے اندراج کیا

|  |  |
|---|---|
| Maqsad | Entry banane wala user |
| Input type | Needs Verification |
| Source | System khud banata hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `waste_sale.party_id`

Urdu help (app se): ویسٹ خریدنے والا

|  |  |
|---|---|
| Maqsad | Waste ka buyer |
| Input type | ref |
| Source | Needs Verification (list: parties) |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['party_id']`, doc_type `waste_sale` (Inferred) |

##### `waste_sale.weight`

Urdu help (app se): بیچا گیا ویسٹ، پاؤنڈ

|  |  |
|---|---|
| Maqsad | Becha gaya waste, Pounds mein |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['weight']`, doc_type `waste_sale` (Inferred) |

##### `waste_sale.rate`

Urdu help (app se): ایک پاؤنڈ ویسٹ کا ریٹ

|  |  |
|---|---|
| Maqsad | Ek Pound waste ki qeemat |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['rate']`, doc_type `waste_sale` (Inferred) |

##### `waste_sale.credit_days`

Urdu help (app se): خریدار کو ادائیگی کی مہلت، دن

|  |  |
|---|---|
| Maqsad | Buyer ko ada karne ke liye din |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | party_credit_days |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['credit_days']`, doc_type `waste_sale` (Inferred) |

##### `waste_sale.received_now`

Urdu help (app se): فروخت کے وقت وصول شدہ رقم

|  |  |
|---|---|
| Maqsad | Sale ke waqt mila paisa |
| Input type | number |
| Source | Needs Verification |
| Zaroori? | Yes |
| Default | zero |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['received_now']`, doc_type `waste_sale` (Inferred) |

##### `waste_sale.received_into`

Urdu help (app se): جس نقد یا بینک کھاتے میں رقم آئی

|  |  |
|---|---|
| Maqsad | Cash ya bank account jis mein paisa aaya |
| Input type | ref |
| Source | Needs Verification (list: accounts) |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['received_into']`, doc_type `waste_sale` (Inferred) |

##### `waste_sale.vehicle_no`

Urdu help (app se): مال لانے یا لے جانے والی گاڑی کا نمبر

|  |  |
|---|---|
| Maqsad | Maal laane wali gari ka number |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['vehicle_no']`, doc_type `waste_sale` (Inferred) |

##### `waste_sale.notes`

Urdu help (app se): کوئی بھی یادداشت جو رکھنی ہو

|  |  |
|---|---|
| Maqsad | Koi bhi note jo aap rakhna chahen |
| Input type | text |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | `document.data['notes']`, doc_type `waste_sale` (Inferred) |

##### `waste_sale.amount`

Urdu help (app se): فروخت کی رقم

|  |  |
|---|---|
| Maqsad | Sale ki raqam |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Weight × fi Pound rate |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `waste_sale.due_date`

Urdu help (app se): ادائیگی کی آخری تاریخ

|  |  |
|---|---|
| Maqsad | Ada karne ki aakhri date |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | No |
| Default | — |
| Editable | No |
| Options | — |
| Formula | Bill date jama credit days |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `waste_sale.gatepass_no`

Urdu help (app se): گیٹ پاس: فروخت شدہ مال کے گاڑی میں فیکٹری سے نکلنے کا ریکارڈ

|  |  |
|---|---|
| Maqsad | Factory se gari mein bahar jane wale beche maal ka record |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | No |
| Default | — |
| Editable | Needs Verification |
| Options | — |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

#### waste_stock

##### `waste_stock.label`

Urdu help (app se): ویسٹ کی قسم

|  |  |
|---|---|
| Maqsad | Waste ki qism |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `waste_stock.in_lbs`

Urdu help (app se): ویسٹ میں آئے پاؤنڈ

|  |  |
|---|---|
| Maqsad | Waste mein aaye Pounds |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `waste_stock.sold`

Urdu help (app se): بیچے گئے پاؤنڈ

|  |  |
|---|---|
| Maqsad | Beche gaye Pounds |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `waste_stock.disposed`

Urdu help (app se): نکالا گیا ویسٹ

|  |  |
|---|---|
| Maqsad | Nikala gaya waste |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `waste_stock.adjusted`

Urdu help (app se): اسٹاک ایڈجسٹمنٹ سے بدلی گئی مقدار

|  |  |
|---|---|
| Maqsad | Stock adjustments se badli quantity |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `waste_stock.balance`

Urdu help (app se): اس وقت موجود ویسٹ، پاؤنڈ

|  |  |
|---|---|
| Maqsad | Abhi maujood waste Pounds |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | No |
| Options | Needs Verification |
| Formula | Stock movements ka total |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

#### worker_earning

##### `worker_earning.entry_date`

Urdu help (app se): کمائی کی تاریخ

|  |  |
|---|---|
| Maqsad | Date the money was earned |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `worker_earning.employee_id`

Urdu help (app se): کمانے والا کاریگر

|  |  |
|---|---|
| Maqsad | Worker who earned it |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `worker_earning.source`

Urdu help (app se): کمائی کس اندراج سے آئی

|  |  |
|---|---|
| Maqsad | Entry the earning came from |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `worker_earning.quality_id`

Urdu help (app se): کام کے کپڑے کی کوالٹی

|  |  |
|---|---|
| Maqsad | Cloth quality of the work |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `worker_earning.grade`

Urdu help (app se): تھان کا گریڈ

|  |  |
|---|---|
| Maqsad | Grade of the than |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `worker_earning.quantity`

Urdu help (app se): جتنے میٹر، بیم یا دن کی اجرت

|  |  |
|---|---|
| Maqsad | Meters, beams or days paid for |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `worker_earning.rate`

Urdu help (app se): کمائی کے وقت لگنے والا ریٹ

|  |  |
|---|---|
| Maqsad | Rate used when it was earned |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `worker_earning.amount`

Urdu help (app se): کمائی یا تبدیلی کی رقم

|  |  |
|---|---|
| Maqsad | Rupees earned or adjusted |
| Input type | Calc |
| Source | Calculate hota hai |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | No |
| Options | Needs Verification |
| Formula | Than meters × share × rate |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |

##### `worker_earning.paid_on`

Urdu help (app se): کس ادائیگی سے یہ کمائی ادا ہوئی، پرانی کمائی پہلے

|  |  |
|---|---|
| Maqsad | Payment that covered this earning, oldest earnings first |
| Input type | Needs Verification |
| Source | Needs Verification |
| Zaroori? | Needs Verification |
| Default | — |
| Editable | Needs Verification |
| Options | Needs Verification |
| Formula | — |
| Kahan use hota hai | — |
| Database mapping | Needs Verification |


## B. Roles and Permissions

| Role | Key | Actions |
|---|---|---|
| owner | dashboard | view |
| owner | dashboard.money_cards | view |
| owner | dashboard.cost_cards | view |
| owner | operations.bora_entry | view, add, edit, cancel |
| owner | operations.purchase_return | view, add, edit, cancel |
| owner | operations.sizing_input | view, add, edit, cancel |
| owner | operations.sizing_output | view, add, edit, cancel |
| owner | operations.direct_beam_receipt | view, add, edit, cancel |
| owner | operations.beam_loading | view, add, edit, cancel |
| owner | operations.daily_production | view, add, edit, cancel |
| owner | operations.doffing | view, add, edit, cancel |
| owner | operations.loom_status | view, add, edit, cancel |
| owner | operations.job_work_orders | view, add, edit, cancel |
| owner | processing.process_issue | view, add, edit, cancel |
| owner | processing.process_receipt | view, add, edit, cancel |
| owner | processing.inhouse_packing | view, add, edit, cancel |
| owner | processing.unpack | view, add, edit, cancel |
| owner | processing.processor_stock | view, add, edit, cancel |
| owner | inventory.stock_summary | view |
| owner | inventory.yarn_stock | view |
| owner | inventory.beam_stock | view |
| owner | inventory.grey_cloth_stock | view |
| owner | inventory.movement_history | view |
| owner | inventory.than_tools | view, add, edit, cancel |
| owner | inventory.yarn_use_change | view, add, edit, cancel |
| owner | inventory.stock_adjustment | view, add, edit, cancel |
| owner | inventory.opening_stock | view, add, edit, cancel |
| owner | inventory.waste | view, add, edit, cancel |
| owner | sales.invoice | view, add, edit, cancel |
| owner | sales.return | view, add, edit, cancel |
| owner | sales.job_work_delivery | view, add, edit, cancel |
| owner | sales.other_sales | view, add, edit, cancel |
| owner | sales.dispatch_gatepass | view, add, edit, cancel |
| owner | finance.payables | view, add, edit, cancel |
| owner | finance.receivables | view |
| owner | finance.party_ledger | view |
| owner | finance.make_payment | view, add, edit, cancel |
| owner | finance.receive_payment | view, add, edit, cancel |
| owner | masters.employees | view, add, edit |
| owner | payroll.earnings | view, add, edit, cancel |
| owner | payroll.advances | view, add, edit, cancel |
| owner | payroll.salary_sheet | view, add, edit, cancel |
| owner | payroll.contract_sheet | view, add, edit, cancel |
| owner | payroll.pay_worker | view, add, edit, cancel |
| owner | payroll.worker_ledger | view, add, edit, cancel |
| owner | payroll.rate_card | view, add, edit |
| owner | masters.parties | view, add, edit |
| owner | masters.qualities | view, add, edit |
| owner | masters.looms | view, add, edit |
| owner | masters.process_types | view, add, edit |
| owner | masters.credit_limits | edit |
| owner | reports.production | view |
| owner | reports.stock | view |
| owner | reports.wastage | view |
| owner | reports.processing | view |
| owner | reports.finance | view |
| owner | reports.payroll | view |
| owner | reports.cost_profit | view |
| owner | admin.users | view, add, edit |
| owner | admin.roles | view, add, edit |
| owner | admin.field_visibility | view, add, edit |
| owner | admin.feature_control | view, add, edit |
| owner | admin.field_help | view, add, edit |
| owner | admin.settings | view, add, edit |
| owner | admin.audit_log | view |
| owner | admin.integrity_check | view |
| owner | finance.cheque_register | view, add, edit |
| owner | finance.payment_invoices | view, add, edit, cancel |
| owner | finance.payment_approval | view, edit |
| owner | finance.cash_bank_book | view, add, edit, cancel |
| owner | finance.daily_expenses | view, add, edit, cancel |
| owner | finance.cost_sheet | view, add |
| owner | finance.payables | view, add, edit, cancel |
| owner | finance.manual_ledger | view, add, edit, cancel |
| owner | masters.expense_heads | view, add, edit |
| owner | masters.accounts | view, add, edit |
| owner | sales.gatepass_register | view |
| owner | payroll.attendance | view, add, edit, cancel |
| owner | masters.lists | view, add, edit |
| manager | dashboard | view |
| manager | dashboard.money_cards | none |
| manager | dashboard.cost_cards | none |
| manager | operations.bora_entry | view, add |
| manager | operations.purchase_return | view, add |
| manager | operations.sizing_input | view, add |
| manager | operations.sizing_output | view, add |
| manager | operations.direct_beam_receipt | view, add |
| manager | operations.beam_loading | view, add |
| manager | operations.daily_production | view, add |
| manager | operations.doffing | view, add |
| manager | operations.loom_status | view, add |
| manager | operations.job_work_orders | view, add |
| manager | processing.process_issue | view, add |
| manager | processing.process_receipt | view, add |
| manager | processing.inhouse_packing | view, add |
| manager | processing.unpack | view, add |
| manager | processing.processor_stock | view, add |
| manager | inventory.stock_summary | view |
| manager | inventory.yarn_stock | view |
| manager | inventory.beam_stock | view |
| manager | inventory.grey_cloth_stock | view |
| manager | inventory.movement_history | view |
| manager | inventory.than_tools | view, add |
| manager | inventory.yarn_use_change | view, add |
| manager | inventory.stock_adjustment | none |
| manager | inventory.opening_stock | none |
| manager | inventory.waste | view, add |
| manager | sales.invoice | view, add |
| manager | sales.return | view, add |
| manager | sales.job_work_delivery | view, add |
| manager | sales.other_sales | view, add |
| manager | sales.dispatch_gatepass | view, add |
| manager | finance.payables | none |
| manager | finance.receivables | none |
| manager | finance.party_ledger | none |
| manager | finance.make_payment | none |
| manager | finance.receive_payment | none |
| manager | masters.employees | view |
| manager | payroll.earnings | none |
| manager | payroll.advances | none |
| manager | payroll.salary_sheet | none |
| manager | payroll.contract_sheet | none |
| manager | payroll.pay_worker | none |
| manager | payroll.worker_ledger | none |
| manager | payroll.rate_card | none |
| manager | masters.parties | view, add |
| manager | masters.qualities | view, add |
| manager | masters.looms | view, add |
| manager | masters.process_types | view, add |
| manager | masters.credit_limits | none |
| manager | reports.production | view |
| manager | reports.stock | view |
| manager | reports.wastage | view |
| manager | reports.processing | view |
| manager | reports.finance | none |
| manager | reports.payroll | none |
| manager | reports.cost_profit | none |
| manager | admin.users | none |
| manager | admin.roles | none |
| manager | admin.field_visibility | none |
| manager | admin.feature_control | none |
| manager | admin.field_help | none |
| manager | admin.settings | none |
| manager | admin.audit_log | none |
| manager | admin.integrity_check | none |
| manager | finance.cheque_register | view |
| manager | finance.payment_invoices | view, add |
| manager | finance.payment_approval | none |
| manager | finance.cash_bank_book | none |
| manager | finance.daily_expenses | view, add |
| manager | finance.cost_sheet | none |
| manager | finance.payables | none |
| manager | finance.manual_ledger | none |
| manager | masters.expense_heads | none |
| manager | masters.accounts | none |
| manager | sales.gatepass_register | none |
| manager | payroll.attendance | none |
| manager | masters.lists | none |
| accountant | dashboard | view |
| accountant | dashboard.money_cards | view |
| accountant | dashboard.cost_cards | view |
| accountant | operations.bora_entry | view |
| accountant | operations.purchase_return | view |
| accountant | operations.sizing_input | view |
| accountant | operations.sizing_output | view |
| accountant | operations.direct_beam_receipt | view |
| accountant | operations.beam_loading | view |
| accountant | operations.daily_production | view |
| accountant | operations.doffing | view |
| accountant | operations.loom_status | view |
| accountant | operations.job_work_orders | view |
| accountant | processing.process_issue | view |
| accountant | processing.process_receipt | view |
| accountant | processing.inhouse_packing | view |
| accountant | processing.unpack | view |
| accountant | processing.processor_stock | view |
| accountant | inventory.stock_summary | view |
| accountant | inventory.yarn_stock | view |
| accountant | inventory.beam_stock | view |
| accountant | inventory.grey_cloth_stock | view |
| accountant | inventory.movement_history | view |
| accountant | inventory.than_tools | view |
| accountant | inventory.yarn_use_change | view |
| accountant | inventory.stock_adjustment | view |
| accountant | inventory.opening_stock | view |
| accountant | inventory.waste | view, add, edit |
| accountant | sales.invoice | view |
| accountant | sales.return | view |
| accountant | sales.job_work_delivery | view |
| accountant | sales.other_sales | view |
| accountant | sales.dispatch_gatepass | view |
| accountant | finance.payables | view, add, edit, cancel |
| accountant | finance.receivables | view |
| accountant | finance.party_ledger | view |
| accountant | finance.make_payment | view, add, edit |
| accountant | finance.receive_payment | view, add, edit |
| accountant | masters.employees | view, add, edit |
| accountant | payroll.earnings | view, add, edit |
| accountant | payroll.advances | view, add, edit |
| accountant | payroll.salary_sheet | view, add, edit |
| accountant | payroll.contract_sheet | view, add, edit |
| accountant | payroll.pay_worker | view, add, edit |
| accountant | payroll.worker_ledger | view, add, edit |
| accountant | payroll.rate_card | view |
| accountant | masters.parties | view |
| accountant | masters.qualities | view |
| accountant | masters.looms | view |
| accountant | masters.process_types | view |
| accountant | masters.credit_limits | none |
| accountant | reports.production | view |
| accountant | reports.stock | view |
| accountant | reports.wastage | view |
| accountant | reports.processing | view |
| accountant | reports.finance | view |
| accountant | reports.payroll | view |
| accountant | reports.cost_profit | view |
| accountant | admin.users | none |
| accountant | admin.roles | none |
| accountant | admin.field_visibility | none |
| accountant | admin.feature_control | none |
| accountant | admin.field_help | none |
| accountant | admin.settings | none |
| accountant | admin.audit_log | view |
| accountant | admin.integrity_check | view |
| accountant | finance.cheque_register | view, add, edit |
| accountant | finance.payment_invoices | view, add, edit |
| accountant | finance.payment_approval | none |
| accountant | finance.cash_bank_book | view, add, edit, cancel |
| accountant | finance.daily_expenses | view, add, edit |
| accountant | finance.cost_sheet | view |
| accountant | finance.payables | view, add, edit, cancel |
| accountant | finance.manual_ledger | view, add |
| accountant | masters.expense_heads | view, add, edit |
| accountant | masters.accounts | view, add, edit |
| accountant | sales.gatepass_register | none |
| accountant | payroll.attendance | none |
| accountant | masters.lists | none |
| viewer | dashboard | view |
| viewer | dashboard.money_cards | none |
| viewer | dashboard.cost_cards | none |
| viewer | operations.bora_entry | view |
| viewer | operations.purchase_return | view |
| viewer | operations.sizing_input | view |
| viewer | operations.sizing_output | view |
| viewer | operations.direct_beam_receipt | view |
| viewer | operations.beam_loading | view |
| viewer | operations.daily_production | view |
| viewer | operations.doffing | view |
| viewer | operations.loom_status | view |
| viewer | operations.job_work_orders | view |
| viewer | processing.process_issue | view |
| viewer | processing.process_receipt | view |
| viewer | processing.inhouse_packing | view |
| viewer | processing.unpack | view |
| viewer | processing.processor_stock | view |
| viewer | inventory.stock_summary | view |
| viewer | inventory.yarn_stock | view |
| viewer | inventory.beam_stock | view |
| viewer | inventory.grey_cloth_stock | view |
| viewer | inventory.movement_history | view |
| viewer | inventory.than_tools | none |
| viewer | inventory.yarn_use_change | none |
| viewer | inventory.stock_adjustment | none |
| viewer | inventory.opening_stock | none |
| viewer | inventory.waste | view |
| viewer | sales.invoice | view |
| viewer | sales.return | view |
| viewer | sales.job_work_delivery | view |
| viewer | sales.other_sales | view |
| viewer | sales.dispatch_gatepass | view |
| viewer | finance.payables | none |
| viewer | finance.receivables | none |
| viewer | finance.party_ledger | none |
| viewer | finance.make_payment | none |
| viewer | finance.receive_payment | none |
| viewer | masters.employees | none |
| viewer | payroll.earnings | none |
| viewer | payroll.advances | none |
| viewer | payroll.salary_sheet | none |
| viewer | payroll.contract_sheet | none |
| viewer | payroll.pay_worker | none |
| viewer | payroll.worker_ledger | none |
| viewer | payroll.rate_card | none |
| viewer | masters.parties | view |
| viewer | masters.qualities | view |
| viewer | masters.looms | view |
| viewer | masters.process_types | view |
| viewer | masters.credit_limits | none |
| viewer | reports.production | view |
| viewer | reports.stock | view |
| viewer | reports.wastage | view |
| viewer | reports.processing | view |
| viewer | reports.finance | none |
| viewer | reports.payroll | none |
| viewer | reports.cost_profit | none |
| viewer | admin.users | none |
| viewer | admin.roles | none |
| viewer | admin.field_visibility | none |
| viewer | admin.feature_control | none |
| viewer | admin.field_help | none |
| viewer | admin.settings | none |
| viewer | admin.audit_log | none |
| viewer | admin.integrity_check | none |
| viewer | finance.cheque_register | view |
| viewer | finance.payment_invoices | none |
| viewer | finance.payment_approval | none |
| viewer | finance.cash_bank_book | none |
| viewer | finance.daily_expenses | view |
| viewer | finance.cost_sheet | none |
| viewer | finance.payables | none |
| viewer | finance.manual_ledger | none |
| viewer | masters.expense_heads | none |
| viewer | masters.accounts | none |
| viewer | sales.gatepass_register | none |
| viewer | payroll.attendance | none |
| viewer | masters.lists | none |


## C. Feature switches

| Switch | Name | Description | When off |
|---|---|---|---|
| waste_tracking | Waste tracking | Waste goes into Waste Stock; you decide to sell, reuse, give away, write off or return it. | Wastage is still calculated and recorded, then written off automatically at the same moment with reason “Waste tracking off”. No waste stock builds up. Existing waste stock stays visible until disposed. |
| dispatch_gatepass | Dispatch Gatepass | Sold goods stay “Sold, awaiting dispatch” until a gatepass marks the vehicle as left. | Goods are treated as dispatched when the invoice is saved. |
| processing | Processing (printing / packing) | Processing module, with printed and packed stock and sales. | Only grey cloth sales. |
| in_house_packing | In-house Packing | One-step packing entry without a party. | Packing only through Send / Receive with a packing party. |
| job_work | Job work | Weaving for clients: Owner field, Job Work Orders and Conversion Bills. | Owner is hidden and always “Own”. |
| direct_beam_receipt | Direct Beam Receipt | Beams received without a Sizing Input. | Beams only from Sizing Output. |
| contract_pay | Contract pay | Rate Card, Contract Earnings and Contract Pay Sheet. | Only salary workers. |
| attendance_register | Attendance register | Daily present / absent for salary workers. | Days Present is typed on the Salary Sheet. |
| daily_production | Daily Production entry | One row per loom per shift, with efficiency and bana issue per shift. | Doffing is the only production entry. Bana is issued with Bana Issue to Loom, efficiency reports are hidden, and contract earnings are split between shift weavers by manual % at doffing. |
| pick_counter | Pick counter | Meters can be calculated from the loom counter. | Meters are typed. |
| than_weight_check | Than weight / GSM check | Weight and GSM fields at doffing. | The fields are hidden. |
| cheques | Cheques | Cheque mode, Cheque Register and post-dated cheque tracking. | Cheque mode is hidden. |
| credit_limits | Credit limits | Warn or block a sale above the party's credit limit. | No credit check. |
| month_lock | Month lock | The Owner can lock months. | Months stay open. Edits are still audited. |
| minimum_wage_check | Minimum wage check | Warns on low contract earnings. | No warning. |
| multi_unit_packed | Multi-unit packed goods | Packed goods in pieces, packs, cartons and bales. | Packed goods are counted in pieces only. |
| weaving_checks | Weaving entry warnings | Asks before saving when one weaving step does not agree with another: loom width, beam ends and weight, weft yarn type, meters against stops, repairs or Daily Production, and unwoven beams. | No question is asked. |
| payment_authorization | Payment authorization | Money is paid only against a printed invoice, signed by the owner and approved in the app. | Payments are saved without an invoice. |
| legacy_gatepasses | Inward, sizing and hand-made gatepasses | Old gatepasses for inward goods, sizing and hand-made passes. | No new gatepass of these kinds. Saved ones stay readable and can be cancelled. |
| legacy_waste_sale | Waste Sale | The old Waste Sale entry. | No new Waste Sale. Saved ones stay readable and can be cancelled. |
| legacy_production_pay | Weaver pay from Daily Production | Weaver pay taken from Daily Production. | Contract earnings come from Doffing. Saved records stay readable. |
| legacy_b_grade | B-grade deduction | Pay deduction for B-grade cloth. | No B-grade deduction. Saved records stay readable. |
| legacy_bana_posting | Bana wastage at entry or at doffing | Post bana wastage at production entry or at doffing. | Bana wastage is judged per beam at Beam Finished. Saved records stay readable. |
| legacy_client_beams | Client beams on Sizing Output | The old Client beams tab on Sizing Output. | Client beams are entered on Direct Beam Receipt. Saved ones stay readable and can be cancelled. |


## D. Database (local SQLite)

### account

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | yes | yes | — |
| name | TEXT | yes | — | — |
| type | TEXT | yes | — | — |
| opening_balance | DECTEXT | yes | — | — |
| opening_date | TEXT | yes | — | — |
| active | INTEGER | yes | — | — |
| version | INTEGER | yes | — | — |
| sync_state | TEXT | yes | — | — |
| bank | TEXT | — | — | — |
| account_no | TEXT | — | — | — |
| iban | TEXT | — | — | — |

### app_setting

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| key | TEXT | yes | yes | — |
| value | TEXT | yes | — | — |

### attachment

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | yes | yes | — |
| owner_entity | TEXT | yes | — | — |
| owner_id | TEXT | yes | — | — |
| sha256 | TEXT | yes | — | — |
| local_path | TEXT | yes | — | — |
| remote_path | TEXT | — | — | — |
| byte_size | INTEGER | yes | — | — |
| status | TEXT | yes | — | — |
| created_at | TEXT | yes | — | — |
| author_id | TEXT | — | — | — |
| last_error | TEXT | — | — | — |

### audit_log

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | INTEGER | — | yes | — |
| at_local | TEXT | yes | — | — |
| user_id | TEXT | — | — | — |
| action | TEXT | yes | — | — |
| entity | TEXT | yes | — | — |
| entity_id | TEXT | yes | — | — |
| detail | TEXT | yes | — | — |

### bill

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | yes | yes | — |
| direction | TEXT | yes | — | — |
| party_id | TEXT | yes | — | — |
| bill_no | TEXT | yes | — | — |
| bill_date | TEXT | yes | — | — |
| due_date | TEXT | yes | — | — |
| total | DECTEXT | yes | — | — |
| source_type | TEXT | yes | — | — |
| source_id | TEXT | yes | — | — |
| source_no | TEXT | yes | — | — |
| source_version | INTEGER | yes | — | — |
| created_by | TEXT | — | — | — |
| created_at | TEXT | yes | — | — |
| client_doc_id | TEXT | — | — | — |

### bill_allocation

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | yes | yes | — |
| bill_id | TEXT | yes | — | — |
| amount | DECTEXT | yes | — | — |
| entry_date | TEXT | yes | — | — |
| source_type | TEXT | yes | — | — |
| source_id | TEXT | yes | — | — |
| source_no | TEXT | yes | — | — |
| source_version | INTEGER | yes | — | — |
| reverses_id | TEXT | — | — | — |
| created_by | TEXT | — | — | — |
| created_at | TEXT | yes | — | — |
| client_doc_id | TEXT | — | — | — |

### bill_void

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | yes | yes | — |
| bill_id | TEXT | yes | — | — |
| void_date | TEXT | yes | — | — |
| reason | TEXT | yes | — | — |
| created_by | TEXT | — | — | — |
| created_at | TEXT | yes | — | — |
| client_doc_id | TEXT | — | — | — |

### cash_line

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | yes | yes | — |
| entry_date | TEXT | yes | — | — |
| account_id | TEXT | yes | — | — |
| money_in | DECTEXT | yes | — | — |
| money_out | DECTEXT | yes | — | — |
| party_id | TEXT | — | — | — |
| source_type | TEXT | yes | — | — |
| source_id | TEXT | yes | — | — |
| source_no | TEXT | yes | — | — |
| source_version | INTEGER | yes | — | — |
| reverses_id | TEXT | — | — | — |
| created_by | TEXT | — | — | — |
| created_at | TEXT | yes | — | — |
| client_doc_id | TEXT | — | — | — |

### confirmed_line

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | yes | yes | — |

### design

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | — | yes | — |
| design_no | TEXT | yes | — | — |
| name | TEXT | yes | — | — |
| process_type_id | TEXT | yes | — | — |
| colour_ways | TEXT | yes | — | — |
| standard_rate | DECTEXT | — | — | — |
| active | INTEGER | yes | — | — |
| version | INTEGER | yes | — | — |
| sync_state | TEXT | yes | — | — |
| created_at | TEXT | — | — | — |
| updated_at | TEXT | — | — | — |

### device

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | yes | yes | — |
| created_at | TEXT | yes | — | — |

### document

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | yes | yes | — |
| doc_type | TEXT | yes | — | — |
| doc_no | TEXT | yes | — | — |
| doc_date | TEXT | yes | — | — |
| party_id | TEXT | — | — | — |
| data | TEXT | yes | — | — |
| uses | TEXT | yes | — | — |
| creates | TEXT | yes | — | — |
| parent_id | TEXT | — | — | — |
| status | TEXT | yes | — | — |
| cancel_reason | TEXT | — | — | — |
| version | INTEGER | yes | — | — |
| sync_state | TEXT | yes | — | — |
| created_by | TEXT | — | — | — |
| created_at | TEXT | yes | — | — |
| updated_at | TEXT | yes | — | — |
| approval_kind | TEXT | — | — | — |
| decided_by | TEXT | — | — | — |
| decided_at | TEXT | — | — | — |
| decision_reason | TEXT | — | — | — |
| updated_by_name | TEXT | — | — | — |

### employee

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | — | yes | — |
| employee_code | TEXT | — | — | — |
| name | TEXT | yes | — | — |
| father_name | TEXT | — | — | — |
| cnic | TEXT | — | — | — |
| phone | TEXT | — | — | — |
| address | TEXT | — | — | — |
| job | TEXT | yes | — | — |
| pay_type | TEXT | — | — | — |
| joining_date | TEXT | — | — | — |
| leaving_date | TEXT | — | — | — |
| linked_user_id | TEXT | — | — | — |
| active | INTEGER | yes | — | — |
| version | INTEGER | yes | — | — |
| sync_state | TEXT | yes | — | — |
| created_at | TEXT | — | — | — |
| updated_at | TEXT | — | — | — |

### employee_pay

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | — | yes | — |
| rate | DECTEXT | — | — | — |
| working_days | INTEGER | — | — | — |
| ot_factor | DECTEXT | — | — | — |
| contract_basis | TEXT | — | — | — |
| rate_override | DECTEXT | — | — | — |
| pay_cycle | TEXT | — | — | — |
| opening_balance | DECTEXT | — | — | — |
| opening_date | TEXT | — | — | — |
| pay_history | TEXT | yes | — | — |

### expense_head

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | — | yes | — |
| name | TEXT | yes | — | — |
| cost_group | TEXT | yes | — | — |
| include_in_cost | INTEGER | yes | — | — |
| active | INTEGER | yes | — | — |
| version | INTEGER | yes | — | — |
| sync_state | TEXT | yes | — | — |
| created_at | TEXT | — | — | — |
| updated_at | TEXT | — | — | — |

### feature_switch

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| key | TEXT | yes | yes | — |
| enabled | INTEGER | yes | — | — |
| version | INTEGER | yes | — | — |
| sync_state | TEXT | yes | — | — |
| updated_at | TEXT | yes | — | — |

### field_help

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| seq | INTEGER | — | yes | — |
| field_key | TEXT | yes | — | — |
| version | INTEGER | yes | — | — |
| english | TEXT | — | — | — |
| urdu | TEXT | — | — | — |
| example | TEXT | — | — | — |
| used_in | TEXT | — | — | — |
| updated_by | TEXT | — | — | — |
| sync_state | TEXT | yes | — | — |
| updated_at | TEXT | yes | — | — |

### field_rule

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | yes | yes | — |
| field_key | TEXT | yes | — | — |
| role | TEXT | — | — | — |
| user_id | TEXT | — | — | — |
| level | TEXT | — | — | — |
| version | INTEGER | yes | — | — |
| sync_state | TEXT | yes | — | — |
| updated_at | TEXT | yes | — | — |

### flag_cache

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| user_id | TEXT | yes | yes | session_profile.user_id |
| flag | TEXT | yes | yes | — |

### gatepass

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | yes | yes | — |
| gatepass_no | TEXT | yes | — | — |
| direction | TEXT | yes | — | — |
| pass_date | TEXT | yes | — | — |
| pass_time | TEXT | — | — | — |
| party_id | TEXT | — | — | — |
| source_type | TEXT | — | — | — |
| source_id | TEXT | — | — | — |
| source_no | TEXT | — | — | — |
| items | TEXT | — | — | — |
| package_count | TEXT | — | — | — |
| quantity | DECTEXT | — | — | — |
| unit | TEXT | — | — | — |
| vehicle_no | TEXT | — | — | — |
| driver_name | TEXT | — | — | — |
| driver_phone | TEXT | — | — | — |
| returnable | INTEGER | yes | — | — |
| created_by | TEXT | — | — | — |
| created_at | TEXT | yes | — | — |
| client_doc_id | TEXT | — | — | — |

### gatepass_event

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | yes | yes | — |
| gatepass_id | TEXT | yes | — | — |
| kind | TEXT | yes | — | — |
| at | TEXT | yes | — | — |
| source_id | TEXT | — | — | — |
| reason | TEXT | — | — | — |
| created_by | TEXT | — | — | — |
| created_at | TEXT | yes | — | — |
| client_doc_id | TEXT | — | — | — |

### integrity_run

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | — | yes | — |
| run_at | TEXT | yes | — | — |
| origin | TEXT | yes | — | — |
| run_by | TEXT | — | — | — |
| passed | INTEGER | yes | — | — |
| results | TEXT | yes | — | — |
| change_id | INTEGER | yes | — | — |

### ledger_line

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | yes | yes | — |
| entry_date | TEXT | yes | — | — |
| party_id | TEXT | yes | — | — |
| debit | DECTEXT | yes | — | — |
| credit | DECTEXT | yes | — | — |
| source_type | TEXT | yes | — | — |
| source_id | TEXT | yes | — | — |
| source_no | TEXT | yes | — | — |
| source_version | INTEGER | yes | — | — |
| reverses_id | TEXT | — | — | — |
| created_by | TEXT | — | — | — |
| created_at | TEXT | yes | — | — |
| client_doc_id | TEXT | — | — | — |

### list_item

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | — | yes | — |
| kind | TEXT | yes | — | — |
| code | TEXT | yes | — | — |
| name | TEXT | yes | — | — |
| hours | DECTEXT | — | — | — |
| sale_rate_pct | DECTEXT | — | — | — |
| disposal_action | TEXT | — | — | — |
| sort_no | INTEGER | yes | — | — |
| active | INTEGER | yes | — | — |
| version | INTEGER | yes | — | — |
| sync_state | TEXT | yes | — | — |
| created_at | TEXT | — | — | — |
| updated_at | TEXT | — | — | — |

### loom

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | — | yes | — |
| loom_no | TEXT | yes | — | — |
| loom_type | TEXT | yes | — | — |
| width_in | DECTEXT | yes | — | — |
| rpm | DECTEXT | yes | — | — |
| hall | TEXT | — | — | — |
| default_weaver_id | TEXT | — | — | — |
| efficiency_target | DECTEXT | — | — | — |
| active | INTEGER | yes | — | — |
| version | INTEGER | yes | — | — |
| sync_state | TEXT | yes | — | — |
| created_at | TEXT | — | — | — |
| updated_at | TEXT | — | — | — |
| double_beam | INTEGER | yes | — | — |
| weavers | TEXT | — | — | — |

### month_lock

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| month | TEXT | yes | yes | — |
| locked | INTEGER | yes | — | — |

### number_counter

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| doc_type | TEXT | yes | yes | — |
| code | TEXT | yes | yes | — |
| period | TEXT | yes | yes | — |
| last | INTEGER | yes | — | — |

### outbox

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| seq | INTEGER | — | yes | — |
| client_doc_id | TEXT | yes | — | — |
| rpc | TEXT | yes | — | — |
| entity | TEXT | yes | — | — |
| entity_id | TEXT | yes | — | — |
| payload | TEXT | yes | — | — |
| status | TEXT | yes | — | — |
| attempts | INTEGER | yes | — | — |
| next_attempt_at | TEXT | — | — | — |
| last_error | TEXT | — | — | — |
| server_result | TEXT | — | — | — |
| created_at | TEXT | yes | — | — |
| done_at | TEXT | — | — | — |
| author_id | TEXT | — | — | — |
| depends_on | TEXT | yes | — | — |
| resolved_at | TEXT | — | — | — |
| resolved_by | TEXT | — | — | — |
| resolution_reason | TEXT | — | — | — |
| replaced_by | TEXT | — | — | — |
| approved_by | TEXT | — | — | — |
| approval_reason | TEXT | — | — | — |

### packing_spec

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | — | yes | — |
| name | TEXT | yes | — | — |
| piece_length_m | DECTEXT | yes | — | — |
| pieces_per_pack | INTEGER | yes | — | — |
| packs_per_carton | INTEGER | — | — | — |
| material_cost_per_piece | DECTEXT | — | — | — |
| active | INTEGER | yes | — | — |
| version | INTEGER | yes | — | — |
| sync_state | TEXT | yes | — | — |
| created_at | TEXT | — | — | — |
| updated_at | TEXT | — | — | — |

### party

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | — | yes | — |
| party_code | TEXT | — | — | — |
| party_name | TEXT | yes | — | — |
| party_type | TEXT | yes | — | — |
| roles | TEXT | yes | — | — |
| contact_person | TEXT | — | — | — |
| phone | TEXT | — | — | — |
| address | TEXT | — | — | — |
| city | TEXT | — | — | — |
| ntn | TEXT | — | — | — |
| strn | TEXT | — | — | — |
| cnic | TEXT | — | — | — |
| opening_balance | DECTEXT | yes | — | — |
| opening_side | TEXT | yes | — | — |
| opening_date | TEXT | — | — | — |
| credit_limit | DECTEXT | yes | — | — |
| credit_days | INTEGER | yes | — | — |
| over_limit_action | TEXT | yes | — | — |
| overdue_block_days | INTEGER | — | — | — |
| default_rate | DECTEXT | — | — | — |
| active | INTEGER | yes | — | — |
| version | INTEGER | yes | — | — |
| sync_state | TEXT | yes | — | — |
| created_at | TEXT | yes | — | — |
| updated_at | TEXT | yes | — | — |
| rate_grey_m | DECTEXT | — | — | — |
| rate_printed_m | DECTEXT | — | — | — |
| rate_packed_m | DECTEXT | — | — | — |
| rate_printing_m | DECTEXT | — | — | — |
| rate_packing_pc | DECTEXT | — | — | — |
| rate_conversion_pick | DECTEXT | — | — | — |
| delivery_addresses | TEXT | yes | — | — |

### payment_invoice

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | yes | yes | — |
| invoice_no | TEXT | yes | — | — |
| invoice_date | TEXT | yes | — | — |
| recipient_type | TEXT | yes | — | — |
| recipient_id | TEXT | — | — | — |
| recipient_name | TEXT | yes | — | — |
| amount | TEXT | yes | — | — |
| purpose | TEXT | yes | — | — |
| category | TEXT | yes | — | — |
| method | TEXT | yes | — | — |
| reference | TEXT | yes | — | — |
| remarks | TEXT | yes | — | — |
| authorizer_name | TEXT | yes | — | — |
| status | TEXT | yes | — | — |
| prepared_by | TEXT | — | — | — |
| prepared_by_name | TEXT | yes | — | — |
| signed_path | TEXT | — | — | — |
| uploaded_by_name | TEXT | — | — | — |
| decided_by_name | TEXT | — | — | — |
| decided_at | TEXT | — | — | — |
| reason | TEXT | — | — | — |
| paid_document_id | TEXT | — | — | — |
| paid_doc_no | TEXT | — | — | — |
| paid_at | TEXT | — | — | — |
| history | TEXT | yes | — | — |
| version | INTEGER | yes | — | — |
| sync_state | TEXT | yes | — | — |
| local_document_id | TEXT | — | — | — |
| updated_at | TEXT | yes | — | — |
| approval_method | TEXT | — | — | — |

### perm_cache

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| user_id | TEXT | yes | yes | session_profile.user_id |
| sub_menu | TEXT | yes | yes | — |
| can_view | INTEGER | yes | — | — |
| can_add | INTEGER | yes | — | — |
| can_edit | INTEGER | yes | — | — |
| can_cancel | INTEGER | yes | — | — |

### process_type

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | — | yes | — |
| name | TEXT | yes | — | — |
| input_stages | TEXT | yes | — | — |
| output_stage | TEXT | yes | — | — |
| output_unit | TEXT | yes | — | — |
| allowed_loss_pct | DECTEXT | — | — | — |
| normal_days | INTEGER | — | — | — |
| charge_basis | TEXT | yes | — | — |
| bill_on | TEXT | yes | — | — |
| active | INTEGER | yes | — | — |
| version | INTEGER | yes | — | — |
| sync_state | TEXT | yes | — | — |
| created_at | TEXT | — | — | — |
| updated_at | TEXT | — | — | — |

### quality

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | — | yes | — |
| quality_code | TEXT | — | — | — |
| quality_name | TEXT | yes | — | — |
| tana_count | DECTEXT | yes | — | — |
| tana_yarn_type | TEXT | yes | — | — |
| bana_count | DECTEXT | yes | — | — |
| bana_yarn_type | TEXT | yes | — | — |
| epi | DECTEXT | yes | — | — |
| ppi | DECTEXT | yes | — | — |
| width_in | DECTEXT | yes | — | — |
| weave | TEXT | yes | — | — |
| tana_crimp_pct | DECTEXT | yes | — | — |
| bana_crimp_pct | DECTEXT | yes | — | — |
| wastage_pct | DECTEXT | yes | — | — |
| sale_rate | DECTEXT | — | — | — |
| active | INTEGER | yes | — | — |
| version | INTEGER | yes | — | — |
| sync_state | TEXT | yes | — | — |
| created_at | TEXT | — | — | — |
| updated_at | TEXT | — | — | — |
| reed_count | DECTEXT | — | — | — |
| ends_per_dent | INTEGER | — | — | — |
| selvedge_ends | INTEGER | — | — | — |
| than_length | DECTEXT | — | — | — |
| rate_printed | DECTEXT | — | — | — |
| rate_packed | DECTEXT | — | — | — |
| conversion_rate | DECTEXT | — | — | — |

### rate_card

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | — | yes | — |
| rate_no | TEXT | — | — | — |
| job | TEXT | yes | — | — |
| basis | TEXT | yes | — | — |
| quality_id | TEXT | — | — | — |
| grade | TEXT | — | — | — |
| loom_type | TEXT | — | — | — |
| rate | DECTEXT | — | — | — |
| effective_from | TEXT | yes | — | — |
| effective_to | TEXT | — | — | — |
| notes | TEXT | — | — | — |
| active | INTEGER | yes | — | — |
| version | INTEGER | yes | — | — |
| sync_state | TEXT | yes | — | — |
| created_at | TEXT | — | — | — |
| updated_at | TEXT | — | — | — |

### server_copy

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| entity | TEXT | yes | yes | — |
| entity_id | TEXT | yes | yes | — |
| data | TEXT | yes | — | — |

### session_profile

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| user_id | TEXT | yes | yes | — |
| full_name | TEXT | yes | — | — |
| role | TEXT | yes | — | — |
| must_change_password | INTEGER | yes | — | — |
| synced_at | TEXT | yes | — | — |
| inactive | INTEGER | yes | — | — |
| label_language | TEXT | yes | — | — |
| help_order | TEXT | yes | — | — |

### setting

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| key | TEXT | yes | yes | — |
| value | TEXT | yes | — | — |
| version | INTEGER | yes | — | — |
| sync_state | TEXT | yes | — | — |
| updated_at | TEXT | yes | — | — |

### sqlite_sequence

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| name | — | — | — | — |
| seq | — | — | — | — |

### stock_movement

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | yes | yes | — |
| move_date | TEXT | yes | — | — |
| place | TEXT | yes | — | — |
| lot_id | TEXT | — | — | — |
| beam_id | TEXT | — | — | — |
| than_id | TEXT | — | — | — |
| quality_id | TEXT | — | — | — |
| grade | TEXT | — | — | — |
| loom_id | TEXT | — | — | — |
| sizing_party_id | TEXT | — | — | — |
| sizing_input_id | TEXT | — | — | — |
| waste_source | TEXT | — | — | — |
| owner | TEXT | yes | — | — |
| owner_party_id | TEXT | — | — | — |
| quantity | DECTEXT | yes | — | — |
| unit | TEXT | yes | — | — |
| source_type | TEXT | yes | — | — |
| source_id | TEXT | yes | — | — |
| source_no | TEXT | yes | — | — |
| source_version | INTEGER | yes | — | — |
| reverses_id | TEXT | — | — | — |
| client_doc_id | TEXT | — | — | — |
| created_by | TEXT | — | — | — |
| created_at | TEXT | yes | — | — |
| printed_lot_id | TEXT | — | — | — |
| packed_lot_id | TEXT | — | — | — |
| fent_lot_id | TEXT | — | — | — |
| design_id | TEXT | — | — | — |
| processor_party_id | TEXT | — | — | — |
| issue_id | TEXT | — | — | — |
| input_stage | TEXT | — | — | — |
| sale_id | TEXT | — | — | — |

### superseded_line

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | — | yes | — |

### sync_cursor

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| stream | TEXT | yes | yes | — |
| cursor | INTEGER | yes | — | — |

### worker_line

| Column | Type | Not null | Primary Key | Foreign Key |
|---|---|---|---|---|
| id | TEXT | yes | yes | — |
| entry_date | TEXT | yes | — | — |
| employee_id | TEXT | yes | — | — |
| kind | TEXT | yes | — | — |
| amount | DECTEXT | yes | — | — |
| source_type | TEXT | yes | — | — |
| source_id | TEXT | yes | — | — |
| source_no | TEXT | yes | — | — |
| source_version | INTEGER | yes | — | — |
| reverses_id | TEXT | — | — | — |
| created_by | TEXT | — | — | — |
| created_at | TEXT | yes | — | — |
| client_doc_id | TEXT | — | — | — |
| quantity | DECTEXT | — | — | — |
| rate | DECTEXT | — | — | — |


## E. API (server functions)

| Function | Parameters — latest migration |
|---|---|
| sf_admin_copy_role | p_from text, p_name text — `20270115000000_permissions_v3.sql` |
| sf_admin_finish_setup |  — `20261225000000_setup_state.sql` |
| sf_admin_link_user | p_email text, p_full_name text, p_user_name text, p_role text, p_phone text default '' — `20261227000000_user_phone.sql` |
| sf_admin_list_roles |  — `20261224000000_role_admin.sql` |
| sf_admin_list_users |  — `20270141000000_user_profile.sql` |
| sf_admin_password_reset | p_user_id uuid, p_reason text — `20261226000000_password_reset.sql` |
| sf_admin_set_permissions | p_role text, p_rows jsonb, p_flags jsonb, p_reason text — `20270115000000_permissions_v3.sql` |
| sf_admin_set_user_active | p_user_id uuid, p_active boolean, p_reason text — `20261223000000_users.sql` |
| sf_admin_set_user_profile | p_user_id uuid, p_linked_employee uuid, p_label_language text, p_help_order text, p_reason text — `20270141000000_user_profile.sql` |
| sf_admin_set_user_role | p_user_id uuid, p_role text, p_reason text — `20261223000000_users.sql` |
| sf_admin_setup_state |  — `20261225000000_setup_state.sql` |
| sf_approve_entry | p_rpc text, p_author uuid, p_reason text, payload jsonb — `20270146000000_process_masters.sql` |
| sf_attach | payload jsonb — `20270101000000_attachments.sql` |
| sf_audit_log | p_from date default null, p_to date default null, p_user uuid default null, p_action text default null, p_entity text default null, p_before_id bigint default null, p_limit integer default 500 — `20270174000000_audit_read.sql` |
| sf_decide_approval | payload jsonb — `20270142000000_edit_safety.sql` |
| sf_hidden_fields |  — `20270137000000_field_enforcement.sql` |
| sf_inactive_users | p_ids uuid[] — `20261230000000_inactive_users.sql` |
| sf_my_profile |  — `20270141000000_user_profile.sql` |
| sf_password_changed |  — `20261221000000_password_change.sql` |
| sf_payment_invoice | payload jsonb — `20270197000000_payment_authorization.sql` |
| sf_pull_accounts | since bigint, max_rows integer default 500 — `20270107000000_posting.sql` |
| sf_pull_bill_allocations | since bigint, max_rows integer default 500 — `20270137000000_field_enforcement.sql` |
| sf_pull_bill_voids | since bigint, max_rows integer default 500 — `20270137000000_field_enforcement.sql` |
| sf_pull_bills | since bigint, max_rows integer default 500 — `20270137000000_field_enforcement.sql` |
| sf_pull_cash_lines | since bigint, max_rows integer default 500 — `20270137000000_field_enforcement.sql` |
| sf_pull_designs | since bigint, max_rows integer default 500 — `20270146000000_process_masters.sql` |
| sf_pull_documents | since bigint, max_rows integer default 500 — `20270137000000_field_enforcement.sql` |
| sf_pull_employee_pays | since bigint, max_rows integer default 500 — `20270148000000_employees_v3.sql` |
| sf_pull_feature_switches | since bigint, max_rows integer default 500 — `20270121000000_feature_switch.sql` |
| sf_pull_field_help | since bigint, max_rows integer default 500 — `20270138000000_field_help.sql` |
| sf_pull_field_rules | since bigint, max_rows integer default 500 — `20270130000000_field_visibility.sql` |
| sf_pull_gatepass_events | since bigint, max_rows integer default 500 — `20270107000000_posting.sql` |
| sf_pull_gatepasses | since bigint, max_rows integer default 500 — `20270107000000_posting.sql` |
| sf_pull_integrity_runs | since bigint, max_rows integer default 500 — `20270143000000_integrity_check.sql` |
| sf_pull_ledger_lines | since bigint, max_rows integer default 500 — `20270137000000_field_enforcement.sql` |
| sf_pull_list_items | since bigint, max_rows integer default 500 — `20270129000000_lists.sql` |
| sf_pull_month_locks | since bigint, max_rows integer default 500 — `20270108000000_month_lock.sql` |
| sf_pull_packing_specs | since bigint, max_rows integer default 500 — `20270146000000_process_masters.sql` |
| sf_pull_parties | since bigint, max_rows integer default 500 — `20270144000000_parties_v3.sql` |
| sf_pull_payment_invoices | since bigint, max_rows integer — `20270197000000_payment_authorization.sql` |
| sf_pull_process_types | since bigint, max_rows integer default 500 — `20270146000000_process_masters.sql` |
| sf_pull_qualities | since bigint, max_rows integer default 500 — `20270145000000_quality_v3.sql` |
| sf_pull_rate_cards | since bigint, max_rows integer default 500 — `20270149000000_rate_card.sql` |
| sf_pull_settings | since bigint, max_rows integer default 500 — `20270102000000_settings.sql` |
| sf_pull_stock_movements | since bigint, max_rows integer default 500 — `20270107000000_posting.sql` |
| sf_pull_worker_lines | since bigint, max_rows integer default 500 — `20270150000000_contract_earnings.sql` |
| sf_record_failed_login | identifier text — `20261222000000_audit.sql` |
| sf_record_login |  — `20261222000000_audit.sql` |
| sf_record_resolution | payload jsonb — `20270139000000_audit_v3.sql` |
| sf_record_view | payload jsonb — `20270139000000_audit_v3.sql` |
| sf_run_integrity_check |  — `20270143000000_integrity_check.sql` |
| sf_save_document | payload jsonb — `20270142000000_edit_safety.sql` |
| sf_set_feature_switch | payload jsonb — `20270122000000_feature_guard.sql` |
| sf_set_field_help | payload jsonb — `20270138000000_field_help.sql` |
| sf_set_field_rule | payload jsonb — `20270130000000_field_visibility.sql` |
| sf_upsert_account | payload jsonb — `20270110000000_masters.sql` |
| sf_upsert_design | payload jsonb — `20270146000000_process_masters.sql` |
| sf_upsert_employee | payload jsonb — `20270110000000_masters.sql` |
| sf_upsert_expense_head | payload jsonb — `20270110000000_masters.sql` |
| sf_upsert_list_item | payload jsonb — `20270129000000_lists.sql` |
| sf_upsert_loom | payload jsonb — `20270132000000_looms_v3.sql` |
| sf_upsert_packing_spec | payload jsonb — `20270146000000_process_masters.sql` |
| sf_upsert_party | payload jsonb — `20270144000000_parties_v3.sql` |
| sf_upsert_process_type | payload jsonb — `20270146000000_process_masters.sql` |
| sf_upsert_quality | payload jsonb — `20270145000000_quality_v3.sql` |
| sf_upsert_rate_card | payload jsonb — `20270149000000_rate_card.sql` |
| sf_upsert_setting | payload jsonb — `20270102000000_settings.sql` |


## F. Business workflow (Inferred: code aur test data se andaza)

```mermaid
flowchart LR
  A[Masters] --> B[Bora Entry / Yarn Purchase] --> C[Sizing] --> D[Beam Receipt] --> E[Beam Loading]
  E --> F[Daily Production] --> G[Doffing] --> H[Grey cloth stock]
  H --> I[Processing: print / pack] --> J[Sales Invoice] --> K[Dispatch Gatepass] --> L[Receive Payment]
  G --> M[Contract earnings] --> N[Pay Sheet] --> O[Pay Worker]
```

## G. Developer architecture aur change ka asar

UI (`src/stockflow/ui`) → services (`services/`) → ek SQLite transaction (rows, outbox, audit) → sync (`sync/`) →
Supabase RPC (`supabase/migrations`). Koi field badalne se pehle yeh check karen: page spec
(`ui/pages/operations.py` ya `services/masters.py`), `services/ops/` ki service, `domain/fields.py`,
`domain/field_help.py`, local migration, server function, reports aur tests.

Technical mapping (entry types, stored keys, button handlers, server functions): [Technical_Mapping.md](Technical_Mapping.md).

## H. Error handling

Save fail ho to screen par wajah aati hai aur kuch save nahi hota. Server jo upload refuse kare woh Sync conflicts
mein aata hai. Kabhi "Save anyway?" warning aati hai (switch `weaving_checks`).

## I. Testing

`uv run pytest -q`. Aakhri poora run (27-12-2026): 1895 pass, 102 skip, 6 fail (5 weaving checks, 1 PDF export).

## J. Istilahat (Glossary aur abbreviations)

Tana = lambai wala dhaga (warp). Bana = chaurai wala dhaga (weft). EPI = ek inch mein ends. PPI = ek inch mein picks.
GSM = ek square metre ka wazan grams mein. Than = loom se utra kapre ka roll. Doffing = loom se kapra utarna.
RPC = server ke function ko call karna.

## K. Aam sawalat (FAQ)

**Kya internet ke baghair chalta hai?** Haan; entries baad mein upload hoti hain. PC par pehli sign-in ke liye
internet chahiye.

**Kya entry delete ho sakti hai?** Nahi. Cancel karen; uska asar ulta hota hai aur record rehta hai.

## L. Verification baqi hai

- Jin buttons par Needs Verification likha hai unka kaam.
- Operations, Processing aur Inventory ke ilawa modules: business maqsad, dependencies, workflows, validation rules, exception cases,
  change ka asar, server mapping, aur data wale screenshots.
- Operations, Processing aur Inventory: har chapter ke section 16 (Verification Status) ki cheezen, aur `Technical_Mapping.md` ki na-hal rows.
- Field ka maqsad, formula, feature switch aur jahan abhi English hai uska Hinglish tarjuma.

## M. Revision history

| Version | Date | Tabdeeli |
|---|---|---|
| 0.1 draft | 27-12-2026 | Pehla generated draft |
| 0.2 draft | 27-12-2026 | Operations ke chapters (10 submodules), test data wali screens ke screenshots ke sath |
| 0.3 draft | 27-12-2026 | Processing ke chapters (5 submodules); screenshots saaf text ke sath dobara liye |
| 0.4 draft | 27-12-2026 | Inventory ke chapters (10 submodules), step-by-step workflows ke sath |
| 0.5 draft | 27-12-2026 | Operations, Processing aur Inventory ke chapters ek jaise 16 sections par; Inventory defect register F1 se F7 add |

## N. Entry form ka layout (29-12-2026 ko update)

### Har entry form kaise chalta hai

Har entry form ek hi tareeqe se bana hai. Bayen taraf save ki hui entries ki list, dayen taraf form.

| Form par | Matlab |
|---|---|
| Laal `*` | Zaroori. Jab tak na bharein, Save mana karega aur Save button ke upar har khali zaroori field ka naam dikhayega |
| **Auto** | Khali chhorein to StockFlow khud bhar deta hai. Jahan rule ijazat de, apni value likh sakte hain |
| Chhota note, maslan *for cheques* | Sirf us surat mein zaroori |
| Koi nishan nahin | Marzi (optional) |
| Band group (▸ wali heading) | Kam istemal hone wale fields. Heading par click karein. Heading batati hai kitne fields bhare hue hain. Kisi field mein ghalti ho to group khud khul jata hai |
| **Calculated (automatic)** | StockFlow ke hisab kiye hue adad. Kuch likhna nahin |

**Save** button aur paighamat form ke neeche hamesha nazar aate hain; sirf fields scroll hote hain. **New** form saaf karta hai.
Save ki hui entry theek karne ke liye list mein us par click karein, Detail View mein **Edit** dabayein, badlein,
**Reason for change** likhein aur save karein. Wapas lene ke liye wajah ke saath **Cancel entry**. Kuch delete nahin hota.
Jo field aap ke role ko dekhne ki ijazat nahin, woh form par hoti hi nahin. Is manual ke purane screenshots purana layout dikhate hain.

Aam paighamat: field ke saath `required` ka matlab hai use bharein. List mein `Nothing downloaded yet` ka matlab hai is PC
par us ka record nahin: Masters mein banayein, ya internet se sync karein.

Masters ke forms bhi isi tarah hain; wahan optional fields par **Optional** likha hai aur calculated values band group mein hain.

### Har entry form kya maangta hai

| Screen | Zaroori `*` | Khali ho to khud bharta hai | Kuch surton mein | Band group | Har line mein |
|---|---|---|---|---|---|
| Bora Entry (Operations → Bora Entry) | Supplier | Date | Paid From (if paid now) | Driver phone and credit days: Driver Phone, Credit Days | Add at least one yarn line: Yarn Type, Count, Use, Bags, Pounds/Bag and a rate. |
| Yarn Purchase Return (Operations → Yarn Purchase Return) | Against Bora Entry, Lot, Reason | Date, Pounds Returned | - | - | - |
| Sizing Input (Operations → Sizing Input) | Sizing Party, Quality, Beam Length (m), No. of Beams | Date, Total Ends, Sizing Rate, Rate Basis | - | - | Add the Tana yarn lots sent, with the bags of each. |
| Sizing Output (Operations → Sizing Output) | Sizing Input | Date, Close Sizing Input?, Sizing Bill, Due Date, Claim Amount | - | - | One line per beam received: Beam No, Length and Weight. |
| Direct Beam Receipt (Operations → Direct Beam Receipt) | From Party, Quality | Date, Owner, Amount | - | - | One line per beam: Beam No and Length. |
| Client Beams (Operations → Sizing Output) | Job Work Client, Quality | Date | - | - | One line per beam: Beam No and Length. |
| Beam Loading (Operations → Beam Loading) | Loom, Beam | Date, Weavers by shift | - | - | - |
| Beam Transfer (Operations → Beam Loading) | From Loom, To Loom, Reason for moving | Date | - | - | - |
| Bana Issue to Loom (Operations → Beam Loading) | Loom, Bana Lot, Bana Issued (Pounds) | Date | - | - | - |
| Daily Production (Operations → Daily Production) | Shift, Loom | Date, Weaver, Meters | Bana Lot (with Bana), Pick Counter (or Meters) | - | - |
| Doffing (Operations → Doffing) | Loom, Meters | Date, Grade, Split Method | Reason for a 0 share (for a 0 share) | Than that crosses a beam change: Previous beam (than crosses a beam change), Meters from previous beam | - |
| Earning Adjustment (Workers and Payroll → Contract Earnings) | Worker, Amount (+ / −), Reason | Date | - | - | - |
| Attendance (Workers and Payroll → Attendance) | - | Date | - | - | One line per worker: Status, times and overtime. |
| Salary Sheet (Workers and Payroll → Salary Sheet) | Month | - | - | - | - |
| Contract Pay Sheet (Workers and Payroll → Contract Pay Sheet) | From, To | Date, From, To | - | - | - |
| Advance / Loan (Workers and Payroll → Advances and Loans) | Worker, Amount, Paid From | Date, Recovery Plan (blank = by type) | Instalment (for instalments) | - | - |
| Advance Write-off (Workers and Payroll → Advances and Loans) | Advance, Reason | Date | - | - | - |
| Final Settlement (Workers and Payroll → Pay Worker) | Leaving Date, Worker | Days Present (blank = by dates) | Deduction Reason (if deducted), Account (paid from / received into) (if money moves), Write-off Reason (if written off) | Write off a balance: Write off what is still receivable, Write-off Reason | - |
| Pay Worker (Workers and Payroll → Pay Worker) | Worker, From Account | Date, Pay Amount (blank = net payable) | Deduction Reason (if deducted) | - | - |
| Loom Status (Operations → Loom Status Board) | Time, Loom, Status | Date, Time | Reason (not for Running) (if not Running) | - | - |
| Job Work Order (Operations → Job Work Orders) | Client, Quality, Meters Ordered, Conversion Rate | Date, Basis, Allowed Wastage % | - | - | - |
| Send for Processing (Processing → Send for Processing) | Process, Processor | Date, Rate, Charge Basis | - | - | Choose the thans or lots sent. Empty meters sends all of it. |
| Receive from Processing (Processing → Receive from Processing) | Against Issue | Date, Quality, Processor Bill (blank = from rate), Due Date, Claim Amount | - | - | - |
| In-house Packing (Processing → In-house Packing) | Piece Length (m), Pieces Packed | Date, Piece Length (m), Pieces per Pack, Count the Lot in | - | - | Choose the thans or lots to pack. Empty meters takes all of it. |
| Unpack / Re-process (Processing → Unpack / Re-process) | Packed Lot, Pieces / Packs to Open, Reason | Date | New Piece Length (m) (if repacking), New Pieces Packed (if repacking) | - | - |
| Waste Disposal (Inventory → Waste Stock and Waste Disposal) | Waste Type, Quantity (Pounds), Action | Date | Receiver or Buyer (sell, give or return), Rate per Pound (Sell) (for Sell), Reuse into Lot (for Reuse), Reason (give away, write off) | - | - |
| Opening Yarn (Inventory → Opening Stock) | - | Date | Client (for client yarn) | - | One line per lot: Lot No, Count and Pounds. |
| Opening Beams (Inventory → Opening Stock) | Quality | Date | Client (for client beams) | - | One line per beam on hand. |
| Opening Grey Cloth (Inventory → Opening Stock) | Quality | Date | Client (for client cloth) | - | One line per than: Than No, Meters and Grade. |
| Opening Printed, Packed and Fents (Inventory → Opening Stock) | Quality, Kind | Date | Client (for client goods), Piece Length (m), packed (packed only) | - | One line per lot: Lot No, Quantity and Grade. |
| Opening Waste (Inventory → Opening Stock) | Waste Source, Quantity (Pounds) | Date | Client (for client waste) | - | - |
| Sales Invoice (Sales → Sales Invoice) | Party | Date | Into Account (if received) | Credit limit override: Credit Override Reason | Add at least one line. Choose the Item. An empty quantity takes all of it. |
| Other Sales (Sales → Other Sales) | Party | Date | Into Account (if received) | Credit limit override: Credit Override Reason | Add at least one line. Choose the Item. An empty quantity takes all of it. |
| Dispatch Gatepass (Sales → Dispatch Gatepass) | Vehicle No | Date | - | Transporter and loading details: Driver CNIC, Transporter, Bilty / LR No, Packages, Loaded By, Checked By | Choose the items leaving. An empty quantity takes all of it. |
| Left Gate (Sales → Dispatch Gatepass) | Gatepass, Left at (HH:MM) | Date | - | - | - |
| Sales Return (Sales → Sales Return) | Reason | Date | Refund From (for a refund) | - | Choose the invoice items coming back. An empty quantity takes all of it. |
| Job Work Delivery (Sales → Job Work Delivery and Conversion Bill) | Job Work Order | Date, Processing Charges, Credit Days | - | - | Choose the thans or lots delivered. |
| Than Tools (Inventory → Than Tools) | Tool, Than, Reason | Date | - | - | - |
| Yarn Use Change (Inventory → Yarn Use Change) | Lot, Move to, Quantity (Pounds), Reason | Date | - | - | - |
| Client Yarn Return (Operations → Job Work Orders) | Job Work Order, Lot, Pounds Returned | Date | - | - | - |
| Waste Sale (Inventory → Waste Stock and Waste Disposal) | Buyer, Weight (Pounds), Rate per Pound | Date, Credit Days | Received Into (if received) | - | - |
| Stock Adjustment (Inventory → Stock Adjustment) | Stock Place, Counted Quantity, Reason | Date | - | - | - |
| Make Payment (Finance → Make Payment) | Party, Amount Paying, From Account | Date, Mode | Cheque No (for cheques), Cheque Date (for cheques) | - | - |
| Receive Payment (Finance → Receive Payment) | Party, Amount Received, Into Account | Date, Mode | Cheque No (for cheques), Cheque Date (for cheques) | - | - |
| Purchase Bill (Finance → Payables) | Supplier, Expense Head, Amount | Date | - | Cost month and credit days: For Month (YYYY-MM), Credit Days | - |
| Cheque Status (Finance → Cheque Register) | Cheque, New Status | Status Date | Deposited To (if deposited), Bounce Charge (if bounced) | - | - |
| Manual Ledger Entry | Party, Debit or Credit, Amount, Reason | Date | - | - | - |
| Account Transfer (Finance → Cash and Bank Book) | From Account, To Account, Amount | Date | - | - | - |
| Daily Cash Closing (Finance → Cash and Bank Book) | Account, Counted Cash | Date | - | - | - |
| Expense (Finance → Daily Expenses) | Head, Amount | Date | Party (on credit) (if on credit) | Cost month and loom: For Month (YYYY-MM), Loom | - |

## O. Manager aur Accountant ke paise wale figures (aarzi, 29-12-2026)

Filhaal Field Visibility se Manager ya Accountant se paisa nahi chhupaya ja sakta: amounts, rates, cost, pay,
balances, discount, charges aur credit ki shartein. Is se un ke balance, credit limit check aur bill payment sahi
rehte hain.

- In roles ke liye aise field par **Hidden** chunna mana hai. Screen wajah batati hai.
- Doosre fields ab bhi chhupaye ja sakte hain. Viewer role par asar nahi.
- Permissions se jo role dekh sakta hai, wo nahi badla.
