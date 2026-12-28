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
