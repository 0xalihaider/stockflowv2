### Inventory: poora module ek kahani mein

Inventory module ek sawal ka jawab deta hai: **hamare paas kya hai, kahan hai, aur kis ka hai?**

App koi "current stock" number save nahi karta jise koi type karke badal sake. Operations, Processing, Sales ya
Inventory ki har entry **stock movements** likhti hai: plus ya minus quantity, kisi jagah par, kisi owner ke liye.
Stock screen un movements ka total hai (rule INV-01). Is liye agar koi figure ghalat lage to **Stock Movement
History** dikhati hai ke kis entry ne wo banaya.

Stock in **jagahon (places)** par ho sakta hai: Tana store, Bana store, At sizing, Beams ready, On loom, Bana on
looms, Grey cloth, At processor, Printed, Packed, Fents, Sold awaiting dispatch, Waste.

**Owner**: "Own", ya job work client. Client ka stock hamari building mein hai magar hamari property nahi.

#### Do qism ki screens
| Qism | Screens | Kaam |
|---|---|---|
| Views (read only) | Stock Summary, Yarn Stock, Beam Stock, Cloth Stock, Waste Stock, Stock Movement History | Figures dikhati hain; kuch nahi badalti |
| Entries (stock badalti hain) | Waste Disposal, Than Tools, Yarn Use Change, Stock Adjustment, Opening Stock | Entries save, edit aur cancel |

#### Kaunsi entry istemal karein
| Aap chahte hain | Istemal karein |
|---|---|
| Software shuru karte waqt maujooda stock dalna | Opening Stock |
| Waste nikalna ya dobara istemal karna | Waste Disposal |
| Than ka grade badalna, kaatna, ya rag mark karna | Than Tools |
| Tana yarn ko Bana mein, ya ulta, istemal karna | Yarn Use Change |
| Book ko physical count ke mutabiq theek karna | Stock Adjustment |

#### Kaun kya kar sakta hai (built-in roles)
| Screen | Owner | Manager | Accountant | Viewer |
|---|---|---|---|---|
| Read-only views | View | View | View | View |
| Than Tools, Yarn Use Change | Add, view, edit, cancel | Add, view | View | Access nahi |
| Stock Adjustment, Opening Stock | Add, view, edit, cancel | Access nahi | View | Access nahi |
| Waste Disposal | Add, view, edit, cancel | Add, view | Add, view, edit | View |

Source: `domain/permissions.py` [S]. Owner inhein badal sakta hai. Sirf Owner ki screens chalayi gayin; Stock
Adjustment aur Opening Stock par Manager ka inkaar runtime par confirm hua [R].

#### Evidence tags
[R] app ka code throw-away database par chala kar verify kiya (`tools/docs_inventory.py`); [S] source mein parha;
[U] screen par dekha; [NV] Needs Verification.

#### Is module ki findings, ek jagah
| # | Finding | Asar | Evidence |
|---|---|---|---|
| F1 | Saved Stock Adjustment edit karne par difference aaj ke stock se dobara calculate hota hai (PD-99) | Sirf alfaz badalne se bhi stock badal sakta hai | [R] |
| F2 | Disposal se becha gaya waste "Sold Pounds" column mein nahi aata | "Sold Pounds" 0 dikhata hai aur "Received Pounds" bechi hui quantity jitna kam | [R][S] |
| F3 | Opening yarn ka Yarn Stock mein koi column nahi | Balance sahi hai, magar columns ka jor us ke barabar nahi | [R][S] |
| F4 | Processed, split ya fent mark kiye gaye thans ka status "Adjusted out" aata hai | Status gumrah karta hai; meters sahi hain | [R][S] |
| F5 | Where-Is mein bina quality wali row aati hai aur waste Pounds "Sold Awaiting Dispatch" mein gine jate hain | Ek total mein Pounds, meters aur pieces mil jate hain | [R][U] |
| F6 | Opening Waste Owner = Client qabool karta hai magar waste Own book karta hai | Client ka waste hamara dikhta hai | [R][S] |
| F7 | Opening Stock mein do tabs ka number "3." hai | Sirf dikhawat | [U] |

Documentation ke dauran application ka koi behaviour nahi badla gaya.

<!-- module-extension -->

#### Defect register (27-12-2026 ka audit)

