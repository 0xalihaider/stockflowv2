# StockFlow business decision register (Hinglish)

27-12-2026 ki surat-e-haal. In points par client ya business ko faisla karna hai. Documentation ke kaam ne yahan kuch
faisla nahi kiya, aur application ka koi behaviour nahi badla. English copy: `Business_Decision_Register.md`.

Saboot ke nishan: **[R]** throwaway local database par chalaya, **[S]** source code mein parha, **[U]** screen par
dekha, **[NV]** verify nahi hua. In mein se koi case server par nahi chalaya gaya. Is file ka koi business rule
approve nahi hua.

| ID | Mauzu | Faisle ki halat | Code change chahiye |
|---|---|---|---|
| PD-98 | Wohi supplier invoice number do dafa | Open | Sirf agar jawab warning ya block ho |
| PD-99 (F1) | Purani Stock Adjustment edit karna | Open | Sirf agar jawab aaj ke behaviour se alag ho |
| F2 | Bika waste *Sold lbs* mein nahi | Faisle ki zaroorat nahi: defect theek karna hai | Haan |
| F3 | Opening yarn Yarn Stock ke columns mein | Open | Haan, columns ka jor nahi banta |
| F4 | Process, split aur fent hue thans ka status | Open, alfaz chahiye | Haan |
| F5 | Where Is view mein bika waste | Open | Haan |
| F6 | Client ka opening waste Own ke naam | Open | Haan, dono jawab par |
| F7 | Opening Stock ke do tabs par number 3 | Faisle ki zaroorat nahi: label theek karna hai | Haan, sirf label |
| PD-82 | Double-beam loom par do beams | Open, har entry par aik beam ke saath bana hua | Sirf agar dono warp aik kapra bunein |

## PD-98: duplicate supplier invoice

- **Mojooda behaviour:** Bora Entry wohi supplier aur Invoice No dobara baghair warning ke save karti hai. Natija: do payable bills aur stock double.
- **Maloom saboot:** `INV-77` do dafa save karne se BE-0001 aur BE-0002 bane, har aik ka apna bill [R]. `invoice_no` text ke taur par save hota hai aur kabhi search nahi hota [S]. Bill Bora ka number leta hai, is liye supplier ka number bill par nahi [S]. PRD rule SYNC-25 wohi supplier bill par warning maangta hai.
- **Mumkin business asar:** supplier ko do dafa payment ho sakti hai aur yarn stock zyada dikh sakta hai.
- **Sawal (English):** When the same supplier's invoice number is entered again, should the app warn and allow it, block it, or accept it silently? Does one invoice ever arrive in several lorries that you enter separately?
- **Sawal (Hinglish):** Ek hi supplier ka wohi invoice number dobara likha jaye to app warning de kar save kare, bilkul rok de, ya khamoshi se qabool kare? Kya kabhi ek invoice ka maal kai lorries mein aata hai jise aap alag alag entry karte hain?
- **Implementation:** warning ya block ke liye local service aur server function mein check chahiye. Pehle se duplicate entries ka manual review zaroori hai.
- **Related:** Purchase Bill supplier, amount aur din par warning deta hai, invoice number par nahi [S].

## PD-99 (defect F1): purani Stock Adjustment edit karna

- **Mojooda behaviour:** edit save karne par farq aaj ke stock se dobara nikalta hai, chahe sirf reason ka text badla ho.
- **Maloom saboot:** -2 lbs farq wali adjustment ko lot mein 5 lbs add hone ke baad edit kiya. Farq -7 lbs ho gaya aur baad wale 5 lbs nikal gaye [R]. `StockAdjustment.build` har save par mojooda balance parhta hai [S]. Isi edit par server ka behaviour [NV] hai.
- **Mumkin business asar:** alfaz ki durusti chup chaap stock badal sakti hai.
- **Sawal (English):** When an old adjustment is edited, should the original counted difference stay, should the app recalculate against today's stock after showing a warning, or should editing be blocked so that a new adjustment is made?
- **Sawal (Hinglish):** Purani adjustment edit karte waqt asal ginti wala farq wohi rahe, warning dikha kar aaj ke stock se dobara nikle, ya edit band ho aur nayi adjustment banani pare?
- **Implementation:** farq qaim rakhne ya block karne ke liye local service, screen aur server function mein tabdeeli chahiye.
- **Faisle tak:** purani adjustments edit na karein; nayi banayein.

## F2: Disposal se bika waste Sold lbs mein nahi

- **Mojooda behaviour:** Sell action se bika waste, Waste Stock ke *Sold lbs* mein nahi gina jata. *Balance* sahi hai.
- **Maloom saboot:** 1 lb bechne ke baad sizing waste mein Received 12.19 (asal 13.19) aur Sold 0.00 dikha [R]. `waste_by_source` sirf source `waste_sale` ginta hai; Sell action source `sale` post karta hai [S].
- **Mumkin business asar:** waste sales aur mila hua waste kam report hote hain.
- **Sawal:** koi nahi. Column mein yeh sale shamil honi chahiye; client ko sirf fix par razi hona hai.
- **Implementation:** haan, stock query mein.

## F3: opening yarn ka Yarn Stock mein column nahi

