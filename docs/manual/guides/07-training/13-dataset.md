# 13. The Complete Demo Data

Everything of the course on one page. Use it to find a mistake, or to enter the data a second time without help. All of it is invented **DEMO DATA**.

## Masters

Accounts: `Demo Cash` (Cash, opening 100,000) and `Demo Bank` (Bank, opening 1,000,000), both from 01-11-2026.

Parties: `Demo Yarn Traders` (Supplier, 30 credit days) and:

<!-- demo:parties -->

| Party Name | Roles | Credit Days | Sizing Rate per Beam | Credit Limit (Rs) |
| --- | --- | --- | --- | --- |
| `Demo Sizing Works` | `Sizing Unit` | `15` | `6000` | leave as it is |
| `Demo Print House` | `Printer` | `30` | leave as it is | leave as it is |
| `Demo Cloth Buyer` | `Buyer` | `30` | leave as it is | `200000` |
| `Demo Job Client` | `Job Work Client` | `15` | leave as it is | leave as it is |
| `Demo Spares Store` | `Supplier` | `30` | leave as it is | leave as it is |
| `Demo Scrap Buyer` | `Waste Buyer` | leave as it is | leave as it is | leave as it is |

<!-- /demo -->

Qualities: `30×30 / 76×68 / 63"` (grey 260 per meter, packed 900 per piece) and `20×20 / 60×60 / 63"`, both Cotton, Plain.

Workers: `Bashir Demo` (Weaver, contract), `Hamid Demo` (Supervisor, salary 45,000) and:

<!-- demo:contract_workers -->

| Name | Job | Pay Type | Contract Basis | Joining Date |
| --- | --- | --- | --- | --- |
| `Imran Demo` | `Weaver` | `Contract` | `Per meter of cloth` | `01-11-2026` |
| `Tariq Demo` | `Weaver` | `Contract` | `Per meter of cloth` | `01-11-2026` |
| `Yusuf Demo` | `Fitter` | `Contract` | `Per beam fitted` | `01-11-2026` |
| `Kamal Demo` | `Packer` | `Contract` | `Per piece packed` | `01-11-2026` |

<!-- /demo -->

<!-- demo:salary_workers -->

| Name | Job | Pay Type | Monthly Salary | Joining Date |
| --- | --- | --- | --- | --- |
| `Naveed Demo` | `Guard` | `Salary` | `42000` | `01-11-2026` |

<!-- /demo -->

Rates: Weaver 20 per meter for the first quality, and:

<!-- demo:rates -->

| Job | Basis | Rate (Rs) | Effective From | Quality (blank = all) | Grade (blank = all) |
| --- | --- | --- | --- | --- | --- |
| `Weaver` | `Per meter of cloth` | `15` | `01-11-2026` | `30×30 / 76×68 / 63"` | `B` |
| `Weaver` | `Per meter of cloth` | `12` | `01-11-2026` | `20×20 / 60×60 / 63"` | leave as it is |
| `Fitter` | `Per beam fitted` | `500` | `01-11-2026` | leave as it is | leave as it is |
| `Packer` | `Per piece packed` | `15` | `01-11-2026` | leave as it is | leave as it is |

<!-- /demo -->

Looms: `L-01` (Air Jet, 75 in, 600 rpm, target 85 %, Morning Bashir, Night Imran) and:

<!-- demo:looms -->

| Loom No | Loom Type | Loom Width (in) | Hall / Shed | Weavers by Shift |
| --- | --- | --- | --- | --- |
| `L-02` | `Normal Power Loom` | `72` | `Hall 1` | `Morning: Tariq Demo` |

<!-- /demo -->

Others: design `D-101 Blue Leaf` (Printing, 30 per meter), packing spec `Suit 2.5 m` (1 piece per pack, material 5), expense heads `Demo Electricity`, `Demo Tea and Food`, `Demo Loom Spares`.

## All entries by date

The list is made by the program from the finished course. Entries that the program made by itself are included.

<!-- demo:entries -->

