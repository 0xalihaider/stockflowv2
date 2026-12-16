# 01. Weaving fundamentals and loom management

Tags: [V] verified with source (Sx = `10-sources.md`), [P] factory policy, [S] software-specific, [R] recommended ERP design.

## A. Weaving fundamentals

### A.1 The complete process (grey weaving mill)

| Step | What happens | Input → output | Main records |
| --- | --- | --- | --- |
| 1. Yarn purchase | Yarn bought by count, type, lot | Money → yarn bags/cartons | PO, gate inward, goods receipt, supplier bill |
| 2. Winding (optional) | Yarn rewound onto suitable packages; weft for shuttle looms wound onto pirns | Cones → cones/pirns | Issue to winding, winding waste |
| 3. Warping | Many cones from a creel wound in parallel onto warper's beams (direct warping) or in sections onto a drum (sectional warping) [V] S15 | Cones → warper's beams | Ends per beam, length, set no. |
| 4. Sizing | Warper's beams combined, passed through size box, squeezed, dried and wound onto weaver's beams [V] S12 | Warp yarn + size → sized warp beams | Sizing input/output, pick-up, waste |
| 5. Drawing-in / knotting (gaiting) | Ends threaded through drop wires, heald eyes and reed dents, or knotted to the previous warp | Beam → loom-ready beam | Beam loading, design/draft |
| 6. Weaving | Shedding, picking, beating-up interlace warp and weft [V] S11 | Beam + weft → grey cloth on cloth roller | Production per shift, stops, weft issue |
| 7. Doffing | Cloth roller removed, cloth cut into pieces | Cloth roll → thans/rolls | Than no., metres, weight, loom, beam |
| 8. Inspection, mending, folding | Defects marked, points counted, graded, folded, packed [V] S6, S8 | Than → graded than | Points, grade, final metres |
| 9. Sale / delivery | Thans picked to order, dispatched | Thans → invoice/challan | Sales invoice, delivery challan, gatepass |
| 10. Waste handling | Waste weighed, stored, sold | Waste → money | Waste stock, waste sale |

Grey fabric (greige) is cloth as it comes from the loom, before bleaching, dyeing or finishing. A weaving unit usually sells grey cloth or weaves it for a client.

### A.2 Glossary (simple language)