F1 se F7, P1 aur P2 open hain. Application code mein koi tabdeeli nahi ki gayi.

##### F1 (PD-99): purani Stock Adjustment edit karne se stock badalta hai

| Item | Tafseel |
|---|---|
| Defect ID | F1 / PD-99 |
| Module / submodule | Inventory / Stock Adjustment |
| Description | Purani adjustment ka edit save karne par difference aaj ke stock se dobara nikalta hai. |
| Dobara paida karne ke steps | 1. Adjustment save karein (system 275, counted 273). 2. Waste reuse se lot mein 5 Pounds daalein. 3. Adjustment kholein, sirf reason ka text badlein, Save. |
| Expected behaviour | Sirf alfaaz badlein; difference -2 hi rahe. |
| Actual behaviour | System 280 ho jata hai, difference -7, balance 273. Baad wale 5 Pounds nikal jate hain. |
| Business par asar | Sirf text theek karna khamoshi se stock badal sakta hai. |
| Data integrity par asar | Zyada: naye count ke baghair stock quantity badalti hai. |
| Jin modules par asar ho sakta hai | Saare stock views, Sizing, Production, sales availability, Stock at Processors |
| Known workaround | Purani adjustment edit na karein. Jab tak masla investigate aur hal na ho, nayi adjustment banayein. |
| Technical investigation | `StockAdjustment.build` (`services/ops/inventory.py`) har save par, edit par bhi, maujooda balance parhta hai aur counted - system nikalta hai. Dobara khula form bhi maujooda figures dikhata hai. |
| Verification status | Runtime par reproduce hua [R] |
| Business faisla chahiye | Haan: edit asal system quantity rakhe, dobara hisaab kare, ya block ho? |

##### F2: Disposal se bika waste Sold Pounds mein nahi

| Item | Tafseel |
|---|---|
| Defect ID | F2 |
| Module / submodule | Inventory / Waste (Waste Stock) |
| Description | Sell action se bika waste Sold Pounds column mein nahi gina jata. |
| Dobara paida karne ke steps | 1. 13.19 Pounds sizing waste ho. 2. 11 Pounds write off, reuse aur give away karein. 3. Sell action se 1 Pound bechein. 4. Waste Stock kholein. |
| Expected behaviour | Received 13.19, Sold 1.00, Disposed 11.00, Balance 1.19. |
| Actual behaviour | Received 12.19, Sold 0.00, Disposed 11.00, Balance 1.19. |
| Business par asar | Waste ki sale aur received waste kam dikhte hain. |
| Data integrity par asar | Balance sahi hai; report ke do columns ghalat. |
| Jin modules par asar ho sakta hai | Waste Stock, jo bhi waste ko Other Sales se milata ho |
| Known workaround | Unresolved. Koi verify shuda workaround nahi. |
| Technical investigation | `waste_by_source` (`services/inventory/stock.py`) sirf source `waste_sale` ginta hai; Disposal se hui sale source `sale` post karti hai, jo kisi column mein nahi. |
| Verification status | Runtime par reproduce [R] aur source mein parha [S] |
| Business faisla chahiye | Nahi: column mein sale shamil honi chahiye. |

##### F3: opening yarn ka Yarn Stock mein column nahi

| Item | Tafseel |
|---|---|
| Defect ID | F3 |
| Module / submodule | Inventory / Yarn Stock |
| Description | Opening Stock se aaya yarn balance mein hai magar kisi movement column mein nahi. |
| Dobara paida karne ke steps | 1. 200 Pounds ka opening yarn lot likhein. 2. Yarn Stock kholein. |
| Expected behaviour | Columns ka jama balance ke barabar ho. |
| Actual behaviour | Received 0.00, Balance 200. |
| Business par asar | Row apne columns se samajh nahi aati. |
| Data integrity par asar | Balance sahi hai; dikhawa adhoora. |
| Jin modules par asar ho sakta hai | Yarn Stock aur us ke exports |
| Known workaround | Unresolved. Koi verify shuda workaround nahi. Stock Movement History mein opening movement dikhti hai [R]. |
| Technical investigation | `yarn_stock` (`services/inventory/stock.py`) mein source `opening` ka column nahi, na `sale` ka (sale wala case nahi chalaya [NV]). |
| Verification status | Opening case reproduce [R]; sale case sirf source [S] |
| Business faisla chahiye | Haan: kaunsa column, ya naya? |

