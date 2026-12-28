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
