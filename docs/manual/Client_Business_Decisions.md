# StockFlow: decisions we need from you

Date prepared: 27-12-2026. Nothing in this document has been decided or approved. The software has not been changed.

**How to answer:** tick a box or write your own answer, then fill in the date and your name. If a question does not apply to your factory, write that.

Part A: points found while testing the software. Part B: questions where the software already works one way and we need you to confirm it.
These cover Operations, Processing and Inventory. Questions for other areas (sales, money, workers, reports) will come with those areas.

## Part A: points found

### PD-98: Same supplier invoice number entered twice

| Item | Detail |
|---|---|
| Affected module | Operations: Bora Entry |
| What the software does now | The second entry saves with no warning. The system then shows two bills to pay and double the yarn. |
| In simple words | If the same delivery is typed twice by mistake, nothing stops it. |
| Why it matters | A supplier could be paid twice, and stock could look larger than it is. |
| Possible choices | ☐ Warn, and let the user save if it is correct<br>☐ Do not allow it at all<br>☐ Keep accepting it without a warning<br>☐ Something else (please write): ______ |
| **Question for you** | **When the same supplier's invoice number is entered again, what should happen? Does one invoice ever arrive in several lorries that you enter separately?** |
| **Your decision** |   |
| **Approval date** |   |
| **Approved by (name and role)** |   |

### PD-99: Editing an old stock correction

| Item | Detail |
|---|---|
| Affected module | Inventory: Stock Adjustment |
| What the software does now | Saving an edit works out the difference again from today's stock, even if only the wording was changed. In a test, a correction of -2 Pounds became -7 Pounds. |
| In simple words | The old count is compared with stock that has changed since the count. |
| Why it matters | Stock can change without anyone meaning to change it. |
| Possible choices | ☐ Keep the difference found on the day of the count<br>☐ Recalculate from today's stock, after a clear warning<br>☐ Do not allow editing; make a new correction instead<br>☐ Something else (please write): ______ |
| **Question for you** | **When an old stock correction is edited, which of these should happen?** |
| **Your decision** |   |
| **Approval date** |   |
| **Approved by (name and role)** |   |

### F3: Starting yarn is not shown in any movement column

| Item | Detail |
|---|---|
| Affected module | Inventory: Yarn Stock and Opening Stock |
| What the software does now | Yarn entered as starting stock is in the balance, but in no column that explains where it came from. In a test a lot showed 0 received and 200 balance. Sold yarn also has no column (read in the program, not tested). |
| In simple words | The columns of the row do not add up to the balance. |
| Why it matters | Staff may think the figure is wrong. |
| Possible choices | ☐ Give starting yarn and sold yarn their own columns<br>☐ Count them inside existing columns, such as Received<br>☐ Something else (please write): ______ |
| **Question for you** | **How should starting yarn and sold yarn appear in Yarn Stock?** |
| **Your decision** |   |
| **Approval date** |   |
| **Approved by (name and role)** |   |

### F4: Words used for rolls (thans) that have left grey stock

| Item | Detail |
|---|---|
| Affected module | Inventory: Cloth Stock |
| What the software does now | A roll still at a processor shows 'At processor'. After it comes back from processing, or is cut into pieces or marked as fent, it shows 'Adjusted out'. |
| In simple words | 'Adjusted out' sounds like a manual correction, but none was made. |
| Why it matters | Staff may believe stock was written off by hand. |
| Possible choices | ☐ Show 'Processed', 'Split' and 'Fent'<br>☐ Use other words that the factory uses<br>☐ Keep 'Adjusted out'<br>☐ Something else (please write): ______ |
| **Question for you** | **What should the status of such a roll say?** |
| **Your decision** |   |
| **Approval date** |   |
| **Approved by (name and role)** |   |

### F5: Sold waste appears in the cloth view

| Item | Detail |
|---|---|
| Affected module | Inventory: Cloth Stock, Where Is |
| What the software does now | Waste that is sold but not yet sent out appears as a row with no quality, and its pounds are added next to meters and pieces. |
| In simple words | Pounds of waste and meters of cloth are added in one total. |
| Why it matters | The total cannot be read as cloth. |
| Possible choices | ☐ Leave sold waste out of the cloth view<br>☐ Show it separately, in pounds<br>☐ Something else (please write): ______ |
| **Question for you** | **Should sold waste appear in the cloth view?** |
| **Your decision** |   |
| **Approval date** |   |
| **Approved by (name and role)** |   |

