# Fields: Process receipt

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `process_receipt.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `doc_no` | Number of this entry, given by the app | — | — | — | — | set by the app |
| `date` | Date of the entry | — | — | — | — | set by the app |
| `status` | Whether the entry is active or cancelled | — | — | — | — | set by the app |
| `created_by` | User who made the entry | — | — | — | — | set by the app |
| `issue_id` | Process Issue the cloth is coming back from | — | — | — | — | required |
| `quality_id` | Which cloth quality came back | — | — | — | — | required |
| `packing_spec_id` | Piece length and packing of the goods | — | — | — | — | — |
| `good` | Processed goods received in good condition: meters or pieces | — | — | — | — | — |
| `rejected` | Processed but faulty goods: meters or pieces | — | — | — | — | — |
| `returned` | Meters sent back without processing | — | — | — | — | required |
| `fents` | Short leftover lengths, in meters | — | — | — | — | required |
| `close` | Tick when nothing more will come back | — | — | — | — | — |
| `claim_loss` | Charge the processor for loss above the allowance | — | — | — | — | — |
| `claim_amount` | Amount claimed by debit note | — | — | — | — | money; hiding it also hides `debit_note.amount` |
| `bill` | Processor's bill amount | — | — | — | — | money; hiding it also hides `process_receipt.expected_bill`, `process_receipt.charge` |
| `bill_no` | Number on the processor's bill | — | — | — | — | — |
| `due_date` | Date the bill is to be paid | — | — | — | — | money |
| `notes` | Any note about this entry | — | — | — | — | — |
| `party_id` | Printer or packer it comes from | — | — | — | — | — |
| `process_type_id` | Process that was done | — | — | — | — | — |
| `design_id` | Design that was printed | — | — | — | — | — |
| `colour_way` | Colour way of the design | — | — | — | — | — |
| `owner` | Whose cloth this is: our own or a job-work client's | — | — | — | — | — |
| `output_unit` | Unit the output is counted in | — | — | — | — | — |
| `meters_sent` | Meters sent on the issue | — | — | — | — | — |
| `received_before` | Meters on earlier receipts | Calc | — | sum of earlier receipts | — | — |
| `still_before` | Meters still at the processor before this receipt | Calc | — | sent - received before | — | — |
| `good_m` | Good output in meters | — | — | — | — | — |
| `rejected_m` | Rejected output in meters | — | — | — | — | — |
| `meters_used` | Meters used by the pieces | Calc | — | pieces x piece length | — | — |
| `received_total` | Meters in all buckets of this receipt | Calc | — | sum of the four buckets | — | — |
| `loss` | Meters lost, worked out when the issue is closed | Calc | — | sent - good - rejected - returned - fents | — | — |
| `loss_pct` | Loss as a percent of meters sent | Calc | — | loss / sent x 100 | — | — |
| `debit_note_no` | Debit note made for the claim | — | — | — | — | — |
| `expected_bill` | Bill worked out from the rate | Calc | — | rate x quantity | — | money; hiding it also hides `process_receipt.bill` |
| `charge` | Processing charge counted in the cost | — | — | — | — | money; hiding it also hides `process_receipt.bill` |
| `cloth_cost` | Cost of the cloth used | — | — | — | — | money; hiding it also hides `process_receipt.cost_per_unit`, `process_receipt.cost_per_meter` |
| `cost_per_unit` | Cost of one meter or piece of output | Calc | — | (cloth cost + charge - claim) / output | — | money; hiding it also hides `process_receipt.cloth_cost`, `process_receipt.cost_per_meter` |
| `cost_per_meter` | Cost of one meter of output | Calc | — | (cloth cost + charge - claim) / output meters | — | money; hiding it also hides `process_receipt.cloth_cost`, `process_receipt.cost_per_unit` |
| `issue_cost_per_unit` | Cost per unit over the whole closed issue | — | — | — | — | money; hiding it also hides `process_receipt.issue_cost_per_meter` |
| `issue_cost_per_meter` | Cost per meter over the whole closed issue | — | — | — | — | money; hiding it also hides `process_receipt.issue_cost_per_unit` |