##### F4: process, split aur fent hue thans Adjusted out dikhte hain

| Item | Tafseel |
|---|---|
| Defect ID | F4 |
| Module / submodule | Inventory / Cloth Stock (By Item) |
| Description | Processing, split ya fent se grey stock chhorne wala than Adjusted out dikhta hai. |
| Dobara paida karne ke steps | 1. Than processing par bhej kar wapas lein, ya split karein, ya fent mark karein. 2. Cloth Stock, By Item kholein. |
| Expected behaviour | Status batae ke kya hua. |
| Actual behaviour | Koi adjustment na hone ke bawajood status Adjusted out (TH-0001, TH-0007, TH-0008). |
| Business par asar | Staff samajh sakta hai ke stock haath se write off hua. |
| Data integrity par asar | Meters sahi; status gumrah karta hai. |
| Jin modules par asar ho sakta hai | Cloth Stock, than tracing, exports |
| Known workaround | Unresolved. Koi verify shuda workaround nahi. Stock Movement History mein than ki movements asal wajah dikhati hain [R]. |
| Technical investigation | `than_status` (`services/inventory/stock.py`) processor par balance ho to At processor, phir Sold ya Delivered; baqi sab Adjusted out. |
| Verification status | Reproduce [R] aur source mein parha [S] |
| Business faisla chahiye | Haan: status ke naam kya hon. |

##### F5: Where-Is mein bika waste kapre ke saath mil jata hai

| Item | Tafseel |
|---|---|
| Defect ID | F5 |
| Module / submodule | Inventory / Cloth Stock (Where-Is) |
| Description | Bika hua magar dispatch na hua waste kapre ke table mein aata hai. |
| Dobara paida karne ke steps | 1. 1 Pound waste bechein, gatepass na banayein. 2. Cloth Stock, Where-Is kholein. |
| Expected behaviour | Sirf kapre ki quantities. |
| Actual behaviour | Khali quality wali row; Sold Awaiting Dispatch mein 1.00 (Pounds) jama. |
| Business par asar | Total ko kapra samajh kar parha nahi ja sakta. |
| Data integrity par asar | Stored data ghalat nahi; total mein units mil jate hain. |
| Jin modules par asar ho sakta hai | Where-Is view aur exports |
| Known workaround | Unresolved. Koi verify shuda workaround nahi. |
| Technical investigation | `where_is` (`services/inventory/cloth.py`) sold-awaiting-dispatch ki har movement leta hai; waste movements ki quality nahi hoti. |
| Verification status | Reproduce [R], screen par dekha [U] |
| Business faisla chahiye | Haan: waste wahan chhupayein ya alag dikhayein? |

##### F6: client ka opening waste Own ke naam book hota hai

| Item | Tafseel |
|---|---|
| Defect ID | F6 |
| Module / submodule | Inventory / Opening Stock (Waste) |
| Description | Waste tab Owner = Client qabool karta hai magar waste Own ke naam save hota hai. |
| Dobara paida karne ke steps | 1. Opening Stock, Waste tab. 2. Owner Client, client chunein. 3. Save. 4. Waste ka owner dekhein. |
| Expected behaviour | Waste client ka ho, ya choice refuse ho. |
| Actual behaviour | Stored owner own hai. |
| Business par asar | Client ka maal hamara dikhta hai aur bik sakta hai. |
| Data integrity par asar | Zyada: stock movement par ghalat owner. |
| Jin modules par asar ho sakta hai | Waste Stock, Disposal, Stock Summary, job work reconciliation |
| Known workaround | Unresolved. Koi verify shuda workaround nahi. |
| Technical investigation | `OpeningWaste.rows` (`services/ops/opening.py`) owner own set karta hai aur `p.movement` bina owner ke bulata hai. |
| Verification status | Reproduce [R] aur source mein parha [S] |
| Business faisla chahiye | Haan: client ka opening waste allow ho, ya choice hata di jaye? |

##### F7: Opening Stock ke do tabs par number 3