### F6: A client's starting waste is recorded as ours

| Item | Detail |
|---|---|
| Affected module | Inventory: Opening Stock, Waste |
| What the software does now | The screen lets the user choose 'Client', then records the waste as the factory's own. |
| In simple words | Another person's property is shown as the factory's. |
| Why it matters | It could be sold by mistake. |
| Possible choices | ☐ A client's waste can exist: record it under that client<br>☐ It cannot exist: remove the Client choice on this screen<br>☐ Something else (please write): ______ |
| **Question for you** | **On the starting day, can waste belonging to a client be in the factory?** |
| **Your decision** |   |
| **Approval date** |   |
| **Approved by (name and role)** |   |

### PD-82: Looms that carry two beams

| Item | Detail |
|---|---|
| Affected module | Operations: Beam Loading, Daily Production, Doffing |
| What the software does now | Each production entry and each roll is counted against one of the two beams. |
| In simple words | The requirements do not say whether the two beams weave one cloth or two. |
| Why it matters | If both beams weave one cloth, the yarn left, the waste and the cost would be wrong. |
| Possible choices | ☐ Two beams weave two separate cloths<br>☐ Two beams weave one cloth together<br>☐ The factory has no such loom<br>☐ Something else (please write): ______ |
| **Question for you** | **On your two-beam looms, do the beams weave one cloth together or two separate cloths?** |
| **Your decision** |   |
| **Approval date** |   |
| **Approved by (name and role)** |   |

### PD-83: Finishing a beam before its last roll is taken off

| Item | Detail |
|---|---|
| Affected module | Operations: Beam Loading (Beam Finished), Doffing |
| What the software does now | The system does not let a beam be marked finished until its rolls are recorded, unless the user ticks 'The last than runs onto the next beam'. |
| In simple words | A roll can start on one beam and finish on the next, so it cannot be recorded before the first beam is finished. |
| Why it matters | The wrong rule blocks the floor or records meters against the wrong beam. |
| Possible choices | ☐ Keep the tick box as it works now<br>☐ Always require the roll to be taken off first<br>☐ Allow finishing and record the roll later<br>☐ Something else (please write): ______ |
| **Question for you** | **Does a roll on your looms ever run from one beam onto the next? How do you record it today?** |
| **Your decision** |   |
| **Approval date** |   |
| **Approved by (name and role)** |   |

### PD-87: Who may raise a claim, and who may see it

| Item | Detail |
|---|---|
| Affected module | Operations: Bora Entry, Sizing Output (claims) |
| What the software does now | Anyone who may save the entry may also claim from the supplier or sizing unit. Seeing the claim note needs the Bora Entry view right, even for a sizing claim. |
| In simple words | The requirements give no separate permission for claims. |
| Why it matters | A claim reduces what is owed to another business. |
| Possible choices | ☐ Keep it as now<br>☐ Only the Owner may claim<br>☐ A separate permission for claims<br>☐ Something else (please write): ______ |
| **Question for you** | **Who in the factory may raise a claim, and who may see it?** |
| **Your decision** |   |
| **Approval date** |   |
| **Approved by (name and role)** |   |

## Part B: please confirm how it works now

### OQ-01: Is sizing charged per beam or per Pound?

| Item | Detail |
|---|---|
| Affected module | Operations: Sizing Input |
| What the software does now | Both can be chosen; per beam is filled in first. |
| In simple words | The sizing unit's charge can be counted by the number of beams or by the weight of yarn. |
| Why it matters | It decides the expected sizing bill and the cost of each beam. |
| Possible choices | ☐ Per beam<br>☐ Per Pound<br>☐ It differs by sizing unit<br>☐ Something else (please write): ______ |
| **Question for you** | **Is sizing charged per beam or per Pound?** |
| **Your decision** |   |
| **Approval date** |   |
| **Approved by (name and role)** |   |

### OQ-02: Are per-pick rates quoted per meter or per yard?

| Item | Detail |
|---|---|
| Affected module | Operations: Job Work Orders |
| What the software does now | A setting; it is set to per meter. |
| In simple words | A conversion rate 'per pick' needs a length unit: meter or yard. |
| Why it matters | A yard is shorter than a meter, so the wrong unit gives a wrong bill. |
| Possible choices | ☐ Per meter<br>☐ Per yard<br>☐ Something else (please write): ______ |
| **Question for you** | **Are per-pick rates quoted per meter or per yard?** |
| **Your decision** |   |
| **Approval date** |   |
| **Approved by (name and role)** |   |

