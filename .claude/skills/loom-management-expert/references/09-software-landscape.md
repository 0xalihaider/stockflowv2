# 09. Weaving software landscape (verified capabilities only)

Researched 16 Dec 2026. A ✔ means the vendor's own page or official documentation names the capability (vendor claims, not independently tested). "—" means **no evidence found on the pages read**, not that the feature is absent. "C" means achievable only by customisation per the cited source. Re-check before quoting to a client: product pages change.

| Capability | Chandni Soft (Surat) S24, S25 | WeavingERP (MobiOffice, Surat) S26 | Odoo (standard) S32–S34 | ERPNext (standard) S27–S31 | TOPWEAVE + SAP Business One S38 | BUSY (textile) S35 | Texfo (Surat) S36 | Loom monitoring (Lakshmi Automachines) S39 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Loom management | ✔ "Loom Master & Planning" | ✔ live loom dashboard; water-jet, air-jet, rapier, jacquard, dobby, projectile, power loom | Generic work centres | Generic workstations | — (summary only) | — | Machinery parameter calculations | ✔ per-loom terminal |
| Production tracking | ✔ "Daily Production Entry"; shift-wise production and efficiency % | ✔ loom production, mobile doffing | Generic work orders | Work orders, job cards; continuous weaving is a poor fit (C) S28 | — | Process-wise production and WIP | — | ✔ meters, efficiency, picks per shift |
| Yarn inventory | ✔ "Yarn Purchase & Stock"; lot/batch tracking | ✔ carton-level tally; owned vs customer yarn segregated | Lots; consignment owner | Batches | — | ✔ yarn/fibre/fabric | ✔ yarn stock | — |
| Beam management | ✔ "Warp Beam Management" | ✔ beam production, beam planning | — | C (custom "Beam Down Status Report") S28 | — | — | ✔ beam stock | Beam planning report |
| Sizing | Mentioned in process flow and costing; "Beam/machine tracking" for sizing units | — | Subcontracting (generic) | Subcontracting for outsourced sizing S28, S29 | — | — | — | — |
| Doffing / than (taka) | — ("taka" not found) | ✔ taka barcode, grading A/B/reject | — | C (roll as batch) S28 | — | Roll/bale/lot/shade | — | — |
| Quality management | ✔ "Quality Inspection" | ✔ taka grading | — (Quality app exists but docs not read) | Quality Inspection templates (GSM etc.) S28 | — | — | — | Stoppage control for A-grade (claim) |
| Wastage | ✔ "waste tracking" | ✔ warp/weft wastage, variance flags, wastage vouchers | Scrap (generic) | Scrap in subcontracting receipt S29 | — | ✔ wastage and rejection costed | — | — |
| Job work | ✔ "Job Work Challan (ITC-04)", material sent/received reconciliation | Customer yarn segregation only | Subcontracting (you outsource) S33; consignment S34 | Subcontracting S29; Subcontracting Inward (you are the job worker, streamlined v16) S30 | — | ✔ issued/received/pending | — | — |
| Finance | ✔ full accounting, GST, outstanding | Wastage vouchers to accounts | ✔ (Accounting app) | ✔ | SAP B1 accounting | ✔ | — | — |
| Costing | ✔ "Production Costing" | ✔ loom-wise profitability | Generic | BOM/routing costing | — | Product and process cost | — | — |
| Payroll / wages | ✔ piece-rate weaver payroll, biometric | — | (HR apps, not verified) | (HR module, not verified) | — | — | — | — |
| Reporting | ✔ MIS, 50+ formats | ✔ loom-wise profit, production vs target | OEE report | Production analytics, Downtime Analysis | — | ✔ stock, WIP, job-work pending | — | ✔ production, stoppages, efficiency, trends |
| Maintenance | — | — | OEE docs: maintenance requests block a work centre ("equipment failure" loss); Maintenance app docs listed, not read | Downtime Entry (machine downtime minutes) S31 | — | — | — | Stop codes incl. maintenance |

Also found but with no weaving-specific evidence: **WS Weaving ERP** (WINS SOFT, India) lists only generic modules S37. **Odoo App Store** has third-party textile modules (e.g. "textile_management", "eb_textile_mill"); their pages could not be read, so no claims are made. **SAP S/4HANA / PP-PI** offers generic process manufacturing (batches, resources/work centres); weaving needs come from partner add-ons such as TOPWEAVE S38.

## What is industry-standard (appears across products)

Yarn stock by lot; daily loom production; loom-wise efficiency; job work issued/received tracking; quality/grade of pieces; wastage recording; accounting with party outstanding; GST/tax (India).

## Advanced features (only some vendors)

Real-time loom monitoring with stop codes (S39); barcode takas and mobile doffing (S26); owned vs customer yarn segregation (S26); automatic weft consumption and variance flags (S26); ITC-04 job-work compliance (S24); piece-rate payroll with biometrics (S24).

## Gaps observed and design opportunities [R]

1. **Beam as a traceable object** is explicit only in weaving-specific products; generic ERPs need customisation (S28). Opportunity: beam events + yarn lot shares + sizing set + production + thans in one chain.
2. **Sizing reconciliation** (sent = beams + spare + waste, apparent pick-up) is not described by any product page read.
3. **Production ↔ doffing reconciliation** and **weft theoretical vs actual per beam**: only WeavingERP mentions variance flags; none describes the reconciliation rule.
4. **Client yarn allowance reconciliation** (K.4) is not described in detail anywhere read.
5. **Gatepass linked to documents without double stock movement**: shown in Dynamics AX India (S23), not in weaving products read.
6. **Efficiency definitions** are rarely stated; reports risk mixing bases.
7. **Offline-capable floor entry** for low-connectivity sheds is not claimed by most products (WeavingERP claims mobile doffing).

Use these as design input, not as a copy of any competitor's screens.
