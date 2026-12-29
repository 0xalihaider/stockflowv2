#### 1. Business Purpose
Puts a beam on a loom. The same screen ends a beam (**Beam Finished**), moves it (**Beam Transfer**) and, when Daily
Production is off, issues weft yarn (**Bana Issue to Loom**).

##### Real-world purpose
A sized beam is useless until it is knotted onto a loom. From that moment the loom "holds" that warp: production,
doffing and wages all hang on the load record. This screen covers the life of a beam on a loom: **load**, **move**,
**feed with weft**, and **finish**.

##### When to use it, before you start and common mistakes

- **When to use it:** A beam goes on a loom, moves to another loom or is finished.
- **Before you start:** The beam is ready in Beam Stock and the loom is free.
- **Example (DEMO DATA):** Beam BM-0101 goes on Loom 5. The board then shows the beam on that loom.

Common mistakes:

- Pressing Beam Finished before the last than is doffed. The thans of a finished beam are locked.
- Forgetting to finish an empty beam. The loom then stays occupied.

#### 2. UI Overview
List and form. A saved load adds the buttons Beam Finished and Beam Transfer; Bana Issue to Loom shows only when the
`daily_production` switch is off.

![With data](screenshots/beam_loading_data.png)
![Beam Finished dialog](screenshots/beam_finished_dialog.png)
![Beam Transfer](screenshots/beam_transfer_form.png)
![Bana Issue to Loom](screenshots/bana_issue_form.png)

##### Four forms in one screen
| Form | Opened by | Records |
|---|---|---|
| Beam Loading | The screen itself | Which beam is on which loom, fitter, weavers |
| Beam Transfer | Button on a saved load, or Loom Status Board | A part-woven beam moving looms |
| Bana Issue to Loom | Button (only with Daily Production off), or the board | Weft given to the loom |
| Beam Finished | Button on a saved load | End of the beam, leftover warp and weft wastage |

#### 3. Field-by-Field Explanation
| Form | Field | Rules |
|---|---|---|
| Load | Date | Warning if before the beam arrived |
| Load | Loom | Free loom (1 beam, or 2 on a double-beam loom), not in Repair |
| Load | Beam | Status Ready |
| Load | Fitter (Knotter) | Optional employee |
| Load | Weavers by shift | Filled from the loom; editable |
| Load | Expected Finish | Calculated |
| Beam Finished | Yarn left on the beam | Waste, or Reusable beam-end yarn (Tana store) |
| Beam Finished | The last than runs onto the next beam | Checkbox |
| Transfer | From Loom, Beam (two-beam loom), To Loom, Reason for moving | Reason required; To Loom free |
| Bana Issue | Loom, Beam (two-beam loom), Bana Lot, Bana Issued (Pounds) | Bana lot of the right count and owner |

##### Fields that need care
- **Loom**: a double-beam loom takes two loads; then every later entry asks which **Beam**.
- **Weavers** come from the loom master. Change them here if this beam is woven by others: they decide who earns.
- **Yarn left on the beam**: *Waste* sends the end to waste stock; *Reusable beam-end yarn* makes a new Tana lot.
- **The last than runs onto the next beam**: tick when cloth is still on the loom and will be cut with the next beam.

##### Every box at a glance

Read from the running form on 29-12-2026. A red star (*) on the form means the box must be filled. **Auto** means StockFlow fills it.
A box that the table calls closed at first is under a heading that you click to open.

| Box | Part of the form | Must fill? | Type | What it is |
|---|---|---|---|---|
| **Date** | Loading | Filled by the app, can be changed | Date | Date of the entry |
| **Loom** | Loading | Yes | Choose from the list | Loom number |
| **Beam** | Loading | Yes | Choose from the list | Roller holding sized tana |
| **Fitter (Knotter)** | Loading | No | Choose from the list | Fitter who knotted the beam on the loom |
| **Weavers by shift** | Weavers | Filled by the app, can be changed | One worker list for each shift | Weaver of each shift for this beam |

**List columns:** **No** (number of the entry), **Date**, **Party** (blank when the entry has none), **Status**, **Sync**
(Not yet synced, Synced, Refused or Conflict).

#### 4. Buttons and Actions
No line grid. [S]

