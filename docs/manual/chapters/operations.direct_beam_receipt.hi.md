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
