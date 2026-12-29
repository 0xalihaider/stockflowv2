# 5. Weaving

The loom takes tana from the beam and bana from the store. A finished roll of cloth is a **than**. Cutting it off the loom is **doffing**. Read [how to read the tables](01-start.md#how-to-read-the-tables) first if you have not done so.

## Exercise 1: Beam Loading

**Goal.** Put beam BM-01 on loom L-01.

**Where.** Operations > Beam Loading.

**Fill the form.**

<!-- demo:load1 -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Loading** |  |  |
| Date (Auto) | `09-11-2026` | The day the beam was put on the loom. |
| Loom (required) | `L-01` | Only looms with room for a beam are listed. |
| Beam (required) | `BM-01 (540 m, own)` | Only Ready beams are listed. |
| Fitter (Knotter) | `Yusuf Demo` | The fitter earns the rate for one beam. |
| **Weavers** |  |  |
| Weavers by shift (Auto) | nothing: the program fills `Morning: Bashir Demo; Night: Imran Demo` | Weaver of each shift for this beam |

Before you save, the form shows:

| Calculated (automatic) | You must see |
| --- | --- |
| Expected Finish | 11-11-2026 |

After you press **Save** the message is `Saved BL-0001`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Stock | Beams ready: BM-01 | -1.00 beam |
| Stock | On loom (tana, meters): BM-01 | +540.00 m |
| Worker Ledger | Yusuf Demo | Earned 500.00 = 1.00 × 500.00 |

<!-- /demo -->

![Beam Loading](screenshots/demo/load1.png)

**What else changes.** The beam is now On loom. The fitter has earned 500.

**Check it.** Yusuf's Worker Ledger shows 500.00.

**Next.** Record the first shift.

## Exercise 2: Daily Production, one shift

**Goal.** Record what the loom wove in the morning shift.

**Where.** Operations > Daily Production, tab **Entries**.

**Fill the form.**

<!-- demo:production1 -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Loom and shift** |  |  |
| Date (Auto) | `10-11-2026` | The day of the shift. |
| Shift (required) | `Morning (12 h)` | One entry for each loom, date and shift. |
| Loom (required) | `L-01` | The running loom. |
| Beam (two-beam loom) | leave empty | Roller holding sized tana |
| Weaver (Auto) | `Bashir Demo` | Who wove. It decides the share of the pay. |
| **Output** |  |  |
| Pick Counter (or Meters) | leave empty | Reading of the loom's pick counter |
| Meters (Auto) | `125` | Meters woven in the shift. |
| **Bana and stoppage** |  |  |
| Bana Lot (with Bana) | `B-01 (450.00 Pounds)` | Only bana lots that fit the beam's cloth and owner are listed. |
| Bana Issued (Pounds) | `25` | Weft given to the loom in this shift. |
| Stop Minutes | `60` | Minutes the loom stood still. |
| Stop Reason | `Power cut` | Needed when there are stop minutes. |

Before you save, the form shows:

| Calculated (automatic) | You must see |
| --- | --- |
| Max Meters | 161.4 |
| Efficiency % | 77.46 |
| Running Efficiency % | 84.51 |
| Bana Expected (Pounds) | 24.40 |
| Picks | 8,500.00 |
| Tana Used (m) | 135.00 |

After you press **Save** the message is `Saved PR-0001`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Stock | Bana store: B-01 | -25.00 Pounds |
| Stock | On loom (bana): BM-01 | +25.00 Pounds |
| Stock | On loom (tana, meters): BM-01 | -135.00 m |

<!-- /demo -->

![Daily Production, one shift](screenshots/demo/production1.png)

**What else changes.** Bana goes from the store to the loom. Tana on the loom falls by 135 m, because 125 m of cloth need 8 % more thread length (crimp).

**Check it.** **Efficiency** compares 125 m with the 161.4 m a loom without any stop could weave.

**Next.** Use the faster way.

## Exercise 3: Daily Production, the shift grid

**Goal.** Record a whole shift for all looms on one page.

**Where.** Operations > Daily Production, tab **Shift grid**. Choose the date and the shift. The program shows every loom that has a beam, with its weaver.

Type Meters, Bana Lot and Bana Pounds. Then press **Save shift**. The message is `1 saved`.

<!-- demo:shifts1 -->

| Date | Shift | Loom | Beam | Weaver | Meters | Bana Lot | Bana Pounds |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 10-11-2026 | Night | L-01 | BM-01 | Imran Demo | 125.00 | B-01 (425.00 Pounds) | 25.00 |

<!-- /demo -->

![The shift grid](screenshots/demo/shift_grid.png)

**What else changes.** The same as in exercise 2.

**Check it.** Tab **Entries** now has 2 entries for 10 November.

**Next.** Cut the first cloth.

## Exercise 4: Doffing

**Goal.** Cut two rolls of 100 m. The program shares the pay between the weavers by the meters each one wove.

**Where.** Operations > Doffing.

**Fill the form.**

<!-- demo:than1 -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Than** |  |  |
| Date (Auto) | `10-11-2026` | The day the roll was cut off the loom. |
| Loom (required) | `L-01` | Only looms with a beam are listed. |
| Beam (two-beam loom) | leave empty | Roller holding sized tana |
| Meters (required) | `100` | Length of the roll. |
| Grade (Auto) | `A` | A is good cloth. The grade can change the pay rate and the sale rate. |
| Weight (kg) | leave empty | Weight of the than in kg |
| Fault Notes | leave empty | Faults seen in the cloth |
| **Weaver shares** |  |  |
| Split Method (Auto) | nothing: the program fills `By shift meters` | How the than is shared between weavers |
| **Than that crosses a beam change** (closed group: click it to open) |  |  |
| Previous beam (than crosses a beam change) | leave empty | Earlier beam, if this than began on it |
| Meters from previous beam | leave empty | Meters of this than woven from the earlier beam |

Before you save, the form shows:

| Calculated (automatic) | You must see |
| --- | --- |
| Shares | Bashir Demo 50% · Imran Demo 50% |

Under the form: `Bashir Demo: 50.00 m × 20.00 = 1,000.00`; `Imran Demo: 50.00 m × 20.00 = 1,000.00`

After you press **Save** the message is `Saved TH-0001`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Stock | Grey cloth: TH-0001 | +100.00 m |
| Stock | On loom (bana): BM-01 | -19.52 Pounds |
| Worker Ledger | Bashir Demo | Earned 1,000.00 = 50.00 × 20.00 |
| Worker Ledger | Imran Demo | Earned 1,000.00 = 50.00 × 20.00 |

<!-- /demo -->

![Doffing](screenshots/demo/than1.png)

Save a second than with exactly the same values. It becomes `TH-0002`.

**What else changes.** Grey cloth is in stock. **Grey** means as it comes from the loom. The bana inside the cloth leaves the loom.

**Check it.** Both weavers wove 125 m. So each of them gets half of the pay.

**Next.** Weave the second day.

## Exercise 5: the second day

Record two more shifts in the **Shift grid**:

<!-- demo:shifts1b -->

| Date | Shift | Loom | Beam | Weaver | Meters | Bana Lot | Bana Pounds |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 11-11-2026 | Morning | L-01 | BM-01 | Bashir Demo | 150.00 | B-01 (400.00 Pounds) | 30.00 |
| 11-11-2026 | Night | L-01 | BM-01 | Imran Demo | 100.00 | B-01 (370.00 Pounds) | 21.00 |

<!-- /demo -->

Then doff three thans, all dated 11 November. `TH-0003` and `TH-0004` are the same, grade A:

<!-- demo:than3 -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Than** |  |  |
| Date (Auto) | `11-11-2026` | The day the roll was cut off the loom. |
| Loom (required) | `L-01` | Only looms with a beam are listed. |
| Beam (two-beam loom) | leave empty | Roller holding sized tana |
| Meters (required) | `100` | Length of the roll. |
| Grade (Auto) | `A` | A is good cloth. The grade can change the pay rate and the sale rate. |
| Weight (kg) | leave empty | Weight of the than in kg |
| Fault Notes | leave empty | Faults seen in the cloth |
| **Weaver shares** |  |  |
| Split Method (Auto) | nothing: the program fills `By shift meters` | How the than is shared between weavers |
| **Than that crosses a beam change** (closed group: click it to open) |  |  |
| Previous beam (than crosses a beam change) | leave empty | Earlier beam, if this than began on it |
| Meters from previous beam | leave empty | Meters of this than woven from the earlier beam |

Before you save, the form shows:

| Calculated (automatic) | You must see |
| --- | --- |
| Shares | Bashir Demo 60% · Imran Demo 40% |

Under the form: `Bashir Demo: 60.00 m × 20.00 = 1,200.00`; `Imran Demo: 40.00 m × 20.00 = 800.00`

After you press **Save** the message is `Saved TH-0003`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Stock | Grey cloth: TH-0003 | +100.00 m |
| Stock | On loom (bana): BM-01 | -19.52 Pounds |
| Worker Ledger | Bashir Demo | Earned 1,200.00 = 60.00 × 20.00 |
| Worker Ledger | Imran Demo | Earned 800.00 = 40.00 × 20.00 |

<!-- /demo -->

The third one, `TH-0005`, has faults. Give it grade B:

<!-- demo:than5 -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Than** |  |  |
| Date (Auto) | `11-11-2026` | The day the roll was cut off the loom. |
| Loom (required) | `L-01` | Only looms with a beam are listed. |
| Beam (two-beam loom) | leave empty | Roller holding sized tana |
| Meters (required) | `100` | Length of the roll. |
| Grade (Auto) | `B` | A is good cloth. The grade can change the pay rate and the sale rate. |
| Weight (kg) | leave empty | Weight of the than in kg |
| Fault Notes | `Weft bars` | Why it is grade B. |
| **Weaver shares** |  |  |
| Split Method (Auto) | nothing: the program fills `By shift meters` | How the than is shared between weavers |
| **Than that crosses a beam change** (closed group: click it to open) |  |  |
| Previous beam (than crosses a beam change) | leave empty | Earlier beam, if this than began on it |
| Meters from previous beam | leave empty | Meters of this than woven from the earlier beam |

Before you save, the form shows:

| Calculated (automatic) | You must see |
| --- | --- |
| Shares | Bashir Demo 60% · Imran Demo 40% |

Under the form: `Bashir Demo: 60.00 m × 15.00 = 900.00`; `Imran Demo: 40.00 m × 15.00 = 600.00`

After you press **Save** the message is `Saved TH-0005`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Stock | Grey cloth: TH-0005 | +100.00 m |
| Stock | On loom (bana): BM-01 | -19.52 Pounds |
| Worker Ledger | Bashir Demo | Earned 900.00 = 60.00 × 15.00 |
| Worker Ledger | Imran Demo | Earned 600.00 = 40.00 × 15.00 |

<!-- /demo -->

Bashir wove 150 m of these 250 m, so Bashir gets 60 %. Grade B pays 15 per meter in place of 20.

**Next.** The beam is empty: 540 m of tana gave 500 m of cloth.

## Exercise 6: Beam Finished

**Goal.** Tell the program that the beam is empty.

**Where.** Operations > Beam Loading. Click entry `BL-0001` in the list. Its Detail View opens. Press **Edit**; the entry is now in the form. Then press **Beam Finished**.

![The question of Beam Finished](screenshots/demo/beam_finished.png)

Leave **Waste** and leave the box unticked. Press **OK**.

<!-- demo:finish1 -->

The message is `Beam finished`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Stock | On loom (bana): BM-01 | -3.40 Pounds |
| Stock | Waste stock: B-01 | +3.40 Pounds |

<!-- /demo -->

**What else changes.** The loom is free. The bana that was issued but is not in the cloth became waste.

!!! note "This entry has today's date"
    Beam Finished does not ask for a date. The program uses today. So this waste does not appear in a November report; it appears in the month in which you do the exercise.

**Next.** Load the next beam.

## Exercise 7: the second beam

**Goal.** Load BM-02 and weave one more day.

**Where.** Operations > Beam Loading, then Daily Production, then Doffing.

**Fill the form.**

<!-- demo:load2 -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Loading** |  |  |
| Date (Auto) | `12-11-2026` | The day the beam was put on the loom. |
| Loom (required) | `L-01` | Only looms with room for a beam are listed. |
| Beam (required) | `BM-02 (540 m, own)` | Only Ready beams are listed. |
| Fitter (Knotter) | `Yusuf Demo` | The fitter earns the rate for one beam. |
| **Weavers** |  |  |
| Weavers by shift (Auto) | nothing: the program fills `Morning: Bashir Demo; Night: Imran Demo` | Weaver of each shift for this beam |

Before you save, the form shows:

| Calculated (automatic) | You must see |
| --- | --- |
| Expected Finish | 14-11-2026 |

After you press **Save** the message is `Saved BL-0002`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Stock | Beams ready: BM-02 | -1.00 beam |
| Stock | On loom (tana, meters): BM-02 | +540.00 m |
| Worker Ledger | Yusuf Demo | Earned 500.00 = 1.00 × 500.00 |

<!-- /demo -->

Two shifts in the grid:

<!-- demo:shifts2 -->

| Date | Shift | Loom | Beam | Weaver | Meters | Bana Lot | Bana Pounds |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 12-11-2026 | Morning | L-01 | BM-02 | Bashir Demo | 150.00 | B-01 (349.00 Pounds) | 30.00 |
| 12-11-2026 | Night | L-01 | BM-02 | Imran Demo | 150.00 | B-01 (319.00 Pounds) | 30.00 |

<!-- /demo -->

Two thans, `TH-0006` and `TH-0007`, with the same values:

<!-- demo:than6 -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Than** |  |  |
| Date (Auto) | `12-11-2026` | The day the roll was cut off the loom. |
| Loom (required) | `L-01` | Only looms with a beam are listed. |
| Beam (two-beam loom) | leave empty | Roller holding sized tana |
| Meters (required) | `100` | Length of the roll. |
| Grade (Auto) | `A` | A is good cloth. The grade can change the pay rate and the sale rate. |
| Weight (kg) | leave empty | Weight of the than in kg |
| Fault Notes | leave empty | Faults seen in the cloth |
| **Weaver shares** |  |  |
| Split Method (Auto) | nothing: the program fills `By shift meters` | How the than is shared between weavers |
| **Than that crosses a beam change** (closed group: click it to open) |  |  |
| Previous beam (than crosses a beam change) | leave empty | Earlier beam, if this than began on it |
| Meters from previous beam | leave empty | Meters of this than woven from the earlier beam |

Before you save, the form shows:

| Calculated (automatic) | You must see |
| --- | --- |
| Shares | Bashir Demo 50% · Imran Demo 50% |

Under the form: `Bashir Demo: 50.00 m × 20.00 = 1,000.00`; `Imran Demo: 50.00 m × 20.00 = 1,000.00`

After you press **Save** the message is `Saved TH-0006`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Stock | Grey cloth: TH-0006 | +100.00 m |
| Stock | On loom (bana): BM-02 | -19.52 Pounds |
| Worker Ledger | Bashir Demo | Earned 1,000.00 = 50.00 × 20.00 |
| Worker Ledger | Imran Demo | Earned 1,000.00 = 50.00 × 20.00 |

<!-- /demo -->

**What else changes.** Two more thans are in stock.

**Check it.** 216 m of tana are still on the loom: 540 − 300 × 1.08.

**Next.** Stop a loom.

## Exercise 8: Loom Status

**Goal.** The power goes off at loom L-02.

**Where.** Operations > Loom Status Board, tab **Loom Status**.

**Fill the form.**

<!-- demo:loom_state -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Loom status** |  |  |
| Date (Auto) | `12-11-2026` | The day it happened. |
| Time (required) | `22:30` | The time it happened, in 24 hours. |
| Loom (required) | `L-02` | Which loom. |
| Status (required) | `Stopped` | Stopped, Repair or Running. |
| Reason (not for Running) (if not Running) | `Power cut` | Needed unless the state is Running. |
| Notes | leave empty | Any remark you want to keep |

After you press **Save** the message is `Saved LS-0001`. The program recorded:

Nothing in the stock or money books; only the entry itself.

<!-- /demo -->

![Loom Status](screenshots/demo/loom_state.png)

**What else changes.** The tile of L-02 on tab **Board** shows Stopped. Reports count the lost minutes.

**Check it.** Look at the board.

**Next.** Check the page.

## Check the page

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

## Next

Go to [6. Job work](06-job-work.md).

## Source and verification

- **Verified** by running `tools/docs_demo.py`: every form on this page was filled through the real screen and saved with its own button on an empty throw-away database. The tables were written from that run. **Beam Finished** was run with its button; its question was answered by the script.
- `src/stockflow/services/ops/weaving.py` (`finish_beam` uses today's date), `services/ops/earnings.py` (`split`).
- Screen chapters: [Beam Loading](../../operations/4-6-beam-loading.md), [Daily Production](../../operations/4-7-daily-production.md), [Doffing](../../operations/4-8-doffing.md), [Loom Status Board](../../operations/4-9-loom-status-board.md).
