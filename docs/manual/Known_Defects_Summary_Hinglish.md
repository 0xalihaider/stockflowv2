# StockFlow ke maloom defects

27-12-2026 ki halat: **neeche har defect open hai. Koi theek nahi hua.** Documentation ke kaam ne application ka koi
behaviour nahi badla. English copy: `Known_Defects_Summary.md`.

Saboot ke nishan: **[R]** throwaway local database par chalaya, **[S]** source code mein parha, **[U]** screen par
dekha, **[NV]** verify nahi hua. **In mein se koi case server par nahi chalaya gaya.** "Workaround: koi verify nahi
hua" ka matlab hai ke defect se bachne ka koi tareeqa test nahi hua.

## Fehrist

| ID | Mukhtasar bayan | Module | Halat | Kis ka intezar |
|---|---|---|---|---|
| P1 | Processed lot number ki jagah internal ID | Processing, Inventory, Sales | Known Defect | Developer |
| P2 | Cancelled entry ke Effects tab mein internal IDs | Operations, Inventory | Known Defect | Developer |
| PD-98 | Wohi supplier invoice bina warning do dafa save | Operations | Known Defect | Pending Client Approval |
| PD-99 (F1) | Purani Stock Adjustment edit karne se stock badalta hai | Inventory | Known Defect | Pending Client Approval |
| F2 | Bika waste Sold lbs mein nahi | Inventory | Known Defect | Developer |
| F3 | Opening yarn kisi movement column mein nahi | Inventory | Known Defect | Pending Client Approval |
| F4 | Process, split aur fent hue thans par Adjusted out | Inventory | Known Defect | Pending Client Approval |
| F5 | Bika waste cloth ke Where-Is view mein | Inventory | Known Defect | Pending Client Approval |
| F6 | Client ka opening waste Own ke naam save | Inventory | Known Defect | Pending Client Approval |
| F7 | Opening Stock ke do tabs par number 3 | Inventory | Known Defect | Developer |

## P1: processed lot number ki jagah internal ID

| Item | Tafseel |
|---|---|
| Mutasir screens | Unpack / Re-process (Detail View: Summary, Lines), In-house Packing (Lines), printed, packed ya fent lot ki Stock Adjustment (Summary). Sales Invoice aur Dispatch Gatepass lines mein bhi aise code. |
| Bayan | Jahan lot number hona chahiye wahan lambi internal ID aati hai. |
| Dobara paida karne ke steps | 1. Unpack / Re-process: koi packed lot kholein aur save karein. 2. List mein entry par click karein. 3. Summary aur Lines parhein. |
| Technical saboot | `services/detail_service.py` ke `_NAMED` mein `processed_lot` nahi, is liye `_name` ID lautata hai. Line tabs stored key (`packed_lot_id`) bhi dikhate hain. [R] [S] |
| Karobari asar | User un jaghon se nahi jaan sakta ke kaunsa lot tha. Saved data sahi hai. |
| Workaround | Unpack ki Summary mein 'Lot no' row bhi hai. Baqi jagah koi workaround verify nahi hua. |
| Halat | Open. Print aur PDF check nahi hue. Sales screens ki wajah check nahi hui. |
| Developer ka kaam | Display mein lot ka naam shamil karein. Sirf memory mein aazmaya: Unpack, In-house Packing aur Stock Adjustment theek hue; hidden-field rules test nahi hue. |

## P2: cancelled entry ke Effects tab mein internal IDs

| Item | Tafseel |
|---|---|
| Mutasir screens | Cancelled Bora Entry, Sizing Output, Direct Beam Receipt, Opening Yarn aur Opening Beams (Detail View: Effects) |
| Bayan | Entry cancel karne ke baad Stock movements ka Item column internal IDs dikhata hai. |
| Dobara paida karne ke steps | 1. Bora Entry save karein. 2. Wajah likh kar cancel karein. 3. Dobara khol kar Effects tab dekhein. |
| Technical saboot | Number un views (`yarn_lot`, `beam`) mein dhoonda jata hai jo cancelled lot ya beam wapas nahi dete. [R] [S] |
| Karobari asar | Cancelled entry ki history lot ya beam number se nahi parhi ja sakti. Stock figures par asar nahi dikha. |
| Workaround | Koi verify nahi hua. |
| Halat | Open. Cancelled Sizing Input, Unpack, In-house Packing aur Receive from Processing mein ID nahi dikhi. 19 entry types check mein kabhi banayi hi nahi gayin. |
| Developer ka kaam | Display ka lookup theek karein, phir baqi entry types check karein. |

