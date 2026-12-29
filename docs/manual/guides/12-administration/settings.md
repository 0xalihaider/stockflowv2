# Every setting explained

**Admin > Settings** holds the numbers and choices that differ from factory to factory. This page explains each one.

![The Settings screen](screenshots/admin_settings_0.png)

## How settings work

| Question | Answer |
| --- | --- |
| Who can change them? | Only the Owner. The PC code too. |
| For whom do they count? | For all users and all PCs. Exceptions: the tabs **Backup** and **This PC** belong to one PC. |
| When do they work? | On this PC after Save. On other PCs after their next sync. |
| Is a restart needed? | No. Two display settings, Labels language and Help order, need a new sign-in. |
| Does it work offline? | Yes. The change is uploaded later. |
| Are old entries changed? | No. A saved entry keeps its own figures, unless this page says otherwise. Alerts and lists use the new value at once. |
| Is it recorded? | Yes, in the Audit Log. |

When you press **Save**, only changed settings are sent. If one value is wrong, StockFlow names it and still saves the correct ones. If somebody else changed the same setting on another PC, your change goes to Sync Conflicts.

In boxes with several lines, write one pair on each line, for example `Night = 144`.

## Factory

| Setting | What it controls | Default | Advice |
| --- | --- | --- | --- |
| Factory name | The heading of prints | empty | Fill in before the first print |
| Address | The heading of prints | empty | Several lines are allowed |
| NTN | Tax number on prints | empty | Fill in if you print invoices |
| Logo | Picture on prints | none | PNG, JPG or WebP. It is made smaller, to at most 320 × 160 pixels. |

## Yarn and weaving

| Setting | What it controls | Default | Options | Advice and effect |
| --- | --- | --- | --- | --- |
| Weight per bag, if hidden from the user (Pounds) | The bag weight used when the user cannot see that field | 100 | Above 0 | Set your usual bag weight. A wrong value gives wrong stock for such users. |
| Weighed vs bill weight tolerance % | How far the scale may differ from the supplier's bill before a warning | 1 | Percent | Lower finds more short deliveries, but warns more |
| Tana crimp % | Extra warp length lost in the weave. Tana is warp yarn. | 8 | Percent | Starting value for new qualities. Measure your own cloth. |
| Bana crimp % | The same for weft. Bana is weft yarn. | 5 | Percent | As above |
| Wastage % | Expected yarn loss in planning | 3 | Percent | Too low makes orders run short |
| Sizing wastage alert % | Warns when sizing loses more | 3 | Percent | Set to what your sizing unit agreed |
| Sizing open order alert (days) | Days until an unfinished sizing order is shown as late | 15 | Whole days | Set just above the normal time |
| Bana wastage alert % (per beam) | Warns when a finished beam lost too much weft | 5 | Percent | |
| Bana wastage posted at | When weft wastage enters the books | Beam Finished | Beam Finished, Doffing, Daily Production entry | Leave it. The other two work only with an old switch turned on. |
| Cost of reused yarn | Value of waste yarn used again | Source lot cost | Source lot cost, Zero | Zero makes later cloth look cheaper. Ask your accountant. |
| Efficiency target % by loom type | Target efficiency for each loom type. It is used in the expected meters per day of a quality. | empty | `type = %` | Without a target, no expected figure is shown |
| Default RPM by loom type | Speed used when a loom has none | 144 for both types | `type = rpm` | Measure real speeds. Wrong RPM gives wrong efficiency. |
| Pick rate unit | Whether pick rates count per meter or per yard | Per pick per meter | Meter, Yard | The starting value of the rate basis on a new Job Work Order. An order keeps its own basis. Choose it before you enter orders. |
| Than weight / GSM alert % | Warns when a roll is too heavy or light. A than is one roll. GSM is grams per square meter. | 5 | Percent | |
| Sized beam weight over yarn alert % | Warns when a sized beam gained too much weight | 20 | Percent | |
| Beam Finished unwoven alert % | Warns when much warp is left on a finished beam | 5 | Percent | |
| Pick counter vs meters tolerance % | Allowed difference between the counter and typed meters | 1 | Percent | |
| Doffing over beam length allowed % | How much more cloth than beam length may be doffed | 3 | Percent | More than this needs the Owner. Keep it small, because it guards against typing errors. |
| A new entry before this hour is dated yesterday | Night shift date | 6 | 0 to 23. 0 means the calendar date. | Set the hour when your night shift ends |

## Workers

| Setting | What it controls | Default | Options | Advice and effect |
| --- | --- | --- | --- | --- |
| Contract earning split | How the pay of one than is divided between weavers | By shift meters | By shift meters, Equal, Typed by hand | Shift meters needs Daily Production entries |
| Contract earning event | What creates the earning | At Doffing | At Doffing, At Daily Production | Agree it with the workers. Change it only between two pay periods. |
| Minimum wage, monthly (Rs) | Low-earning warning | 40,000 | Amount | Check the legal wage every year |
| Advance needs approval above (Rs) | Advances above this wait for approval | 20,000 | Amount | |
| Advance limit per worker (Rs) | Warns when a worker owes more | 50,000 | Amount | It only warns |
| Working days per month | Divides a monthly salary into days | 30 | 1 to 31 | Changes the pay of new Salary Sheets. Agree it first. |
| Overtime factor | Pay for overtime against normal time | 1.0 | Number | 2.0 means double |
| Days counted per attendance mark | Value of each mark | Present 1, Absent 0, Leave 0, Half day 0.5, Holiday 1 | `mark = days` | Leave = 1 means paid leave |
| Charge sales returns to the weaver | Whether returned cloth can reduce a weaver's pay | Off | On, Off | Turn on only with a written agreement |

