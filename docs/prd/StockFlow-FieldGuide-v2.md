# StockFlow High-Level Field Guide

**Weaving Factory Management Software · Modules, Sub-menus, Fields, Field Types and Workflows**

Prepared from StockFlow PRD v3 ([StockFlow-PRD-v3.md](StockFlow-PRD-v3.md))
Version 2.0 · 21 December 2026 · replaces Field Guide v1.0 (17 December 2026)

> **About this Markdown copy.** Made on 21 December 2026 from `StockFlow-HighLevel-v2.pdf` (21 pages), which stays the client-facing version; if the two ever differ, the PDF wins. Text taken with `pdftotext -layout` and checked against page images where a table's layout was unclear. Nothing was summarised or dropped; page footers are left out. The Urdu in 8.2 and 10.5 could not be extracted cleanly (Nastaliq glyphs come out split), so it was typed in from the page images. The Processing stage diagram in section 3 is cut off at the right edge in the PDF itself; it is copied as it appears, ending in `…`. This guide uses the same section numbers as the PRD v3 menu tree (PRD Part 3.1); where the guide and the PRD differ, the PRD wins (see `V3_DELTA.md`, section D).

## Purpose

A meeting-friendly reference showing what users will see when they open each StockFlow module, which fields they enter, which values are picked from lists, and which values the system creates or calculates. Every field also has an ⓘ help icon with an English and Urdu explanation.

---

## What is new in this version

| # | Change | What the client will see |
| --- | --- | --- |
| 1 | Gatepass only for sales | No gatepass on Bora Entry, Sizing, Processing or Returns. A **Dispatch Gatepass** is made only when a vehicle is loaded with sold goods and is ready to leave for the client (Sales 5.2) |
| 2 | Salary and contract workers | New **Workers and Payroll** module. Contract (theke pe kaam) pay = meters produced × rate for the quality and grade, worked out when the than is taken off the loom. Advances are kept in a worker khata, so "earned 10,000 − advance 2,000 = pay 8,000" is automatic |
| 3 | Open any entry | Clicking any row in any list opens a **Detail View** with every field, line, attachment, linked entry, stock and money effect, and edit history |
| 4 | Admin control and field help | Admin can switch features on or off, and hide or lock any field per role or per user. Every field has an ⓘ icon that shows its meaning in English and Urdu |
| 4b | Quality fields explained | Quality Master shows each technical field (pick, EPI, reed, crimp, GSM) in plain English and Urdu; choosing a quality anywhere shows its related fields in a side panel |
| 5 | Flexible features | Any optional feature can be turned off without breaking the rest. Waste can be sold, reused, given away, written off or returned, or written off automatically if waste tracking is off |
| 6 | Printed and packed cloth | New **Processing** module: send grey to printing, receive printed, send to packing, receive packed. Inventory shows grey, at printer, printed, at packer, packed. Three kinds of sale: grey, printed, packed |

## How to read this document

The guide describes the screens and field behaviour across StockFlow. Exact layout can be refined in UI design, but field roles and business flow should stay as approved in PRD v3.

| Field type | Meaning |
| --- | --- |
| Input | User types a value |
| Date | Date picker; defaults to today and can be changed |
| Dropdown | User picks one option from a list |
| Multi-select | User picks several records (e.g. thans) |
| Auto-no. | System makes a unique number |
| Linked | Value comes from another selected record (supplier, lot, beam, employee) |
| Default | System fills a value; user may change it if permitted |
| Calc | System calculates it |
| Photo | User attaches a photo or PDF |
| System | System records status, user, time |
| Read Only | Shown, not typed on that screen |

### Rules that apply to every field and every screen

| Symbol / rule | Meaning |
| --- | --- |
| ⓘ Help | Every field has a small ⓘ icon. Clicking it (or F1) opens a pop-up: field name, meaning in English, meaning in Urdu, example, formula (for Calc fields) and where the value goes. The Owner can edit the text |
| Detail View | Every saved entry opens in full by clicking its row: Summary · Lines · Effects · Linked entries · Attachments · History |
| Field Visibility | The Owner can set each field to Editable, View only or Hidden for a role (e.g. Manager) or for one user |
| (switch) | The screen or field belongs to an optional feature that the Owner can turn off in Admin → Feature Control. When off, it is hidden and a safe automatic behaviour takes over |
| Never deleted | Saved entries are edited or cancelled with a reason; effects are reversed and history is kept |

## Module map

| Module | Sub-menus |
| --- | --- |
| 1. Dashboard | Money, production, cloth where-is, workers, alerts |
| 2. Operations | Bora Entry · Yarn Purchase Return · Sizing Input · Sizing Output · Direct Beam Receipt · Beam Loading / Transfer / Finish · Daily Production · Doffing · Loom Status Board · Job Work Orders |
| 3. Processing (switch) | Send for Processing · Receive from Processing · In-house Packing · Unpack / Re-process · Stock at Processors |
| 4. Inventory | Stock Summary · Yarn · Beams · Cloth (Grey / Printed / Packed / Fents / Where-Is) · Waste and Disposal · Than Tools · Yarn Use Change · Stock Adjustment · Opening Stock · Movement History |
| 5. Sales | Sales Invoice · Dispatch Gatepass · Gatepass Register · Sales Return · Job Work Delivery · Other Sales |
| 6. Finance | Payables · Make Payment · Receivables · Receive Payment · Party Ledger · Cheque Register · Cash and Bank Book · Daily Expenses · Monthly Cost Sheet |
| 7. Workers and Payroll | Employees · Contract Rate Card · Attendance · Contract Earnings · Advances and Loans · Salary Sheet · Contract Pay Sheet · Pay Worker · Worker Ledger |
| 8. Masters | Parties · Quality Master · Looms · Process Types and Designs · Expense Heads · Cash and Bank Accounts · Lists |
| 9. Reports | Production · Stock · Wastage · Processing · Finance · Payroll · Cost and Profit |
| 10. Admin | Users · Roles and Permissions · Field Visibility · Feature Control · Field Help · Audit Log · Integrity Check · Settings |

---

# 1. Dashboard

Read only. Every card opens the list behind it; every row opens its Detail View. Cards follow Field Visibility and Feature Control.

