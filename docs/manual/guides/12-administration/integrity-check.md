# Integrity Check

The Integrity Check tests whether the books of StockFlow agree with each other. For example, no stock is below zero, and no bill is paid twice. It **only reads**. It never repairs anything.

By default the Owner and the Accountant may use it.

![The Integrity Check](screenshots/admin_integrity_check_0.png)

## The three buttons

| Button | What it checks | Needs internet |
| --- | --- | --- |
| Check this PC | The copy on this PC. It may include entries that are not uploaded yet. | No |
| Check on the server | The server, for all PCs | Yes |
| Latest server result | Shows the newest server result that this PC has downloaded | No |

The server can also run the check every night at 02:00 Pakistan time. This works only if the server has the extension `pg_cron`. Ask the person who set up the server.

## Read the result

At the top you see **Pass** or **Fail** and which copy was checked. Each line is one check, or one record with a problem. Click a line to open the record.

| Check | What it means when it fails |
| --- | --- |
| Stock never negative | More went out than came in |
| Stock changed only by its own entries | A stock line has a source that should not touch that place |
| Every than is doffed once | A cloth roll was recorded twice |
| Beams against their length | A beam holds more than it was made with, or is in two places |
| Grey cloth by place and by than | The totals by quality and by roll differ |
| Cancelled and edited entries add to zero | An undo did not take everything back |
| Bills paid within their total | A bill was paid more than its amount |
| Payments against bills | A payment is set against more than its money |
| Account transfers | The two sides of a transfer differ |
| Bills agree with the party ledger | A bill and the ledger show different amounts |
| Cash and bank accounts | An account does not add up |
| Worker balances agree with their entries | A worker's ledger line does not match its entry |
| Earnings agree with doffing | Shares are not 100%, or an earning is calculated wrongly |
| Closed sizing orders add up | Yarn sent is not beams plus returns plus wastage |
| Bana of finished beams is used up | Weft yarn is left on a finished beam |
| Finished beams add up | Meters are missing on a finished beam |
| Doffing has Daily Production | Cloth was doffed but no production was entered |
| Cloth sent for processing is all accounted for | Meters are missing at a processor |
| Packed lots against their entries | Pieces and meters of a packed lot differ |
| Moves between places lose nothing | A change of use, a split or a disposal does not net out |
| Sold against dispatched | Goods sold are not waiting and not on exactly one gatepass |

If you may not see a field, its numbers are left blank. The Pass or Fail is still correct.

## When a check fails

1. Sync first, if you checked this PC. Then check on the server too.
2. Open the record and read its history.
3. Correct it with a normal entry: edit it, cancel it, or make a Stock Adjustment.
4. Run the check again.
5. If you do not understand it, make a backup, write down the rule code (for example `INV-05`) and the entry number, and ask for support. Do not try many changes at once.

"This check could not run" means that some data could not be read. Treat it as a failure.

## Source and verification

- **Verified** by reading: `services/reconciliation.py` (all 21 checks), `ui/pages/integrity_check.py`; migration 20270143.
- **Not verified**: whether the nightly run is active on any server.