### OQ-03: How many shifts, and how many hours each?

| Item | Detail |
|---|---|
| Affected module | Operations: Daily Production |
| What the software does now | Two shifts of 12 hours; can be changed in Settings and lists. |
| In simple words | Production is recorded shift by shift. |
| Why it matters | Efficiency and each weaver's share depend on the shifts and their hours. |
| Possible choices | ☐ 2 x 12 hours<br>☐ Other (write it)<br>☐ Something else (please write): ______ |
| **Question for you** | **How many shifts, and how many hours each?** |
| **Your decision** |   |
| **Approval date** |   |
| **Approved by (name and role)** |   |

### OQ-10: Should cloth sent to a printer or packer also get a gatepass?

| Item | Detail |
|---|---|
| Affected module | Processing: Send and Receive |
| What the software does now | No gatepass; a Processing Challan is made. |
| In simple words | Cloth leaves the factory when it goes for printing or packing. |
| Why it matters | It decides what paper travels with the cloth and what the gate can check. |
| Possible choices | ☐ Challan is enough<br>☐ Also a gatepass<br>☐ Something else (please write): ______ |
| **Question for you** | **Should cloth sent to a printer or packer also get a gatepass?** |
| **Your decision** |   |
| **Approval date** |   |
| **Approved by (name and role)** |   |

### OQ-11: Is contract pay earned when a roll is taken off, or from the daily production meters?

| Item | Detail |
|---|---|
| Affected module | Operations: Doffing, Daily Production |
| What the software does now | When a roll is taken off (Doffing); the other way is a setting. |
| In simple words | Contract workers earn by meters. The meters can be taken from two different entries. |
| Why it matters | It decides when and how much a worker is paid. |
| Possible choices | ☐ At Doffing<br>☐ From Daily Production<br>☐ Something else (please write): ______ |
| **Question for you** | **Is contract pay earned when a roll is taken off, or from the daily production meters?** |
| **Your decision** |   |
| **Approval date** |   |
| **Approved by (name and role)** |   |

### OQ-15: On what basis do printers charge, and how much loss is allowed?

| Item | Detail |
|---|---|
| Affected module | Processing: Send and Receive |
| What the software does now | Per meter received, 6% loss allowed; both can be changed for each process. |
| In simple words | The printer's bill can follow meters sent, meters returned or pieces. Some cloth is lost in printing. |
| Why it matters | It decides the printer's bill and when a loss is flagged. |
| Possible choices | ☐ Per meter received<br>☐ Per meter sent<br>☐ Per piece<br>☐ Something else (please write): ______ |
| **Question for you** | **On what basis do printers charge, and how much loss is allowed?** |
| **Your decision** |   |
| **Approval date** |   |
| **Approved by (name and role)** |   |

### OQ-16: Is packing done in the factory, outside, or both? Which pack sizes?

| Item | Detail |
|---|---|
| Affected module | Processing: In-house Packing |
| What the software does now | Both are available; sizes are entered in Packing Specs. |
| In simple words | The software can pack in the factory, or send cloth to an outside packer. |
| Why it matters | Screens you do not use can be switched off. |
| Possible choices | ☐ In the factory<br>☐ Outside<br>☐ Both<br>☐ Something else (please write): ______ |
| **Question for you** | **Is packing done in the factory, outside, or both? Which pack sizes?** |
| **Your decision** |   |
| **Approval date** |   |
| **Approved by (name and role)** |   |

### OQ-17: What normally happens to each kind of waste?

| Item | Detail |
|---|---|
| Affected module | Inventory: Waste Stock and Disposal |
| What the software does now | Chosen for each waste type; no single default. |
| In simple words | Waste can be sold, used again, given away or written off. |
| Why it matters | A usual action per type saves typing and avoids mistakes. |
| Possible choices | ☐ Sell<br>☐ Reuse<br>☐ Give away<br>☐ Write off<br>☐ Something else (please write): ______ |
| **Question for you** | **What normally happens to each kind of waste?** |
| **Your decision** |   |
| **Approval date** |   |
| **Approved by (name and role)** |   |