| Card | Type | What happens / example |
| --- | --- | --- |
| They Owe Us / We Owe | Calc | Total buyers owe us / total we owe suppliers, sizing units, printers, packers |
| Due This Week / Overdue From Buyers | Calc | Bills due in 7 days / invoices past due |
| Cash in Hand / Bank Balance | Calc | Account balances |
| Sales This Month | Calc | Split into Grey, Printed, Packed |
| Meters This Month / Cost per Meter | Calc | Doffed meters; cost per meter (Owner / Accountant) |
| Cloth Where-Is | Calc | Grey in factory · at printers · printed · at packers · packed pieces · sold awaiting dispatch |
| At Processor Too Long | Calc | Cloth at a printer or packer longer than 15 days |
| Owed to Workers / Advances Outstanding | Calc | Net we owe workers / advances not yet recovered (needs View Salaries) |
| Looms Running / Stopped / Idle | Calc | From the Loom Status Board |
| Awaiting Dispatch / Pending Exits | Calc | Invoices not yet loaded / gatepasses not yet marked as left |
| Pending Cheques, Buyers Over Limit, Pending Boras, Pending Sizings, Unsold > 30 days | Calc | Alerts |
| Approvals and Integrity Alerts | Calc | Owner only: requests waiting for approval; balances that do not add up |

---

# 2. Operations Module

Factory day-to-day work. **No Operations screen makes a gatepass.** Vehicle and driver are kept as plain fields where a vehicle is involved.

## 2.1 Bora Entry (Yarn Receipt)

| Field | Type | What happens / example |
| --- | --- | --- |
| Entry No | Auto-no. | BE-0045 |
| Date | Date | Defaults to today |
| Supplier | Dropdown | Supplier, or job-work client |
| Owner | Default | Own / Client (switch: Job work) |
| Job Work Order | Dropdown | Shown only when Owner is a client |
| Invoice No | Input | Supplier's bill number |
| Vehicle No / Driver | Input (optional) | Kept for record; no gatepass |
| Credit Days | Linked | From the supplier |
| Due Date | Calc | Date + credit days |
| Receipt | Photo | Supplier bill image |
| Notes | Input | Short weight, wet bags |

Yarn rows (several per entry):

| Field | Type | What happens / example |
| --- | --- | --- |
| Yarn Type / Count | Dropdown | Cotton, 30 |
| Use (Tana / Bana) | Dropdown | Required; decides Tana or Bana store |
| Lot No | Input | Auto if blank; T-031 |
| Bags | Input | 5 |
| lbs per Bag | Default | 100 |
| Bill lbs | Calc | Bags × lbs per bag = 500 |
| Weighed lbs | Input | Our scale; stock is added at this weight |
| Short / Excess lbs | Calc | Weighed − Bill; short can be claimed from supplier |
| Rate per 10 lbs | Input | 3,000 (0 only for job work) |
| Amount | Calc | Bill lbs ÷ 10 × rate = 150,000 |

Payment section: Total Bags / Weight (Calc) · Bill Amount (Calc) · Paid Now (Input, if permitted) · Paid From (Dropdown) · Balance (Calc) · Bill Status (System).

**After Save:** yarn lot per row; Tana / Bana stock up; supplier bill (own yarn); payment if paid now; dashboard and audit updated. No gatepass.

## 2.2 Yarn Purchase Return (new)

| Field | Type | What happens / example |
| --- | --- | --- |
| Return No / Date | Auto-no. / Date | YR-003 |
| Against Bora Entry | Dropdown | BE-0045 |
| Lot | Dropdown | Lots of that entry with balance |
| Bags / lbs Returned | Input | 1 bag, 100 lbs |
| Rate per lb | Linked | 300 |
| Return Amount | Calc | lbs × rate = 30,000; reduces what we owe |
| Reason | Input (required) | Count mismatch |
| Vehicle / Driver | Input (optional) | Record only |

**After Save:** stock down; supplier bill reduced (or supplier advance if already paid).

## 2.3 Sizing Input (Tana sent to sizing)

| Field | Type | What happens / example |
| --- | --- | --- |
| Sizing Input No / Date | Auto-no. / Date | SI-012 |
| Sizing Party | Dropdown | Sizing unit |
| Yarn Lot(s) | Dropdown | One or more Tana lots of the same count and owner |
| Owner / Count / Type | Linked | From the lot |
| Bags Sent / Total Weight | Input / Calc | 5 bags, 500 lbs |
| Quality | Dropdown | Q-01; Quality Info panel opens |
| Total Ends | Linked / editable | EPI × width = 4,788 |
| Beam Length / Number of Beams | Input | 1,080 m, 2 |
| Expected Cloth per Beam | Calc | 1,000 m |
| Yarn Needed / Spare Yarn | Calc | 448.8 lbs / 51.2 lbs |
| Sizing Rate / Rate Basis | Default / Dropdown | 20,000 per beam |
| Expected Sizing Bill | Calc | 40,000 |
| Vehicle / Driver | Input (optional) | Printed on Sizing Challan; no gatepass |
| Status | System | Open / Partly received / Closed |

**After Save:** Tana store down, At Sizing up; Pending Sizings +1.

## 2.4 Sizing Output (Beams received)

| Field | Type | What happens / example |
| --- | --- | --- |
| Sizing Output No / Date | Auto-no. / Date | SO-012 |
| Sizing Input Reference | Dropdown | Open sizing orders |
| Party, Lot, Count, Quality, Owner | Linked | From the order |
| Close Sizing Input? | Checkbox | Tick when nothing more will come back |
| Beam Number | Input | BM-0101 (unique) |
| Ends / Beam Length / Beam Weight | Default / Input / Input | 4,788 / 1,080 m / 238 lbs |
| Yarn in Beam / Size Pick-up % | Calc | 224.4 lbs / 6.1% |
| Beam Cost | Calc | Yarn cost + sizing share |
| Remaining Yarn Returned | Input | 38 lbs back to store |
| Wastage / Wastage % | Calc (when closing) | 13.2 lbs, 2.6% |
| Sizing Bill / Bill Difference / Due Date | Default / Calc / Calc | 40,000 / 0 |
| Bill Photo | Photo | |

**After Save:** ready beams up; returned yarn back; wastage to Waste (or written off automatically if Waste is switched off); sizing bill. Partial receipts allowed.

## 2.5 Direct Beam Receipt (new, switch)

| Field | Type | What happens / example |
| --- | --- | --- |
| Receipt No / Date | Auto-no. / Date | DB-004 |
| From Party / Owner / Job Work Order | Dropdown / Default / Dropdown | Client sends ready beams |
| Quality | Dropdown | Q-01 |
| Beam rows: Number, Ends, Length, Count, Weight | Input | BM-C-01 |
| Yarn in Beam | Calc | For reconciliation |
| Rate / Amount | Input (if bought) | Supplier bill |

## 2.6 Beam Loading, Transfer and Finish