| Button | When | Effect |
|---|---|---|
| Save | Loading | Beam leaves Ready and goes On loom |
| Beam Finished | The beam has run out | Dialog; closes the load |
| Beam Transfer | Loom broke down or plan changed | Meters and weft move to the other loom |
| Bana Issue to Loom | Production is not being logged | Weft moves from store to loom |
| Cancel entry | Wrong load or finish | Reversal; refused if later entries depend on it, or the loom now holds another beam |

#### 5. Step-by-Step Workflow
Load: choose Loom and Beam, check weavers, Save. Finish: doff the last than, open the load, press Beam Finished, choose
what happens to left yarn, OK.

##### Walk-through [R]
**Load:** New → choose a free loom → choose a Ready beam → check fitter and weavers → Save. Beams ready −1, On loom
+1,080 m; Expected Finish shown.

**Transfer:** open the load → Beam Transfer → To Loom → reason → Save. In the run, 1,047.6 m and 1.12 Pounds of weft
moved.

**Finish:** first doff the last than (or tick that it crosses) → open the load → **Beam Finished** → choose what
happens to the left yarn → OK. In the run: On loom −1,047.6 m, 217.67 Pounds to waste (beam end) and 10.14 Pounds weft
waste.

#### 6. Business Logic
- Load: Beams ready −1, On loom + beam length. Fitter earning is posted when contract pay is on.
- Expected Finish = date + cloth on beam ÷ expected meters per day.
- Finish: refused while woven meters not doffed exceed `doffing_over_length_pct`, unless the last than crosses.
  Beam end metres = length − cloth × (1 + crimp); its Pounds go to Waste or a new lot `BE-yarn <beam>`. Bana issued above
  what the cloth needed becomes Waste; above `bana_wastage_alert_pct` warns.
- Transfer: remaining meters and bana move to the new loom; cannot be dated before later entries of that beam.

Runtime [R]: load → Beams ready −1, On loom +1080 m. Transfer → 1047.6 m and 1.12 Pounds bana moved. Finish (last than
crosses) → On loom −1047.6, waste 217.67 Pounds beam end and 10.14 Pounds bana.

#### 7. Calculations and Validations
##### Calculations
| Value | Formula |
|---|---|
| Cloth on the beam | Beam length ÷ (1 + tana crimp) |
| Expected Finish | Load date + cloth ÷ expected meters per day, rounded up |
| Not doffed | Daily Production meters − doffed meters |
| Beam end meters | Beam length − cloth woven × (1 + crimp), not below 0 |
| Beam end Pounds | Beam yarn Pounds in proportion to end meters (F-50) |

##### All checks (source: `BeamLoading`, `BeamTransfer`, `BeamFinish`, `BanaIssue`)
| Check | Message |
|---|---|
| Loom has room | `loom_id: this loom already has a beam` / `two beams` |
| Loom not in Repair | `<loom> is in Repair: mark it Running on Loom Status first` |
| Beam Ready | `beam_id: the beam is <status>, not ready` |
| Loom has a beam | `loom_id: there is no beam on this loom`; `beam_id: this loom has two beams; choose one` |
| Date order | `date: is before the beam was on this loom`; `is before entries already made on this beam` |
| Transfer target | `the beam is already on this loom`; `this loom has no room for another beam` |
| Bana lot | `is not bana yarn`; wrong count; different owner; `more than the lot balance (<n> lbs)` |
| Finish once | `this beam is already finished` |
| Doff first | `<m> m woven on beam <no> is not doffed: doff the last than first` |
| Cancel | `cannot cancel: <loom> has another beam on it now` |
| Warnings (`weaving_checks`) | reed width above the loom's; beam received after the load date; much unwoven warp at finish; bana wastage above `bana_wastage_alert_pct` |

#### 8. Data Flow
Screen form → `DocumentService.save` (permission, switch, locks) → the type's `build` (validation and calculation) → one SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` checks everything again on the server.

| Entry type | Server function | Server tables written |
|---|---|---|
| `beam_loading` | `private.doc_beam_loading` `supabase/migrations/20270193000000_weaving_checks.sql:39` | none: stores only the `document` row |
| `beam_finish` | `private.doc_beam_finish` `supabase/migrations/20270135000000_beam_finished_v3.sql:227` | `stock_movement` (via `post_movement`) |
| `beam_transfer` | `private.doc_beam_transfer` `supabase/migrations/20270193000000_weaving_checks.sql:47` | none: stores only the `document` row |
| `bana_issue` | `private.doc_bana_issue` `supabase/migrations/20270158000000_beam_transfer_bana_issue.sql:117` | `stock_movement` (via `post_movement`) |