- **Mojooda behaviour:** Opening Stock se dala gaya yarn *Balance lbs* mein hai magar kisi movement column mein nahi.
- **Maloom saboot:** lot OP-T1 mein Received 0.00 aur Balance 200 dikha [R]. Query mein source `opening` ka column nahi, aur `sale` ka bhi nahi; sale wala case chalaya nahi gaya [S][NV].
- **Mumkin business asar:** row apne columns se samjhayi nahi ja sakti.
- **Sawal (English):** Should opening yarn and sold yarn each have their own column, or be counted inside *Received lbs* and another existing column?
- **Sawal (Hinglish):** Opening yarn aur beche gaye yarn ke apne alag column hon, ya *Received lbs* aur kisi maujooda column mein gine jayein?
- **Implementation:** haan, stock query aur column list mein. Balances pehle se sahi hain.

## F4: process, split aur fent hue thans "Adjusted out" dikhate hain

- **Mojooda behaviour:** jo than abhi processor ke paas hai woh *At processor* dikhata hai [S]. Processing se wapas aane, split hone ya fent mark hone ke baad *Adjusted out* dikhata hai.
- **Maloom saboot:** TH-0001, TH-0007 aur TH-0008 ne baghair kisi adjustment ke yeh dikhaya [R]. `than_status` processor par balance check karta hai, phir sale aur delivery; baqi sab *Adjusted out* par girta hai [S].
- **Mumkin business asar:** staff samajh sakta hai ke stock haath se write off hua.
- **Sawal (English):** Which status words should these thans show? Suggested choices to confirm or replace: "Processed", "Split", "Fent" (*At processor* already exists).
- **Sawal (Hinglish):** In thans ka status kin alfaz mein dikhe? Tasdeeq ya tabdeeli ke liye tajweez: "Processed", "Split", "Fent" (*At processor* pehle se hai).
- **Implementation:** haan, status calculation mein. Meters pehle se sahi hain.

## F5: bika waste kapre ke Where Is view mein

- **Mojooda behaviour:** bika magar abhi dispatch na hua waste, baghair quality wali row ban kar dikhta hai, aur us ke pounds *Sold Awaiting Dispatch* mein meters aur pieces ke saath jurte hain.
- **Maloom saboot:** us column mein 1 lb dikha [R][U]. `where_is` us jagah ki har movement shamil karta hai [S].
- **Mumkin business asar:** total ko kapre ke taur par nahi parha ja sakta.
- **Sawal (English):** Should sold waste be left out of the cloth view, or shown separately with its own unit?
- **Sawal (Hinglish):** Bika hua waste kapre ke view se hata diya jaye, ya apni unit ke saath alag dikhaya jaye?
- **Implementation:** haan, view query mein. Saved data sahi hai.

## F6: client ka opening waste Own ke naam book hota hai

- **Mojooda behaviour:** Opening Stock ka Waste tab Owner = Client qabool karta hai, phir waste ko Own ke naam save karta hai.
- **Maloom saboot:** saved owner own tha [R]. `OpeningWaste.rows` movement baghair owner ke post karta hai [S].
- **Mumkin business asar:** client ka maal hamara dikhta hai aur becha ja sakta hai.
- **Sawal (English):** Can a client's waste exist on the starting day? If yes, it must be stored under that client; if no, the Client choice should be removed from this tab.
- **Sawal (Hinglish):** Kya shuru ke din kisi client ka waste para ho sakta hai? Agar haan to usi client ke naam save hona chahiye; agar nahi to is tab se Client ka option hata dena chahiye.
- **Implementation:** haan, dono surat mein. Pehle se saved opening waste entries ka review chahiye.

## F7: Opening Stock ke do tabs par number 3

- **Mojooda behaviour:** *3. Grey Cloth* aur *3. Printed, Packed, Fents* dono tabs par number 3 hai.
- **Maloom saboot:** tab labels `ui/pages/operations.py` mein [S]; screen par dekha [U].
- **Mumkin business asar:** training mein halka confusion.
- **Sawal:** koi nahi.
- **Implementation:** haan, label ki tabdeeli.

## PD-82: double-beam loom par do beams

- **Mojooda behaviour:** double-beam mark wale loom par do beams ho sakti hain. Har production entry aur har than in mein se aik ka hota hai, aur screen poochti hai kaunsa [S].
- **Maloom saboot:** `services/ops/weaving.py` kehta hai "this loom has two beams; choose one" [S]. PRD nahi batata ke dono warp aik kapra bunte hain ya do. Documentation scenarios mein chalaya nahi [NV].
- **Mumkin business asar:** agar dono warp aik kapra bunte hain to tana sirf aik beam se kat-ta hai, is liye dono beams ke bache meters, Beam Finished wastage aur cost ghalat hain.
- **Sawal (English):** On your double-beam looms, do the two beams weave one cloth together (warp used from both for the same meters), or two separate cloths?
- **Sawal (Hinglish):** Aap ke double-beam loom par dono beam mil kar ek kapra bunte hain (ek hi meters ke liye dono se tana lagta hai), ya do alag kapre?
- **Implementation:** do alag kapron ke liye kuch nahi. Aik mushtarka kapre ke liye Daily Production, Doffing aur Beam Finished mein tabdeeli chahiye, local aur server dono par.