| Field | Type | What happens / example |
| --- | --- | --- |
| Load No / Date | Auto-no. / Date | BL-0033 |
| Loom | Dropdown | Idle looms |
| Beam | Dropdown | Ready beams |
| Quality / Lot / Owner / Length | Linked | From beam |
| Fitter (Knotter) | Dropdown | Rafiq; earns per beam if on contract |
| Weavers by Shift | Default | Morning Akram, Night Nadeem |
| Expected Finish Date | Calc | From expected meters per day |
| Beam Transfer button | Form | Move a part-woven beam to another loom, with reason |
| Beam Finished button | Form | Frees loom; beam-end yarn to Waste or reusable lot; bana wastage for the beam worked out |

## 2.7 Daily Production (switch)

| Field | Type | What happens / example |
| --- | --- | --- |
| Entry No / Date / Shift / Shift Hours | Auto-no. / Date / Dropdown / Default | PR-2201, Morning, 12 |
| Loom | Dropdown | L-07 |
| Weaver | Default | From loom and shift |
| Beam / Quality / Owner | Linked | |
| Pick Counter | Input (switch) | Counter reading |
| Meters | Input / Calc | 30.0 |
| Bana Lot / Bana Issued | Dropdown / Input | B-032, 6.2 lbs |
| Bana Expected | Calc | 5.86 lbs |
| Stop Minutes / Stop Reason | Input / Dropdown | 60, Power cut |
| Max Meters / Efficiency % / Running Efficiency % | Calc | 37.65 / 79.7% / 86.9% |
| Picks / Tana Used | Calc | 2,040 / 32.4 m |

**After Save:** bana moves to "on loom"; beam meters reduce; meters saved per weaver for the than split. Pay is not earned here (it is earned at Doffing). If switched off, bana is issued with a simple Bana Issue form.

## 2.8 Doffing (Than Entry)

| Field | Type | What happens / example |
| --- | --- | --- |
| Than No | Auto-no. | TH-0501 (label / barcode) |
| Date | Date | Also the earning date for contract pay |
| Loom | Dropdown | L-07 |
| Beam(s) / Quality / Owner / Tana Lot / Bana Lots | Linked | Full trace |
| Meters | Input | 100 |
| Grade | Dropdown | A / B / Rag / Fent |
| Fault Notes | Input | |
| Weight / Measured GSM | Input / Calc (switch) | 19 kg / 119 |
| Than Cost | Calc | Provisional, final at month lock |
| Contract earning rows | Calc (split editable) | Akram 55 m × Rs 20 = 1,100 · Nadeem 45 m × Rs 20 = 900 |
| Split Method | Default | By shift meters / Equal / Manual % |

**After Save:** grey cloth up; than In stock; contract workers' earnings posted to their khata automatically. Blocks if a needed rate is missing or shares are not 100%.

## 2.9 Loom Status Board

| Field | Type | What happens / example |
| --- | --- | --- |
| Loom No / Type | Linked | L-07, Normal Power Loom |
| Status | System | Running / Stopped / Beam change / Repair / Idle |
| Weavers by shift / Quality / Beam | Linked | |
| Beam Meters Left / Cloth not yet doffed | Calc | |
| Today's Meters / Last Shift Efficiency / Expected Finish | Calc | |

Read only. A small Loom Status form records stops and repairs with a reason.

## 2.10 Job Work Orders (switch)

| Field | Type | What happens / example |
| --- | --- | --- |
| Order No / Date / Client / Quality | Auto-no. / Date / Dropdown / Dropdown | JW-007 |
| Meters Ordered | Input | 2,000 |
| Conversion Rate and Basis | Input / Dropdown | 0.30 per pick per meter |
| Allowed Wastage % | Default | 3 |
| Processing by us allowed? | Checkbox | Allows printing / packing client cloth |
| Yarn Received / Woven / Delivered / Held | Calc | Reconciliation |
| Client Yarn Return | Button / form | Yarn sent back to client |
| Status | System | Open / Partly delivered / Closed |

---

# 3. Processing Module (Printing and Packing) (switch)

Grey cloth can be sent to a printer and come back as printed cloth; printed (or grey) cloth can be sent to a packer, or packed in-house, and come back as packed pieces. While cloth is with a printer or packer it is still our stock, shown as "At processor". Every meter sent must come back as good, rejected, returned, fents or loss.

```
GREY ──Send for Printing──► AT PRINTER ──Receive──► PRINTED ──Send for Packing──► AT PACKER ──Receive──► PA…
  ▲                                      │                                                     (or In-house…
  └────── unprinted cloth returned ──────┘
```

## 3.1 Send for Processing (Process Issue)

| Field | Type | What happens / example |
| --- | --- | --- |
| Issue No / Date | Auto-no. / Date | PI-0007 |
| Process Type | Dropdown | Printing / Packing / others the Owner adds |
| Processor | Dropdown | Example Printers |
| Owner | Default | Own (client cloth only if the job-work order allows) |
| Design / Colour Way | Dropdown / Input | D-214 Floral, Blue |
| Output Spec (packing) | Input | 2.5 m per piece, poly bag |
| Items Sent | Multi-select | Thans (grey) or printed lots; e.g. 5 thans |
| Quality / Grade | Linked | Q-01, A |
| Meters Sent | Calc | 500 m |
| Cost Sent | Calc (Owner / Accountant) | 131,663 |
| Rate / Charge Basis | Default / Dropdown | Rs 30 per meter received |
| Expected Back Date | Calc | Date + normal days |
| Vehicle / Driver | Input (optional) | Printed on Processing Challan; no gatepass |
| Status | System | Open / Partly received / Closed |

Example: 50 thans of grey in stock; 5 thans (500 m) sent to printing → grey shows 45 thans, "At Example Printers" shows 500 m.

**After Save:** Grey stock down; At processor up; Cloth Where-Is updated.

## 3.2 Receive from Processing (Process Receipt)

| Field | Type | What happens / example |
| --- | --- | --- |
| Receipt No / Date | Auto-no. / Date | PR-P-0011 |
| Against Issue | Dropdown | PI-0007 |
| Process / Processor / Design / Quality | Linked | |
| Meters Sent / Received Before / Still at Processor | Linked / Calc / Calc | 500 / 300 / 200 |
| Good Output | Input | 174 m printed A (or pieces for packing) |
| Rejected Output | Input | 6 m misprint → printed B grade |
| Returned Unprocessed | Input | Back to grey |
| Fents (packing) | Input | Short leftover lengths, sellable |
| Close Issue? | Checkbox | Nothing more will come back |
| Length Loss / Loss % | Calc (when closing) | 500 − 474 − 6 = 20 m, 4.0% (allowed 6%) |
| Claim from Processor? | Checkbox | Only if loss is above the allowance |
| Processor Bill / Bill No / Photo | Default / Input / Photo | 480 × 30 = 14,400 |
| Processed Lot No | Auto-no. | PL-0002 |
| Lot Cost per Unit | Calc (Owner / Accountant) | (131,663 + 14,400) ÷ 480 = 304.30 per m |

