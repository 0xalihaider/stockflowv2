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