| Term | Meaning | Unit | Note |
| --- | --- | --- | --- |
| Warp (tana) | Lengthwise yarns held under tension on the loom | ends | Must be strong; is sized [V] S12 |
| Weft / filling (bana) | Crosswise yarn inserted one pick at a time | picks | Not sized |
| End | One warp thread | count | Total ends = EPI × width (+ selvedge) |
| Pick | One insertion of weft across the warp | count | One loom revolution = one pick on single-pick looms |
| EPI / ends per cm | Warp density | ends/in | Construction "76 × 68" means EPI 76, PPI 68 |
| PPI / picks per cm | Weft density | picks/in | Set on the loom take-up; drives production speed |
| Yarn count | Fineness of yarn | Ne, Nm, tex, denier | See A.3 |
| Construction | Full recipe: "warp count × weft count / EPI × PPI / width" e.g. 30 × 30 / 76 × 68 / 63" | text | Also weave (plain, twill, satin) and blend |
| Quality / sort | The factory's code for one construction | code | Master data |
| Reed | Comb-like frame of wires that separates ends and beats up the weft | dents/in | Reed count expresses dents per unit width; Stockport count = dents per 2 in [V] S1 |
| Denting | Number of ends drawn through each dent (e.g. 2 per dent) | ends/dent | Reed count = ends ÷ (reed width × ends per dent) [V] S1 |
| Reed width / reed space | Width of warp sheet in the reed | in | Wider than cloth because weft crimps: cloth width × (1 + weft crimp) [V] S1 |
| Crimp | Waviness of yarn in cloth; extra yarn length per unit cloth length | % | ASTM D3883: C = 100 (Y − F)/F [V] S5 |
| Take-up | Same waviness expressed on yarn length | % | T = 100 (Y − F)/Y [V] S5 |
| GSM | Fabric mass per square metre | g/m² | LF-12 |
| Selvedge | Firm edge on both sides of the cloth | ends | Selvedge ends add to total ends [P] how many |
| Grey width | Cloth width off the loom | in/cm | Narrows after finishing (shrinkage) |
| Than / taka / piece / roll | A cut length of grey cloth, the unit of stock and sale | m, kg | Length is factory/buyer policy [P] |
| Fent / rag | Short leftover cloth pieces | m or kg | Sold cheaper or as waste [P] |
| Grade (A/B/C) | Quality class from inspection points | grade | Point limits are buyer/factory agreement [V] S6 |
| Cone / cheese | Cross-wound yarn package from the spinner | kg/lb | Weft for shuttleless looms is fed from cones |
| Pirn / bobbin | Small package placed in a shuttle | — | Needed for shuttle looms [V] S10 |
| Bora | Yarn bag or carton from the spinner, with a nominal net weight marked on it | bags | Nominal weight is a trade practice [P]; always weigh it (LF-04) |
| Lot / batch | Yarn from one spinning run/shipment with uniform properties | lot no. | Never mix lots on one beam without recording it [R] |
| Beam (weaver's beam) | Flanged roller holding the full sized warp sheet | ends × m | The central traceable object of a weaving ERP [R] |
| Gaiting / tying-in | Mounting and joining a new beam to the loom | min | A downtime reason |
| Doffing | Removing woven cloth from the loom | — | Creates thans |

### A.3 Yarn count systems [V] S4

| System | Type | Definition | Bigger number means |
| --- | --- | --- | --- |
| Ne (English cotton count) | Indirect | Number of 840-yd hanks per lb | Finer yarn |
| Nm (metric) | Indirect | km per kg | Finer yarn |
| Tex | Direct | grams per 1,000 m | Coarser yarn |
| Decitex (dtex) | Direct | grams per 10,000 m | Coarser yarn |
| Denier | Direct | grams per 9,000 m (filament/man-made) | Coarser yarn |

Conversions (S4 table): tex = 590.5/Ne; denier = 5315/Ne; Nm = 1.69 × Ne (more precisely 1.6934); tex × 9 = denier; dtex = 5905/Ne.
Example: 30s Ne = 19.68 tex = 177.2 denier = 50.8 Nm. A 150-denier polyester filament ≈ 35.4 Ne.

**Ply yarns** (e.g. 2/40s): resultant count is about 40/2 = 20s for weight purposes (ignoring twist contraction). Record ply and single count separately in masters [R].

### A.4 Yarn types (what an ERP must distinguish)

Fibre (cotton, polyester, viscose, blends such as PC 52/48), spinning system (ring, open-end/rotor, air-jet spun), filament vs spun, twist direction, ply, carded vs combed, raw white vs dyed. These affect price, size recipe and weaving behaviour; for example, the J. Cotton Science study found air-jet-spun blend yarn picked up more size than ring-spun under the same conditions [V] S14. Keep them as attributes of the yarn master, not as free text [R].

### A.5 Grey fabric, thans and grades

- A than is identified by a unique number and carries: quality, loom, beam, weaver/shift (if tracked), doff date, metres, weight, grade, owner (own or client), location, status [R].
- Grades come from inspection points (4-point or 10-point system) [V] S6. Example 4-point rule seen in industry: ≤ 40 points per 100 linear yards first quality, 40–80 second, > 80 third [V] S8 (knit example; woven limits are agreed with the buyer [V] S6).
- Rejection, B-grade and fents are separate stock statuses with their own price [P].

## B. Loom types and loom management

### B.1 How every loom works [V] S11

- **Primary motions:** shedding (lifting some ends to open a gap), picking (inserting weft through the gap), beating-up/battening (reed pushes the pick into the cloth fell).
- **Secondary motions:** let-off (releases warp from the beam at controlled tension) and take-up (winds cloth onto the cloth roller; sets PPI).
- **Tertiary/stop motions:** weft stop motion (stops the loom when weft breaks or runs out) [V] S11; warp stop motion with drop wires stops on a warp break (standard on power looms; not stated in S11, so treat as general knowledge).
- **Shedding devices:** tappet/cam (simple weaves), dobby (more heald shafts, small patterns), jacquard (individual end control, large designs) [V] S11 for dobby/jacquard.

### B.2 Loom types compared

Speeds below come from different sources and eras; quote them as ranges with their source, never as a specification of a particular machine.

| Type | Working principle | Speeds reported | Suits | Strengths | Limits / problems |
| --- | --- | --- | --- | --- | --- |
| Shuttle power loom (plain/ordinary) | A wooden shuttle carrying a pirn is thrown across the shed [V] S10 | about 110–225 picks/min [V] S10; 60–160 rpm (1980s table) [V] S3 | Coarse to medium cotton, simple weaves; common in small power-loom units | Cheap, simple, repairable locally | Slow, noisy; shuttle abrades and breaks warp [V] S10; manual pirn change means weaver attention; shuttle-flying and smash risk |
| Automatic shuttle loom | Shuttle loom with automatic pirn/cop change without stopping (Northrop-type, Draper Corporation, 1889) [V] S10 | Similar to shuttle looms | Same fabrics as shuttle loom | One weaver can mind more looms | Still shuttle speed limits; pirn winding needed |
| Projectile (gripper) loom | Small gripper (~90 mm, ~40 g) launched by a torsion bar pulls weft from a cone [V] S9 | up to ~300 ppm [V] S10; 250–400 rpm, WIR 600–1,250 m/min (1980s) [V] S3 | Wide widths (to ~5.4 m), wide yarn range [V] S3, S9 | Versatile; long life; reported lower breakage than conventional [V] S17 (garbled source) | High capital cost; lower rpm than jets; many precision parts |
| Rapier loom | Rigid or flexible rapier(s) carry weft; double rapier transfers at centre [V] S9 | about 200–260 ppm (older figure) [V] S10; flexible rapier 200–500 rpm (1980s) [V] S3 | Most versatile: fancy yarns, colour changes, dobby/jacquard, heavy fabrics | Flexible weft selection; handles weak/fancy yarns | Slower than air-jet; rapier tape/gripper wear; weft transfer faults |
| Air-jet loom | Main and relay nozzles blow weft through a profile reed; measuring drum sets length [V] S9 | up to ~600 ppm (generic) [V] S10; 400–700 rpm (1980s) and 896–1,342 rpm examples (1992) [V] S3 | High-volume staple and filament fabrics, medium weights | Highest productivity; low noise; wide fabric range [V] S9 | Needs dry compressed air (~5 bar quoted) [V] S9; high energy per m² (0.652 kWh/m² vs projectile 0.261 in the ITU table) [V] S3; heavy warp density hard with confuser [V] S9 |
| Water-jet loom | Single water jet carries weft [V] S9 | up to ~600 ppm (generic) [V] S10; 800 rpm; 1,230–1,530 rpm examples [V] S3 | Hydrophobic yarns only, mainly 100 % synthetic filament [V] S9 | Low noise and energy [V] S9 | Cannot weave cotton/absorbent yarn; width ≤ ~230 cm; drying needed [V] S9 |
| Jacquard / dobby | Shedding devices fitted on any of the above [V] S11 | Depends on base loom | Designs, bedsheets, dobby shirtings | Patterns | More stoppages, more maintenance, harness costs |

Note on "speed": manufacturers quote rpm (one pick per rev on single-pick looms). **Weft insertion rate** (WIR, m/min) = rpm × working width; it is the fair comparison between narrow and wide looms [V] S3. Example: 700 rpm × 1.68 m = 1,176 m/min.

### B.3 Loom master and configuration [R]

| Field | Why |
| --- | --- |
| Loom no. (unique, physical tag) and shed/line/row | Reports and floor location |
| Type, make, model, year, serial | Maintenance, spare parts |
| Reed space / max width | Which qualities fit |
| Shedding (tappet/dobby/jacquard), max shafts | Which designs fit |
| Rated rpm and current set rpm (history) | Theoretical production; rpm changes must be dated |
| Picks per revolution (1 normally) | Multi-pick/double-width cases |
| Number of cloth panels (single/double width) | Production per rev |
| Weft feeders/colours | Weft changes |
| Owner (own/rented) and cost centre | Costing |
| Expected efficiency % (by quality) | Targets |
| Status (see B.4) | Planning |

Loom numbering: use a stable physical number; never reuse a number when a loom is scrapped; keep the history [R].

### B.4 Loom status model [R]

`Running` (beam loaded, producing) → `Stopped` (short stop inside shift: break, weft out) → `Idle` (no beam / no order / no weaver / no power) → `Beam change` (gaiting) → `Repair (breakdown)` → `Preventive maintenance` → `Retired`.

Rules: every status change has a time stamp and a reason code; the sum of status durations in a shift equals shift time; production can only be posted against a loom that was Running and had a beam loaded during that time.

Typical stop reason codes (from a loom-monitoring vendor list): knotting, gaiting, electrical, mechanical, cleaning, maintenance, spare-parts shortage [V] S39. Add warp break, weft break, doffing, no weaver, no beam, no weft, power failure, quality hold [R].

### B.5 Assignment, shifts and beam change

- **Weaver assignment**: a weaver minds one or more looms per shift; record the assignment per shift so production and wages attach to the right person [R]. Looms per weaver depends on loom type and factory practice [P].
- **Shift management**: shift code, start/end, break minutes, whether 2 × 12 h or 3 × 8 h [P]. Shift time = scheduled minutes minus planned breaks (define this consistently, because efficiency depends on it) [R].
- **Beam change**: close the old beam (record metres woven and remaining warp), log gaiting minutes as downtime, load the new beam (beam ID, quality, ends, length) and reset the beam counter [R].
- **Downtime**: record from/to time and reason; ERPNext has a "Downtime Entry" document for machine downtime in minutes and a "Downtime Analysis" report [S] S31.
- **Maintenance history**: every repair/PM linked to the loom, with parts and cost (see file 05).
- **Loom-wise production, efficiency and profitability**: metres and picks per loom per shift; efficiency LF-22; profit = (selling value or conversion income of metres) − (yarn + wages + power + repairs + allocated overhead) per loom (file 05).