**After Save:** At processor down; Printed (or Packed) stock up; processor bill in Payables. Several receipts per issue are allowed.

## 3.3 In-house Packing (switch)

| Field | Type | What happens / example |
| --- | --- | --- |
| Packing No / Date | Auto-no. / Date | IP-0004 |
| Source | Multi-select | Printed lots or grey thans; 200 m |
| Piece Length / Pieces per Pack | Input | 2.5 m / 1 |
| Pieces Packed | Input | 78 |
| Fents | Input | 4 m |
| Loss | Calc | 200 − 195 − 4 = 1 m |
| Packing Material Cost | Input (optional) | Bags, cartons |
| Packers and pieces | Dropdown / Input | Bilal 78 pcs → earns 78 × 15 = 1,170 |
| Packed Lot / Carton Nos | Auto-no. / Input | PK-0001 |

## 3.4 Unpack / Re-process

Unpack (pieces back to meters), Re-process (rejected printed cloth sent again), Repack (new pack size). Each is a normal entry with reason and history; no meter is lost.

## 3.5 Stock at Processors

| Field | Type | What happens / example |
| --- | --- | --- |
| Processor / Issue | Linked | Example Printers, PI-0007 |
| Sent / Good / Rejected / Returned / Loss | Calc | |
| Still at Processor | Calc | Sent − all received − loss |
| Days Out / Expected Back | Calc | Red when late |
| Processor Statement | Print | For monthly agreement with the printer |

---

# 4. Inventory Module

Mostly read-only. Every quantity is the sum of saved movements; every number opens the movements behind it.

## 4.1 Stock Summary

| Field | Type | What happens / example |
| --- | --- | --- |
| Tana / Bana Yarn | Calc | lbs by lot |
| Yarn at Sizing / Bana on Looms | Calc | lbs |
| Ready Beams / Beams on Looms | Calc | beams, meters |
| Grey Cloth | Calc | thans, meters |
| Grey at Processors | Calc | meters, by party |
| Printed Cloth / Printed at Packers | Calc | meters |
| Packed Goods | Calc | pieces (packs, cartons) |
| Fents | Calc | meters |
| Sold, Awaiting Dispatch | Calc | Sold but not yet loaded |
| Waste | Calc | lbs by waste type |
| Stock Value | Calc | Owner / Accountant |

## 4.2 Yarn Stock · 4.3 Beam Stock

| Field | Type | What happens / example |
| --- | --- | --- |
| Lot / Owner / Type / Count / Use | Linked | |
| Received / Sent to Sizing / Returned / Issued / Purchase Return / Use Change / Adjusted | Calc | |
| Balance lbs / Cost per lb / Value / Days in Stock | Calc | |
| Beam No / Quality / Source / Length / Status | Linked / System | Ready / On loom / Finished |
| Meters of Tana Left / Expected Cloth Left / Beam Cost | Calc | |

## 4.4 Cloth Stock (Grey / Printed / Packed / Fents / Where-Is)

| Field | Type | What happens / example |
| --- | --- | --- |
| By quality / design | Read Only | Quality, design, grade, owner, units, meters or pieces, value |
| By item | Read Only | Than / printed lot / packed lot / carton, meters or pieces, source, age, status |
| Where-Is tab | Read Only | One row per quality: Grey in factory · Grey at printers · Printed · Printed at packers · Packed · Fents · Awaiting dispatch |

## 4.5 Waste Stock and Waste Disposal (switch)

| Field | Type | What happens / example |
| --- | --- | --- |
| Disposal No / Date | Auto-no. / Date | WD-006 |
| Waste Type | Dropdown | Sizing, Bana, Beam-end yarn, Loom sweep, Cloth cut |
| Owner | Default | Client waste can only be returned or written off |
| Quantity (lbs) | Input | 23 |
| Action | Dropdown | Sell · Reuse · Give away · Write off · Return to client |
| Buyer / Receiver | Dropdown | For sell, give away, return |
| Rate / Amount | Input / Calc | Sell only; 23 × 40 = 920 (creates an Other Sale with gatepass) |
| Reuse Into | Dropdown | e.g. a Bana lot |
| Reason | Input | Required for give away and write off |

If Waste tracking is off, wastage is still calculated and written off automatically, so balances still add up.

## 4.6 Than Tools · 4.7 Yarn Use Change

| Field | Type | What happens / example |
| --- | --- | --- |
| Regrade | Form | Than A → B with reason; contract earning adjusted |
| Split | Form | 100 m than → 60 m + 40 m (TH-0501-1, -2) |
| Mark as Fent / Rag | Form | Short or damaged piece to Fent stock |
| Yarn Use Change | Form | Lot, lbs, Tana ↔ Bana, reason |

## 4.8 Stock Adjustment (Owner only)

| Field | Type | What happens / example |
| --- | --- | --- |
| Adjustment No / Date | Auto-no. / Date | ADJ-003 |
| Stock Place | Dropdown | Tana, Bana, Grey, Printed, Packed, Fents, Waste, At processor |
| Item | Dropdown | Lot / than / processed lot |
| System Quantity / Counted / Difference | Calc / Input / Calc | 295 / 292 / −3 |
| Reason | Input (required) | Bag weight short |
| Approved By | System | Owner |

## 4.9 Opening Stock (go-live)

One-time wizard (Owner): yarn lots, beams, cloth at every stage including cloth already at printers, waste, party balances and open bills, cash and bank, worker opening balances.

## 4.10 Stock Movement History

| Field | Type | What happens / example |
| --- | --- | --- |
| Date / Place / Item / Quality / Owner | Linked | |
| Quantity (+/−) / Unit | Calc | |
| Source / Reference No | Linked | Opens the source entry's Detail View |
| User | System | |

---

# 5. Sales Module

Three kinds of sale (grey, printed, packed) plus job-work delivery and other sales. The **Dispatch Gatepass** in this module is the only gatepass in StockFlow.

## 5.1 Sales Invoice

