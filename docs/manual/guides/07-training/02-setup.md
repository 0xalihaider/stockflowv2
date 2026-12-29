# 2. Set Up the Factory

A **master** is a record that you make once and choose many times: a party, a cloth quality, a worker. Before the first purchase, the factory needs its masters. Read [how to read the tables](01-start.md#how-to-read-the-tables) first if you have not done so.

Each master page has a list and a form. Press **New**, fill the form, press **Save**.

## Exercise 1: name the factory

**Goal.** Put the factory's name on prints.

**Where.** Admin > Settings, tab **Factory**.

| Field | What to type or select | Why |
| --- | --- | --- |
| Factory name | `Demo Loom House` | Printed on challans and invoices |
| Address | leave empty | Printed under the name |
| NTN | leave empty | National Tax Number |
| Logo | leave empty | Picture on prints |

Press **Save changes**.

![Settings, tab Factory](screenshots/demo/settings_factory.png)

**What else changes.** Only prints.

**Check it.** Open another page, then Settings again. The name is still there.

**Next.** Make the accounts.

## Exercise 2: cash and bank accounts

**Goal.** Make a cash box and a bank account with the money you start with.

**Where.** Masters > Cash and Bank Accounts.

**Fill the form.**

<!-- demo:cash -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Account** |  |  |
| Account Name (required) | `Demo Cash` | The cash box of the factory. |
| Type (required) | `Cash` | Cash accounts can be counted with Daily Cash Closing. |
| Opening Balance (Optional) | `100000` | The money in the box on the day the books start. |
| Opening Date (Optional) | `01-11-2026` | The course starts on 1 November 2026. |
| **Bank details** (closed group: click it to open) |  |  |
| Bank | leave empty | Bank name |
| Account No | leave empty | Bank account number |
| IBAN | leave empty | International bank account number (IBAN) |

<!-- /demo -->

![cash and bank accounts](screenshots/demo/cash.png)

Now make a second account in the same way:

<!-- demo:accounts -->

| Account Name | Type | Opening Balance | Opening Date |
| --- | --- | --- | --- |
| `Demo Bank` | `Bank` | `1000000` | `01-11-2026` |

<!-- /demo -->

**What else changes.** They can be chosen wherever money comes in or goes out.

**Check it.** Finance > Cash and Bank Book: choose Demo Cash. The opening is 100,000.00.

**Next.** Make the parties.

## Exercise 3: parties

**Goal.** A **party** is everybody you do business with. The **role** decides on which screens a party can be chosen.

**Where.** Masters > Parties.

**Fill the form.**

<!-- demo:supplier -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Party** |  |  |
| Party Name (required) | `Demo Yarn Traders` | The business you buy yarn from. |
| Party Type (required) | `Company` | Company or person; it is information only. |
| Roles (required) | `Supplier` | The role decides on which screens the party can be chosen. |
| **Contact** |  |  |
| Contact Person (Optional) | leave empty | Person to talk to |
| Phone (Optional) | `0300-0000001` | An invented number. |
| City (Optional) | `Demo City` | An invented city. |
| Address (Optional) | leave empty | Postal address |
| **Balance and credit** |  |  |
| Opening Balance (Optional) | leave `0` | Receivable or payable when the party was added |
| Opening Balance Side (Optional) | leave `Receivable` | Receivable or payable |
| Opening As Of (Optional) | leave empty | Date the opening balance is as of |
| Credit Limit (Rs) (Optional) | leave `0` | Highest receivable or payable; days to pay |
| Credit Days (Optional) | `30` | Their bills are due 30 days after the bill date. |
| **Tax numbers, delivery and rates** (closed group: click it to open) |  |  |
| Delivery Addresses | leave empty | Places where this party takes delivery, one address per line |
| NTN | leave empty | National Tax Number |
| STRN | leave empty | Sales Tax Registration Number |
| CNIC | leave empty | National identity card number |
| Over-limit Action | leave `Warn` | Warn or block when the credit limit is crossed |
| Block if overdue more than (days) | leave empty | Block new sales if a bill is overdue more than this many days |
| Sizing Rate per Beam | leave empty | Usual sizing rate per beam with this party |
| Grey Sale Rate per Meter | leave empty | Usual sale rate of one meter of grey cloth |
| Printed Sale Rate per Meter | leave empty | Usual sale rate of one meter of printed cloth |
| Packed Sale Rate per Meter | leave empty | Usual sale rate of one meter of packed cloth |
| Printing Rate per Meter | leave empty | Usual printing charge per meter |
| Packing Rate per Piece | leave empty | Usual packing charge per piece |
| Conversion Rate per Pick | leave empty | Usual job-work fee per pick |

<!-- /demo -->

![parties](screenshots/demo/supplier.png)

Make six more parties. Fill only these fields:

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

The sizing rate of Demo Sizing Works will be copied to the sizing order.

**What else changes.** Each party gets a ledger.

**Check it.** The list shows 7 parties.

**Next.** Make the qualities.

## Exercise 4: cloth qualities

**Goal.** A **quality** is the recipe of a cloth. **Tana** (warp) is the yarn along the length. **Bana** (weft) is the yarn across. The program calculates how much yarn one meter needs.

**Where.** Masters > Quality Master.

**Fill the form.**

<!-- demo:quality -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Warp (tana) and weft (bana)** |  |  |
| Tana Count (required) | `30` | Warp yarn thickness. 30 is finer than 20. |
| Tana Yarn Type (required) | `Cotton` | The warp material. |
| Bana Count (required) | `30` | Weft yarn thickness. |
| Bana Yarn Type (required) | `Cotton` | The weft material. |
| **Fabric** |  |  |
| EPI (required) | `76` | Warp threads in one inch of width. |
| PPI (required) | `68` | Weft threads in one inch of length. |
| Width (in) (required) | `63` | Finished width in inches. |
| Weave (required) | `Plain` | The simplest weave. |
| Quality Name (Auto) | leave empty: the program fills it | Full recipe in the market format |
| **Sale rates** |  |  |
| Standard Sale Rate Grey (per m) (Optional) | `260` | Copied to a sale of grey cloth when you leave the rate empty. |
| Standard Sale Rate Printed (per m) (Optional) | leave empty | Default price per meter of printed cloth |
| Standard Sale Rate Packed (per pc) (Optional) | `900` | Copied to a sale of packed pieces. |
| Conversion Rate (per pick) (Optional) | `0.45` | For job work; not used for this quality in the course. |
| **Advanced specifications** (closed group: click it to open) |  |  |
| Tana Crimp % (required) | leave `8` | Extra tana length used because threads go up and down in weaving; beam length is longer than cloth length |
| Bana Crimp % (required) | leave `5` | Extra bana length; cloth on the loom (reed width) is wider than finished cloth |
| Wastage % (required) | leave `3` | Normal yarn loss in sizing and weaving |
| Reed Count | leave empty | Number of dents (gaps) per inch in the reed (the comb on the loom that spaces the tana) |
| Ends per Dent | leave empty | Tana threads passed through each dent |
| Selvedge Ends | leave empty | Extra tana threads at both edges (kinara) to make strong edges |
| Standard Than Length (m) | leave empty | Normal length of one roll |
| **Calculated values** (closed group: click it to open) |  |  |
| Total Ends (Auto) | nothing: the program fills `4,788` | All tana threads across the beam |
| Reed Width (in) (Auto) | nothing: the program fills `66.15` | Width of the tana in the reed, before the cloth narrows |
| Tana Pounds per meter (Auto) | nothing: the program fills `0.2244` | Weight of tana yarn in one meter of cloth |
| Bana Pounds per meter (Auto) | nothing: the program fills `0.1952` | Weight of bana yarn in one meter of cloth |
| Yarn per meter incl. wastage (Auto) | nothing: the program fills `0.4322` | Total yarn to buy for one meter |
| Picks per meter (Auto) | nothing: the program fills `2,677` | Picks in one meter; used for pick-based pay and conversion bills |
| GSM (Auto) | nothing: the program fills `119` | Weight of one square meter of cloth in grams |
| Expected Meters per Day (24h) (Auto) | leave empty: the program fills it | Meters one loom can weave in a day, per loom type |
| Contract Rates (Auto) | nothing: the program fills `No rate for today. Add one in Workers and Payroll → Contract Rate Card.` | Weaver rate per meter for each grade |
| Latest Cost per Meter (Auto) | leave empty: the program fills it | Latest cost of one meter, from the Cost Sheet |

<!-- /demo -->

![cloth qualities](screenshots/demo/quality.png)

Make a second quality for job work:

<!-- demo:qualities -->

| Tana Count | Tana Yarn Type | Bana Count | Bana Yarn Type | EPI | PPI | Width (in) | Weave |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `20` | `Cotton` | `20` | `Cotton` | `60` | `60` | `63` | `Plain` |

<!-- /demo -->

**What else changes.** Yarn, sizing, production and cost all use these figures.

**Check it.** Open the record from the list. The calculated values are the same as in the table.

**Next.** Make the workers.

## Exercise 5: workers

**Goal.** A **contract** worker is paid for the work done. A **salary** worker is paid by the month.

**Where.** Workers and Payroll > Employees.

**Fill the form.**

<!-- demo:bashir -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Employee** |  |  |
| Name (required) | `Bashir Demo` | The name on lists, slips and the Worker Ledger. |
| Job (required) | `Weaver` | The job picks the rate on the Contract Rate Card. |
| Phone (Optional) | leave empty | Phone number |
| Joining Date (Optional) | `01-11-2026` | Information; a salary worker's pay starts here. |
| **Pay** |  |  |
| Pay Type (required) | `Contract` | Paid for the work done, not by the month. |
| Contract Basis (Optional) | `Per meter of cloth` | A weaver is paid per meter doffed. |
| **Personal details, pay overrides and opening balance** (closed group: click it to open) |  |  |
| Father's Name | leave empty | Father's name |
| CNIC | leave empty | National identity card number |
| Address | leave empty | Postal address |
| Personal Rate Override | leave empty | A special rate for this worker instead of the rate card |
| Pay Cycle | leave empty | How often this worker is normally paid |
| Leaving Date | leave empty | Date the employee left |
| Linked App User | leave empty | App login of this employee |
| Opening Balance (+ payable, - receivable) | leave empty | Wages payable (+) or advance receivable (-) on go-live day |
| Opening As Of | leave empty | Date of the opening balance |

<!-- /demo -->

![workers](screenshots/demo/bashir.png)

Make four more contract workers:

<!-- demo:contract_workers -->

| Name | Job | Pay Type | Contract Basis | Joining Date |
| --- | --- | --- | --- | --- |
| `Imran Demo` | `Weaver` | `Contract` | `Per meter of cloth` | `01-11-2026` |
| `Tariq Demo` | `Weaver` | `Contract` | `Per meter of cloth` | `01-11-2026` |
| `Yusuf Demo` | `Fitter` | `Contract` | `Per beam fitted` | `01-11-2026` |
| `Kamal Demo` | `Packer` | `Contract` | `Per piece packed` | `01-11-2026` |

<!-- /demo -->

Now a worker with a monthly salary:

<!-- demo:hamid -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Employee** |  |  |
| Name (required) | `Hamid Demo` | A worker paid by the month. |
| Job (required) | `Supervisor` | The work this person does. |
| Phone (Optional) | leave empty | Phone number |
| Joining Date (Optional) | `01-11-2026` | Days before this date are not paid. |
| **Pay** |  |  |
| Pay Type (required) | `Salary` | Paid by the month, on the Salary Sheet. |
| Monthly Salary (Optional) | `45000` | The salary for a full month. |
| **Personal details, pay overrides and opening balance** (closed group: click it to open) |  |  |
| Father's Name | leave empty | Father's name |
| CNIC | leave empty | National identity card number |
| Address | leave empty | Postal address |
| Working Days per Month | leave `30` | Days in a full month of salary |
| Overtime Rate Factor | leave `1.0` | Multiplier for overtime pay |
| Pay Cycle | leave empty | How often this worker is normally paid |
| Leaving Date | leave empty | Date the employee left |
| Linked App User | leave empty | App login of this employee |
| Opening Balance (+ payable, - receivable) | leave empty | Wages payable (+) or advance receivable (-) on go-live day |
| Opening As Of | leave empty | Date of the opening balance |

<!-- /demo -->

![A salary worker](screenshots/demo/hamid.png)

<!-- demo:salary_workers -->

| Name | Job | Pay Type | Monthly Salary | Joining Date |
| --- | --- | --- | --- | --- |
| `Naveed Demo` | `Guard` | `Salary` | `42000` | `01-11-2026` |

<!-- /demo -->

**What else changes.** Weavers can be chosen on looms. Salary workers appear in Attendance.

**Check it.** The list shows 7 workers.

**Next.** Set the rates.

## Exercise 6: contract rates

**Goal.** Say what each kind of work pays. A rate for one quality or one grade is more exact, and it wins over a general rate.

**Where.** Workers and Payroll > Contract Rate Card.

**Fill the form.**

<!-- demo:rate_a -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Rate** |  |  |
| Job (required) | `Weaver` | The rate is for this job. |
| Basis (required) | `Per meter of cloth` | Pay = meters × rate. |
| Rate (Rs) (required) | `20` | Rupees for one meter. |
| Effective From (required) | `01-11-2026` | Used for work done from this date. |
| **Applies to (blank = all)** |  |  |
| Quality (blank = all) (Optional) | `30×30 / 76×68 / 63"` | Only for this cloth. Another cloth has its own rate. |
| Grade (blank = all) (Optional) | leave empty | Cloth grade the rate is for; blank means all |
| Loom Type (blank = all) (Optional) | leave empty | Loom type the rate is for; blank means all |
| **End date and notes** (closed group: click it to open) |  |  |
| Effective To | leave empty | Last day the rate applies; blank means no end |
| Notes | leave empty | Any remark about this rate |

<!-- /demo -->

![contract rates](screenshots/demo/rate_a.png)

Four more rates:

<!-- demo:rates -->

| Job | Basis | Rate (Rs) | Effective From | Quality (blank = all) | Grade (blank = all) |
| --- | --- | --- | --- | --- | --- |
| `Weaver` | `Per meter of cloth` | `15` | `01-11-2026` | `30×30 / 76×68 / 63"` | `B` |
| `Weaver` | `Per meter of cloth` | `12` | `01-11-2026` | `20×20 / 60×60 / 63"` | leave as it is |
| `Fitter` | `Per beam fitted` | `500` | `01-11-2026` | leave as it is | leave as it is |
| `Packer` | `Per piece packed` | `15` | `01-11-2026` | leave as it is | leave as it is |

<!-- /demo -->

Grade B cloth pays 15 in place of 20. That is why the grade on Doffing matters to the weaver.

**What else changes.** Doffing, Beam Loading and In-house Packing use these rates.

**Check it.** The list shows 5 rates.

**Next.** Make the looms.

## Exercise 7: looms

**Goal.** A **loom** is the weaving machine. Give each loom its normal weavers, so that you need not type them every day.

**Where.** Masters > Looms.

**Fill the form.**

<!-- demo:loom1 -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Loom** |  |  |
| Loom No (required) | `L-01` | The number painted on the loom. |
| Loom Type (required) | `Air Jet` | The type sets the speed and can choose the pay rate. |
| Loom Width (in) (required) | `75` | Must be at least the reed width of the cloth (66.15 in). |
| Double Beam? (Optional) | leave unticked | Tick if the loom runs two beams |
| Hall / Shed (Optional) | `Hall 1` | Where it stands. |
| **Weavers** |  |  |
| Weavers by Shift (Optional) | `Morning: Bashir Demo; Night: Imran Demo` | Filled in for you on Beam Loading and Daily Production. |
| **Expected output** |  |  |
| Speed for Quality (Optional) | `30×30 / 76×68 / 63"` | Only to look at the speed below. It is not saved. |
| Max Meters per Hour (Auto) | nothing: the program fills `13.45` | The fastest this loom can weave this cloth |
| Expected Meters per Day (shift hours) (Auto) | nothing: the program fills `274.3` | At the efficiency target, over all shifts of a day |
| **Machine settings** (closed group: click it to open) |  |  |
| RPM | `600` | Picks per minute. The program does not know a speed for Air Jet, so type it. |
| Efficiency Target % | `85` | What you expect from this loom. It gives the expected meters per day. |

<!-- /demo -->

![looms](screenshots/demo/loom1.png)

<!-- demo:looms -->

| Loom No | Loom Type | Loom Width (in) | Hall / Shed | Weavers by Shift |
| --- | --- | --- | --- | --- |
| `L-02` | `Normal Power Loom` | `72` | `Hall 1` | `Morning: Tariq Demo` |

<!-- /demo -->

**What else changes.** Beam Loading and Daily Production show the weavers.

**Check it.** Operations > Loom Status Board shows two looms.

**Next.** Make design, packing spec and expense heads.

## Exercise 8: design, packing spec and expense heads

**Goal.** Prepare printing, packing and expenses.

**Where.** Masters > Process Types and Designs, tab **Designs**. The process types Printing and Packing are already in tab **Process Types**.

<!-- demo:design -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Design** |  |  |
| Design No (required) | `D-101` | The number on the screen or the artwork. |
| Name (required) | `Blue Leaf` | Its name. |
| Process Type (required) | `Printing` | This design is for printing. |
| **Colours and rate** (closed group: click it to open) |  |  |
| Colour Ways (one per line) | leave empty | Colours this design is made in, one per line |
| Standard Rate | `30` | Copied as the printing rate per meter. |

<!-- /demo -->

![A design](screenshots/demo/design.png)

Tab **Packing Specs**. A packing spec says how cloth is cut and packed:

<!-- demo:spec -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Packing** |  |  |
| Name (required) | `Suit 2.5 m` | What you call this packing. |
| Piece Length (m) (required) | `2.5` | Cloth in one piece. |
| Pieces per Pack (required) | `1` | Pieces in one pack. |
| **Carton and material cost** (closed group: click it to open) |  |  |
| Packs per Carton | leave empty | Packs in one carton |
| Material Cost per Piece | `5` | Bag and label. Added to the cost of each piece. |

<!-- /demo -->

![A packing spec](screenshots/demo/spec.png)

Masters > Expense Heads. A head is a kind of cost:

<!-- demo:electric -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Expense head** |  |  |
| Head Name (required) | `Demo Electricity` | The kind of cost. |
| Group (required) | `Variable` | It rises when you weave more. Fixed costs do not. |
| Include in Cost per Meter (Optional) | leave ticked | Count this expense in cost per meter |

<!-- /demo -->

![An expense head](screenshots/demo/electric.png)

Two more heads:

<!-- demo:heads -->

| Head Name | Group |
| --- | --- |
| `Demo Tea and Food` | `Fixed` |
| `Demo Loom Spares` | `Variable` |

<!-- /demo -->

**What else changes.** The names appear in the lists of Send for Processing, In-house Packing and Daily Expenses.

**Check it.** Each tab shows the new record.

**Next.** The factory is ready. [Buy yarn](03-yarn.md).

## What about opening stock?

Demo Loom House starts with empty stores, so the course does not use **Inventory > Opening Stock**. A real factory that already has yarn, beams, cloth or debts enters them there once, on its first day. See the chapter [Opening Stock](../../inventory/6-9-opening-stock.md).

## Source and verification

- **Verified** by running `tools/docs_demo.py`: every form on this page was filled through the real screen and saved with its own button on an empty throw-away database. The tables were written from that run. The factory name was saved through the settings service, not by the button **Save changes**.
- `src/stockflow/ui/pages/master_page.py`, `ui/pages/settings.py`, `domain/field_help.py`.
