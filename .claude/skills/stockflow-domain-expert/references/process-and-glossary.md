# Process and Glossary

Source: PRD v3 Part 1, Part 3 §3.4 (four books), Part 6 to Part 11, Part 19 (glossary). Menu numbers below are the v3 sub-menu numbers.

## Physical process → StockFlow screen

| Physical event | Screen | Stock effect | Money / worker / gate effect |
| --- | --- | --- | --- |
| Truck brings yarn bags (boriyan) from a spinning mill or a job-work client | 2.1 Bora Entry | + **Weighed** lbs to Tana or Bana store, per line Use | Supplier bill on **Bill** lbs if Owner = Own; optional debit note for short lbs; **no gatepass** |
| Yarn goes back to the supplier | 2.2 Yarn Purchase Return (YR-) | − lbs from the store | Ledger Debit to supplier (F-37) |
| Tana yarn (one or several lots, same count and owner) sent to a sizing unit | 2.3 Sizing Input | Tana store → At sizing | Sizing Challan printed; no gatepass |
| Sized beams come back, plus leftover yarn | 2.4 Sizing Output | At sizing → beams ready + returned yarn; wastage at close only | Sizing bill |
| Client beams or bought beams arrive | 2.5 Direct Beam Receipt (DB-, switch) | + beams ready | Supplier bill for bought beams |
| Fitter / knotter knots a beam onto a loom | 2.6 Beam Loading | beam ready → on loom (meters) | Fitter earns per beam if on contract; weavers by shift recorded |
| Loom breaks mid-beam | 2.6 Beam Transfer | beam moves to another loom, meters left kept | — |
| Beam runs out | 2.6 Beam Finished | beam-end yarn → Waste or BE-yarn lot; bana wastage posted | Loom status Beam change |
| A shift weaves cloth | 2.7 Daily Production (switch) or Bana Issue to Loom | Bana store → On loom (bana); tana meters from beam | **No pay**; meters only feed efficiency and the earning split |
| A than is cut off, measured and graded (A / B / Rag / Fent) | 2.8 Doffing | + meters grey cloth; bana on loom → into cloth | **Contract earnings** to weavers by share (Worker Ledger) |
| Cloth sent to a printer or packer | 3.1 Send for Processing (PI-) | Grey or Printed → At processor | Processing Challan; no gatepass (Part 20 Q1) |
| Processed cloth comes back | 3.2 Receive from Processing (PR-P-) | At processor → Printed (PL-) / Packed (PK-) / Fents / back to grey; loss at close | Processor bill per issue (default) or per receipt |
| Cloth packed in our own hall | 3.3 In-house Packing (IP-, switch) | Printed or Grey → Packed pieces + fents + loss | Packers earn per piece |
| Cloth sold | 5.1 Sales Invoice | items → **Sold, awaiting dispatch** | Buyer Debit |
| Vehicle loads and leaves the gate | 5.2 Dispatch Gatepass (GP-, switch) | Sold awaiting dispatch → Dispatched | — (the only gatepass in v3) |
| Buyer sends goods back | 5.4 Sales Return | + to the stage it was sold from | Buyer Credit; optional charge to the weaver (setting, off) |
| Client's cloth delivered | 5.5 Job Work Delivery | client thans → sold awaiting dispatch (client) | Conversion bill (client Debit) |
| Waste, surplus yarn or fents sold | 4.5 Waste Disposal → Sell creates 5.6 Other Sale (OS-) | − waste / yarn / fents | Buyer Debit; Other income |
| Worker takes money ahead of pay | 7.5 Advances and Loans (ADV-) | — | Worker Ledger Advance; cash out; not an expense |
| Worker is paid | 7.6 Salary Sheet, 7.7 Contract Pay Sheet, 7.8 Pay Worker | — | Worker Ledger Paid; cash out |

## Four books (PRD Part 3 §3.4)

Stock movements, party ledger, cash and bank, and (new in v3) the **Worker Ledger (khata)**: balance = Σ earned + Σ adjustments − Σ advances − Σ paid − Σ deductions, positive = we owe the worker (F-41). One Save may write all four.

## Glossary (PRD Part 19, extended with field meanings)

| Term | Meaning in StockFlow |
| --- | --- |
| Tana (warp) | Lengthwise threads; must be sized and wound on a beam |
| Bana (weft) | Crosswise threads (picks); issued to the loom in lbs, held "On loom (bana)" until doffing |
| Bora / bori | Yarn bag, default 100 lbs (Settings) |
| Bill lbs / Weighed lbs | Supplier's figure / our scale's figure; stock uses Weighed |
| Count (20s, 30s) | English cotton count Ne: 840-yard hanks per lb; higher = finer |
| Lot | One batch of yarn from one bill line; unique Lot No |
| Sizing | Starch coating of tana at an outside sizing unit |
| Size pick-up | % weight of starch added; about 6% normal for cotton |
| Beam | Roller holding sized tana; unique Beam Number; tracked in meters |
| Beam-end yarn | Tana left on a finished beam (F-50) |
| Ends / EPI | Number of tana threads / tana threads per inch |
| Selvedge ends | Extra ends at the cloth edges, added to Total Ends (F-01) |
| Pick / PPI | One crossing of bana / picks per inch |
| Pana | Cloth width in inches |
| Reed width | Width on the loom before bana crimp shrinks it |
| Crimp | Extra yarn length due to interlacing (tana 8%, bana 5% defaults) |
| Than | Roll of grey cloth; unique Than No; grade A / B / Rag / Fent |
| Fent | Short leftover piece, sellable, with cost |
| Doffing | Cutting a than off the loom; the moment contract workers earn |
| GSM | Grams per square meter |
| RPM | Loom speed in picks per minute |
| Efficiency | Real meters ÷ possible meters |
| Running efficiency | Efficiency excluding stop minutes |
| Job work / conversion | Weaving a client's yarn for a fee |
| Owner | Own or the client; on every stock record |
| Kora kapra | Grey (unfinished) cloth |
| Printed lot (PL-) / Packed lot (PK-) | Processed cloth, linked back to its thans |
| Process loss | Meters lost in processing, at close (F-44) |
| Salary worker (tankhwah dar) / contract worker (theke pe kaam) | Paid a fixed monthly salary / paid by work done (meters, pieces) |
| Rate card | Piece rates by quality and grade (Contract Rate Card, Part 11 §7.2) |
| Advance | Money given to a worker before it is earned; recovered oldest first; not an expense |
| Khata | Running statement: party ledger or worker ledger |
| Processor | Outside printer or packer |
| Kabari | Waste dealer |

## Loom types (PRD Part 1, Part 12 §8.3)

| Type | RPM default |
| --- | --- |
| Normal Power Loom (shuttle) | about 144 |
| Automatic Loom (auto shuttle) | about 144 to 210 |
| Air Jet | up to about 1,000 |

A loom carries one beam, two only if marked **Double beam** (Part 12 §8.3). Weavers are set by shift on the loom.

## Quality naming

`tana count × bana count / EPI × PPI / width"`. Example Q-01 = `30×30 / 76×68 / 63"`. The name is calculated but editable.
