# StockFlow: aap se darkar faisle

Tayyari ki tareekh: 27-12-2026. Is document mein kuch bhi tay ya manzoor nahi hua. Software mein koi tabdeeli nahi hui.

**Jawab kaise dein:** box par tick karein ya apna jawab likhein, phir tareekh aur naam likhein. Agar sawal aap ki factory par lagu nahi to yeh likh dein.

Hissa A: software test karte waqt mile points. Hissa B: jahan software pehle se ek tareeqe se chalta hai aur aap ki tasdeeq chahiye.
Yeh Operations, Processing aur Inventory ke hain. Doosre hisson (sales, paisa, mazdoor, reports) ke sawal un ke saath aayenge.

## Hissa A: mile hue points

### PD-98: Ek hi supplier invoice number do dafa

| Item | Tafseel |
|---|---|
| Module | Operations: Bora Entry |
| Software abhi kya karta hai | Doosri entry baghair warning ke save ho jati hai. System do bill aur double yarn dikhata hai. |
| Aasan alfaz mein | Agar ek hi maal ghalti se do dafa likha jaye to koi rok nahi. |
| Yeh kyun zaroori hai | Supplier ko do dafa payment ho sakti hai aur stock zyada dikh sakta hai. |
| Mumkin raaste | ☐ Warning de, sahi ho to save karne de<br>☐ Bilkul save na hone de<br>☐ Baghair warning ke qabool karta rahe<br>☐ Kuch aur (likhein): ______ |
| **Aap se sawal** | **Wohi supplier ka wohi invoice number dobara likha jaye to kya ho? Kya kabhi ek invoice ka maal kai lorries mein aata hai jise aap alag alag entry karte hain?** |
| **Aap ka faisla** |   |
| **Manzoori ki tareekh** |   |
| **Manzoori dene wala (naam aur ohda)** |   |

### PD-99: Purani stock durusti ko edit karna

| Item | Tafseel |
|---|---|
| Module | Inventory: Stock Adjustment |
| Software abhi kya karta hai | Edit save karne par farq aaj ke stock se dobara nikalta hai, chahe sirf alfaz badle hon. Test mein -2 Pounds ki durusti -7 Pounds ban gayi. |
| Aasan alfaz mein | Purani ginti ka muqabla us stock se hota hai jo ginti ke baad badal chuka hai. |
| Yeh kyun zaroori hai | Kisi ke irade ke baghair stock badal sakta hai. |
| Mumkin raaste | ☐ Ginti wale din ka farq hi rahe<br>☐ Saaf warning ke baad aaj ke stock se dobara nikale<br>☐ Edit band ho; nayi durusti banayi jaye<br>☐ Kuch aur (likhein): ______ |
| **Aap se sawal** | **Purani stock durusti edit ho to in mein se kya ho?** |
| **Aap ka faisla** |   |
| **Manzoori ki tareekh** |   |
| **Manzoori dene wala (naam aur ohda)** |   |

### F3: Shuru wala yarn kisi movement column mein nahi

| Item | Tafseel |
|---|---|
| Module | Inventory: Yarn Stock aur Opening Stock |
| Software abhi kya karta hai | Shuru ke stock mein dala yarn balance mein hai, magar kisi column mein nahi ke kahan se aaya. Test mein ek lot mein received 0 aur balance 200 dikha. Beche gaye yarn ka bhi column nahi (program mein parha, test nahi hua). |
| Aasan alfaz mein | Row ke columns jama karke balance nahi banta. |
| Yeh kyun zaroori hai | Staff samajh sakta hai ke figure ghalat hai. |
| Mumkin raaste | ☐ Shuru wale aur beche gaye yarn ke apne column<br>☐ Maujooda columns mein gine, jaise Received<br>☐ Kuch aur (likhein): ______ |
| **Aap se sawal** | **Yarn Stock mein shuru wala aur becha hua yarn kaise dikhe?** |
| **Aap ka faisla** |   |
| **Manzoori ki tareekh** |   |
| **Manzoori dene wala (naam aur ohda)** |   |

### F4: Grey stock se nikle than ke liye alfaz