| Date | No | Entry | Party or worker | Amount Rs | Status |
| --- | --- | --- | --- | --- | --- |
| 02-11-2026 | BE-0001 | Bora Entry | Demo Yarn Traders |  |  |
| 02-11-2026 | PAY-0001 | Make Payment | Demo Yarn Traders | 35,000.00 |  |
| 03-11-2026 | YR-001 | Yarn Purchase Return | Demo Yarn Traders | 16,000.00 |  |
| 04-11-2026 | SI-001 | Sizing Input | Demo Sizing Works |  |  |
| 06-11-2026 | SO-001 | Sizing Output | Demo Sizing Works |  |  |
| 07-11-2026 | DB-001 | Direct Beam Receipt | Demo Sizing Works | 15,000.00 |  |
| 08-11-2026 | JW-001 | Job Work Order | Demo Job Client |  |  |
| 08-11-2026 | BE-0002 | Bora Entry | Demo Job Client |  |  |
| 08-11-2026 | DB-002 | Direct Beam Receipt | Demo Job Client |  |  |
| 09-11-2026 | BL-0001 | Beam Loading |  |  |  |
| 10-11-2026 | PR-0001 | Daily Production |  |  |  |
| 10-11-2026 | PR-0002 | Daily Production |  |  |  |
| 10-11-2026 | TH-0001 | Doffing |  |  |  |
| 10-11-2026 | TH-0002 | Doffing |  |  |  |
| 10-11-2026 | ATT-2026-11-10 | Attendance |  |  |  |
| 11-11-2026 | PR-0003 | Daily Production |  |  |  |
| 11-11-2026 | PR-0004 | Daily Production |  |  |  |
| 11-11-2026 | TH-0003 | Doffing |  |  |  |
| 11-11-2026 | TH-0004 | Doffing |  |  |  |
| 11-11-2026 | TH-0005 | Doffing |  |  |  |
| 11-11-2026 | ATT-2026-11-11 | Attendance |  |  |  |
| 12-11-2026 | BL-0002 | Beam Loading |  |  |  |
| 12-11-2026 | PR-0005 | Daily Production |  |  |  |
| 12-11-2026 | PR-0006 | Daily Production |  |  |  |
| 12-11-2026 | TH-0006 | Doffing |  |  |  |
| 12-11-2026 | TH-0007 | Doffing |  |  |  |
| 12-11-2026 | LS-0001 | Loom Status |  |  |  |
| 13-11-2026 | LS-0002 | Loom Status |  |  |  |
| 13-11-2026 | BL-0003 | Beam Loading |  |  |  |
| 13-11-2026 | PR-0007 | Daily Production |  |  |  |
| 13-11-2026 | PI-0001 | Send for Processing | Demo Print House |  |  |
| 14-11-2026 | PR-0008 | Daily Production |  |  |  |
| 15-11-2026 | PR-0009 | Daily Production |  |  |  |
| 15-11-2026 | TH-0008 | Doffing |  |  |  |
| 15-11-2026 | ADV-001 | Advance / Loan | Bashir Demo | 2,000.00 |  |
| 15-11-2026 | ADV-002 | Advance / Loan | Naveed Demo | 6,000.00 |  |
| 16-11-2026 | JD-001 | Job Work Delivery | Demo Job Client | 2,700.00 |  |
| 16-11-2026 | GP-0001 | Dispatch Gatepass |  |  |  |
| 16-11-2026 | EA-001 | Earning Adjustment | Tariq Demo | 300.00 |  |
| 17-11-2026 | CYR-001 | Client Yarn Return | Demo Job Client |  |  |
| 17-11-2026 | PR-P-0001 | Receive from Processing | Demo Print House |  |  |
| 18-11-2026 | IP-0001 | In-house Packing |  |  |  |
| 19-11-2026 | UR-001 | Unpack / Re-process |  |  |  |
| 20-11-2026 | SA-0001 | Sales Invoice | Demo Cloth Buyer | 116,000.00 |  |
| 20-11-2026 | GP-0002 | Dispatch Gatepass |  |  |  |
| 20-11-2026 | GP-0002-L1 | Left Gate |  |  |  |
| 22-11-2026 | SR-001 | Sales Return | Demo Cloth Buyer | 4,500.00 |  |
| 23-11-2026 | OS-001 | Other Sales | Demo Scrap Buyer | 320.00 |  |
| 23-11-2026 | RCV-0001 | Receive Payment | Demo Scrap Buyer | 320.00 |  |
| 24-11-2026 | TT-001 | Than Tools |  |  |  |
| 24-11-2026 | YU-001 | Yarn Use Change |  |  |  |
| 24-11-2026 | ADJ-001 | Stock Adjustment |  |  |  |
| 24-11-2026 | WD-001 | Waste Disposal |  |  |  |
| 24-11-2026 | RCV-0002 | Receive Payment | Demo Cloth Buyer | 50,000.00 |  |
| 25-11-2026 | RCV-0003 | Receive Payment | Demo Cloth Buyer | 20,000.00 |  |
| 25-11-2026 | RCV-0004 | Receive Payment | Demo Job Client | 5,000.00 |  |
| 25-11-2026 | PAY-0002 | Make Payment | Demo Yarn Traders | 100,000.00 |  |
| 25-11-2026 | PB-0001 | Purchase Bill | Demo Spares Store | 6,000.00 |  |
| 26-11-2026 | CS-001 | Cheque Status | Demo Cloth Buyer | 50,000.00 |  |
| 26-11-2026 | PAY-0003 | Make Payment | Demo Sizing Works | 18,000.00 |  |
| 26-11-2026 | PAY-0004 | Make Payment | Demo Print House | 5,000.00 |  |
| 26-11-2026 | EX-0001 | Expense |  | 12,000.00 |  |
| 26-11-2026 | EX-0002 | Expense |  | 500.00 |  |
| 27-11-2026 | RCV-0005 | Receive Payment | Demo Cloth Buyer | 10,000.00 |  |
| 28-11-2026 | AT-001 | Account Transfer |  | 50,000.00 |  |
| 30-11-2026 | CS-002 | Cheque Status | Demo Cloth Buyer | 10,000.00 |  |
| 30-11-2026 | CS-003 | Cheque Status | Demo Sizing Works | 18,000.00 |  |
| 30-11-2026 | CPS-0001 | Contract Pay Sheet |  |  |  |
| 30-11-2026 | SAL-2026-11 | Salary Sheet |  |  |  |
| 30-11-2026 | PW-0001 | Pay Worker | Bashir Demo | 5,300.00 |  |
| 30-11-2026 | PW-0002 | Pay Worker | Imran Demo | 3,000.00 |  |
| 30-11-2026 | PW-0003 | Pay Worker | Hamid Demo | 45,375.00 |  |
| 30-11-2026 | EX-0003 | Expense |  | 90.00 | cancelled |
| 30-11-2026 | DCC-001 | Daily Cash Closing |  |  |  |
| the day you do it | BL-0001 | Beam Finished |  |  |  |
| the day you do it | BL-0003 | Beam Finished |  |  |  |
| the day you do it | ML-001 | Lock Month |  |  |  |

