#### 1. Business purpose
Waste yarn aur kapre ka wazan aur qeemat hoti hai. Yeh screen dikhati hai kitna waste para hai, aur record karti
hai ke us ka kya hua: bika, dobara istemal hua, de diya gaya, client ko wapas gaya, ya write off hua.

#### 2. Screens [U]
![Waste Stock](screenshots/inv_waste.png)
![Disposal](screenshots/inv_waste_disposal.png)

#### 3. Step-by-step workflow
**Waste kahan se aata hai:** Sizing, Daily Production (bana waste), khatam beams (beam ends), processing loss,
than cuts, Opening Stock. Is screen par waste andar type nahi karte.

**A. Waste dekhna (tab Waste Stock)**
Chhe rows, har source ki ek: Sizing, Bana, Beam ends, Loom sweep, Processing loss, Cloth cut / rag. Columns:
*Received Pounds*, *Sold Pounds*, *Disposed Pounds*, *Adjusted*, *Balance Pounds*. Filters: Owner, Up to. Row par double click
se waste movements (saare sources) [S].

**B. Waste nikalna (tab Disposal)**

*Aap kya karna chahte hain:* ek waste type ka kuch wazan stock se nikalna aur wajah record karna.

*Shuru karne se pehle:* waste type, kis ka waste hai, wazan, aur sale ke liye buyer aur rate.

1. **Date** — jis din waste gaya. Aaj ki date se shuru.
2. **Waste Type** — chhe sources mein se ek. Zaroori, kyun ke har source ka apna balance hai.
3. **Owner** — Own, ya client. Client ka waste hamara nahi: sirf wapas ya write off ho sakta hai.
4. **Quantity (Pounds)** — us owner ke us type ke stock se zyada nahi.
5. **Action** — tay karta hai ke aur kya poocha jayega:

| Action | Aur kya chahiye | Save par kya hota hai |
|---|---|---|
| Write off | Reason | Waste kam. Bas |
| Sell | Receiver or Buyer, Rate per Pound | Is entry ke saath **Other Sale** banti hai; wohi stock hilati aur bill banati hai |
| Reuse | Reuse into Lot (apna Bana lot) | Waste kam; Bana lot utna zyada |
| Give away | Receiver or Buyer, Reason | Waste kam |
| Return to client | Owner = wo client | Client waste kam; client receiver |

6. **Notes** — free text.
7. **Save** dabayein. **New** agli entry ke liye form saaf karta hai. Saved entry edit karne se pehle **Reason for
   change** likhein, ya **Cancel entry** istemal karein.

**Add line:** lines nahi hain; ek entry ek waste type.

**Data kahan jata hai:** entry ko number milta hai (WD-001). Movements us type ke sab se purane waste se pehle
likhi jati hain, is liye har ek apna lot ya beam rakhta hai [S]. Sale Other Sale, us ka bill aur party ledger bhi
likhti hai; Dispatch Gatepass tak wazan "Sold awaiting dispatch" mein rehta hai.

**Amli misalein** [R] (13.19 Pounds sizing waste stock mein):
- 5 Pounds write off, reason "Spoiled" → WD-001, waste −5.
- 5 Pounds lot B-032 mein reuse → WD-002, waste −5, Bana store +5.
- 1 Pound 40 par sell → WD-003, Other Sale OS-001, bill 40.00, waste −1, sold awaiting dispatch +1.
- 1 Pound give away, "Charity" → WD-004, waste −1.

**Cancel** [R]: reuse aur sale wali entry cancel ho gayi; cancel movements ulta karta hai.

**Exceptions** [R]: stock se zyada: *"Pounds: only 13.19 Pounds of this waste are in stock"*. Reason ke baghair write
off: *"disposal_reason: required"*.

**Jab Waste tracking off ho** (Feature Control): naya waste banane wali entry hi use foran write off karti hai [S].

#### 4. Fields [S]
| Field | Kaise | Rules |
|---|---|---|
| Date | Manual | |
| Waste Type | Dropdown | Required |
| Owner | Dropdown | Default Own |
| Quantity (Pounds) | Manual | 0 se zyada, stock se zyada nahi |
| Action | Dropdown | Default Write off |
| Receiver or Buyer | Dropdown | Sell, Give away, Return to client par zaroori (return mein owner se) |
| Rate per Pound (Sell) | Manual | Sell par zaroori, 0 se zyada |
| Reuse into Lot | Dropdown | Reuse par zaroori; apna Bana lot |
| Reason | Manual | Give away aur Write off par zaroori |
| Notes | Manual | Optional |

#### 5. Buttons aur actions
Save, New, Cancel entry, Columns, Excel, PDF, Print, Search, From, To, Party, Status [U].

#### 6. Business logic [S]
Purane version ki **Waste Sale** entry band hai (*"Waste Sale is switched off in Feature Control"* [R]); saved
entries parhi ja sakti hain. Ab bechna yahan Sell se, ya Other Sales mein hota hai.

#### 7. Dependencies aur change impact
Sell ke liye Other Sales feature aur Other Sales add karne ka haq chahiye. Buyer credit limit se upar ho to entry
kehti hai sale Other Sales mein karein [S]. Reuse Yarn Stock badalta hai.

#### 8. Errors aur exceptions
| Message | Wajah |
|---|---|
| only … Pounds of this waste are in stock | Wazan us type aur owner ke balance se zyada |
| disposal_reason: required | Reason ke baghair Write off ya Give away |
| a client's waste can only be returned or written off | Client owner ke saath Sell, Reuse ya Give away |
| choose whose waste goes back | Owner Own ke saath Return to client |
| choose a bana lot of our own | Ghalat lot mein Reuse |

#### 9. Technical mapping
`SPECS["waste_disposal"]`, `WasteDisposalPage`; `services/ops/waste.py` (`WasteDisposal`, `write_off_new`);
`DocumentService._sell_waste`; server `private.doc_waste_disposal`. Permission `inventory.waste`.

#### 10. Testing
`tests/test_ops_inventory.py`, `tests/test_accept_iv.py` pass [R].

#### 11. Findings
**F2 [R][S]:** Sell se bika waste *Sold Pounds* mein nahi gina jata, jo sirf purani Waste Sale entry ginta hai. 1 Pound
bechne ke baad sizing ne Received 12.19 (asal 13.19), Sold 0.00, Disposed 11.00, Balance 1.19 dikhaya. Balance
sahi hai; pehle do columns nahi.

#### 12. Needs Verification [NV]
Client waste return runtime par; Sell entry ka server upload; credit-limit message; printing.
