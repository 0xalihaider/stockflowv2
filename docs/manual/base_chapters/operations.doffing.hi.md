#### 1. Business maqsad
Buna hua kapra loom se **than** (roll) ki shakal mein utarta hai, grey cloth stock mein dalta hai aur record karta hai
ke kamai kis ki hai.

#### 2. Screen [U]
List aur form; saved than par **Print label** aata hai.

![Data ke sath](screenshots/doffing_data.png)
![Detail View](screenshots/doffing_detail.png)
![Dropdown](screenshots/doffing_dropdown.png)

#### 3. Fields [S]
| Field | Kaise bharta hai | Rules |
|---|---|---|
| Date | Haath se | Beam load se pehle nahi |
| Loom; Beam (two-beam loom) | Dropdown | Loom par beam ho |
| Previous beam (than crosses a beam change) | Ikhtiyari | Just pehle wala beam; quality, owner, order same |
| Meters from previous beam | Previous beam ke sath | 0 se zyada aur Meters se kam |
| Meters | Haath se | 0 se zyada |
| Grade | List, default A | |
| Fault Notes | Text | |
| Weight (kg) | Ikhtiyari | Measured GSM nikalta hai (`than_weight_check`) |
| Split Method | By shift meters / Equal / Manual % | |
| Reason for a 0 share | Sirf Manual % | |
| Shares: Worker, Share % | Sirf Manual % | |

#### 4. Workflow
Loom chunen, Meters aur Grade likhen, share split dekhen, Save, Print label.

#### 5. Add line [S]
Share grid sirf Manual % par dikhti hai. Har line ek worker aur percentage hai, than ke sath save hoti hai.

#### 6. Business logic [S]
- Kapra Grey cloth stock mein (than, quality, grade). Uska bana On loom bana se nikalta hai.
- Tana Daily Production post karta hai; Doffing sirf woh post karta hai jo pehle nahi hua.
- Beam par bache kapre (plus tolerance) se zyada refuse; sirf Owner confirm kar sakta hai.
- Warnings: Daily Production se zyada utara; GSM `gsm_alert_pct` se zyada alag; weaver record nahi.
- Split se contract earnings banti hain (contract pay on, rate card zaroori).

Runtime [R]: 25 m grade A → Grey cloth +25 m, On loom bana −4.88 Pounds, split `Akram 100%`.

#### 7. Technical mapping
`SPECS["doffing"]`, `DoffingPage`, `ui/label.py`; `services/ops/weaving.py` (`Doffing`, `_tana`),
`services/ops/earnings.py`; server `private.doc_doffing`; view `than`. Permission `operations.doffing`.

#### 8. Dependencies
Load, Daily Production meters, weavers, rate card leta hai. Than Cloth Stock, Sales, Processing ko; earnings Payroll ko.

#### 9. Errors aur edge cases
| Halat | Nateeja |
|---|---|
| Daily Production se zyada [R] | Popup `75.00 m doffed from beam BM-0101, but Daily Production has only 30.00 m` |
| Beam se zyada, Owner nahi [S] | `more than the cloth left on beam ... only the Owner can confirm it` |
| Previous meters bare [S] | `must be less than the than's meters` |
| Baad mein use hua than cancel [R] | `cannot change: already used by BT-001` |

#### 10. Change ka asar
Than ki keys cloth stock, sales, processing, gatepass, label aur contract pay ko jati hain. Split badalne se ujrat
badalti hai.

#### 11. Test cases
25 m utaren: stock +25. Production se zyada: popup. Manual % split jiska jor 100 ho. Do beam par phaila than.

#### 12. Needs Verification [NV]
Label printer par print; crossed-beam aur manual split chala kar; kamai ki raqam; server upload. 27-12-2026 ko
`test_doffing_v3.py` ke teen tests nayi weaving warnings ki wajah se fail hue.