<!-- /demo -->

## Figures after each page

Page 3:

<!-- demo:purchase.verify -->

| Open | Look for | You must see |
| --- | --- | --- |
| Inventory > Yarn Stock | T-01, Tana store | **500.00** |
| Inventory > Yarn Stock | B-01, Bana store | **450.00** |
| Finance > Party Ledger | Demo Yarn Traders, closing balance (minus = you owe them) | **-284,000.00** |
| Finance > Cash and Bank Book | Demo Bank, closing balance | **965,000.00** |

<!-- /demo -->

Page 4:

<!-- demo:sizing.verify -->

| Open | Look for | You must see |
| --- | --- | --- |
| Inventory > Yarn Stock | T-01, Tana store | **155.00** |
| Inventory > Waste Stock and Waste Disposal | Sizing waste, Pounds | **8.39** |
| Inventory > Beam Stock | Beams with status Ready | **4.00** |
| Finance > Party Ledger | Demo Sizing Works, closing balance | **-33,000.00** |

<!-- /demo -->

Page 5:

<!-- demo:weaving.verify -->

| Open | Look for | You must see |
| --- | --- | --- |
| Inventory > Cloth Stock > Grey | Grey cloth in stock, meters | **700.00** |
| Inventory > Yarn Stock | B-01, Bana store | **289.00** |
| Inventory > Waste Stock and Waste Disposal | Bana waste, Pounds | **3.40** |
| Inventory > Stock Summary | Tana on the loom, meters | **216.00** |
| Workers and Payroll > Worker Ledger | Bashir Demo | **7,300.00** |
| Workers and Payroll > Worker Ledger | Imran Demo | **6,200.00** |
| Workers and Payroll > Worker Ledger | Yusuf Demo | **1,000.00** |

<!-- /demo -->

Page 6:

<!-- demo:job.verify -->

| Open | Look for | You must see |
| --- | --- | --- |
| Finance > Party Ledger | Demo Job Client, closing balance (plus = they owe you) | **2,700.00** |
| Inventory > Yarn Stock | C-B1, Bana store | **0.00** |
| Workers and Payroll > Worker Ledger | Tariq Demo | **1,200.00** |

<!-- /demo -->

Page 7:

<!-- demo:processing.verify -->

| Open | Look for | You must see |
| --- | --- | --- |
| Inventory > Cloth Stock > Grey | Grey cloth in stock, meters | **400.00** |
| Inventory > Cloth Stock > Printed | Printed cloth in stock, meters | **95.00** |
| Inventory > Cloth Stock > Packed | Packed pieces in stock | **76.00** |
| Inventory > Cloth Stock > Fents | Fents in stock, meters | **7.00** |
| Finance > Party Ledger | Demo Print House, closing balance | **-8,700.00** |
| Workers and Payroll > Worker Ledger | Kamal Demo | **1,170.00** |

<!-- /demo -->

Page 8:

<!-- demo:sales.verify -->

