# ADR-0004: Adopting PRD v3

- **Status:** Accepted. The project owner approved the v3 adoption plan on 21 Dec 2026.
- **Extends:** ADR-0001, ADR-0002 and ADR-0003. Nothing in them is reversed.
- **Sources:** PRD v3 (`docs/prd/StockFlow-PRD-v3.md`; the PDF wins), Field Guide v2.0 and `docs/prd/V3_DELTA.md` (row numbers below refer to it).

## Context

PRD v3 (21 Dec 2026) replaces PRD v2. Phases 0 to 6 were built against v2, so some built behaviour differs from v3:

- the inward gatepass and the sizing gatepasses;
- Waste Sale (WS-);
- production-based weaver pay;
- the v2 menu tree;
- the `cost_fields` column hiding (V3_DELTA §E).

v3 also adds platform rules that apply to every screen:

- Detail View (§4.1);
- Field Visibility (§4.2, §10.3);
- Feature Control with an "off" behaviour for each switch (§4.3, §10.4);
- Field Help in English and Urdu (§4.4, §10.5);
- the Integrity Check (§10.7, Part 18).

It also adds new stock stages for processing (Part 7 §7.0) and a fourth book, the Worker Ledger (Part 3 §3.4).

This ADR records how the code adopts v3 without breaking CLAUDE.md rules 4 (never delete), 5 (PERM-02) and 10 (append-only migrations). The business rules are in the PRD and the rule files, and this ADR does not restate them.

## Decision

### 1. Feature Control

1. **Where the switches live.** Each of the 16 switches in PRD Part 4 §4.3 is a company-wide value, kept and synced like Settings (BR-14). It is versioned, Owner-only (flag `manage_features`, §10.2) and audited ("Feature switch", §10.6). Each switch stores its parent: for example, In-house Packing depends on Processing and Contract Rate Card depends on Contract pay. Switching a parent off switches its children off, and switching a child on asks to switch the parent on (§10.4).
2. **How a feature registers.** The code keeps the current layout (`domain/`, `services/`, `ui/`; ADR-0001, ADR-0003). It is not split into the per-feature packages that PRD Part 3 §3.3 suggests. A registration is a **feature key** on what the core already lists. Things that belong to no optional feature have no key. The things that carry a key are:
   - document types (`DocType`, ADR-0003);
   - menu entries;
   - stock places and source types;
   - report definitions;
   - dashboard cards;
   - Settings rows;
   - Field Visibility field keys.

   The menu, the lists, reports and cards, and the document service read the switches through the core. The core never imports feature code. Postings are still written only by the core posting engine (ADR-0003). This meets §4.3 "How switches are built".
3. **When a feature is off:**
   - Its screens, menus, fields, cards and reports are hidden, and combined reports drop the feature's column (§4.3).
   - **The local service and the server RPC both refuse a new document of a switched-off type.** The server reads its own copy of the switch, never the PC's.
   - An entry queued offline before the switch went off is refused by the server and goes to Sync Conflicts (ADR-0002). It is never dropped.
   - Saved records of the feature stay in their tables. They still count in every balance and the Integrity Check, and they can still be opened read-only. Cancelling them follows rule 1.3 below.
4. **Off behaviour.** Each switch's automatic off behaviour is exactly the one in PRD §4.3's table: for example, an automatic write-off "Waste tracking off", dispatched at invoice save, or Bana Issue to Loom. It is built by the step that builds the feature, posted by the core like any other document, and tested both on and off.
5. **Switch-off check.** Each switch defines a query for the "Can it be turned off while records are open?" column. The Check button and the switch-off action run it. They list the records that stop the switch-off, each one clickable, and they refuse while the list is not empty. The server runs the same query again before it accepts the change.
6. **Switching back on** shows the old data unchanged. Nothing is rebuilt or migrated.

### 2. Field Visibility (PERM-02)

1. **Three levels** (§4.2): feature (Feature Control), then screen and action per role (Roles and Permissions, unchanged), then field. At field level each field is Editable, View only or Hidden, per role, with per-user exceptions. Rules are stored by `screen.field` key, synced, Owner-only (flag `manage_fields`) and audited ("Field visibility change").
2. **Enforced in the service.** Services apply the user's field rules:
   - Hidden and View-only fields are not accepted on save.
   - A hidden required field takes its configured default. §4.2 rule 2: a field with no safe default cannot be hidden.
   - Hidden fields are removed from what the service returns to lists, the Detail View, reports, prints, exports and cards.
   - Hidden fields are still calculated and saved (§4.2 rule 1).
   - Totals that reveal a hidden field are hidden with it unless the Owner allows them (rule 4). This needs a per-field "reveals" list kept beside the field keys.
   - System fields and the fields that §4.2 rule 3 protects cannot be hidden.
3. **Enforced in the database.** The server applies the same rules:
   - It strips hidden fields from what it sends to that user, in downloads and in RPC results.
   - It refuses a write that sets a field the user may not edit.
   - It keeps column-safe views and RLS for tables that are read directly.
   - It recalculates hidden values itself instead of trusting the PC.

   The P5-44 `cost_privacy` strip (srv 20270112) and the protected pay-rate table (srv 20270110) become cases of this mechanism. Their current behaviour stays as the shipped default rules: cost and profit fields follow `view_costs_profit`, and pay fields follow `view_salaries`.
