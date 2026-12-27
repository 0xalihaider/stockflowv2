#### 1. Business purpose
Lists every beam, where it is, and how much warp it still holds. It is used to plan which beam goes on which loom.

#### 2. Screen [U]
![Beam Stock](screenshots/inv_beam_stock.png)

#### 3. Step-by-step workflow
**What you are trying to do:** find a ready beam of the needed quality, or see how long a loom's beam will last.

**Before you start:** beams come from Sizing Output, Direct Beam Receipt or Opening Stock.

1. Open **Inventory > Beam Stock**. Each row is one beam.
2. Filter by **Owner**, **Lot**, **Quality** or **Count**. There is no date filter: a beam's status is always as of
   now.
3. *Source* says how the beam arrived (Sizing Output or Direct Receipt) and *Entry* gives that entry's number.
4. *Status*: **Ready** (waiting), **On loom** with the loom number, **Finished**.
5. *Meters of Tana Left*: a Ready beam has its full length; a loaded beam has what the movements leave.
6. *Expected Cloth Left*: cloth the remaining warp should give, after the quality's warp crimp.
7. Click a row for the beam's Detail View.

**Calculation** [S]: expected cloth = formula `cloth_from_beam(meters left, tana crimp)`. The crimp comes from the
quality; if the beam has no quality, from Settings.

**Practical example** [R]: BM-0101 Finished, 0 m left. BM-0102 Ready, 1,080 m. OP-BM1 (opening) Ready, 900 m,
source "Direct Receipt", entry OPN-002.

**Saved data:** nothing is saved. Beam Loading and Daily Production change these figures.

**Exceptions:** *Beam Cost* is empty on every row. The code sets it empty until the Cost Sheet provides it [S].

#### 4. Fields (filters) [S]
Owner, Lot, Quality, Count.

#### 5. Buttons and actions [S]
Row click opens the Detail View. Columns, Excel, PDF, Print and Search act on the list shown.

#### 6. Business logic [S]
`stock.beam_stock()` reads table `beam`, the open rows of `beam_load`, and movements at place `on_loom`.
Finished beams stay in the list.

#### 7. Dependencies and change impact
Sizing Output, Direct Beam Receipt, Opening Beams, Beam Loading, Daily Production, Beam Finished, Doffing, Quality
master (crimp). A change of crimp in the master changes *Expected Cloth Left* for beams already listed.

#### 8. Errors and exceptions
Read only.

#### 9. Technical mapping
`stock_page.BEAMS`, `services/inventory/stock.py` (`beam_stock`), tables `beam`, `beam_load`, `quality`,
`yarn_lot`, `loom`, `document`. Permission `inventory.beam_stock`.

#### 10. Testing
`tests/test_inventory.py` and `tests/test_inventory_pages.py` passed [R].

#### 11. Findings
An opening beam shows source "Direct Receipt" [R]; there is no "Opening" wording in this column.

#### 12. Needs Verification [NV]
An "On loom" row on screen; client beams; Beam Cost after a Cost Sheet; large lists.