## PD-98: wohi supplier invoice bina warning do dafa save

| Item | Tafseel |
|---|---|
| Mutasir screens | Operations: Bora Entry |
| Bayan | Wohi supplier aur Invoice No bina warning dobara save ho jata hai. Rule SYNC-25 wohi supplier bill par warning mangta hai. |
| Dobara paida karne ke steps | 1. Invoice No `INV-77` ke saath Bora Entry save karein. 2. Usi supplier aur number ki doosri entry save karein. |
| Technical saboot | BE-0001 aur BE-0002 dono bane, har ek ka apna bill [R]. `invoice_no` kabhi search nahi hota (`services/ops/purchase.py`, `services/duplicates.py`) [S]. |
| Karobari asar | Supplier ko do dafa payment ho sakti hai aur yarn stock zyada dikh sakta hai. |
| Workaround | Ehtiyat, test nahi hui: save se pehle Bora Entry list search karein aur supplier ka statement dekhein. |
| Halat | Open. Server behaviour [NV]. |
| Baqi faisla | Warning dein, rok dein, ya qabool karte rahein (`Client_Business_Decisions_Hinglish.md`, PD-98). |
| Developer ka kaam | Jawab ke baad: local service aur server function mein check; pehle se double entries ka jaiza. |

## PD-99 (F1): purani Stock Adjustment edit karne se stock badalta hai

| Item | Tafseel |
|---|---|
| Mutasir screens | Inventory: Stock Adjustment |
| Bayan | Edit save karte waqt farq aaj ke stock se dobara nikalta hai, chahe sirf reason ke alfaz badle hon. |
| Dobara paida karne ke steps | 1. -2 lbs farq wali adjustment save karein. 2. Usi lot mein 5 lbs barhayein. 3. Adjustment edit karein, sirf reason badlein, save karein. |
| Technical saboot | Farq -7 lbs ho gaya [R]. `StockAdjustment.build` har save par mojooda balance parhta hai [S]. |
| Karobari asar | Sirf alfaz ki durusti se stock khamoshi se badal sakta hai. |
| Workaround | Ehtiyat: purani adjustments edit na karein; nayi banayein. |
| Halat | Open. Server behaviour [NV]. |
| Baqi faisla | Asal farq rakhein, warning de kar dobara hisab karein, ya edit band karein (PD-99). |
| Developer ka kaam | Jawab ke baad: local service, screen aur server function. |

## F2: bika waste Sold lbs mein nahi

| Item | Tafseel |
|---|---|
| Mutasir screens | Inventory: Waste Stock |
| Bayan | Sell action se bika waste Sold lbs mein nahi ginta, aur Received lbs bhi utna hi kam dikhta hai. |
| Dobara paida karne ke steps | 1. 13.19 lbs sizing waste ho. 2. 11 lbs write off, reuse aur give away se dispose karein. 3. 1 lb Sell karein. 4. Waste Stock kholein. |
| Technical saboot | Received 12.19, Sold 0.00, Balance 1.19 dikhta hai [R]. `waste_by_source` sirf source `waste_sale` ginta hai; Sell source `sale` post karta hai (`services/inventory/stock.py`) [S]. |
| Karobari asar | Waste ki sales aur received kam report hoti hain. Balance sahi hai. |
| Workaround | Koi verify nahi hua. |
| Halat | Open |
| Developer ka kaam | Stock query mein sale shamil karein. Karobari faisle ki zaroorat nahi. |

## F3: opening yarn kisi movement column mein nahi

| Item | Tafseel |
|---|---|
| Mutasir screens | Inventory: Yarn Stock aur us ke exports |
| Bayan | Opening Stock se aaya yarn Balance lbs mein hai magar kisi movement column mein nahi. |
| Dobara paida karne ke steps | 1. 200 lbs ka opening yarn lot enter karein. 2. Yarn Stock kholein. |
| Technical saboot | Received 0.00, Balance 200 [R]. `yarn_stock` mein source `opening` ka column nahi, `sale` ka bhi nahi (sale case nahi chalaya) [S] [NV]. |
| Karobari asar | Row ko us ke columns se samjhaya nahi ja sakta. Balance sahi hai. |
| Workaround | Stock Movement History mein opening movement nazar aati hai [R]. |
| Halat | Open |
| Baqi faisla | Apne alag columns, ya maujooda columns mein ginti (F3). |
| Developer ka kaam | Jawab ke baad stock query aur column list. |