4. **Offline.** A PC stores only what its signed-in users may see. A rule change reaches that PC at the next sync, like permission changes today (STATUS "Known broken or risky"). The local database file is still not encrypted (EQ-07).
5. **Not decided here.** V3_DELTA D-12 is open: when `view_costs_profit` or `view_salaries` disagrees with a Field Visibility rule, which wins? D-11 is also open: which "rates" are Owner-only to edit. Both go to `OPEN_QUESTIONS.md` and the ROADMAP "Flexible options". The build must keep either answer reachable without rewriting saved data.

### 3. Retiring built v2 features: switched off, not deleted

This part is decided under the owner's flexibility rule (17 Dec 2026). It is listed in ROADMAP "Flexible options".

1. A built v2 behaviour that v3 removes is **switched off, not deleted**. That covers:
   - the inward gatepass on Bora Entry, the gatepasses on Sizing Input and Output, non-sales outward and hand-made gatepasses, and returnable tracking (V3_DELTA rows 19, 75);
   - Waste Sale WS- (row 61);
   - pay from Daily Production (row 34);
   - the B-grade deduction (row 99);
   - the per-entry and at-doffing bana-wastage options (row 36);
   - the prefixes WG-, GP-IN-, GP-OUT- and WS- (row 123).

   Each of these sits behind a **legacy switch** that is off by default and changed only by the Owner. The legacy switch is shown in Feature Control apart from the 16 PRD switches. While it is off:
   - No new record of that kind is created, either locally or by the server RPC.
   - Saved records stay readable in lists, the Detail View and Movement History. They keep printing, keep counting in every balance and in the Integrity Check, and can be cancelled through the normal reversal (BR-06).
   - Editing an old document re-posts it under the v3 rules. For example, an edited old BE- with an inward gatepass voids that gatepass line by the ADR-0003 reversal and posts none.
2. Plain fields that v3 keeps on the same screens stay where they are. For example, Vehicle No and Driver stay on Bora Entry and Sizing and print on the challan (row 19).
3. **Migrations stay append-only** (CLAUDE.md rule 10). No released local or server migration is edited. No table, column, CHECK value or saved row is dropped. Changes come in new migrations:
   - widening a CHECK (pay types, waste types, places, source types, grades);
   - adding columns;
   - adding new places and series.

   In SQLite a widened CHECK needs a table rebuild inside a new migration, keeping every row. Old values such as v2 pay types and v2 prefixes remain valid for saved rows.
4. Saved v2 records are **not converted** into v3 documents. Where v3 wants a different shape, the old record keeps its v2 meaning, and new records use the v3 shape. One example is a client beam numbered in the SO- series (P5-42) versus a v3 DB- receipt. Reports read both.
5. The v2 PRD (Markdown and PDF) is archived in `docs/prd/archive/`, not deleted.

### 4. Processing stock stages are movement places

1. Processing is not a separate stock store. Each stage is a **place** in the existing stock-movement book, so stock stays the sum of movements (INV-01) and the Integrity Check can prove every meter. PRD Part 3 §3.4 names the places as tana store, at sizing, bana store, beams ready, on loom, grey cloth, at processor, printed, packed, sold awaiting dispatch and waste. Part 6 §2.7 adds **on loom (bana)**, Part 8 §4.4 adds **fents**, and §8.4 and Part 7 §7.0 add a **process loss** movement.
2. **At processor** is one place. Each movement there carries:
   - the processor party;
   - the Process Issue it belongs to;
   - its input stage (grey or printed).

   "Grey at printers" and "Printed at packers" (§4.1, §4.4 Where-Is) are sums over that place grouped by input stage and process type. A process type added later (dyeing, §7.0) needs a master row and no new place.
3. The movement row gains the item kinds **printed lot (PL-)**, **packed lot (PK-)** and **fent lot**, besides lot, beam and than. It also gains the unit: meters for grey, printed and fents; pieces for packed, or packs, cartons and bales when "Multi-unit packed goods" is on. Every processed lot links to the thans or lots it came from (§7.0), so the Detail View "Linked entries" and the backward trace can walk the chain.
4. **Process loss** is a movement out of the processor stage, booked with waste type "Processing loss (non-physical)" (§4.5). It is non-physical, so it counts in the loss and wastage reports but cannot be sold or reused.
5. **Sold, awaiting dispatch** is a place too. The invoice moves goods into it, and the Dispatch Gatepass moves them out. When the Dispatch Gatepass switch is off, both movements are posted at invoice save (§4.3).
6. The new places, source types and item kinds come in a **new local migration and a new server migration**. The CHECKs in loc 0011 and srv 20270103 are widened there, not edited (rule 3.3).

## Consequences

- Phase 6R in the roadmap reworks the DONE steps that V3_DELTA §E lists, using the rules above. A Platform phase (Feature Control, Field Visibility, Field Help, Detail View, Integrity Check) comes before the new v3 screens, because every screen needs it.
- Every new document type declares its feature key, its field keys (each with English and Urdu help) and its "reveals" lists. The release fails if any help text is missing (§4.4 rule 1, RELEASE_CHECKLIST).
- Old data never disappears, so tests must cover each retired feature in both states: legacy switch off (refused, old records readable) and on.
- The server has more to re-check: switches, field rules and recalculated hidden values. Parity tests (ADR-0003 §7) are extended to cover them.
- Open: D-12 and D-11 (above). Every other contradiction listed in V3_DELTA §D also goes through `OPEN_QUESTIONS.md`; this ADR settles none of them.