| Item | Tafseel |
|---|---|
| Defect ID | F7 |
| Module / submodule | Inventory / Opening Stock |
| Description | Grey Cloth aur Printed, Packed, Fents dono par number 3 hai. |
| Dobara paida karne ke steps | Opening Stock khol kar tab ke naam parhein. |
| Expected behaviour | Har tab ka apna number ho. |
| Actual behaviour | Do tabs 3 se shuru hote hain. |
| Business par asar | Training mein halki uljhan. |
| Data integrity par asar | Koi nahi. |
| Jin modules par asar ho sakta hai | Opening Stock screen |
| Known workaround | Unresolved. Koi verify shuda workaround nahi. Number nahi, tab ka naam istemal karein. |
| Technical investigation | `ui/pages/operations.py` mein dono tab labels 3 se shuru. |
| Verification status | Screen par [U] aur source mein [S] |
| Business faisla chahiye | Nahi. |

**Defect P1: processed lot number ke bajaye internal ID dikhta hai**

| Item | Tafseel |
|---|---|
| Actual behaviour | Summary row *Printed / Packed / Fent Lot* mein internal ID. |
| Expected nateeja (matlooba nateeja, confirm shuda business rule nahi) | Lot number, misaal PL-0001. |
| Dobara paida karne ke steps | 1. Stock Adjustment: Stock Place Printed, lot chunein, ginti aur reason likhein, save karein. 2. Entry par click karein. |
| Jin views par asar | Printed, packed ya fent lot ki Stock Adjustment Detail View: Summary. |
| User par asar | User nahi parh sakta ke kaunsa lot adjust hua. Parhne layak lot number wali row nahi mili. Print / PDF: check nahi hua. |
| Technical wajah | `services/detail_service.py`: naam wali list `_NAMED` mein `processed_lot` nahi, is liye `_name` ID ko waise hi lautata hai. Line tabs mein nested value apni stored key (`packed_lot_id`, `printed_lot_id`) ke saath chhapti hai. |
| Source ka saboot | `services/detail_service.py` mein `_NAMED`, `_name`, `_text`, `_document`; `migrations/0055_opening_stock.sql` mein view `processed_lot`. |
| Database relationship | Stored ID (`lot_id`, `processed_lot_id`, ya `sources` ke andar `packed_lot_id` / `printed_lot_id`) `processed_lot.id` ki taraf ishara karta hai; number `processed_lot.lot_no` hai. |
| Code change chahiye | Haan, sirf display mein. Test ke taur par `processed_lot` memory mein list mein add kiya: Unpack, In-house Packing aur Stock Adjustment wale masle ghayab ho gaye. Is tabdeeli ke saath hidden-field rules test nahi hue. Koi file nahi badli. Line tab ke key naam phir bhi rahenge. |
| Verification status | [R] throwaway databases par Detail View banaya, working tree; Unpack last commit par bhi. [S] |

**Defect P2: cancelled entry ke Effects tab mein internal IDs dikhte hain**

| Item | Tafseel |
|---|---|
| Actual behaviour | Entry cancel karne ke baad Effects tab, table *Stock movements*, column *Item* mein internal ID. |
| Expected nateeja (matlooba nateeja, confirm shuda business rule nahi) | Lot ya beam number, jaisa cancel se pehle. |
| Dobara paida karne ke steps | 1. Opening Stock: opening yarn ya beams save karein. 2. Entry cancel karein. 3. Dobara kholein, Effects tab. |
| Jin views par asar | Cancelled Opening Yarn aur Opening Beams Detail Views: Effects. |
| User par asar | Cancelled entry ki history lot ya beam number se nahi parhi ja sakti. Stock figures par asar nahi. |
| Technical wajah | Number aisi view se dhoonda jata hai jo cancelled entry ke lots ya beams nahi lautati, is liye `_name` ID lautata hai. |
| Source ka saboot | `services/detail_service.py` mein `_name` aur `_NAMED`; views `yarn_lot` aur `beam`. |
| Database relationship | `stock_movement.lot_id` / `beam_id` aisi rows ki taraf hain jo cancel ke baad `yarn_lot` / `beam` nahi lautatein. |
| Code change chahiye | Haan, display mein. Koi fix try nahi ki. |
| Verification status | [R] Bora Entry, Sizing Output, Direct Beam Receipt, Opening Yarn aur Opening Beams throwaway databases par, working tree. Cancelled Sizing Input, Unpack, In-house Packing aur Receive from Processing mein ID nahi dikha. Doosri entry types: test nahi hui. [S] |
