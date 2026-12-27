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