| Field | Type | What happens / example |
| --- | --- | --- |
| Invoice No / Date | Auto-no. / Date | SA-0033 |
| Buyer | Dropdown | Example Textiles |
| Credit Limit / Current Balance / Available Credit | Linked / Calc | 300,000 / 0 / 300,000 (switch) |
| Delivery Address | Default | From buyer |
| Sale Type (per line) | Dropdown | Grey / Printed / Packed / Fent |
| Quality / Design / Grade | Dropdown | Q-01, D-214 Blue, A |
| Items | Multi-select | Thans (grey), printed lots or rolls, packed lots or cartons |
| Quantity / Unit | Calc / Linked | 900 m · 78 pcs |
| Rate | Default | Standard rate for that type: 200 per m · 950 per piece |
| Amount | Calc | 180,000 · 74,100 |
| Discount / Freight / Other | Input | |
| Invoice Total | Calc | 254,100 |
| Credit Days / Due Date | Linked / Calc | 30 / 19-01-2027 |
| Received Now / Into Account | Input / Dropdown | If permitted |
| Balance Due / Invoice Status | Calc / System | Unpaid / Partly Paid / Paid / Overdue |
| Dispatch Method | Dropdown | Later on Dispatch Gatepass / Buyer collects now |
| Dispatch Status | System | Not dispatched / Partly / Dispatched |
| Cost of Goods / Gross Profit | Calc | Owner / Accountant only |
| Notes / Receipt | Input / Photo | |

**After Save:** items marked Sold and moved to "Sold, awaiting dispatch"; buyer owes us; Sales This Month by type. Credit-limit warning or block applies (Owner can override with reason).

## 5.2 Dispatch Gatepass (the only gatepass)

Made when the vehicle carrying sold goods is loaded and ready to leave for the client.

| Field | Type | What happens / example |
| --- | --- | --- |
| Gatepass No | Auto-no. | GP-0205 |
| Date and Time | System | 20-12-2026 16:40 |
| Invoices | Multi-select | One vehicle can carry several invoices; one invoice can go in several vehicles |
| Items Loaded | Multi-select | Default: all undispatched items of the invoice |
| Quantities | Calc | 9 thans, 900 m · 1 carton, 78 pcs |
| Packages / Bales | Input | 10 |
| Party / Delivery Address | Linked | From invoice |
| Vehicle No | Input (required) | LES-9012 |
| Driver Name / Phone / CNIC | Input | Imtiaz |
| Transporter / Bilty No | Dropdown / Input | BT-5531 |
| Loaded By | Dropdown | Rafiq |
| Checked By | System | guard1 |
| Left Gate | Checkbox + time | Guard confirms the vehicle left: 16:55 |
| Photo | Photo (optional) | Loaded vehicle |

**After Save:** goods leave stock (Dispatched); invoice dispatch status updated; Pending Exits until Left Gate is ticked. Also used for job-work deliveries and other sales.

## 5.3 Gatepass Register

| Field | Type | What happens / example |
| --- | --- | --- |
| Date / Party / Vehicle / Invoice | Filters | |
| Not Yet Left Gate | Filter | Vehicles loaded but not out |
| Gatepass Details | Read Only | Items, vehicle, driver, times, checked by |

## 5.4 Sales Return

| Field | Type | What happens / example |
| --- | --- | --- |
| Return No / Date | Auto-no. / Date | SR-002 |
| Against Invoice | Dropdown | SA-0033 |
| Buyer / Rates | Linked | |
| Items Returned | Multi-select | Dispatched items of that invoice |
| Quantity / Unit | Calc | 100 m |
| Return Grade | Dropdown | B |
| Return Amount | Calc | 20,000 |
| Reason | Dropdown + Input | Weaving fault / Print fault / Short length / Wrong item |
| Charge to Weaver? | Checkbox (setting) | Weaving faults only |
| Vehicle / Driver | Input (optional) | No gatepass |

**After Save:** goods back to the same stage (grey, printed or packed); buyer owes less, or advance / refund if already paid.

## 5.5 Job Work Delivery and Conversion Bill (switch)

| Field | Type | What happens / example |
| --- | --- | --- |
| Delivery No / Date / Order | Auto-no. / Date / Dropdown | JD-015, JW-007 |
| Client / Quality / Rate | Linked | 0.30 per pick |
| Thans | Multi-select | Client's thans |
| Total Meters / Picks | Calc | 1,000 / 68,000 |
| Conversion Amount | Calc | 20,400 |
| Processing Charges | Calc | If we printed or packed the client's cloth |
| Due Date | Calc | |

Leaves on a Dispatch Gatepass.

## 5.6 Other Sales

Waste (lbs), surplus yarn (lot, lbs) and fents (meters), same layout as Sales Invoice; leaves on a Dispatch Gatepass.

---

# 6. Finance Module

Bills, payments, receipts, cheques, cash and bank, expenses and cost per meter. Worker pay moved to module 7.

## 6.1 Payables (What We Owe)

| Field | Type | What happens / example |
| --- | --- | --- |
| Bill No / Party | Linked | From Bora Entry, Sizing Output, Direct Beam Receipt, Process Receipt (printer, packer), Purchase Bill |
| Bill Date / Due Date | Linked / Calc | |
| Bill Amount / Paid / Balance | Linked / Calc / Calc | 300,000 / 200,000 / 100,000 |
| Status | System | Unpaid / Partly Paid / Paid / Overdue |
| Debit Notes | Linked | Claims (short weight, excess processing loss) reduce what we owe |
| Purchase Bill form | Form | Supplier, invoice no, For Month, expense head, amount, due date, photo |

## 6.2 Make Payment

| Field | Type | What happens / example |
| --- | --- | --- |
| Payment No / Date | Auto-no. / Date | PAY-0090 |
| Party | Dropdown | Example Cotton Mills |
| We Owe This Party | Calc | 300,000 |
| Amount Paying | Input | 200,000 (partial allowed) |
| From Account / Mode | Dropdown | Bank, transfer / cash / cheque / online |
| Cheque No / Date | Input (if cheque) | |
| Bills to Allocate / Pay per Bill | Linked / Input | Oldest first |
| Unallocated (Advance) / Balance After | Calc | 0 / 100,000 |
| Reference / Receipt / Notes / Created By | Input / Photo / Input / System | |

## 6.3 Receivables · 6.4 Receive Payment

| Field | Type | What happens / example |
| --- | --- | --- |
| Invoice No / Buyer / Dates | Linked / Calc | Sales invoices (all types), conversion bills, other sales |
| Total / Received / Balance / Status | Linked / Calc | |
| Receipt No / Date / Party | Auto-no. / Date / Dropdown | RCV-0051 |
| Amount Received / Into Account / Mode | Input / Dropdown | 100,000, cheque |
| Cheque No / Bank / Date | Input (if cheque) | Money enters the bank only when the cheque is Cleared |
| Invoices to Allocate / Advance | Linked / Calc | Oldest first |