Load: two beam movements (Beams ready −1, On loom +length) and a fitter earning when contract pay is on. Finish: On
loom and On loom bana cleared, beam end to Waste or a new Tana lot, weft excess to Waste.

#### 9. Technical Mapping
`SPECS["beam_loading"]`, `BeamLoadingPage`, `BeamEndDialog`; `services/ops/weaving.py` (`BeamLoading`, `BeamFinish`,
`BeamTransfer`, `BanaIssue`); server `private.doc_beam_loading`, `doc_beam_finish`, `doc_beam_transfer`,
`doc_bana_issue`; views `beam_load`, `beam`. Permission `operations.beam_loading`.

**Field to stored value** (generated from source; a dash means no local view reads the key):

| Entry type | Screen field | Stored key | Local view columns | Status |
|---|---|---|---|---|
| `beam_loading` | Date | `date` | - | Confirmed from source |
| `beam_loading` | Loom | `loom_id` | `beam_load.loom_id` | Confirmed from source |
| `beam_loading` | Beam | `beam_id` | `beam_load.beam_id` | Confirmed from source |
| `beam_loading` | Fitter (Knotter) | `fitter_id` | `beam_load.fitter_id` | Confirmed from source |
| `beam_loading` | Weavers by shift | `weavers` | - | Confirmed from source |
| `beam_transfer` | Date | `date` | - | Confirmed from source |
| `beam_transfer` | From Loom | `loom_id` | `beam_load.loom_id` | Confirmed from source |
| `beam_transfer` | Beam (two-beam loom) | `beam_id` | `beam_load.beam_id` | Confirmed from source |
| `beam_transfer` | To Loom | `to_loom_id` | - | Confirmed from source |
| `beam_transfer` | Reason for moving | `move_reason` | - | Confirmed from source |
| `bana_issue` | Date | `date` | - | Confirmed from source |
| `bana_issue` | Loom | `loom_id` | - | Confirmed from source |
| `bana_issue` | Beam (two-beam loom) | `beam_id` | - | Confirmed from source |
| `bana_issue` | Bana Lot | `bana_lot_id` | `bana_issued.lot_id` | Confirmed from source |
| `bana_issue` | Bana Issued (Pounds) | `bana_lbs` | `bana_issued.lbs` | Confirmed from source |

#### 10. Module Dependencies
Gets beams (Sizing Output, Direct Beam Receipt), looms, employees, Loom Status. Gives the running load to Daily
Production and Doffing.

#### 11. Error Handling
| Case | Result |
|---|---|
| Loom full [R] | `this loom already has a beam` |
| Loom in Repair [S] | `<loom> is in Repair: mark it Running on Loom Status first` |
| Beam not ready [S] | `the beam is <status>, not ready` |
| Finish with undoffed cloth [R] | `5.00 m woven on beam BM-0101 is not doffed: doff the last than first` |
| Finish twice [S] | `this beam is already finished` |

#### 12. Edge Cases
| Edge case | What happens | Evidence |
|---|---|---|
| Double-beam loom | Two open loads; entries ask which beam | [S] |
| Finish with undoffed cloth within the over-length tolerance | Allowed | [S] |
| Reusable beam end of 0 Pounds | No new lot | [S] |
| Contract pay on but user may not see pay | Earning is left to the server | [S] |

#### 13. Testing Scenarios
Load ready beam; load second beam on single loom (refused); finish with undoffed cloth (refused); finish with reuse
(new Tana lot); transfer then cancel while first loom is taken (refused).

#### 14. Known Issues
No defect was found. Open question: whether a double-beam loom weaves one cloth from two warps (PD-82).

#### 15. Change-Impact Analysis
The load record drives Production, Doffing, Loom Status Board, contract earnings, waste stock and yarn reuse. Finishing
locks the thans of the beam. The weaving checks are also in the server migration `20270193000000`.

#### 16. Verification Status
**Needs Verification [NV]. Not yet checked:** Reuse option and Bana Issue on screen with Daily Production off; fitter earning; server upload.

| Area | State |
|---|---|
| Source read | Yes [S] |
| Run on a local database | Load, transfer, finish, refusals [R] |
| Reuse option, Bana Issue with production off, server | Not verified |
| Fully Verified | **No** |
