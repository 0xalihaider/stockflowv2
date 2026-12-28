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
