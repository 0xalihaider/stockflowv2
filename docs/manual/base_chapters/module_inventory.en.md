### Inventory: the module in one story

The Inventory module answers one question: **what do we have, where is it, and whose is it?**

The app never keeps a "current stock" number that someone can type over. Every entry in Operations, Processing,
Sales or Inventory writes **stock movements**: plus or minus a quantity, at a place, for an owner. A stock screen
is the sum of those movements (rule INV-01). So if a figure looks wrong, **Stock Movement History** shows which
entry made it.

**Places** stock can be: Tana store, Bana store, At sizing, Beams ready, On loom, Bana on looms, Grey cloth, At
processor, Printed, Packed, Fents, Sold awaiting dispatch, Waste.

**Owner**: "Own", or a job work client. Client stock is in our building but is not our property.

#### Two kinds of screens
| Kind | Screens | What they do |
|---|---|---|
| Views (read only) | Stock Summary, Yarn Stock, Beam Stock, Cloth Stock, Waste Stock, Stock Movement History | Show figures; change nothing |
| Entries (change stock) | Waste Disposal, Than Tools, Yarn Use Change, Stock Adjustment, Opening Stock | Save, edit and cancel entries |

#### Which entry to use
| You want to | Use |
|---|---|
| Start using the software with the stock you already have | Opening Stock |
| Get rid of waste, or use it again | Waste Disposal |
| Change a than's grade, cut it, or mark it as rag | Than Tools |
| Use warp yarn as weft, or the reverse | Yarn Use Change |
| Correct the book to match a physical count | Stock Adjustment |

#### Who can do what (built-in roles)
| Screen | Owner | Manager | Accountant | Viewer |
|---|---|---|---|---|
| The read-only views | View | View | View | View |
| Than Tools, Yarn Use Change | Add, view, edit, cancel | Add, view | View | No access |
| Stock Adjustment, Opening Stock | Add, view, edit, cancel | No access | View | No access |
| Waste Disposal | Add, view, edit, cancel | Add, view | Add, view, edit | View |

Source: `domain/permissions.py` [S]. The Owner may change these. Only the Owner screens were run; the Manager
refusals for Stock Adjustment and Opening Stock were confirmed at runtime [R].

#### Evidence tags
[R] verified by running the app's code on a throw-away database (`tools/docs_inventory.py`); [S] read in source;
[U] seen on screen; [NV] Needs Verification.

#### Findings of this module, in one place

F2 to F7 are fixed in version 0.2.0. For F1 the program now shows a warning (PD-99 is still open). The table shows what
the audit of 27-12-2026 found.

| # | Finding | Effect | Evidence |
|---|---|---|---|
| F1 | Editing a saved Stock Adjustment re-calculates the difference against today's stock (PD-99) | An edit of only the wording can change stock | [R] |
| F2 | Waste sold through Disposal is not in the "Sold Pounds" column | "Sold Pounds" shows 0 and "Received Pounds" is too low by the sold quantity | [R][S] |
| F3 | Opening yarn has no column in Yarn Stock | Balance is right, but the columns do not add up to it | [R][S] |
| F4 | Thans that were processed, split or marked fent show status "Adjusted out" | The status misleads; the meters are right | [R][S] |
| F5 | Where-Is shows a row with no quality and counts waste Pounds under "Sold Awaiting Dispatch" | A total mixes Pounds with meters and pieces | [R][U] |
| F6 | Opening Waste accepts Owner = Client but books the waste as Own | Client waste appears as ours | [R][S] |
| F7 | Opening Stock has two tabs numbered "3." | Cosmetic | [U] |

No application behaviour was changed while documenting.
