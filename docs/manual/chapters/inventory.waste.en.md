#### 1. Business Purpose
Waste yarn and cloth has weight and value. This screen shows how much waste is held, and records what happens to
it: sold, used again, given away, returned to the client, or written off.

##### When to use it, before you start and common mistakes

- **When to use it:** You check waste, sell it, reuse it, give it away or write it off.
- **Before you start:** Waste exists from sizing, looms, processing or Opening Stock.
- **Example (DEMO DATA):** 10 Pounds of sizing waste are sold at Rs 40 per Pound, which is Rs 400.

Common mistakes:

- Selling waste of a client. It can only be returned or written off.

#### 2. UI Overview
![Waste Stock](screenshots/inv_waste.png)
![Disposal](screenshots/inv_waste_disposal.png)

#### 3. Field-by-Field Explanation
| Field | Entered | Rules |
|---|---|---|
| Date | Manual | |
| Waste Type | Dropdown | Required |
| Owner | Dropdown | Default Own |
| Quantity (Pounds) | Manual | Greater than 0, not above stock |
| Action | Dropdown | Default Write off |
| Receiver or Buyer | Dropdown | Required for Sell, Give away, Return to client (set from the owner) |
| Rate per Pound (Sell) | Manual | Required and above 0 for Sell |
| Reuse into Lot | Dropdown | Required for Reuse; own Bana lot |
| Reason | Manual | Required for Give away and Write off |
| Notes | Manual | Optional |

##### Every box at a glance

Read from the running form on 29-12-2026. A red star (*) on the form means the box must be filled. **Auto** means StockFlow fills it.
A box that the table calls closed at first is under a heading that you click to open.

| Box | Part of the form | Must fill? | Type | What it is |
|---|---|---|---|---|
| **Date** | Waste | Filled by the app, can be changed | Date | Date of the entry |
| **Waste Type** | Waste | Yes | Choose from the list: Sizing, Bana, Beam ends, Loom sweep, Processing loss, Cloth cut / rag | Kind of waste |
| **Owner** | Waste | No | Choose from the list: Own | Our waste or a client's |
| **Quantity (Pounds)** | Waste | Yes | Number | Weight disposed of |
| **Action** | Waste | Yes | Choose from the list: Write off, Sell, Reuse, Give away, Return to client | What is done with it |
| **Receiver or Buyer** | Details | Only sell, give or return | Choose from the list | Who receives it |
| **Rate per Pound (Sell)** | Details | Only for Sell | Number | Price per Pound when the waste is sold |
| **Reuse into Lot** | Details | Only for Reuse | Choose from the list | Bana lot it goes into |
| **Reason** | Details | Only give away, write off | Text | Why |
| **Notes** | Details | No | Text | Any note about this entry |

**List columns:** **No** (number of the entry), **Date**, **Party** (blank when the entry has none), **Status**, **Sync**
(Not yet synced, Synced, Refused or Conflict).

#### 4. Buttons and Actions
Save, New, Cancel entry, Columns, Excel, PDF, Print, Search, From, To, Party, Status [U].

#### 5. Step-by-Step Workflow
**Where waste comes from:** Sizing, Daily Production (bana waste), finished beams (beam ends), processing loss,
than cuts, Opening Stock. You do not type waste in on this screen.

**A. Check the waste (tab Waste Stock)**
Six rows, one per source: Sizing, Bana, Beam ends, Loom sweep, Processing loss, Cloth cut / rag. Columns:
*Received Pounds*, *Sold Pounds*, *Disposed Pounds*, *Adjusted*, *Balance Pounds*. Filters: Owner, Up to. Double click a row to
see waste movements (all sources) [S].

**B. Dispose of waste (tab Disposal)**

*What you are trying to do:* take a weight of one waste type out of stock and record why.

*Before you start:* know the waste type, whose waste it is, the weight, and for a sale the buyer and the rate.

1. **Date** — the day the waste left. Starts as today.
2. **Waste Type** — one of the six sources. Required, because each source has its own balance.
3. **Owner** — Own, or a client. A client's waste is not ours: it can only be returned or written off.
4. **Quantity (Pounds)** — not more than that owner's stock of that type.
5. **Action** — decides what else is asked:

| Action | Also needed | What happens on Save |
|---|---|---|
| Write off | Reason | Waste goes down. Nothing else |
| Sell | Receiver or Buyer, Rate per Pound | An **Other Sale** is made with this entry; it moves the stock and raises the bill |
| Reuse | Reuse into Lot (an own Bana lot) | Waste goes down; the Bana lot goes up by the same weight |
| Give away | Receiver or Buyer, Reason | Waste goes down |
| Return to client | Owner = that client | Client waste goes down; the client is the receiver |

6. **Notes** — free text.
7. Press **Save**. **New** clears the form for the next entry. On a saved entry, type **Reason for change** before
   saving an edit, or use **Cancel entry**.

**Add line:** there are no lines; one entry is one waste type.

