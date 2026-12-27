#### 1. Business maqsad
Woh tayyar beam record karta hai jo hamari Sizing Input se nahi aaye: khareede hue tayyar beam, ya job-work client ke.

#### 2. Screen [U]
![Data ke sath](screenshots/direct_beam_receipt_data.png)
![Detail View](screenshots/direct_beam_receipt_detail.png)
![Dropdown](screenshots/direct_beam_receipt_dropdown.png)

#### 3. Fields [S]
| Field | Kaise bharta hai | Rules | Kahan kaam aata hai |
|---|---|---|---|
| Date | Haath se | Sahi date | Stock, bill |
| From Party | Dropdown | Supplier, Sizing Unit ya Job Work Client | Bill, owner |
| Owner | Own (bought) / Client (job work); default party role se | Role se mile | Milkiyat |
| Job Work Order | Ikhtiyari | Khula, wahi client | Job work |
| Quality | Dropdown | Zaroori | Ends, count |
| Rate per beam | Haath se | 0 ya zyada; client ke liye nahi | Bill |
| Amount | Haath se; khali = rate × beams | Client ke liye nahi | Bill |
| Vehicle No, Driver | Haath se | Text | Record |
| Beam lines (Count samet) | Line grid | Beam number naya; har beam ka count | Beam stock |

#### 4. Workflow
From Party aur Quality chunen, har beam ki line, khareede beam ke liye rate ya amount, Save.

#### 5. Add line [S]
Har beam ki ek line `document.data.beams_in[]` mein. Kam az kam ek zaroori.

#### 6. Business logic [S]
Har beam Beams ready mein 1 jorta hai. Amount wale khareede beam supplier bill aur ledger credit banate hain aur purane
advance adjust karte hain; due date = date + party ke credit days. Rate/amount na ho: warning, bill nahi. Amount, rate ×
beams se alag ho: warning.

Runtime [R]: 25,000 ka ek beam → Beams ready +1, ledger credit 25,000.

#### 7. Technical mapping
`SPECS["direct_beam"]`, `DirectBeamPage`; `services/ops/direct_beam.py`; server `private.doc_direct_beam`; tables
`document`, `stock_movement`, `bill`, `ledger_line`. Permission `operations.direct_beam_receipt`; switch
`direct_beam_receipt`.

#### 8. Dependencies
Parties, Quality, Job Work Orders leta hai. Beam Loading ko beam; Payables ko bill deta hai.

#### 9. Errors aur edge cases
| Halat | Nateeja |
|---|---|
| Duplicate number [R] | `beam DB-1 is already used: add a suffix, such as DB-1-2` |
| Koi beam nahi [S] | `beams_in: add a beam` |
| Client beam par amount [S] | `a client's beams have no supplier bill` |
| Ghalat role [S] | `the party is not a Job Work Client` / `choose a Supplier or Sizing Unit` |

#### 10. Change ka asar
Beam ka structure Sizing Output jaisa hai, isliye beam key badalne se dono aur view `beam` parhne wali har cheez par
asar parta hai.

#### 11. Test cases
Rate wala khareeda beam: bill. Client beam: bill nahi. Duplicate number: refuse. Load na hua beam cancel: stock se hatta.

#### 12. Needs Verification [NV]
Client-owned receipt chala kar; server upload.
