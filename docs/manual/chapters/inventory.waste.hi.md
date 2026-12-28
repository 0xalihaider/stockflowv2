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
