#### 1. Business purpose
Records ready beams that did not come from our own Sizing Input: beams bought ready, or a job-work client's beams.

#### 2. Screen [U]
![With data](screenshots/direct_beam_receipt_data.png)
![Detail View](screenshots/direct_beam_receipt_detail.png)
![Dropdown](screenshots/direct_beam_receipt_dropdown.png)

#### 3. Fields [S]
| Field | Entered | Rules | Used for |
|---|---|---|---|
| Date | Manual | A date | Stock, bill |
| From Party | Dropdown | Supplier, Sizing Unit or Job Work Client | Bill, owner |
| Owner | Own (bought) / Client (job work); default by party role | Must match the role | Ownership |
| Job Work Order | Optional | Open, same client | Job work |
| Quality | Dropdown | Required | Ends, count |
| Rate per beam | Manual | 0 or more; not for client | Bill |
| Amount | Manual; blank = rate × beams | Not for client | Bill |
| Vehicle No, Driver | Manual | Text | Record |
| Beam lines incl. Count | Line grid | Unique beam number; count per beam | Beam stock |

#### 4. Workflow
Choose From Party and Quality, add one line per beam, enter rate or amount for bought beams, Save.

#### 5. Add line [S]
One line per beam in `document.data.beams_in[]`. At least one is required.

#### 6. Business logic [S]
Each beam adds 1 to Beams ready. Bought beams with an amount make a supplier bill, ledger credit, and use earlier
advances; due date = date + party credit days. No rate or amount: warning, no bill. Amount different from rate ×
beams: warning.

Runtime [R]: one beam at 25,000 → Beams ready +1, ledger credit 25,000.

#### 7. Technical mapping
`SPECS["direct_beam"]`, `DirectBeamPage`; `services/ops/direct_beam.py`; server `private.doc_direct_beam`; tables
`document`, `stock_movement`, `bill`, `ledger_line`. Permission `operations.direct_beam_receipt`; switch
`direct_beam_receipt`.

#### 8. Dependencies
Gets Parties, Quality, Job Work Orders. Gives beams to Beam Loading; bill to Payables.

#### 9. Errors and edge cases
| Case | Result |
|---|---|
| Duplicate number [R] | `beam DB-1 is already used: add a suffix, such as DB-1-2` |
| No beam [S] | `beams_in: add a beam` |
| Client beams with amount [S] | `a client's beams have no supplier bill` |
| Wrong role [S] | `the party is not a Job Work Client` / `choose a Supplier or Sizing Unit` |

#### 10. Change impact
Same beam structure as Sizing Output, so a beam key change affects both and everything that reads view `beam`.

#### 11. Test cases
Bought beam with rate: bill. Client beam: no bill. Duplicate number: refused. Cancel unloaded beam: removed from stock.

#### 12. Needs Verification [NV]
Client-owned receipt at runtime; server upload.