| Item | Tafseel |
|---|---|
| Module | Inventory: Cloth Stock |
| Software abhi kya karta hai | Jo than abhi processor ke paas hai woh 'At processor' dikhata hai. Processing se wapas aane, tukre hone ya fent mark hone ke baad 'Adjusted out' dikhata hai. |
| Aasan alfaz mein | 'Adjusted out' haath se durusti jaisa lagta hai, jab ke koi durusti nahi hui. |
| Yeh kyun zaroori hai | Staff samajh sakta hai ke stock haath se kaata gaya. |
| Mumkin raaste | ☐ 'Processed', 'Split' aur 'Fent' dikhaye<br>☐ Factory ke apne alfaz<br>☐ 'Adjusted out' hi rahe<br>☐ Kuch aur (likhein): ______ |
| **Aap se sawal** | **Aise than ka status kya likha ho?** |
| **Aap ka faisla** |   |
| **Manzoori ki tareekh** |   |
| **Manzoori dene wala (naam aur ohda)** |   |

### F5: Bika hua waste kapre ke view mein

| Item | Tafseel |
|---|---|
| Module | Inventory: Cloth Stock, Where Is |
| Software abhi kya karta hai | Bika magar abhi na bheja gaya waste baghair quality wali row mein dikhta hai, aur us ke pounds meters aur pieces ke saath jurte hain. |
| Aasan alfaz mein | Waste ke pounds aur kapre ke meters ek total mein jurte hain. |
| Yeh kyun zaroori hai | Total ko kapra nahi samjha ja sakta. |
| Mumkin raaste | ☐ Bika waste kapre ke view se nikal dein<br>☐ Alag, pounds mein dikhayein<br>☐ Kuch aur (likhein): ______ |
| **Aap se sawal** | **Kya bika hua waste kapre ke view mein dikhe?** |
| **Aap ka faisla** |   |
| **Manzoori ki tareekh** |   |
| **Manzoori dene wala (naam aur ohda)** |   |

### F6: Client ka shuru wala waste hamare naam

| Item | Tafseel |
|---|---|
| Module | Inventory: Opening Stock, Waste |
| Software abhi kya karta hai | Screen 'Client' chunne deti hai, phir waste factory ka apna likh deti hai. |
| Aasan alfaz mein | Kisi aur ka maal factory ka dikhta hai. |
| Yeh kyun zaroori hai | Ghalti se becha ja sakta hai. |
| Mumkin raaste | ☐ Client ka waste ho sakta hai: usi client ke naam likhein<br>☐ Nahi ho sakta: is screen se Client ka option hata dein<br>☐ Kuch aur (likhein): ______ |
| **Aap se sawal** | **Shuru ke din kya kisi client ka waste factory mein ho sakta hai?** |
| **Aap ka faisla** |   |
| **Manzoori ki tareekh** |   |
| **Manzoori dene wala (naam aur ohda)** |   |

### PD-82: Do beam wale loom

| Item | Tafseel |
|---|---|
| Module | Operations: Beam Loading, Daily Production, Doffing |
| Software abhi kya karta hai | Har production entry aur har than do mein se ek beam ke naam gina jata hai. |
| Aasan alfaz mein | Requirements nahi batatin ke dono beam ek kapra bunte hain ya do. |
| Yeh kyun zaroori hai | Agar dono ek kapra bunte hain to bacha yarn, waste aur cost ghalat honge. |
| Mumkin raaste | ☐ Do beam do alag kapre bunte hain<br>☐ Do beam mil kar ek kapra bunte hain<br>☐ Factory mein aisa loom nahi<br>☐ Kuch aur (likhein): ______ |
| **Aap se sawal** | **Aap ke do beam wale loom par dono beam mil kar ek kapra bunte hain ya do alag?** |
| **Aap ka faisla** |   |
| **Manzoori ki tareekh** |   |
| **Manzoori dene wala (naam aur ohda)** |   |

### PD-83: Aakhri than utarne se pehle beam khatam karna

| Item | Tafseel |
|---|---|
| Module | Operations: Beam Loading (Beam Finished), Doffing |
| Software abhi kya karta hai | Than record hone tak system beam ko khatam mark nahi karne deta, jab tak user 'The last than runs onto the next beam' par tick na kare. |
| Aasan alfaz mein | Than ek beam par shuru ho kar agli par khatam ho sakta hai, is liye pehli beam khatam hone se pehle record nahi ho sakta. |
| Yeh kyun zaroori hai | Ghalat rule kaam rok deta hai ya meters ghalat beam ke naam likhta hai. |
| Mumkin raaste | ☐ Tick box jaisa hai waisa rahe<br>☐ Pehle than utarna hamesha zaroori ho<br>☐ Beam khatam karne dein, than baad mein record ho<br>☐ Kuch aur (likhein): ______ |
| **Aap se sawal** | **Kya aap ke loom par than ek beam se agli beam par jata hai? Aaj aap ise kaise likhte hain?** |
| **Aap ka faisla** |   |
| **Manzoori ki tareekh** |   |
| **Manzoori dene wala (naam aur ohda)** |   |

