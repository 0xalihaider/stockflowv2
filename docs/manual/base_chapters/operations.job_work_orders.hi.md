#### 1. Business maqsad
Us client ka order jo yarn khud deta hai aur bunai ki ujrat deta hai. Client ka yarn, beam, kapra aur wapsi sab is se
jurte hain.

#### 2. Screen [U]
List aur form; saved order par **Return yarn to client** aata hai.

![Data ke sath](screenshots/job_work_orders_data.png)
![Detail View](screenshots/job_work_orders_detail.png)
![Dropdown](screenshots/job_work_orders_dropdown.png)
![Return yarn to client](screenshots/client_return_form.png)

#### 3. Fields [S]
| Field | Kaise bharta hai | Rules |
|---|---|---|
| Date | Haath se | Sahi date |
| Client | Dropdown | Job Work Client |
| Quality | Dropdown | Zaroori |
| Meters Ordered | Haath se | 0 se zyada |
| Conversion Rate | Haath se | 0 ya zyada |
| Basis | Per pick per meter, per pick per yard, ya per meter; default setting se | |
| Allowed Wastage % | Haath se; khali = setting | 0 ya zyada |
| Processing by us allowed? | Checkbox | Off ho to Process Issue band |
| Closed | Checkbox | Sirf jab kuch baqi na ho |
| Notes | Text | |
| Return form: yarn lot, Pounds, reason | | Is order ka lot; Pounds stock se zyada nahi; reason zaroori |

#### 4. Workflow
Order banayen; Bora Entry se client yarn lein (Owner = Client, yeh order); sizing, bunai, doffing; Sales se delivery;
bacha yarn wapas; Closed tick.

#### 5. Add line
Line grid nahi. [S]

#### 6. Business logic [S]
Order khud koi stock ya paisa post nahi karta. Status Open, Partly delivered, Delivered ya Closed. Yarn ya kapra record
hone ke baad Client aur Quality nahi badalte. Use hone ke dauran bhi order edit ho sakta hai. Band karne ke liye client
ka yarn zero aur bina-delivery kapra zero ho. Band order mein kuch aur nahi jata.

Runtime [R]: order JW-001 (1000 m, 0.45); 500 Pounds client yarn bina bill aaya; close refuse; 100 Pounds wapas (CYR-001,
Tana store −100).

#### 7. Technical mapping
`SPECS["job_order"]`, `JobOrderPage`, `ClientReturnPage`; `services/ops/weaving.py` (`JobOrder`),
`services/ops/client_return.py`; server `private.doc_job_order`, `doc_client_yarn_return`; view `job_order`.
Permission `operations.job_work_orders`; switch `job_work`.

#### 8. Dependencies
Parties, Quality leta hai. Bora Entry, Sizing, Direct Beam Receipt, delivery aur Processing ise use karte hain.

#### 9. Errors aur edge cases
| Halat | Nateeja |
|---|---|
| Yarn baqi hote close [R] | `the order still holds 500.00 lbs of the client's yarn and 0 m of cloth not delivered` |
| Bina reason wapsi [R] | `return_reason: required` |
| Use ke baad client badalna [S] | `yarn or cloth is already recorded on this order` |
| Band order par entry [S] | `<order> is closed` |

#### 10. Change ka asar
Rate basis se job-work delivery ki billing chalti hai. `processing_allowed` processing rokta hai. Reconciliation queries
order ka naam lene wali har entry parhti hain.

#### 11. Test cases
Order banayen, yarn lein, close (refuse), yarn wapas, close, us par nayi Bora Entry (refuse).

#### 12. Needs Verification [NV]
Har basis par delivery billing (Sales module); delivery ke baad status chala kar; server upload.