## 6.5 Party Ledger · 6.6 Cheque Register (switch) · 6.7 Cash and Bank Book

| Field | Type | What happens / example |
| --- | --- | --- |
| Party / Date range | Filter | |
| Date / Type / Reference / Description | Linked | Opens Detail View |
| Debit / Credit / Running Balance | Calc | They owe us / we owe |
| Cheque No / Direction / Party / Bank / Amount / Cheque Date | Linked | |
| Cheque Status | Dropdown | Pending / Deposited / Cleared / Bounced / Cancelled |
| Account / Money In / Money Out / Balance | Linked / Calc | Payments, receipts, expenses, salaries, contract pay, advances, transfers |
| Account Transfer / Daily Cash Closing | Form | Counted vs expected cash |

## 6.8 Daily Expenses

| Field | Type | What happens / example |
| --- | --- | --- |
| Expense No / Date | Auto-no. / Date | EX-0120 |
| For Month | Default | Month the cost belongs to |
| Expense Head | Dropdown | Electricity, diesel, repairs, packing material … |
| Description / Paid To | Input / Dropdown | |
| Amount | Input | Above Rs 50,000 by a Manager → waits for Owner approval |
| Paid From | Dropdown | Account, or On credit (becomes a bill) |
| Loom (optional) / Bill Photo | Dropdown / Photo | |

## 6.9 Monthly Cost Sheet

| Field | Type | What happens / example |
| --- | --- | --- |
| Month | Dropdown | December 2026 |
| Meters Produced | Calc | 3,000 (doffed, own) |
| Yarn / Sizing | Calc | 388,980 / 60,000 |
| Weaving Labour (contract) | Calc | 60,000 (by doffing date) |
| Staff Salaries / Expenses by Head | Calc | 90,000 / 191,000 |
| Total Cost / Grey Cost per Meter | Calc | 789,980 / 263.33 |
| Printed Cost per Meter / Packed Cost per Piece | Calc | 304.30 / 779.27 |
| Sales by Type / Other Income / Profit Estimate | Calc | Owner / Accountant |
| Lock Month | Button (Owner) | Freezes the month |

---

# 7. Workers and Payroll Module (new)

Two pay types. **Salary:** fixed monthly, not linked to loom output. **Contract (theke pe kaam):** earned from cloth produced, at the moment the than is taken off the loom and measured. Both can take advances. Everything is kept in each worker's khata. Pay figures need the View Salaries permission.

**Example.** Akram (contract weaver, Q-01 A at Rs 20 per meter). Monday: advance Rs 2,000. Tuesday to Friday: his share of doffed thans = 500 m → earned Rs 10,000. Friday: Pay Worker shows **Earned 10,000 − Advance 2,000 = Pay 8,000**. Balance after payment: 0.

## 7.1 Employees

| Field | Type | What happens / example |
| --- | --- | --- |
| Employee Code | Auto-no. | E-007 |
| Name / Father's Name / CNIC / Phone / Address / Photo | Input / Photo | Akram |
| Job | Dropdown | Weaver, Helper, Knotter, Packer, Supervisor, Guard … |
| Pay Type | Dropdown | Salary / Contract (required) |
| Monthly Salary / Working Days / OT Factor | Input / Default / Default | Salary only: 40,000 / 30 / 1.0 |
| Contract Basis | Linked | Contract only: per meter of cloth / per piece / per beam / per day |
| Personal Rate Override | Input (Owner) | Optional special rate |
| Default Looms and Shift | Multi-select / Dropdown | L-07, L-08, Morning |
| Pay Cycle | Dropdown | Weekly / Fortnightly / Monthly / On demand |
| Joining / Leaving Date | Date | |
| Opening Balance | Input (go-live) | Advance owed or wages owed |
| Current Balance | Calc | + we owe worker / − worker owes us |
| Active | Checkbox | Only after balance is settled |

## 7.2 Contract Rate Card

| Field | Type | What happens / example |
| --- | --- | --- |
| Rate No | Auto-no. | RC-0004 |
| Job / Basis | Dropdown | Weaver, per meter of cloth |
| Quality / Grade / Loom Type | Dropdown | Q-01 · A · All |
| Rate | Input | Rs 20 per meter (B grade 15, Rag 0) |
| Effective From / To | Date | Old cloth keeps old rate |

## 7.3 Attendance (switch)

| Field | Type | What happens / example |
| --- | --- | --- |
| Date / Employee | Date / Linked | |
| Status | Dropdown | Present / Absent / Leave / Half day / Holiday |
| In / Out Time / Overtime Hours | Input | Feeds the Salary Sheet |

## 7.4 Contract Earnings

| Field | Type | What happens / example |
| --- | --- | --- |
| Date / Worker | Linked | From Doffing, In-house Packing, Beam Loading |
| Source Entry | Linked | TH-0521 (opens Detail View) |
| Quality / Grade / Quantity / Rate | Linked | Q-01, A, 55 m, 20 |
| Amount | Calc | 1,100 |
| Paid On | Linked | PW-0102 |
| Earning Adjustment | Form | + / − with reason (regrade, cancelled than, rate correction, bonus) |

## 7.5 Advances and Loans

| Field | Type | What happens / example |
| --- | --- | --- |
| Advance No / Date / Employee | Auto-no. / Date / Dropdown | ADV-021, 14-12, Akram |
| Type | Dropdown | Advance (against next pay) / Loan (instalments) |
| Amount / Paid From | Input / Dropdown | 2,000, Cash |
| Recovery Plan / Instalment | Dropdown / Input | Full at next pay / Fixed instalment / Manual |
| Recovered / Outstanding / Status | Calc / Calc / System | 2,000 / 0 / Recovered |
| Reason / Approved By | Input / System | Owner approval above the limit |

## 7.6 Salary Sheet (salary workers, monthly)

| Field | Type | What happens / example |
| --- | --- | --- |
| Sheet No / Month | Auto-no. / Dropdown | SAL-2026-12 |
| Employee / Monthly Salary | Linked | Rafiq, 40,000 |
| Working Days / Days Present | Default / Linked or Input | 30 / 28 |
| Earned Salary | Calc | 37,333 |
| Overtime Hours / Amount / Bonus | Input / Calc / Input | 10 / 1,667 / 0 |
| Advances Outstanding / Advance Deduction / Other Deduction | Linked / Default / Input | 20,000 / 5,000 / 0 |
| Net Salary / Paid / Paid From / Status | Calc / Input / Dropdown / System | 34,000 |

## 7.7 Contract Pay Sheet (any period)