### PD-87: Claim kaun banaye aur kaun dekhe

| Item | Tafseel |
|---|---|
| Module | Operations: Bora Entry, Sizing Output (claims) |
| Software abhi kya karta hai | Jo entry save kar sakta hai woh supplier ya sizing unit par claim bhi kar sakta hai. Claim note dekhne ke liye Bora Entry dekhne ka haq chahiye, sizing claim ke liye bhi. |
| Aasan alfaz mein | Requirements mein claim ke liye alag ijazat nahi. |
| Yeh kyun zaroori hai | Claim se doosre karobar ko deni wali raqam kam hoti hai. |
| Mumkin raaste | ☐ Jaisa hai waisa<br>☐ Sirf Owner claim kare<br>☐ Claim ke liye alag ijazat<br>☐ Kuch aur (likhein): ______ |
| **Aap se sawal** | **Factory mein claim kaun banaye aur kaun dekhe?** |
| **Aap ka faisla** |   |
| **Manzoori ki tareekh** |   |
| **Manzoori dene wala (naam aur ohda)** |   |

## Hissa B: mojooda tareeqe ki tasdeeq

### OQ-01: Sizing ka charge per beam hai ya per Pound?

| Item | Tafseel |
|---|---|
| Module | Operations: Sizing Input |
| Software abhi kya karta hai | Dono chune ja sakte hain; pehle per beam bhara hota hai. |
| Aasan alfaz mein | Sizing unit ka charge beam ki ginti se ya yarn ke wazan se lag sakta hai. |
| Yeh kyun zaroori hai | Is se expected sizing bill aur har beam ki laagat banti hai. |
| Mumkin raaste | ☐ Per beam<br>☐ Per Pound<br>☐ Har sizing unit ka alag<br>☐ Kuch aur (likhein): ______ |
| **Aap se sawal** | **Sizing ka charge per beam hai ya per Pound?** |
| **Aap ka faisla** |   |
| **Manzoori ki tareekh** |   |
| **Manzoori dene wala (naam aur ohda)** |   |

### OQ-02: Per-pick rate meter ke hisab se hai ya yard?

| Item | Tafseel |
|---|---|
| Module | Operations: Job Work Orders |
| Software abhi kya karta hai | Setting hai; abhi per meter. |
| Aasan alfaz mein | 'Per pick' conversion rate ke liye lambai ki unit chahiye: meter ya yard. |
| Yeh kyun zaroori hai | Yard meter se chhota hai, is liye ghalat unit se bill ghalat banega. |
| Mumkin raaste | ☐ Per meter<br>☐ Per yard<br>☐ Kuch aur (likhein): ______ |
| **Aap se sawal** | **Per-pick rate meter ke hisab se hai ya yard?** |
| **Aap ka faisla** |   |
| **Manzoori ki tareekh** |   |
| **Manzoori dene wala (naam aur ohda)** |   |

### OQ-03: Kitni shift, aur har shift kitne ghante?

| Item | Tafseel |
|---|---|
| Module | Operations: Daily Production |
| Software abhi kya karta hai | 12 ghante ki do shift; Settings aur lists se badal sakti hain. |
| Aasan alfaz mein | Production har shift ke hisab se likhi jati hai. |
| Yeh kyun zaroori hai | Efficiency aur har weaver ka hissa shift aur ghanton par hai. |
| Mumkin raaste | ☐ 2 x 12 ghante<br>☐ Kuch aur (likhein)<br>☐ Kuch aur (likhein): ______ |
| **Aap se sawal** | **Kitni shift, aur har shift kitne ghante?** |
| **Aap ka faisla** |   |
| **Manzoori ki tareekh** |   |
| **Manzoori dene wala (naam aur ohda)** |   |

### OQ-10: Printer ya packer ko jane wale kapre ka gatepass bhi bane?