## Sales, processing and money

| Setting | What it controls | Default | Options | Advice and effect |
| --- | --- | --- | --- | --- |
| Alert: days at processor | Days until cloth at a processor is shown as late | 15 | Whole days | |
| Over-receipt allowance % | Extra cloth accepted back without approval | 3 | Percent | More than this waits for the Owner |
| Processing bill per | Whether one bill covers an issue or each receipt | Issue | Issue, Receipt | Follow how the processor bills you |
| Awaiting dispatch alert (days) | Days until sold goods that did not leave are shown | 3 | Whole days | |
| Overdue block days (party has none) | Age of an unpaid bill that counts as overdue in the credit check | 60 | Whole days | A party's own value wins |
| New party: over credit limit | Starting choice for **new** parties | Warn | Warn, Block | Existing parties do not change |
| Offline over-limit sale | What happens on a PC without internet | Follow the party | Follow the party, Block | Block is safer, because balances may be old. Only the PC checks it. |
| Warn at this % of a supplier limit | Early warning for purchases | blank | Percent, or blank to warn only when over | 80 is a common choice |
| Sales tax % | Tax on new sales | 0 | Percent | Saved entries keep their own rate |
| Large expense above (Rs) | The limit for large expenses | 50,000 | Amount | |
| Large expense | What happens above the limit | Needs approval | Needs approval, Warn only | Warn only lets it through |
| Paid Now needs the payment right | Whether "Paid Now" on a purchase needs Add on Make Payment | On | On, Off | Off lets a store person pay out cash. Keep it on. |
| Overhead shared for cost by quality | How shared costs are divided | By meters | By meters, By picks | Picks is fairer if some cloth is much denser. It changes the cost reports. |
| Cost Sheet includes per-beam and per-day pay | Whether that pay counts as cost | On | On, Off | |
| Opening Stock is closed | Stops more opening entries | Off | On, Off | Turn on when opening is complete. A locked month also closes it. |
| Unsold stock after (days) | Age for the unsold stock list | 30 | Whole days | |
| Show the Pending Exits card | An extra Dashboard card | Off | On, Off | |

## Display, access and PCs

| Setting | What it controls | Default | Options | Advice and effect |
| --- | --- | --- | --- | --- |
| Decimal places shown | Digits after the point in lists, totals, exports and prints | money 2, lbs 2, meters 1, pieces 0 | 0 to 6 each | Display only. Exact values stay in the books. Forms still show 2 decimals. |
| Labels language | Language of field labels | English | English, Urdu, Both | Needs a new sign-in. A user can have their own. Most labels have no Urdu text yet. |
| Help order | Which help text comes first | English first | English first, Urdu first | Needs a new sign-in |
| Manager can edit own entries the same day | Lets the Manager role correct today's own entries | Off | On, Off | Useful in a busy factory. Copies of Manager do not get it. |
| Log who views salary sheets and the Cost Sheet | Records each viewing | On | On, Off | Keep it on |
| Cost fields hidden without View Costs | The field names that count as cost | 25 names | One name per line | Do not remove names. A removed name becomes visible to roles that should not see costs. |
| Offline sign-in allowed for (days) | Days a person may sign in without internet after the last online sign-in | 3 | 0 to 365. 0 means never. | Longer is easier, but a dismissed user can work longer |
| Than label width and height (mm) | Size of the printed roll label | 50 × 30 | Up to 300 | Measure your label paper |
| PC duties apply | When the list below is enforced | When offline | Never, When offline, Always | The server checks it only with Always |
| PC that enters a document | Which PC may enter which document | empty | `document = PC code` | Stops two offline PCs from doing the same work |

!!! danger "Three settings that affect pay or access"

    Take special care with **Working days per month**, **Contract earning event** and **Cost fields**. A wrong value pays people wrongly or shows costs to the wrong person.

## Number series

Each entry type has a prefix, for example `SA-` for a sales invoice.

- Use capital letters and end with a dash. The longest is 12 characters. No two may be the same.
- A new prefix is used only for **new** entries. Old numbers stay.
- The prefixes of old, retired entry types are fixed.

Change prefixes before you start, not in the middle of a year.

## Backup

These settings belong to **this PC**.

| Setting | Default | Advice |
| --- | --- | --- |
| Backup folder | A folder inside StockFlow's own data folder | Choose a folder on another disk. A backup on the same disk is lost with the disk. |
| Keep for days | 30 | 1 to 3650 |

StockFlow makes one backup each day while it is open. **Back up now** makes one at once. The file is called `stockflow-full-….zip` and holds the database and the attachments.

!!! warning "Backups are not encrypted"

    Anyone who has the file can read everything in it, including pay. Keep the folder private.

To put a backup back, see [Backup and restore](../backup-restore/index.md).

## This PC

The **PC code** has 1 to 4 letters or digits and starts with a letter, for example `A` or `ST1`. It becomes part of entry numbers, so that two PCs offline never use the same number. Give every PC a different code before it works offline. Nobody checks for you that two PCs have different codes.

## Shifts

Shift names and hours are not on this screen. Change them in [Lists](../../masters/10-7-lists.md).

## Source and verification

- **Verified** by reading: `domain/settings.py`, `ui/pages/settings.py`, `services/settings_service.py`, `services/backup.py`, `services/number_series.py`, and the places in `src/stockflow` that use each setting.
- **Verified** by running: the project's settings tests passed on 29 December 2026.
- Advice is **Inferred** from what the setting does. It is not a rule of the program.
