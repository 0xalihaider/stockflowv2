#### 1. Business purpose
Factory ka saara stock ek nazar mein: har stock jagah ke liye ek tile. Owner is se dekhta hai ke maal kahan atka
hua hai (maslan sizing par bohat yarn, ya processors ke paas bohat kapra).

#### 2. Screen [U]
![Stock Summary](screenshots/inv_stock_summary.png)

#### 3. Step-by-step workflow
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

#### 4. Fields [S]
| Field | Kaise | Matlab |
|---|---|---|
| Owner | Dropdown, optional | All owners, Own, ya ek client |
| Up to | Date, optional | Us date ki position |

#### 5. Buttons aur actions [S]
| Action | Natija |
|---|---|
| Filter badalna | Tiles dobara calculate hoti hain |
| Tile par double click | Stock Movement History us jagah ke saath khulti hai |
| Stock Value (Own) par mouse | Note batata hai kya gina gaya |

#### 6. Business logic [S]
Read only. `stock.summary()` `stock_movement_live` rows ko place ke hisab se jorta hai. Cancelled aur refused
entries nahi gini jatin.

#### 7. Dependencies aur change impact
Stock hilane wali har entry par depend karta hai. Ghalat figure source entry mein, ya Stock Adjustment se, theek
hota hai, yahan kabhi nahi. Kisi entry ka movement post karne ka tareeqa badlein to yeh tiles badlengi.

#### 8. Errors aur exceptions
View haq na ho to screen nahi khulti. Cost haq na ho to value tile nahi milti.

#### 9. Technical mapping
`ui/pages/stock_page.py` (`SummaryPage`), `services/inventory/stock.py` (`summary`, `_stock_value`,
`_cloth_value`), filters `services/inventory/filters.py`. Local read; koi server function nahi. Permission
`inventory.stock_summary`. Poori table: `Technical_Mapping.md`.

#### 10. Testing
`tests/test_inventory.py` aur `tests/test_inventory_pages.py` baaqi Inventory test files ke saath pass hue (96
passed, 27-12-2026) [R].

#### 11. Findings
Is screen ki koi khaas finding nahi. 1366-pixel screen par tiles door door hain [U].

#### 12. Needs Verification [NV]
Manager, Accountant aur Viewer ki screen; processing-off layout; bare data par speed.
