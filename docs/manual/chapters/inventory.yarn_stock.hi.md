#### 1. Business Purpose (maqsad)
Lot ba lot dikhata hai ke kitna yarn aaya, kahan gaya aur kitna bacha.

#### 2. UI Overview (screen ka taaruf)
![Yarn Stock](screenshots/inv_yarn_stock.png)

#### 3. Field-by-Field Explanation (har field)
| Field | Matlab |
|---|---|
| Owner | All, Own ya ek client |
| Lot | Ek lot |
| Count | Yarn count |
| Up to | Us date ki position |

#### 4. Buttons and Actions (buttons aur kaam)
| Action | Natija |
|---|---|
| Row par click ya Enter | Lot Detail View |
| Columns | Columns dikhana ya chhupana |
| Excel / PDF / Print | Dikhayi gayi list export |

#### 5. Step-by-Step Workflow (qadam ba qadam)
**Aap kya karna chahte hain:** "lot T-031 kitna bacha hai?" ya "kaunse lots purane hain?" ka jawab.

**Shuru karne se pehle:** lots Bora Entry, job work yarn receipt, ya Opening Stock se bante hain.

1. **Inventory > Yarn Stock** kholein. Har row ek lot hai.
2. **Owner**, **Lot**, **Count** (yarn count, maslan 30) aur **Up to** se list chhoti karein.
3. Row bayen se dayen parhein: *Received Pounds*, *Sent to Sizing*, *Returned* (sizing se wapas),
   *Issued to Looms*, *Purchase Return* (supplier ya client ko wapas), *Use Change* (Tana aur Bana ke darmiyan),
   *Adjusted* (count corrections), *Balance Pounds*.
4. Cost haq wale users ko *Rate per Pound* aur *Value* = balance × rate bhi dikhta hai.
5. *Days in Stock* lot ki date se aaj tak ke din hain.
6. Row par click karein to lot ka Detail View khulta hai.
7. **Search**, **Columns**, **Excel**, **PDF** aur **Print** dikhayi ja rahi list par kaam karte hain; data nahi
   badalte.

**Calculation** [S]: Balance = Tana aur Bana stores mein lot ki saari movements ka total. Sizing par para yarn is
balance mein nahi.

**Amli misaal** [R]: lot T-031 ko 500 Pounds mila, 500 sizing gaya, 38 wapas: balance 38. Lot B-032 ko 500 mila, 205
looms ko issue: balance 295.

**Saved data aur aage istemal:** screen kuch save nahi karti. Sizing Input, Daily Production aur Bana Issue inhi
balances se lete hain.

**Exceptions:** negative balance laal shade hota hai [S]. Jis lot ki cost nahi us ki value khali.

#### 6. Business Logic (kaam ke rules)
`stock.yarn_stock()` movements ko lot aur entry ki qism ke hisab se group karta hai. "Received" Bora,
beam-finished aur doffing returns, aur lot mein reuse hua waste jorta hai.

#### 7. Calculations and Validations (hisaab aur checks)
| Value ya check | Rule |
|---|---|
| Balance Pounds | Lot ki Tana aur Bana store movements ka jama |
| Value | Balance × rate per Pound (sirf cost ka haq ho) |
| Days in Stock | Aaj − lot ki date |

#### 8. Data Flow (data kahan jata hai)
| Qadam | Kya hota hai |
|---|---|
| 1. Filter | Owner, Lot, Count, Up to |
| 2. Parhna | `stock.yarn_stock()` movements ko lot aur source ke hisaab se jorta hai |
| 3. Dikhana | Har lot ki ek row; kuch likha nahi jata |

#### 9. Technical Mapping (code se taluq)
`stock_page.YARN`, `services/inventory/stock.py` (`yarn_stock`, `lot_cost`), view `stock_movement_live`, table
`yarn_lot`. Permission `inventory.yarn_stock`.

#### 10. Module Dependencies (doosre modules se taluq)
Bora Entry, Sizing Input aur Output, Daily Production, Bana Issue, Yarn Purchase Return, Yarn Use Change, Stock
Adjustment, Waste Disposal (Reuse), Opening Stock. Yarn movement ki nayi qism ko yahan column bhi dena hoga, warna
columns ka jor nahi milega (section 14 dekhein).

#### 11. Error Handling (errors)
Read only, is liye validation errors nahi.

#### 12. Edge Cases (khaas halaat)
| Edge case | Kya hota hai | Evidence |
|---|---|---|
| Opening lot | Column ke baghair balance (F3) | [R] |
| Lot mein reuse hua waste | Received mein gina jata hai | [R] |
| Minus balance | Row laal | [S] |

#### 13. Testing Scenarios (test ke tareeqe)
`tests/test_inventory.py` pass [R]. Neeche di findings ka koi test nahi.

#### 14. Known Issues (maloom masail)
**F3 [R][S]:** Opening Stock se aaya yarn *Balance* mein hai magar kisi column mein nahi. Lot OP-T1 ne Received
0.00 aur Balance 200 dikhaya. Isi code mein beche gaye yarn (source type `sale`) ka bhi column nahi [S]; yahan
yarn sale nahi chalayi gayi [NV].

**Yeh bhi [S]:** lot mein reuse hua waste *Received Pounds* mein gina jata hai. Lot B-032 ne 5 Pounds waste reuse ke
baad 505 dikhaya [R].

#### 15. Change-Impact Analysis (badlao ka asar)
| Agar aap badlein | Yeh bhi check karein |
|---|---|
| Yarn ki nayi movement | Us ka column add karein, warna columns balance ke barabar nahi honge |
| Lot costing | Value column, Stock Summary value tile |

#### 16. Verification Status (kya verify hua)
**Needs Verification [NV]. Abhi check nahi hua:** Yarn sale ke baad columns; screen par client lots; doosre roles ki screen; bari lists.

| Cheez | Haalat |
|---|---|
| Source parha | Haan [S] |
| Local database par chalaya | Upar [R] wale hisse |
| Server, doosre roles, bara data | Verify nahi hua |
| Fully Verified | **Nahi** |