| Field | Type | What happens / example |
| --- | --- | --- |
| Period From / To | Date | 15-12 to 18-12 |
| Worker | Linked | Every contract worker with unpaid earnings |
| Meters / Pieces by Quality and Grade | Calc | Q-01 A 500 m |
| Earnings / Adjustments / Earlier Owed | Calc | 10,000 / 0 / 0 |
| Advances Outstanding / Deduction | Linked / Default | 2,000 / 2,000 |
| Net Payable / Pay Now / Carry Forward | Calc / Input / Calc | 8,000 / 8,000 / 0 |
| Signature / Thumb column | Print | Pay register in English or Urdu |

## 7.8 Pay Worker · 7.9 Worker Ledger

| Field | Type | What happens / example |
| --- | --- | --- |
| Payment No / Date / Employee | Auto-no. / Date / Dropdown | PW-0102 |
| Unpaid Earnings / Adjustments / Advances / Deductions | Calc | 10,000 / 0 / −2,000 / 0 |
| Net Payable | Calc | 8,000 |
| Pay / From Account | Input / Dropdown | Less = rest stays owed; more = becomes a new advance |
| Pay Slip | Print | English / Urdu |
| Final Settlement | Button | When a worker leaves |
| Ledger: Date / Type / Reference / Earned / Given-Paid / Balance | Linked / Calc | Opening · Earned · Adjustment · Advance · Paid · Deduction · Write-off |

---

# 8. Masters Module

## 8.1 Parties

| Field | Type | What happens / example |
| --- | --- | --- |
| Party Code / Name / Type | Auto-no. / Input / Dropdown | P-0012 |
| Roles | Multi-select | Supplier, Buyer, Sizing Unit, Job Work Client, Printer, Packer, Other Processor, Transporter, Waste Buyer |
| Contact / Phone / Address / NTN / CNIC | Input | |
| Opening Balance | Input | |
| Credit Limit / Credit Days / Over-limit Action / Overdue Block Days | Input / Input / Dropdown / Input | 300,000 / 30 / Block / 60 |
| Default Rates | Input | Sizing, sale by type, printing, packing, conversion |
| Delivery Addresses | Input | For gatepass |
| Current Balance / Available Credit / Cloth Held | Calc | |
| Active | Checkbox | |

## 8.2 Quality Master (with explanations)

A quality is a cloth recipe: 30×30 / 76×68 / 63". When a quality is chosen on any screen, a **Quality Info panel** shows its related fields.

| Field | Type | What it means (English) | اردو وضاحت |
| --- | --- | --- | --- |
| Quality Code / Name | Auto-no. / Calc | Short code; full recipe name | کوالٹی کوڈ اور ترکیب کا نام |
| Tana Count / Yarn Type | Input / Dropdown | Warp yarn thickness and material; higher count = finer | تانے کا کاؤنٹ اور قسم؛ زیادہ کاؤنٹ = باریک دھاگہ |
| Bana Count / Yarn Type | Input / Dropdown | Weft yarn thickness and material | بانے کا کاؤنٹ اور قسم |
| EPI (Ends per Inch) | Input | Tana threads in one inch of width (76) | چوڑائی کے ایک انچ میں تانے کے دھاگے |
| PPI (Picks per Inch) | Input | Bana threads (picks) in one inch of length (68). One pick = one bana thread across the cloth | لمبائی کے ایک انچ میں بانے کے دھاگے (پک)۔ ایک پک = بانے کا ایک دھاگہ آر پار |
| Width (Pana) | Input | Finished cloth width in inches (63) | کپڑے کا پنا انچ میں |
| Weave | Dropdown | Plain, twill, satin | بُنائی کا انداز |
| Reed Count / Ends per Dent | Input (optional) | Dents per inch in the loom's reed; threads per dent | ریڈ (کنگھی) کے فی انچ خانے؛ ہر خانے میں دھاگے |
| Selvedge Ends | Input (optional) | Extra edge threads | کنی کے اضافی دھاگے |
| Total Ends | Calc | EPI × width (+ selvedge) = 4,788 | تانے کے کل دھاگے |
| Tana Crimp % / Bana Crimp % | Default | Extra yarn length taken by weaving (8 / 5) | بُنائی میں دھاگے کی اضافی لمبائی |
| Reed Width | Calc | Width × (1 + bana crimp) = 66.15 | ریڈ پر تانے کی چوڑائی |
| Wastage % | Default | Normal yarn loss (3) | دھاگے کا عام ضیاع |
| Tana / Bana lbs per meter | Calc | 0.2244 / 0.1952 | ایک میٹر میں تانے / بانے کا وزن |
| Picks per meter | Calc | PPI × 39.37 = 2,677 | ایک میٹر میں کل پک |
| GSM | Calc | 119 grams per square meter | ایک مربع میٹر کا وزن گرام میں |
| Standard Than Length | Input | 100 m | تھان کی معیاری لمبائی |
| Sale Rates: Grey / Printed / Packed | Input | 200 / 280 per m; 950 per piece | کورے، پرنٹڈ، پیکڈ کا ریٹ |
| Conversion Rate / Contract Rates | Input / Linked | 0.30 per pick; weaver A 20, B 15 | جاب ورک فیس؛ بُنکر کا ریٹ |
| Expected Meters per Day / Latest Cost per Meter | Calc | 60.2 / 263.33 | روزانہ متوقع میٹر؛ فی میٹر لاگت |

## 8.3 Looms · 8.4 Process Types and Designs · 8.5 Expense Heads · 8.6 Accounts · 8.7 Lists

| Field | Type | What happens / example |
| --- | --- | --- |
| Loom No / Type / Width / Double beam / RPM / Hall | Input / Dropdown / Input / Checkbox / Default / Input | L-07, Normal Power Loom, 72", 140 |
| Weavers by Shift / Efficiency Target | Dropdown / Default | Akram, Nadeem / 80% |
| Max Meters per Hour / Expected per Day / Status | Calc | 3.14 / 60.2 |
| Process Type: Name / Input Stage / Output Stage / Unit / Allowed Loss % / Charge Basis | Input / Dropdown | Printing, Grey → Printed, m, 6%, per m received |
| Design: No / Name / Colour Ways / Photo / Rate | Input / Photo | D-214 Floral |
| Packing Spec: Piece Length / Pieces per Pack / Packs per Carton | Input | 2.5 m / 1 / 78 |
| Expense Head: Name / Group / In Cost per Meter | Input / Dropdown / Checkbox | Electricity, Variable, Yes |
| Account: Name / Type / Bank / Opening / Current Balance | Input / Dropdown / Input / Calc | Meezan Bank |
| Lists | Input | Shifts, stop reasons, grades, yarn types, units, waste types (default action), jobs |

---

# 9. Reports Module