| Open | Look for | You must see |
| --- | --- | --- |
| Finance > Party Ledger | Demo Cloth Buyer, closing balance (plus = they owe you) | **111,500.00** |
| Inventory > Cloth Stock > Grey | Your own grey cloth in stock, meters | **200.00** |
| Inventory > Cloth Stock > Packed | Packed pieces in stock | **11.00** |
| Inventory > Waste Stock and Waste Disposal | Sizing waste, Pounds | **0.39** |
| Finance > Cash and Bank Book | Demo Cash, closing balance | **100,320.00** |

<!-- /demo -->

Page 9:

<!-- demo:inventory.verify -->

| Open | Look for | You must see |
| --- | --- | --- |
| Inventory > Cloth Stock > Grey | Your own grey cloth in stock, meters | **199.00** |
| Inventory > Yarn Stock | T-01, Tana store | **135.00** |
| Inventory > Yarn Stock | T-01, Bana store | **20.00** |
| Inventory > Yarn Stock | B-01, Bana store | **287.00** |
| Inventory > Waste Stock and Waste Disposal | Bana waste, your own and the client's, Pounds | **1.06** |

<!-- /demo -->

Page 10:

<!-- demo:money.verify -->

| Open | Look for | You must see |
| --- | --- | --- |
| Finance > Party Ledger | Demo Cloth Buyer | **42,000.00** |
| Finance > Party Ledger | Demo Job Client (minus = you hold their advance) | **-2,300.00** |
| Finance > Party Ledger | Demo Yarn Traders | **-184,000.00** |
| Finance > Party Ledger | Demo Sizing Works | **-15,000.00** |
| Finance > Party Ledger | Demo Print House | **-3,700.00** |
| Finance > Party Ledger | Demo Spares Store | **-6,000.00** |
| Finance > Cash and Bank Book | Demo Bank | **835,000.00** |
| Finance > Cash and Bank Book | Demo Cash | **169,820.00** |

<!-- /demo -->

Page 11 and the end of the course:

<!-- demo:payroll.verify -->

| Open | Look for | You must see |
| --- | --- | --- |
| Workers and Payroll > Worker Ledger | Bashir Demo | **0.00** |
| Workers and Payroll > Worker Ledger | Imran Demo | **3,200.00** |
| Workers and Payroll > Worker Ledger | Tariq Demo | **1,500.00** |
| Workers and Payroll > Worker Ledger | Yusuf Demo | **1,500.00** |
| Workers and Payroll > Worker Ledger | Kamal Demo | **1,170.00** |
| Workers and Payroll > Worker Ledger | Hamid Demo | **0.00** |
| Workers and Payroll > Worker Ledger | Naveed Demo | **33,200.00** |
| Finance > Cash and Bank Book | Demo Cash | **153,520.00** |
| Finance > Cash and Bank Book | Demo Bank | **789,625.00** |

<!-- /demo -->

Integrity Check:

<!-- demo:integrity.verify -->

| Open | Look for | You must see |
| --- | --- | --- |
| Admin > Integrity Check | Checks with a difference | **0.00** |

<!-- /demo -->

## My figure is different

1. Go back to the first page whose table does not agree with your screen. The mistake is on that page.
2. Compare the entries of that page with the list above: date, quantity, rate.
3. Open the wrong entry, correct it, type a reason and save. See [exercise 1 of page 12](12-results.md#exercise-1-edit-and-cancel-an-entry).
4. If the month is locked, open Finance > Monthly Cost Sheet and press **Unlock month** first.
5. If the program refuses the change because later entries depend on it, start again from zero.

## Reset: start again from zero

The training data is only in the folder of `STOCKFLOW_HOME`. Close the program, then run in PowerShell:

```powershell
$env:STOCKFLOW_HOME = "$HOME\stockflow-training"
$env:STOCKFLOW_DEV_ROLE = "owner"
Remove-Item Env:STOCKFLOW_SUPABASE_URL, Env:STOCKFLOW_SUPABASE_PUBLISHABLE_KEY -ErrorAction SilentlyContinue
Remove-Item -Recurse -Force "$HOME\stockflow-training"
uv run stockflow --paths
uv run stockflow
```

Every path must contain `stockflow-training`. To keep the old copy, do not delete it: use a new folder name in the first line.

!!! warning "Before real work"
    Never enter real data in the training folder, and never delete another folder with these lines. Close the PowerShell window when you finish; the settings end with it.

## Source and verification

- **Verified** by running `tools/docs_demo.py`: every form of the course was filled through the real screen and saved with its own button on an empty throw-away database. The tables were written from that run.
- `src/stockflow/config.py`, `AppPaths.default`; `src/stockflow/app.py`, `dev_session`.
