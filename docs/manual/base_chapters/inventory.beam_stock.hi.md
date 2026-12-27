#### 1. Business purpose
Har beam, wo kahan hai, aur us mein kitna warp baqi hai. Is se tay hota hai ke kaunsa beam kis loom par chadhega.

#### 2. Screen [U]
![Beam Stock](screenshots/inv_beam_stock.png)

#### 3. Step-by-step workflow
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

#### 4. Fields (filters) [S]
Owner, Lot, Quality, Count.

#### 5. Buttons aur actions [S]
Row click Detail View kholta hai. Columns, Excel, PDF, Print aur Search dikhayi gayi list par.

#### 6. Business logic [S]
`stock.beam_stock()` table `beam`, `beam_load` ki open rows, aur place `on_loom` ki movements parhta hai. Finished
beams list mein rehte hain.

#### 7. Dependencies aur change impact
Sizing Output, Direct Beam Receipt, Opening Beams, Beam Loading, Daily Production, Beam Finished, Doffing, Quality
master (crimp). Master mein crimp badalne se pehle se listed beams ka *Expected Cloth Left* badal jata hai.

#### 8. Errors aur exceptions
Read only.

#### 9. Technical mapping
`stock_page.BEAMS`, `services/inventory/stock.py` (`beam_stock`), tables `beam`, `beam_load`, `quality`,
`yarn_lot`, `loom`, `document`. Permission `inventory.beam_stock`.

#### 10. Testing
`tests/test_inventory.py` aur `tests/test_inventory_pages.py` pass [R].

#### 11. Findings
Opening beam ka source "Direct Receipt" aata hai [R]; is column mein "Opening" ka lafz nahi.

#### 12. Needs Verification [NV]
Screen par "On loom" row; client beams; Cost Sheet ke baad Beam Cost; bari lists.
