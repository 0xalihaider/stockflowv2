#### 1. Business maqsad
Tana (warp) yarn bahar ke sizing unit ko bhejta hai aur order record karta hai: kitne beam, kitni length, kis rate par.

#### 2. Screen [U]
Baayen list; daayen yarn lot ki grid wala form. Saved entry par **Print challan** (Sizing Challan) aata hai.

![Data ke sath](screenshots/sizing_input_data.png)
![Detail View](screenshots/sizing_input_detail.png)
![Dropdown](screenshots/sizing_input_dropdown.png)

#### 3. Fields [S]
| Field | Kaise bharta hai | Rules | Kahan kaam aata hai |
|---|---|---|---|
| Date | Haath se; aaj | Sahi date | Order ki umar |
| Sizing Party | Dropdown | Role Sizing Unit | Baad mein bill |
| Quality | Dropdown | Zaroori | Ends, crimp |
| Total Ends | Haath se; khali = quality ke ends | 0 se zyada | Zaroori yarn |
| Beam Length (m) | Haath se | 0 se zyada | Zaroori yarn, andazan kapra |
| No. of Beams | Haath se | Poora number, 0 se zyada | Order band karna |
| Sizing Rate | Haath se; khali = party ka default rate | 0 ya zyada | Andazan bill |
| Rate Basis | Per beam (default) / Per Pound | | Bill ka tareeqa |
| Job Work Order | Ikhtiyari; lots ka ek hi order ho to wahi | Khula, wahi client | Job work |
| Vehicle No, Driver | Haath se | Text | Challan |
| Yarn Lot | Line dropdown | Tana lot, repeat nahi; count, yarn type, owner same | Stock |
| Bags Sent | Line | 0 ya zyada | Default wazan |
| Weight (Pounds, part bags) | Line; khali = bags × Pounds/Bag | 0 se zyada, lot balance se zyada nahi | Stock move |

Calculate hone wale: Count, Yarn Type, Owner, Total Bags aur doosri summary rows.

#### 4. Workflow
Sizing Party aur Quality chunen, length, beams aur rate likhen, har lot ke liye Add line, Save, Print challan.

#### 5. Add line [S]
Har line ek tana lot hai, `document.data.lines[]` mein save hoti hai. Sab lines ka count, yarn type aur owner same ho.
Baad mein istemal aur wastage pehli line se pehle kata jata hai; baqi aakhri line leti hai.

#### 6. Business logic [S]
- Zaroori yarn = ek beam ka yarn (ends, length, count) × beams. Spare = wazan − zaroori. Kam yarn par warning.
- Andazan kapra = beam length, quality ke tana crimp ke hisaab se kam.
- Andazan bill = beams × rate, ya Pounds × rate.
- Stock: Tana store −, At sizing +. Yahan koi paisa post nahi hota.

Runtime [R]: 500 Pounds, 1080 m ke 2 beam, 4788 ends, rate 20,000 per beam → zaroori yarn 448.81 Pounds, spare 51.19,
andazan kapra 1000 m, andazan bill 40,000.

#### 7. Technical mapping
`SPECS["sizing_input"]`, `SizingInputPage`; `services/ops/sizing.py` (`SizingInput`, `_lots`); server
`private.doc_sizing_input`; tables `document`, `stock_movement`, `outbox`; view `sizing_order`. Permission
`operations.sizing_input`.

#### 8. Dependencies
Lots (Bora Entry, client yarn), Quality, Parties leta hai. Khula order Sizing Output ko deta hai.

#### 9. Errors aur edge cases
| Halat | Nateeja |
|---|---|
| Balance se zyada wazan [R] | `weight: more than the lot balance (0.00 lbs)` |
| Bana lot [S] | `only tana yarn is sized` |
| Wahi lot do dafa [S] | `lot <no> is entered twice` |
| Alag count/type/owner [S] | `the lots must have the same count, yarn type and owner` |
| Adhoora beam number [S] | `beams: a whole number` |
| Sizing Unit nahi [S] | `party_id: choose a Sizing Unit` |

#### 10. Change ka asar
Sizing Output is entry se `count`, `ends`, `rate`, `rate_basis`, `lines`, `quality_id` parhta hai. Inmein tabdeeli se
wastage, sizing bill, claim aur At sizing stock par asar parta hai.

#### 11. Test cases
500 Pounds bhejen: Tana −500, At sizing +500. Balance se zyada: refuse. Do alag count: refuse. Receipt se pehle cancel:
yarn Tana store mein wapas.

#### 12. Needs Verification [NV]
Challan print; party default rate ka screen par bharna; server upload.
