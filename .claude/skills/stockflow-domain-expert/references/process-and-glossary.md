# Process and Glossary

Source: PRD Part 1, Part 5, Part 15.

## Physical process → StockFlow screen

| Physical event | Screen | Stock effect | Money / gate effect |
| --- | --- | --- | --- |
| Truck brings yarn bags (boriyan) from a spinning mill or a job-work client | 2.1 Bora Entry | + lbs to Tana store or Bana store, per line Use | Supplier bill if Owner = Own; Gatepass Inward |
| Tana yarn sent to a sizing unit with an order (quality, ends, beam length, beams) | 2.2 Sizing Input | Tana store → At sizing | Returnable Gatepass Outward |
| Sized beams come back, plus leftover yarn | 2.3 Sizing Output | At sizing → beams ready + returned yarn + waste | Sizing bill; Gatepass Inward; closes returnable pass |
| Fitter knots a beam onto a loom | 2.4 Beam Loading | beam ready → on loom (meters) | Loom status Running |
| Beam runs out | Beam Finished button | unwoven tana → Waste | Loom status Beam change |
| A shift weaves cloth | 2.5 Daily Production | − bana lbs; − tana meters from beam | Wages accrue; meters to cost sheet and job-work order |
| A roll is cut off, measured and graded | 2.6 Doffing | + meters grey cloth (than) | — |
| Cloth sold | 4.1 Sales Invoice | − meters; thans Sold | Buyer Debit; Gatepass Outward |
| Buyer sends cloth back | 4.2 Sales Return | + meters; than Returned | Buyer Credit; Gatepass Inward |
| Client's cloth delivered | 4.3 Job Work Delivery | − client meters | Conversion bill (client Debit) |
| Waste sold to a kabari | 3.5 Waste Sale | − waste lbs | Buyer Debit or cash; Other income |

## Glossary (PRD Part 15, extended with field meanings)

| Term | Meaning in StockFlow |
| --- | --- |
| Tana (warp) | Lengthwise threads; must be sized and wound on a beam |
| Bana (weft) | Crosswise threads (picks); issued to the loom in lbs |
| Bora / bori | Yarn bag, default 100 lbs (Settings) |
| Count (20s, 30s) | English cotton count Ne: 840-yard hanks per lb; higher = finer |
| Lot | One batch of yarn from one bill line; unique Lot No |
| Sizing | Starch coating of tana at an outside sizing unit |
| Size pick-up | % weight of starch added; about 6% normal for cotton |
| Beam | Roller holding sized tana; unique Beam Number; tracked in meters |
| Ends / EPI | Number of tana threads / tana threads per inch |
| Pick / PPI | One crossing of bana / picks per inch |
| Pana | Cloth width in inches |
| Reed width | Width on the loom before bana crimp shrinks it |
| Crimp | Extra yarn length due to interlacing (tana 8%, bana 5% defaults) |
| Than | Roll of grey cloth; unique Than No; grade A / B / Rag |
| Doffing | Cutting a than off the loom |
| GSM | Grams per square meter |
| RPM | Loom speed in picks per minute |
| Efficiency | Real meters ÷ possible meters |
| Running efficiency | Efficiency excluding stop minutes |
| Job work / conversion | Weaving a client's yarn for a fee per pick |
| Owner | Own or the client; on every stock record |
| Kora kapra | Grey (unfinished) cloth |
| Kabari | Waste dealer |
| Khata | Party ledger statement |

## Loom types (PRD Part 1, Part 10 §7.3)

| Type | RPM default |
| --- | --- |
| Normal Power Loom (shuttle) | about 144 |
| Automatic Loom (auto shuttle) | about 144 to 210 |
| Air Jet | up to about 1,000 |

## Quality naming

`tana count × bana count / EPI × PPI / width"`. Example Q-01 = `30×30 / 76×68 / 63"`. The name is calculated but editable.