| Item | Tafseel |
|---|---|
| Module | Processing: Send and Receive |
| Software abhi kya karta hai | Gatepass nahi; Processing Challan banta hai. |
| Aasan alfaz mein | Printing ya packing ke liye kapra factory se bahar jata hai. |
| Yeh kyun zaroori hai | Is se tay hota hai ke kapre ke saath kaunsa kaghaz jaye aur gate kya check kare. |
| Mumkin raaste | ☐ Challan kaafi hai<br>☐ Gatepass bhi<br>☐ Kuch aur (likhein): ______ |
| **Aap se sawal** | **Printer ya packer ko jane wale kapre ka gatepass bhi bane?** |
| **Aap ka faisla** |   |
| **Manzoori ki tareekh** |   |
| **Manzoori dene wala (naam aur ohda)** |   |

### OQ-11: Contract mazdoori than utarne par banti hai ya daily production meters se?

| Item | Tafseel |
|---|---|
| Module | Operations: Doffing, Daily Production |
| Software abhi kya karta hai | Than utarne par (Doffing); doosra tareeqa setting mein. |
| Aasan alfaz mein | Contract mazdoor meters par kamata hai. Meters do alag entries se liye ja sakte hain. |
| Yeh kyun zaroori hai | Is se tay hota hai ke mazdoor ko kab aur kitna mile. |
| Mumkin raaste | ☐ Doffing par<br>☐ Daily Production se<br>☐ Kuch aur (likhein): ______ |
| **Aap se sawal** | **Contract mazdoori than utarne par banti hai ya daily production meters se?** |
| **Aap ka faisla** |   |
| **Manzoori ki tareekh** |   |
| **Manzoori dene wala (naam aur ohda)** |   |

### OQ-15: Printer kis hisab se charge karta hai, aur kitna loss manzoor hai?

| Item | Tafseel |
|---|---|
| Module | Processing: Send and Receive |
| Software abhi kya karta hai | Wapas mile meter par, 6% loss; har process ke liye badal sakte hain. |
| Aasan alfaz mein | Printer ka bill bheje meter, wapas meter ya piece par ho sakta hai. Printing mein kuch kapra zaya hota hai. |
| Yeh kyun zaroori hai | Is se printer ka bill aur loss ki warning tay hoti hai. |
| Mumkin raaste | ☐ Wapas mile meter par<br>☐ Bheje meter par<br>☐ Per piece<br>☐ Kuch aur (likhein): ______ |
| **Aap se sawal** | **Printer kis hisab se charge karta hai, aur kitna loss manzoor hai?** |
| **Aap ka faisla** |   |
| **Manzoori ki tareekh** |   |
| **Manzoori dene wala (naam aur ohda)** |   |

### OQ-16: Packing factory mein, bahar, ya dono? Pack size kya hain?

| Item | Tafseel |
|---|---|
| Module | Processing: In-house Packing |
| Software abhi kya karta hai | Dono maujood; size Packing Specs mein likhe jate hain. |
| Aasan alfaz mein | Software factory mein packing ya bahar ke packer ko bhejna, dono kar sakta hai. |
| Yeh kyun zaroori hai | Jo screen istemal nahi hoti woh band ki ja sakti hai. |
| Mumkin raaste | ☐ Factory mein<br>☐ Bahar<br>☐ Dono<br>☐ Kuch aur (likhein): ______ |
| **Aap se sawal** | **Packing factory mein, bahar, ya dono? Pack size kya hain?** |
| **Aap ka faisla** |   |
| **Manzoori ki tareekh** |   |
| **Manzoori dene wala (naam aur ohda)** |   |

### OQ-17: Har qisam ke waste ka aam tor par kya hota hai?

| Item | Tafseel |
|---|---|
| Module | Inventory: Waste Stock and Disposal |
| Software abhi kya karta hai | Har waste type ke liye alag; koi ek default nahi. |
| Aasan alfaz mein | Waste becha, dobara istemal, de diya ya khatam likha ja sakta hai. |
| Yeh kyun zaroori hai | Har type ka aam action likhne ka kaam aur ghaltiyan kam karta hai. |
| Mumkin raaste | ☐ Bechna<br>☐ Dobara istemal<br>☐ De dena<br>☐ Khatam likhna<br>☐ Kuch aur (likhein): ______ |
| **Aap se sawal** | **Har qisam ke waste ka aam tor par kya hota hai?** |
| **Aap ka faisla** |   |
| **Manzoori ki tareekh** |   |
| **Manzoori dene wala (naam aur ohda)** |   |

