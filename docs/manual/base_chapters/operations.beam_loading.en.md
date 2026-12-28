#### 1. Business purpose
Puts a beam on a loom. The same screen ends a beam (**Beam Finished**), moves it (**Beam Transfer**) and, when Daily
Production is off, issues weft yarn (**Bana Issue to Loom**).

#### 2. Screen [U]
List and form. A saved load adds the buttons Beam Finished and Beam Transfer; Bana Issue to Loom shows only when the
`daily_production` switch is off.

![With data](screenshots/beam_loading_data.png)
![Beam Finished dialog](screenshots/beam_finished_dialog.png)
![Beam Transfer](screenshots/beam_transfer_form.png)
![Bana Issue to Loom](screenshots/bana_issue_form.png)

#### 3. Fields [S]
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

#### 4. Workflow
Load: choose Loom and Beam, check weavers, Save. Finish: doff the last than, open the load, press Beam Finished, choose
what happens to left yarn, OK.

#### 5. Add line
No line grid. [S]

#### 6. Business logic [S]
- Load: Beams ready −1, On loom + beam length. Fitter earning is posted when contract pay is on.
- Expected Finish = date + cloth on beam ÷ expected meters per day.
- Finish: refused while woven meters not doffed exceed `doffing_over_length_pct`, unless the last than crosses.
  Beam end metres = length − cloth × (1 + crimp); its Pounds go to Waste or a new lot `BE-yarn <beam>`. Bana issued above
  what the cloth needed becomes Waste; above `bana_wastage_alert_pct` warns.
- Transfer: remaining meters and bana move to the new loom; cannot be dated before later entries of that beam.

Runtime [R]: load → Beams ready −1, On loom +1080 m. Transfer → 1047.6 m and 1.12 Pounds bana moved. Finish (last than
crosses) → On loom −1047.6, waste 217.67 Pounds beam end and 10.14 Pounds bana.

#### 7. Technical mapping
`SPECS["beam_loading"]`, `BeamLoadingPage`, `BeamEndDialog`; `services/ops/weaving.py` (`BeamLoading`, `BeamFinish`,
`BeamTransfer`, `BanaIssue`); server `private.doc_beam_loading`, `doc_beam_finish`, `doc_beam_transfer`,
`doc_bana_issue`; views `beam_load`, `beam`. Permission `operations.beam_loading`.

#### 8. Dependencies
Gets beams (Sizing Output, Direct Beam Receipt), looms, employees, Loom Status. Gives the running load to Daily
Production and Doffing.

#### 9. Errors and edge cases
| Case | Result |
|---|---|
| Loom full [R] | `this loom already has a beam` |
| Loom in Repair [S] | `<loom> is in Repair: mark it Running on Loom Status first` |
| Beam not ready [S] | `the beam is <status>, not ready` |
| Finish with undoffed cloth [R] | `5.00 m woven on beam BM-0101 is not doffed: doff the last than first` |
| Finish twice [S] | `this beam is already finished` |

#### 10. Change impact
The load record drives Production, Doffing, Loom Status Board, contract earnings, waste stock and yarn reuse. Finishing
locks the thans of the beam. The weaving checks are also in an uncommitted server migration (`20270193000000`).

#### 11. Test cases
Load ready beam; load second beam on single loom (refused); finish with undoffed cloth (refused); finish with reuse
(new Tana lot); transfer then cancel while first loom is taken (refused).

#### 12. Needs Verification [NV]
Reuse option and Bana Issue on screen with Daily Production off; fitter earning; server upload.