Users choose filters; results are calculated from saved data; every row opens its Detail View; export to PDF and Excel.

| Report group | Filters | Output |
| --- | --- | --- |
| Production | Date, loom, weaver, quality, shift | Meters, efficiency, stops, weaver performance, beam report |
| Stock | Date, owner, lot, quality, stage, place | Yarn, beams, cloth by stage, Where-Is, value, movements |
| Wastage | Date, quality, source, waste type | Sizing, bana per beam, beam-end, disposal by action, job-work reconciliation |
| Processing | Date, processor, process, design | Cloth at processors (aged), issue vs receipt, loss % by processor, processor statement, processing cost |
| Finance | Date, party, account, status | Balances, aging, cheques, cash and bank, expenses, debit notes |
| Payroll | Date, worker, pay type, quality | Worker balances, contract earnings, salary register, advances, pay register (English / Urdu), minimum wage check |
| Cost and Profit | Month, quality, sale type | Cost sheet, grey / printed / packed cost, sales by type, profit |

---

# 10. Admin Module

## 10.1 Users · 10.2 Roles and Permissions

| Field | Type | What happens / example |
| --- | --- | --- |
| User / Full Name / Email / Phone | Input | manager1 |
| Password | Input (secure) | Stored as a hash, never plain text |
| Role | Dropdown | Owner, Manager, Accountant, Viewer, or custom (e.g. Guard) |
| Linked Employee / Language | Dropdown | English / Urdu / Both labels |
| Active / Last Login | Checkbox / System | |
| Module / Screen | Linked | Permission target |
| View / Add / Edit / Cancel | Toggles | Per role |
| Special Flags | Toggles | Override credit, view costs, view salaries, approve expense, approve advance, lock month |

## 10.3 Field Visibility (new)

| Field | Type | What happens / example |
| --- | --- | --- |
| Screen | Dropdown | Sales Invoice |
| Role / User Exception | Dropdown | Manager / manager2 |
| Field | Linked | Every field of the screen |
| Setting | Toggle | Editable / View only / Hidden |
| Default if Hidden | Default | Required for hidden required fields |
| Preview | Button | See the form as that role sees it |

Hidden fields are still calculated; they disappear from forms, Detail View, lists, reports, prints and exports for that role.

## 10.4 Feature Control (new)

| Field | Type | What happens / example |
| --- | --- | --- |
| Feature | Linked | Waste tracking, Dispatch Gatepass, Processing, In-house Packing, Job work, Direct Beam Receipt, Contract pay, Attendance, Daily Production, Pick counter, Than weight, Cheques, Credit limits, Month lock, Minimum wage check, Multi-unit packing |
| Status | Toggle | On / Off |
| Off Behaviour | Read Only | e.g. "Waste is written off automatically" |
| Depends On | Read Only | In-house Packing needs Processing |
| Check | Button | Lists open records that stop a switch-off |

## 10.5 Field Help (English / Urdu) (new)

| Field | Type | What happens / example |
| --- | --- | --- |
| Module / Screen / Field Key | Linked | Quality Master · PPI |
| Label English / Label Urdu | Input | PPI (Picks per Inch) / پی پی آئی |
| Help English / Help Urdu | Input | Shown in the ⓘ pop-up |
| Example | Input | 68 |
| Status | System | Default / Edited / Missing Urdu |
| Export / Import | Button | Spreadsheet for translators |

## 10.6 Audit Log · 10.7 Integrity Check (new) · 10.8 Settings

| Field | Type | What happens / example |
| --- | --- | --- |
| Date-Time / User / Action / Module / Entry | System | Created, edited, cancelled, approved, permission, field, feature and help changes |
| Old Value / New Value / Reason | System / Input | |
| Integrity checks | System | Yarn per lot, sizing per order, bana per beam, cloth per quality, processing per issue, waste, party, cash, worker balances; Pass / Fail with records |
| Factory Name / Address / NTN / Logo | Input / Photo | Printouts |
| Production defaults | Input | Bag weight, crimp, wastage, shifts, efficiency, alerts |
| Payroll defaults | Input | Split method, earning event (at Doffing), minimum wage, advance limits, working days, OT factor |
| Processing defaults | Input | Alert days, over-receipt allowance, bill per issue / receipt |
| Sales and finance defaults | Input | Awaiting dispatch alert, overdue block days, large expense limit |
| Rounding / Language / Number Series | Input | BE-, SI-, SO-, PI-, PR-P-, SA-, GP-, PW-, ADV- … |

---

# 11. At a Glance: Where Users Enter Data

| Module | User entry? | Automatic / calculated behaviour |
| --- | --- | --- |
| Dashboard | No | Money, production, cloth where-is, worker balances, alerts |
| Operations | Yes | Numbers, linked fields, stock, production calculations, contract earnings at doffing; no gatepass |
| Processing | Yes | Stock at processors, loss, processed lot cost, processor bills |
| Inventory | Mostly no | Live balances; Waste Disposal, Than Tools, Use Change, Adjustment, Opening Stock accept entries |
| Sales | Yes | Invoice totals, credit check, dispatch status, the only gatepass |
| Finance | Yes | Allocations, balances, cheques, cost per meter |
| Workers and Payroll | Yes | Earnings, advances, net pay, worker khata |
| Masters | Yes | Reusable lists, quality calculations, rate card |
| Reports | Filters only | Calculated from saved data |
| Admin | Yes for setup | Permissions, field visibility, feature switches, help text, audit, integrity checks |

# 12. Important Product Rules for the Client Meeting

- **Gatepass only for sales.** Goods we sell get a Dispatch Gatepass when the loaded vehicle is ready to leave. Other movements keep vehicle and driver as plain fields.
- **Two kinds of workers.** Salary workers are paid a fixed salary; contract workers earn per meter by quality and grade at doffing. Advances are netted automatically.
- **Click to see everything.** Every row opens a Detail View with all fields, effects, links and history.
- **Admin is in control.** Features can be switched off; fields can be hidden or locked per role or user; every field has English and Urdu help.
- **Nothing is lost.** Every lb of yarn, meter of cloth, piece, rupee and worker balance must add up; the Integrity Check shows anything that does not.
- **Cloth at every stage is visible:** grey, at printer, printed, at packer, packed, sold awaiting dispatch.
- **Never deleted.** Entries are edited or cancelled with a reason; history stays.
- **Stock and money come only from posted entries,** never from typing a total.

**Meeting note.** Please confirm the open questions in PRD v3 Part 20 (gatepass for cloth sent to printers, when contract pay is earned, grade-wise rates, printing charge basis and loss allowance, pack sizes, default waste action, label language).