**Where the data goes:** the entry gets a number (WD-001). Movements are written from the oldest waste of that type
first, so each keeps the lot or beam it came from [S]. A sale also writes the Other Sale, its bill and the party
ledger; the cloth-side "Sold awaiting dispatch" holds the weight until a Dispatch Gatepass.

**Practical examples** [R] (13.19 Pounds of sizing waste in stock):
- Write off 5 Pounds, reason "Spoiled" → WD-001, waste −5.
- Reuse 5 Pounds into lot B-032 → WD-002, waste −5, Bana store +5.
- Sell 1 Pound at 40 → WD-003, Other Sale OS-001, bill 40.00, waste −1, sold awaiting dispatch +1.
- Give away 1 Pound, "Charity" → WD-004, waste −1.

**Cancel** [R]: cancelling the reuse entry and the sale entry was accepted; cancel reverses the movements.

**Exceptions** [R]: more than in stock: *"Pounds: only 13.19 Pounds of this waste are in stock"*. Write off without a
reason: *"disposal_reason: required"*.

**When Waste tracking is off** (Feature Control): new waste is written off at once by the entry that made it [S].

#### 6. Business Logic
The **Waste Sale** entry of the older version is switched off (*"Waste Sale is switched off in Feature Control"*
[R]); saved ones stay readable. Selling is now done by Sell here, or in Other Sales.

#### 7. Calculations and Validations
| Value or check | Rule |
|---|---|
| Balance per source and owner | Sum of waste movements |
| Order of consumption | Oldest waste of the type first |
| Sale amount | Pounds × rate per Pound |
| Quantity check | `lbs: only <n> lbs of this waste are in stock` |

#### 8. Data Flow
Screen form → `DocumentService.save` (permission, switch, locks) → the type's `build` (validation and calculation) → one SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` checks everything again on the server.

| Entry type | Server function | Server tables written |
|---|---|---|
| `waste_disposal` | `private.doc_waste_disposal` `supabase/migrations/20270166000000_waste_disposal.sql:20` | `stock_movement` (via `post_movement`) |

#### 9. Technical Mapping
`SPECS["waste_disposal"]`, `WasteDisposalPage`; `services/ops/waste.py` (`WasteDisposal`, `write_off_new`);
`DocumentService._sell_waste`; server `private.doc_waste_disposal`. Permission `inventory.waste`.

**Field to stored value** (generated from source; a dash means no local view reads the key):

| Entry type | Screen field | Stored key | Local view columns | Status |
|---|---|---|---|---|
| `waste_disposal` | Date | `date` | - | Confirmed from source |
| `waste_disposal` | Waste Type | `waste_source` | - | Confirmed from source |
| `waste_disposal` | Owner | `owner` | - | Confirmed from source |
| `waste_disposal` | Quantity (Pounds) | `lbs` | - | Confirmed from source |
| `waste_disposal` | Action | `action` | - | Confirmed from source |
| `waste_disposal` | Receiver or Buyer | `party_id` | - | Confirmed from source |
| `waste_disposal` | Rate per Pound (Sell) | `rate` | - | Confirmed from source |
| `waste_disposal` | Reuse into Lot | `reuse_lot_id` | - | Confirmed from source |
| `waste_disposal` | Reason | `disposal_reason` | - | Confirmed from source |
| `waste_disposal` | Notes | `notes` | - | Confirmed from source |

#### 10. Module Dependencies
Sell needs the Other Sales feature and the right to add Other Sales. If the buyer is over the credit limit, the
entry asks you to make the sale in Other Sales [S]. Reuse changes Yarn Stock.

#### 11. Error Handling
| Message | Cause |
|---|---|
| only … Pounds of this waste are in stock | Weight above the balance of that type and owner |
| disposal_reason: required | Write off or Give away without reason |
| a client's waste can only be returned or written off | Sell, Reuse or Give away with a client owner |
| choose whose waste goes back | Return to client with owner Own |
| choose a bana lot of our own | Reuse into a wrong lot |

#### 12. Edge Cases
| Edge case | What happens | Evidence |
|---|---|---|
| Client's waste | Only return or write off | [S] |
| Sold through Sell | Counted in Sold Pounds | [S] |
| Waste tracking off | New waste written off by its own entry | [S] |

#### 13. Testing Scenarios
`tests/test_ops_inventory.py`, `tests/test_accept_iv.py` passed [R].

#### 14. Known Issues
None open. Older versions left waste sold through Sell out of *Sold Pounds* (F2). Version 0.2.0 counts it [S].

#### 15. Change-Impact Analysis
| If you change | Also check |
|---|---|
| A new waste source | Six rows of Waste Stock, form list, adjustment list (three types today) |
| Sell path | Other Sales, bills, gatepass, Sold Pounds column |

#### 16. Verification Status
**Needs Verification [NV]. Not yet checked:** Client waste return at runtime; server upload of a Sell entry; credit-limit message; printing.

| Area | State |
|---|---|
| Source read | Yes [S] |
| Run on a local database | Parts tagged [R] above |
| Server, other roles, large data | Not verified |
| Fully Verified | **No** |
