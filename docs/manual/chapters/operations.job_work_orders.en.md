#### 1. Business Purpose
An order from a client who supplies yarn and pays for weaving. It ties the client's yarn, beams, cloth and returns
together.

##### Real-world purpose
Much weaving is done for others: the client sends yarn, the factory weaves for a fee. The order is the agreement and
the folder that keeps the client's material separate from ours until it is delivered or returned.

##### When to use it, before you start and common mistakes

- **When to use it:** A client sends yarn and pays you to weave it.
- **Before you start:** The client and the quality exist.
- **Example (DEMO DATA):** Demo Client B orders 2,000 m of Q-01 at Rs 30 per meter.

Common mistakes:

- Receiving the yarn without choosing the order. The order then does not show it.
- Closing the order before the spare yarn is returned.

#### 2. UI Overview
List and form; a saved order adds **Return yarn to client**.

![With data](screenshots/job_work_orders_data.png)
![Detail View](screenshots/job_work_orders_detail.png)
![Dropdown](screenshots/job_work_orders_dropdown.png)
![Return yarn to client](screenshots/client_return_form.png)

##### The screen in parts
Order list with status; order form; on a saved order, **Return yarn to client**.

#### 3. Field-by-Field Explanation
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

##### Fields that need care
- **Conversion Rate** and **Basis** together decide the delivery bill. A per-pick rate multiplies by the quality's
  PPI; a per-meter rate does not.
- **Allowed Wastage %** is what the client accepts as lost.
- **Processing by us allowed?** must be ticked before the client's cloth can be sent for printing or packing.
- **Closed** can be ticked only when nothing of the client's is left.

##### Every box at a glance

Read from the running form on 29-12-2026. A red star (*) on the form means the box must be filled. **Auto** means StockFlow fills it.
A box that the table calls closed at first is under a heading that you click to open.

| Box | Part of the form | Must fill? | Type | What it is |
|---|---|---|---|---|
| **Date** | Order | Filled by the app, can be changed | Date | Date of the entry |
| **Client** | Order | Yes | Choose from the list | Client who wants the cloth woven |
| **Quality** | Order | Yes | Choose from the list | Cloth quality (recipe) |
| **Meters Ordered** | Order | Yes | Number | Cloth ordered, in meters |
| **Conversion Rate** | Terms | Yes | Number | Weaving fee agreed with the client |
| **Basis** | Terms | Filled by the app, can be changed | Choose from the list: Per pick per meter, Per pick per yard, Per meter | Whether the fee is per pick or per meter |
| **Allowed Wastage %** | Terms | Filled by the app, can be changed | Number | Yarn wastage the client allows |
| **Processing by us allowed?** | Terms | No | Tick box | Whether we may print or pack this client's cloth |
| **Closed** | Terms | No | Tick box | Tick when the order is finished |
| **Notes** | Terms | No | Text | Any remark you want to keep |

**List columns:** **No** (number of the entry), **Date**, **Party** (blank when the entry has none), **Status**, **Sync**
(Not yet synced, Synced, Refused or Conflict).

#### 4. Buttons and Actions
No line grid. [S]

| Control | Result |
|---|---|
| Save | Creates or changes the order (allowed even while in use) |
| Return yarn to client | Opens the return form for this order |
| Cancel entry | Refused once other entries use the order |
| New | Empty form |

#### 5. Step-by-Step Workflow
Create the order; receive client yarn with Bora Entry (Owner = Client, this order); size, weave and doff; deliver from
Sales; return spare yarn; tick Closed.

##### Walk-through [R]
**Goal:** weave 1,000 m for a client at 0.45.

1. New; choose client and quality, meters 1000, rate 0.45, basis. Save (JW-001).
2. When the yarn arrives: Bora Entry with Owner = Client and this order.
3. Size or receive beams, load, weave, doff: all stay the client's.
4. Bill by Job Work Delivery (Sales).
5. Return spare yarn: open the order, Return yarn to client, lot, Pounds, reason (100 Pounds gave CYR-001).
6. Tick **Closed** when nothing is held.

#### 6. Business Logic
The order posts no stock or money itself. Status is Open, Partly delivered, Delivered or Closed. After yarn or cloth is
recorded, Client and Quality cannot change. The order may be edited while in use. Closing requires zero client yarn and
zero undelivered cloth. A closed order accepts nothing more.

Runtime [R]: order JW-001 (1000 m, 0.45); 500 Pounds client yarn in without bill; close refused; 100 Pounds returned
(CYR-001, Tana store −100).

