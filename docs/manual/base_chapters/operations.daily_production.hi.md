#### 1. Business maqsad
Har loom aur shift ke liye bune meters, istemal hua weft yarn aur rukawat record karta hai.

#### 2. Screen [U]
Do tabs. **Shift grid**: Date, Shift, har charhe beam ki ek row jiski entry nahi hui, **Save shift**. **Entries**: list
aur single form. Grid khali ho to ya koi beam load nahi ya us date/shift ki sab entries ho chuki. Jis ke paas add
permission nahi usay sirf Entries dikhta hai.

![Shift grid](screenshots/daily_production_data.png)
![Entries tab](screenshots/daily_production_entries.png)

#### 3. Fields [S]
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

#### 4. Workflow
Daily Production kholen, Date aur Shift set karen, har row mein meters (bana, stops) likhen, Save shift. Bina meters wali
row chhor di jati hai. Har row alag entry banti hai; fail row wajah ke sath grid mein rehti hai.

#### 5. Add line
Grid mein Add line nahi: rows load hue looms se aati hain. [S]

#### 6. Business logic [S]
- Max meters RPM, PPI aur shift hours se. Efficiency % poori shift par; running efficiency stop time nikal kar.
- Tana used = meters × (1 + crimp), On loom se. Bana, Bana store se On loom bana mein.
- Contract pay on ho to kamai settle hoti hai.
- Warnings: beam ke bache se zyada meters; (`weaving_checks`) poori shift band magar meters, loom Repair mein, weft
  yarn type alag, pick counter alag.

Runtime [R]: 30 m, 6 Pounds bana, 60 stop min → max 37.65 m, efficiency 79.68%, running 86.92%, tana used 32.4 m.

#### 7. Technical mapping
`ui/pages/production.py` (`ProductionPage`, `save_all`), `SPECS["production"]`; `services/ops/weaving.py`
(`Production`); server `private.doc_production`; view `production_row`. Permission `operations.daily_production`;
switch `daily_production`.

#### 8. Dependencies
Load (Beam Loading), Quality, Loom, bana lots, weavers leta hai. Meters Doffing checks, stock, payroll, reports ko.

#### 9. Errors aur edge cases [R]
| Halat | Nateeja |
|---|---|
| Wahi loom, date, shift | `L-07 already has an entry for this date and shift` |
| Capacity se zyada | `the loom cannot make more than 37.65 meters in this shift` |
| Lot se zyada bana | `bana_lbs: more than the lot balance (444.00 lbs)` |

#### 10. Change ka asar
Tana ya bana ka hisaab badalne se On loom stock, Beam Finished waste, Doffing aur cost par asar parta hai.

#### 11. Test cases
Do loom ek sath save; wahi shift do dafa (refuse); capacity se zyada (refuse); meters edit karke stock dekhen.

#### 12. Needs Verification [NV]
Rows ke sath Save shift chala kar (sirf single-entry service chalayi); contract earnings ki raqam; server upload.
