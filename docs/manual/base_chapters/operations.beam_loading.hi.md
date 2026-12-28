#### 1. Business maqsad
Beam ko loom par charhata hai. Isi screen se beam khatam (**Beam Finished**), doosre loom par muntaqil (**Beam
Transfer**) aur, Daily Production off ho to, weft yarn issue (**Bana Issue to Loom**) hota hai.

#### 2. Screen [U]
List aur form. Saved load par Beam Finished aur Beam Transfer buttons aate hain; Bana Issue to Loom sirf tab dikhta hai
jab `daily_production` switch off ho.

![Data ke sath](screenshots/beam_loading_data.png)
![Beam Finished dialog](screenshots/beam_finished_dialog.png)
![Beam Transfer](screenshots/beam_transfer_form.png)
![Bana Issue to Loom](screenshots/bana_issue_form.png)

#### 3. Fields [S]
| Form | Field | Rules |
|---|---|---|
| Load | Date | Beam aane se pehle ho to warning |
| Load | Loom | Khali loom (1 beam, double-beam par 2), Repair mein na ho |
| Load | Beam | Status Ready |
| Load | Fitter (Knotter) | Ikhtiyari employee |
| Load | Weavers by shift | Loom se bharte hain; badal sakte hain |
| Load | Expected Finish | Calculate hota hai |
| Beam Finished | Yarn left on the beam | Waste, ya Reusable beam-end yarn (Tana store) |
| Beam Finished | The last than runs onto the next beam | Checkbox |
| Transfer | From Loom, Beam (two-beam loom), To Loom, Reason for moving | Reason zaroori; To Loom khali |
| Bana Issue | Loom, Beam (two-beam loom), Bana Lot, Bana Issued (Pounds) | Sahi count aur owner wala bana lot |

#### 4. Workflow
Load: Loom aur Beam chunen, weavers dekhen, Save. Finish: aakhri than utaren, load kholen, Beam Finished dabayen, bache
yarn ka faisla karen, OK.

#### 5. Add line
Line grid nahi. [S]

#### 6. Business logic [S]
- Load: Beams ready −1, On loom + beam length. Contract pay on ho to fitter ki kamai post hoti hai.
- Expected Finish = date + beam ka kapra ÷ rozana expected meters.
- Finish: jab tak buna hua bina-utara kapra `doffing_over_length_pct` se zyada ho refuse, siwaye jab aakhri than agle
  beam par jaye. Beam end meters = length − kapra × (1 + crimp); uska Pounds Waste ya naye lot `BE-yarn <beam>` mein. Zarurat
  se zyada issue hua bana Waste banta hai; `bana_wastage_alert_pct` se zyada par warning.
- Transfer: baqi meters aur bana naye loom par; us beam ki baad wali entries se pehle ki date nahi ho sakti.

Runtime [R]: load → Beams ready −1, On loom +1080 m. Transfer → 1047.6 m aur 1.12 Pounds bana muntaqil. Finish (aakhri
than cross) → On loom −1047.6, beam end waste 217.67 Pounds aur bana waste 10.14 Pounds.

#### 7. Technical mapping
`SPECS["beam_loading"]`, `BeamLoadingPage`, `BeamEndDialog`; `services/ops/weaving.py` (`BeamLoading`, `BeamFinish`,
`BeamTransfer`, `BanaIssue`); server `private.doc_beam_loading`, `doc_beam_finish`, `doc_beam_transfer`,
`doc_bana_issue`; views `beam_load`, `beam`. Permission `operations.beam_loading`.

#### 8. Dependencies
Beam (Sizing Output, Direct Beam Receipt), looms, employees, Loom Status leta hai. Chalta load Daily Production aur
Doffing ko deta hai.

#### 9. Errors aur edge cases
| Halat | Nateeja |
|---|---|
| Loom bhara hua [R] | `this loom already has a beam` |
| Loom Repair mein [S] | `<loom> is in Repair: mark it Running on Loom Status first` |
| Beam ready nahi [S] | `the beam is <status>, not ready` |
| Bina utare kapre ke sath finish [R] | `5.00 m woven on beam BM-0101 is not doffed: doff the last than first` |
| Do dafa finish [S] | `this beam is already finished` |

#### 10. Change ka asar
Load record se Production, Doffing, Loom Status Board, contract earnings, waste stock aur yarn reuse chalte hain.
Finish karne se us beam ke than lock ho jate hain. Weaving checks ek uncommitted server migration (`20270193000000`)
mein bhi hain.

#### 11. Test cases
Ready beam load; single loom par doosra beam (refuse); bina utare kapre ke sath finish (refuse); reuse ke sath finish
(naya Tana lot); transfer ke baad pehla loom bhara ho to cancel (refuse).

#### 12. Needs Verification [NV]
Reuse option aur Daily Production off par Bana Issue screen par; fitter ki kamai; server upload.
