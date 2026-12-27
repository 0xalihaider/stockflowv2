**Is module mein saboot ke tags:** [R] aarzi database par chala kar dekha (`tools/docs_scenarios.py`), [S] source code
mein parha, [U] screen par dekha, [NV] Needs Verification (abhi pakka nahi).

#### Module ka taaruf
Operations factory ke kaam ka record rakhta hai: yarn (dhaga) aata hai, sizing par jata hai, beam ban kar wapas aata
hai, loom par charhta hai, bunai hoti hai, aur kapra than (roll) ki shakal mein utarta hai.

```mermaid
flowchart LR
  BE[Bora Entry] --> SI[Sizing Input] --> SO[Sizing Output] --> BL[Beam Loading] --> DP[Daily Production] --> DF[Doffing]
  BE --> YR[Yarn Purchase Return]
  DBR[Direct Beam Receipt] --> BL
  BL --> BF[Beam Finished]
  LS[Loom Status Board] -.repair blocks.-> BL
  JW[Job Work Orders] -.client yarn.-> BE
```

#### Operations mein har Save kaise hota hai [S]
Source: `services/ops/service.py`, `DocumentService.save`.

1. Naye form ko ek pakka `post_id` milta hai, isliye Save do dafa dabane par bhi entry ek hi banti hai.
2. Role ki permission aur feature switch check hote hain. Chhupe ya sirf-dekhne wale fields saaf kiye jate hain (`Locks`).
3. Us entry type ka `build` method validation aur hisaab karta hai.
4. Ek hi SQLite transaction mein `document`, stock (`stock_movement`), paisa (`ledger_line`, `bill`,
   `bill_allocation`, `cash_line`), upload queue (`outbox`) aur audit log likhe jate hain.
5. Stock zero se neeche nahi ja sakta (loom par charha kapra is se mustasna hai).
6. Warning ho to jab tak user **Save anyway?** par Yes na kare, kuch save nahi hota.
7. Upload server function `sf_save_document` ko call karta hai, jo `private.doc_<type>` chalata hai.

**Edit** purani posting ulta (reverse) karke nayi post karta hai; **Reason for change** zaroori hai. **Cancel entry**
asar ulta karta hai aur record rakhta hai. Dono refuse ho jate hain agar baad ki koi entry isay use kar chuki ho [R],
entry pehle se cancel ho, ya server ne refuse ki ho (pehle Sync Conflicts mein hal karen).
`manager_edit_own_same_day` setting on ho to Manager apni aaj ki entry edit kar sakta hai.

#### Aam error messages [S]
| Message | Matlab | Kya karen |
|---|---|---|
| `<field>: required` | Zaroori value khali hai | Bharen |
| `<field> must be above 0` / `0 or more` | Zero ya minus number | Number theek karen |
| `<field>: not found` / `is not active` | Master record nahi ya deactivate hai | Active record chunen |
| `changed by <user> at <time>; reload and try again` | Naya version save ho chuka | Entry dobara kholen |
| `this would leave less than nothing in <place>` | Stock minus ho jata | Quantity aur pichli entries check karen |
| `cannot change: already used by <numbers>` | Baad ki entries is par depend karti hain | Pehle unhen cancel karen |

<!-- module-extension -->

#### Is module ke submodules
| Submodule | Kis kaam ka | Kahan se leta hai | Kahan deta hai |
|---|---|---|---|
| Bora Entry | Yarn ke bags stock mein lena | Parties, Job Work Orders | Yarn Stock, payables |
| Yarn Purchase Return | Yarn supplier ko wapas | Bora Entry | Yarn Stock, ledger |
| Sizing Input | Warp yarn sizing par bhejna | Yarn Stock | Sizing Output |
| Sizing Output | Beams, wastage aur bill lena | Sizing Input | Beam Stock, Waste, payables |
| Direct Beam Receipt | Khareede ya client ke beams | Parties, Quality | Beam Stock, payables |
| Beam Loading | Beam load, move, weft aur finish | Beam Stock | Production, Doffing |
| Daily Production | Shift ke meters, weft aur rukawat | Beam Loading | Efficiency, wages |
| Doffing | Kapra than bana kar utarna | Beam Loading | Cloth Stock, wages |
| Loom Status Board | Running, stopped, repair | Looms | Downtime, load checks |
| Job Work Orders | Client ke bunai orders | Parties, Quality | Bora, Sizing, delivery |

#### Kaun kya kar sakta hai (built-in roles)
| Owner | Manager | Accountant | Viewer |
|---|---|---|---|
| Add, view, edit, cancel | Add, view | View | View |

Is module ke har submenu par lagta hai (`domain/permissions.py`) [S]. Owner inhein badal sakta hai. Sirf Owner ki screens chalayi gayin [R].

#### Defect register (27-12-2026)

Open defects. Application code mein koi tabdeeli nahi ki gayi.

##### bora_entry

**Defect P2: cancelled entry ke Effects tab mein internal IDs dikhte hain**

