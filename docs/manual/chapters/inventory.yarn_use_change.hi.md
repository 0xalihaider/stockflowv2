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
