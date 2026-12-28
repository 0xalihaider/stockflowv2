#### 1. Business purpose
Waste yarn and cloth has weight and value. This screen shows how much waste is held, and records what happens to
it: sold, used again, given away, returned to the client, or written off.

#### 2. Screens [U]
![Waste Stock](screenshots/inv_waste.png)
![Disposal](screenshots/inv_waste_disposal.png)

#### 3. Step-by-step workflow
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

#### 4. Fields [S]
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

#### 5. Buttons and actions
Save, New, Cancel entry, Columns, Excel, PDF, Print, Search, From, To, Party, Status [U].

#### 6. Business logic [S]
The **Waste Sale** entry of the older version is switched off (*"Waste Sale is switched off in Feature Control"*
[R]); saved ones stay readable. Selling is now done by Sell here, or in Other Sales.

#### 7. Dependencies and change impact
Sell needs the Other Sales feature and the right to add Other Sales. If the buyer is over the credit limit, the
entry asks you to make the sale in Other Sales [S]. Reuse changes Yarn Stock.

#### 8. Errors and exceptions
| Message | Cause |
|---|---|
| only … Pounds of this waste are in stock | Weight above the balance of that type and owner |
| disposal_reason: required | Write off or Give away without reason |
| a client's waste can only be returned or written off | Sell, Reuse or Give away with a client owner |
| choose whose waste goes back | Return to client with owner Own |
| choose a bana lot of our own | Reuse into a wrong lot |

#### 9. Technical mapping
`SPECS["waste_disposal"]`, `WasteDisposalPage`; `services/ops/waste.py` (`WasteDisposal`, `write_off_new`);
`DocumentService._sell_waste`; server `private.doc_waste_disposal`. Permission `inventory.waste`.

#### 10. Testing
`tests/test_ops_inventory.py`, `tests/test_accept_iv.py` passed [R].

#### 11. Findings
**F2 [R][S]:** waste sold through Sell is not counted in *Sold Pounds*, which counts only the old Waste Sale entry.
After selling 1 Pound, sizing showed Received 12.19 (real 13.19), Sold 0.00, Disposed 11.00, Balance 1.19. The
balance is right; the first two columns are not.

#### 12. Needs Verification [NV]
Client waste return at runtime; server upload of a Sell entry; credit-limit message; printing.