#### 7. Calculations and Validations
| Value or check | Rule |
|---|---|
| Status | Closed; else Delivered when delivered meters reach ordered; Partly delivered; Open |
| Wastage default | Setting `wastage_pct` |
| Basis default | `pick_` + setting `pick_rate_unit` |
| Client fixed after use | `party_id: yarn or cloth is already recorded on this order` |
| Close only when empty | `closed: the order still holds <n> lbs of the client's yarn and <m> m of cloth not delivered` |
| Return | `lot_id: choose a yarn lot of this Job Work Order`; `lbs: only <n> lbs of lot <no> are in store`; reason required |

#### 8. Data Flow
Screen form → `DocumentService.save` (permission, switch, locks) → the type's `build` (validation and calculation) → one SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` checks everything again on the server.

| Entry type | Server function | Server tables written |
|---|---|---|
| `job_order` | `private.doc_job_order` `supabase/migrations/20270127000000_job_work_v3.sql:59` | none: stores only the `document` row |
| `client_yarn_return` | `private.doc_client_yarn_return` `supabase/migrations/20270159000000_client_return_integrity.sql:60` | `stock_movement` (via `post_movement`) |

The order stores only its `document` row (view `job_order`). The return entry posts one stock movement out of the
store, under the client's ownership.

#### 9. Technical Mapping
`SPECS["job_order"]`, `JobOrderPage`, `ClientReturnPage`; `services/ops/weaving.py` (`JobOrder`),
`services/ops/client_return.py`; server `private.doc_job_order`, `doc_client_yarn_return`; view `job_order`.
Permission `operations.job_work_orders`; switch `job_work`.

**Field to stored value** (generated from source; a dash means no local view reads the key):

| Entry type | Screen field | Stored key | Local view columns | Status |
|---|---|---|---|---|
| `job_order` | Date | `date` | - | Confirmed from source |
| `job_order` | Client | `party_id` | - | Confirmed from source |
| `job_order` | Quality | `quality_id` | `job_order.quality_id` | Confirmed from source |
| `job_order` | Meters Ordered | `meters` | `job_order.meters` | Confirmed from source |
| `job_order` | Conversion Rate | `rate` | `job_order.rate` | Confirmed from source |
| `job_order` | Basis | `rate_basis` | - | Confirmed from source |
| `job_order` | Allowed Wastage % | `wastage_pct` | `job_order.wastage_pct` | Confirmed from source |
| `job_order` | Processing by us allowed? | `processing_allowed` | - | Confirmed from source |
| `job_order` | Closed | `closed` | - | Confirmed from source |
| `job_order` | Notes | `notes` | - | Confirmed from source |
| `client_yarn_return` | Date | `date` | - | Confirmed from source |
| `client_yarn_return` | Job Work Order | `order_id` | - | Confirmed from source |
| `client_yarn_return` | Lot | `lot_id` | - | Confirmed from source |
| `client_yarn_return` | Pounds Returned | `lbs` | - | Confirmed from source |
| `client_yarn_return` | Reason | `return_reason` | - | Confirmed from source |
| `client_yarn_return` | Vehicle No | `vehicle_no` | - | Confirmed from source |

#### 10. Module Dependencies
Gets Parties, Quality. Used by Bora Entry, Sizing, Direct Beam Receipt, delivery and Processing.

#### 11. Error Handling
| Case | Result |
|---|---|
| Close while holding yarn [R] | `the order still holds 500.00 lbs of the client's yarn and 0 m of cloth not delivered` |
| Return without reason [R] | `return_reason: required` |
| Change client after use [S] | `yarn or cloth is already recorded on this order` |
| Entry on closed order [S] | `<order> is closed` |

#### 12. Edge Cases
| Edge case | What happens | Evidence |
|---|---|---|
| Processing not allowed | Process Issue of this order's cloth is refused | [S] |
| Job work switched off | Order not offered; saved data kept | [S] |
| Order closed | Later entries naming it are refused | [S] |

#### 13. Testing Scenarios
Create, receive yarn, try to close (refused), return yarn, close, try another Bora Entry on it (refused).

#### 14. Known Issues
No defect was found. Delivery billing per basis is documented in **Sales > Job Work Delivery**.

#### 15. Change-Impact Analysis
The rate basis drives job-work delivery billing. `processing_allowed` blocks processing. Reconciliation queries read
every entry that names the order.

#### 16. Verification Status
**Needs Verification [NV]. Not yet checked:** Delivery billing per basis (Sales module); statuses after delivery at runtime; server upload.

| Area | State |
|---|---|
| Source read | Yes [S] |
| Run on a local database | Order, client yarn in, close refusal, return [R] |
| Delivery statuses, server | Not verified |
| Fully Verified | **No** |