| Item | Tafseel |
|---|---|
| Actual behaviour | Entry cancel karne ke baad Effects tab, table *Stock movements*, column *Item* mein internal ID. |
| Expected nateeja (matlooba nateeja, confirm shuda business rule nahi) | Lot ya beam number, jaisa cancel se pehle. |
| Dobara paida karne ke steps | 1. Bora Entry: aik lot save karein. 2. Reason ke saath entry cancel karein. 3. Dobara kholein, Effects tab. |
| Jin views par asar | Cancelled Bora Entry Detail View: Effects. |
| User par asar | Cancelled entry ki history lot ya beam number se nahi parhi ja sakti. Stock figures par asar nahi. |
| Technical wajah | Number aisi view se dhoonda jata hai jo cancelled entry ke lots ya beams nahi lautati, is liye `_name` ID lautata hai. |
| Source ka saboot | `services/detail_service.py` mein `_name` aur `_NAMED`; views `yarn_lot` aur `beam`. |
| Database relationship | `stock_movement.lot_id` / `beam_id` aisi rows ki taraf hain jo cancel ke baad `yarn_lot` / `beam` nahi lautatein. |
| Code change chahiye | Haan, display mein. Koi fix try nahi ki. |
| Verification status | [R] Bora Entry, Sizing Output, Direct Beam Receipt, Opening Yarn aur Opening Beams throwaway databases par, working tree. Cancelled Sizing Input, Unpack, In-house Packing aur Receive from Processing mein ID nahi dikha. Doosri entry types: test nahi hui. [S] |

![P2](screenshots/bora_entry_cancelled_effects.png)

##### sizing_output

**Defect P2: cancelled entry ke Effects tab mein internal IDs dikhte hain**

| Item | Tafseel |
|---|---|
| Actual behaviour | Entry cancel karne ke baad Effects tab, table *Stock movements*, column *Item* mein internal ID. |
| Expected nateeja (matlooba nateeja, confirm shuda business rule nahi) | Lot ya beam number, jaisa cancel se pehle. |
| Dobara paida karne ke steps | 1. Sizing Output: beams receive karke save karein. 2. Beam use hone se pehle cancel karein. 3. Effects tab. |
| Jin views par asar | Cancelled Sizing Output Detail View: Effects. |
| User par asar | Cancelled entry ki history lot ya beam number se nahi parhi ja sakti. Stock figures par asar nahi. |
| Technical wajah | Number aisi view se dhoonda jata hai jo cancelled entry ke lots ya beams nahi lautati, is liye `_name` ID lautata hai. |
| Source ka saboot | `services/detail_service.py` mein `_name` aur `_NAMED`; views `yarn_lot` aur `beam`. |
| Database relationship | `stock_movement.lot_id` / `beam_id` aisi rows ki taraf hain jo cancel ke baad `yarn_lot` / `beam` nahi lautatein. |
| Code change chahiye | Haan, display mein. Koi fix try nahi ki. |
| Verification status | [R] Bora Entry, Sizing Output, Direct Beam Receipt, Opening Yarn aur Opening Beams throwaway databases par, working tree. Cancelled Sizing Input, Unpack, In-house Packing aur Receive from Processing mein ID nahi dikha. Doosri entry types: test nahi hui. [S] |

##### direct_beam_receipt

**Defect P2: cancelled entry ke Effects tab mein internal IDs dikhte hain**

| Item | Tafseel |
|---|---|
| Actual behaviour | Entry cancel karne ke baad Effects tab, table *Stock movements*, column *Item* mein internal ID. |
| Expected nateeja (matlooba nateeja, confirm shuda business rule nahi) | Lot ya beam number, jaisa cancel se pehle. |
| Dobara paida karne ke steps | 1. Direct Beam Receipt: aik beam save karein. 2. Beam use hone se pehle cancel karein. 3. Effects tab. |
| Jin views par asar | Cancelled Direct Beam Receipt Detail View: Effects. |
| User par asar | Cancelled entry ki history lot ya beam number se nahi parhi ja sakti. Stock figures par asar nahi. |
| Technical wajah | Number aisi view se dhoonda jata hai jo cancelled entry ke lots ya beams nahi lautati, is liye `_name` ID lautata hai. |
| Source ka saboot | `services/detail_service.py` mein `_name` aur `_NAMED`; views `yarn_lot` aur `beam`. |
| Database relationship | `stock_movement.lot_id` / `beam_id` aisi rows ki taraf hain jo cancel ke baad `yarn_lot` / `beam` nahi lautatein. |
| Code change chahiye | Haan, display mein. Koi fix try nahi ki. |
| Verification status | [R] Bora Entry, Sizing Output, Direct Beam Receipt, Opening Yarn aur Opening Beams throwaway databases par, working tree. Cancelled Sizing Input, Unpack, In-house Packing aur Receive from Processing mein ID nahi dikha. Doosri entry types: test nahi hui. [S] |
