**Saboot ke tags:** [R] aarzi database par chala kar dekha (`tools/docs_processing.py`), [S] source code mein parha,
[U] screen par dekha, [NV] Needs Verification.

#### Module ka taaruf
Processing grey kapre ko printed ya packed kapra banata hai, bahar ke processor par ya factory ke andar.

```mermaid
flowchart LR
  G[Grey thans] --> PI[Send for Processing] --> PR[Receive from Processing] --> PL[Printed or packed lots]
  G --> IP[In-house Packing] --> PK[Packed lots and fents]
  PL --> IP
  PK --> UP[Unpack / Re-process]
  PI -.still out.-> SP[Stock at Processors]
```

Save, edit, cancel aur sync Operations wale tareeqe se chalte hain. `processing` switch poora module chhupata hai;
`in_house_packing` sirf In-house Packing. [S]

<!-- module-extension -->

#### Is module ke submodules
| Submodule | Kis kaam ka | Kahan se leta hai | Kahan deta hai |
|---|---|---|---|
| Send for Processing | Kapra printer ya packer ko | Cloth Stock | Receive, Stock at Processors |
| Receive from Processing | Lots wapas, loss, bill, claim | Send for Processing | Cloth Stock, payables |
| In-house Packing | Factory mein pieces pack | Cloth Stock | Packed lots, wages |
| Unpack / Re-process | Packed maal kholna | Packed lots | Cloth Stock |
| Stock at Processors | Har processor ke paas kya hai | Send and Receive | Statement |

#### Kaun kya kar sakta hai (built-in roles)
| Owner | Manager | Accountant | Viewer |
|---|---|---|---|
| Add, view, edit, cancel | Add, view | View | View |

Is module ke har submenu par lagta hai (`domain/permissions.py`) [S]. Owner inhein badal sakta hai. Sirf Owner ki screens chalayi gayin [R].

#### Defect register (27-12-2026)

Open defects. Application code mein koi tabdeeli nahi ki gayi.

##### unpack

**Defect P1: processed lot number ke bajaye internal ID dikhta hai**

| Item | Tafseel |
|---|---|
| Actual behaviour | Summary row *Packed Lot* mein `b249d548-ce64-49ff-9cee-a65906ff8f24` jaisa ID; Lines tab ke *Sources* column mein `packed_lot_id: <ID>`. |
| Expected nateeja (matlooba nateeja, confirm shuda business rule nahi) | Dono jagah packed lot number, misaal PK-0001. |
| Dobara paida karne ke steps | 1. Unpack / Re-process: koi packed lot kholein aur save karein. 2. List mein entry par click karein. 3. Summary aur Lines parhein. |
| Jin views par asar | Unpack Detail View: Summary aur Lines. |
| User par asar | User un jaghon se nahi parh sakta ke kaunsa lot khola gaya. Summary mein *Lot no* row mein number bhi hai. Print / PDF: check nahi hua. |
| Technical wajah | `services/detail_service.py`: naam wali list `_NAMED` mein `processed_lot` nahi, is liye `_name` ID ko waise hi lautata hai. Line tabs mein nested value apni stored key (`packed_lot_id`, `printed_lot_id`) ke saath chhapti hai. |
| Source ka saboot | `services/detail_service.py` mein `_NAMED`, `_name`, `_text`, `_document`; `migrations/0055_opening_stock.sql` mein view `processed_lot`. |
| Database relationship | Stored ID (`lot_id`, `processed_lot_id`, ya `sources` ke andar `packed_lot_id` / `printed_lot_id`) `processed_lot.id` ki taraf ishara karta hai; number `processed_lot.lot_no` hai. |
| Code change chahiye | Haan, sirf display mein. Test ke taur par `processed_lot` memory mein list mein add kiya: Unpack, In-house Packing aur Stock Adjustment wale masle ghayab ho gaye. Is tabdeeli ke saath hidden-field rules test nahi hue. Koi file nahi badli. Line tab ke key naam phir bhi rahenge. |
| Verification status | [R] throwaway databases par Detail View banaya, working tree; Unpack last commit par bhi. [S] |

![P1](screenshots/unpack_detail.png)

##### inhouse_packing

**Defect P1: processed lot number ke bajaye internal ID dikhta hai**

| Item | Tafseel |
|---|---|
| Actual behaviour | Lines tab ke *Sources* column mein `printed_lot_id: <ID> · meters: 200`. |
| Expected nateeja (matlooba nateeja, confirm shuda business rule nahi) | Printed lot number, misaal PL-0001, parhne layak label ke saath. |
| Dobara paida karne ke steps | 1. In-house Packing: printed lot pack karke save karein. 2. Entry par click karein. 3. Lines tab kholein. |
| Jin views par asar | In-house Packing Detail View: Lines. |
| User par asar | Us column se packed lot ka source lot nahi parha ja sakta. Print / PDF: check nahi hua. |
| Technical wajah | `services/detail_service.py`: naam wali list `_NAMED` mein `processed_lot` nahi, is liye `_name` ID ko waise hi lautata hai. Line tabs mein nested value apni stored key (`packed_lot_id`, `printed_lot_id`) ke saath chhapti hai. |
| Source ka saboot | `services/detail_service.py` mein `_NAMED`, `_name`, `_text`, `_document`; `migrations/0055_opening_stock.sql` mein view `processed_lot`. |
| Database relationship | Stored ID (`lot_id`, `processed_lot_id`, ya `sources` ke andar `packed_lot_id` / `printed_lot_id`) `processed_lot.id` ki taraf ishara karta hai; number `processed_lot.lot_no` hai. |
| Code change chahiye | Haan, sirf display mein. Test ke taur par `processed_lot` memory mein list mein add kiya: Unpack, In-house Packing aur Stock Adjustment wale masle ghayab ho gaye. Is tabdeeli ke saath hidden-field rules test nahi hue. Koi file nahi badli. Line tab ke key naam phir bhi rahenge. |
| Verification status | [R] throwaway databases par Detail View banaya, working tree; Unpack last commit par bhi. [S] |

**Documented modules ke bahar bhi dekha [R]:** Sales Invoice, Lines, *Item* mein `grey|<ID>`; Dispatch Gatepass, Lines, *Item Waiting* mein `<ID>|packed_lot_id|<ID>`. Wajah check nahi hui. Sales abhi document nahi hua.
