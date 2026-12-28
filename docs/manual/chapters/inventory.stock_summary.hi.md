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