## F4: process, split aur fent hue thans par Adjusted out

| Item | Tafseel |
|---|---|
| Mutasir screens | Inventory: Cloth Stock (By Item) |
| Bayan | Jo than processing se wapas aaya, split hua ya fent mark hua, us par 'Adjusted out' aata hai. |
| Dobara paida karne ke steps | 1. Than processing par bhej kar receive karein, ya split karein, ya fent mark karein. 2. Cloth Stock, By Item kholein. |
| Technical saboot | TH-0001, TH-0007, TH-0008 par bina kisi adjustment ke yeh aaya [R]. `than_status` aakhir mein *Adjusted out* par girta hai [S]. Processor ke paas para than *At processor* dikhata hai [S]. |
| Karobari asar | Staff samajh sakta hai ke stock haath se write off hua. Meters sahi hain. |
| Workaround | Stock Movement History mein than ki movements asal wajah dikhati hain [R]. |
| Halat | Open |
| Baqi faisla | Status ke alfaz (F4). |
| Developer ka kaam | Jawab ke baad status calculation. |

## F5: bika waste cloth ke Where-Is view mein

| Item | Tafseel |
|---|---|
| Mutasir screens | Inventory: Cloth Stock (Where-Is) aur us ke exports |
| Bayan | Bika magar dispatch na hua waste bina quality wali row mein aata hai; us ke pounds meters aur pieces ke saath jama hote hain. |
| Dobara paida karne ke steps | 1. 1 lb waste sell karein aur gatepass na banayein. 2. Cloth Stock, Where-Is kholein. |
| Technical saboot | Sold Awaiting Dispatch mein 1.00 aaya [R] [U]. `where_is` us jagah ki har movement shamil karta hai (`services/inventory/cloth.py`) [S]. |
| Karobari asar | Total ko kapre ke taur par nahi parha ja sakta. Saved data sahi hai. |
| Workaround | Koi verify nahi hua. |
| Halat | Open |
| Baqi faisla | Waste wahan se hatayein, ya alag dikhayein (F5). |
| Developer ka kaam | Jawab ke baad view query. |

## F6: client ka opening waste Own ke naam save

| Item | Tafseel |
|---|---|
| Mutasir screens | Inventory: Opening Stock (Waste tab); Waste Stock, Disposal, Stock Summary bhi |
| Bayan | Tab Owner = Client qabool karta hai magar waste Own ke naam save karta hai. |
| Dobara paida karne ke steps | 1. Opening Stock, Waste tab. 2. Owner Client, client chunein. 3. Save. 4. Waste ka owner dekhein. |
| Technical saboot | Saved owner own tha [R]. `OpeningWaste.rows` movement bina owner ke post karta hai (`services/ops/opening.py`) [S]. |
| Karobari asar | Client ka maal factory ka dikhta hai aur bik sakta hai. Ghalat owner save hota hai. |
| Workaround | Koi verify nahi hua. |
| Halat | Open. Asar bara hai. |
| Baqi faisla | Client ka opening waste allow karein, ya Client option hatayein (F6). |
| Developer ka kaam | Jawab ke baad theek karein; pehle se saved opening waste ka jaiza. |

## F7: Opening Stock ke do tabs par number 3

| Item | Tafseel |
|---|---|
| Mutasir screens | Inventory: Opening Stock |
| Bayan | 'Grey Cloth' aur 'Printed, Packed, Fents' dono par number 3 hai. |
| Dobara paida karne ke steps | Opening Stock kholein aur tabs ke naam parhein. |
| Technical saboot | `ui/pages/operations.py` ke tab labels [S] [U]. |
| Karobari asar | Training mein thori uljhan. Data par asar nahi. |
| Workaround | Number nahi, tab ka naam use karein. |
| Halat | Open |
| Developer ka kaam | Label badlein. Karobari faisle ki zaroorat nahi. |

## Jo yahan defect nahi gine gaye

- Faisla ho chuka magar adhoora kaam (PD-40, PD-04) `Developer_Verification_Checklist.md` mein hai.
- Uncommitted weaving checks se hone wale test failures, aur PDF export test, `Documentation_QA_Report.md` mein hain.
