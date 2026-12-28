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
