#### 1. Business purpose
An order from a client who supplies yarn and pays for weaving. It ties the client's yarn, beams, cloth and returns
together.

#### 2. Screen [U]
List and form; a saved order adds **Return yarn to client**.

![With data](screenshots/job_work_orders_data.png)
![Detail View](screenshots/job_work_orders_detail.png)
![Dropdown](screenshots/job_work_orders_dropdown.png)
![Return yarn to client](screenshots/client_return_form.png)

#### 3. Fields [S]
| Field | Entered | Rules |
|---|---|---|
| Date | Manual | A date |
| Client | Dropdown | Job Work Client |
| Quality | Dropdown | Required |
| Meters Ordered | Manual | Above 0 |
| Conversion Rate | Manual | 0 or more |
| Basis | Per pick per meter, per pick per yard, or per meter; default from setting | |
| Allowed Wastage % | Manual; blank = setting | 0 or more |
| Processing by us allowed? | Checkbox | Blocks Process Issue when off |
| Closed | Checkbox | Only when nothing is held |
| Notes | Text | |
| Return form: yarn lot, Pounds, reason | | Lot of this order; Pounds not above stock; reason required |

#### 4. Workflow
Create the order; receive client yarn with Bora Entry (Owner = Client, this order); size, weave and doff; deliver from
Sales; return spare yarn; tick Closed.

#### 5. Add line
No line grid. [S]

#### 6. Business logic [S]
The order posts no stock or money itself. Status is Open, Partly delivered, Delivered or Closed. After yarn or cloth is
recorded, Client and Quality cannot change. The order may be edited while in use. Closing requires zero client yarn and
zero undelivered cloth. A closed order accepts nothing more.

Runtime [R]: order JW-001 (1000 m, 0.45); 500 Pounds client yarn in without bill; close refused; 100 Pounds returned
(CYR-001, Tana store −100).

#### 7. Technical mapping
`SPECS["job_order"]`, `JobOrderPage`, `ClientReturnPage`; `services/ops/weaving.py` (`JobOrder`),
`services/ops/client_return.py`; server `private.doc_job_order`, `doc_client_yarn_return`; view `job_order`.
Permission `operations.job_work_orders`; switch `job_work`.

#### 8. Dependencies
Gets Parties, Quality. Used by Bora Entry, Sizing, Direct Beam Receipt, delivery and Processing.

#### 9. Errors and edge cases
| Case | Result |
|---|---|
| Close while holding yarn [R] | `the order still holds 500.00 lbs of the client's yarn and 0 m of cloth not delivered` |
| Return without reason [R] | `return_reason: required` |
| Change client after use [S] | `yarn or cloth is already recorded on this order` |
| Entry on closed order [S] | `<order> is closed` |

#### 10. Change impact
The rate basis drives job-work delivery billing. `processing_allowed` blocks processing. Reconciliation queries read
every entry that names the order.

#### 11. Test cases
Create, receive yarn, try to close (refused), return yarn, close, try another Bora Entry on it (refused).

#### 12. Needs Verification [NV]
Delivery billing per basis (Sales module); statuses after delivery at runtime; server upload.
