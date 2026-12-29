# Feature switches and setting defaults

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/features.py and domain/settings.py`. Do not edit it by hand.


## Feature switches

| Switch | Key | Default | Kind | Needs | What it does | When off |
| --- | --- | --- | --- | --- | --- | --- |
| Waste tracking | `waste_tracking` | on | — | — | Waste goes into Waste Stock; you decide to sell, reuse, give away, write off or return it. | Wastage is still calculated and recorded, then written off automatically at the same moment with reason “Waste tracking off”. No waste stock builds up. Existing waste stock stays visible until disposed. |
| Dispatch Gatepass | `dispatch_gatepass` | on | — | — | Sold goods stay “Sold, awaiting dispatch” until a gatepass marks the vehicle as left. | Goods are treated as dispatched when the invoice is saved. |
| Processing (printing / packing) | `processing` | on | — | — | Processing module, with printed and packed stock and sales. | Only grey cloth sales. |
| In-house Packing | `in_house_packing` | on | — | processing | One-step packing entry without a party. | Packing only through Send / Receive with a packing party. |
| Job work | `job_work` | on | — | — | Weaving for clients: Owner field, Job Work Orders and Conversion Bills. | Owner is hidden and always “Own”. |
| Direct Beam Receipt | `direct_beam_receipt` | on | — | — | Beams received without a Sizing Input. | Beams only from Sizing Output. |
| Contract pay | `contract_pay` | on | — | — | Rate Card, Contract Earnings and Contract Pay Sheet. | Only salary workers. |
| Attendance register | `attendance_register` | on | — | — | Daily present / absent for salary workers. | Days Present is typed on the Salary Sheet. |
| Daily Production entry | `daily_production` | on | — | — | One row per loom per shift, with efficiency and bana issue per shift. | Doffing is the only production entry. Bana is issued with Bana Issue to Loom, efficiency reports are hidden, and contract earnings are split between shift weavers by manual % at doffing. |
| Pick counter | `pick_counter` | on | — | — | Meters can be calculated from the loom counter. | Meters are typed. |
| Than weight / GSM check | `than_weight_check` | on | — | — | Weight and GSM fields at doffing. | The fields are hidden. |
| Cheques | `cheques` | on | — | — | Cheque mode, Cheque Register and post-dated cheque tracking. | Cheque mode is hidden. |
| Credit limits | `credit_limits` | on | — | — | Warn or block a sale above the party's credit limit. | No credit check. |
| Month lock | `month_lock` | on | — | — | The Owner can lock months. | Months stay open. Edits are still audited. |
| Minimum wage check | `minimum_wage_check` | on | — | — | Warns on low contract earnings. | No warning. |
| Multi-unit packed goods | `multi_unit_packed` | on | — | — | Packed goods in pieces, packs, cartons and bales. | Packed goods are counted in pieces only. |
| Weaving entry warnings | `weaving_checks` | on | — | — | Asks before saving when one weaving step does not agree with another: loom width, beam ends and weight, weft yarn type, meters against stops, repairs or Daily Production, and unwoven beams. | No question is asked. |
| Payment authorization | `payment_authorization` | off | — | — | Money is paid only against a printed invoice, signed by the owner and approved in the app. | Payments are saved without an invoice. |
| Inward, sizing and hand-made gatepasses | `legacy_gatepasses` | off | legacy | — | Old gatepasses for inward goods, sizing and hand-made passes. | No new gatepass of these kinds. Saved ones stay readable and can be cancelled. |
| Waste Sale | `legacy_waste_sale` | off | legacy | — | The old Waste Sale entry. | No new Waste Sale. Saved ones stay readable and can be cancelled. |
| Weaver pay from Daily Production | `legacy_production_pay` | off | legacy | — | Weaver pay taken from Daily Production. | Contract earnings come from Doffing. Saved records stay readable. |
| B-grade deduction | `legacy_b_grade` | off | legacy | — | Pay deduction for B-grade cloth. | No B-grade deduction. Saved records stay readable. |
| Bana wastage at entry or at doffing | `legacy_bana_posting` | off | legacy | — | Post bana wastage at production entry or at doffing. | Bana wastage is judged per beam at Beam Finished. Saved records stay readable. |
| Client beams on Sizing Output | `legacy_client_beams` | off | legacy | — | The old Client beams tab on Sizing Output. | Client beams are entered on Direct Beam Receipt. Saved ones stay readable and can be cancelled. |

## Setting defaults

| Setting key | Shipped default |
| --- | --- |
| `factory_name` | `""` |
| `factory_address` | `""` |
| `factory_ntn` | `""` |
| `factory_logo` | `""` |
| `weight_per_bag_lbs` | `"100"` |
| `tana_crimp_pct` | `"8"` |
| `bana_crimp_pct` | `"5"` |
| `wastage_pct` | `"3"` |
| `sizing_wastage_alert_pct` | `"3"` |
| `bana_wastage_alert_pct` | `"5"` |
| `shifts` | `[{"name": "Morning", "hours": "12"}, {"name": "Night", "hours": "12"}]` |
| `efficiency_targets` | `{}` |
| `pick_rate_unit` | `"meter"` |
| `working_days_per_month` | `30` |
| `overdue_block_days` | `60` |
| `large_expense_approval_above` | `"50000"` |
| `large_expense_action` | `"approve"` |
| `unsold_stock_days` | `30` |
| `dashboard_pending_exits` | `false` |
| `cost_include_beam_day` | `true` |
| `manager_edit_own_same_day` | `false` |
| `opening_stock_closed` | `false` |
| `overhead_sharing` | `"meters"` |
| `number_prefixes` | `{"bora_entry": "BE-", "sizing_input": "SI-", "sizing_output": "SO-", "beam_loading": "BL-", "production": "PR-", "than": "TH-", "sales_invoice": "SA-", "sales_return": "SR-", "job_work_order": "JW-", "job_work_delivery": "JD-", "purchase_bill": "PB-", "payment": "PAY-", "receipt": "RCV-", "expense": "EX-", "salary_sheet": "SAL-", "wage_sheet": "WG-", "advance": "ADV-", "gatepass_in": "GP-IN-", "gatepass_out": "GP-OUT-", "waste_sale": "WS-", "stock_adjustment": "ADJ-", "yarn_return": "YR-", "direct_beam": "DB-", "process_issue": "PI-", "process_receipt": "PR-P-", "packing": "IP-", "dispatch_gatepass": "GP-", "other_sale": "OS-", "waste_disposal": "WD-", "contract_sheet": "CPS-", "pay_worker": "PW-", "rate_card": "RC-", "printed_lot": "PL-", "packed_lot": "PK-", "beam_transfer": "BT-", "loom_status": "LS-", "bana_issue": "BI-", "yarn_use_change": "YU-", "than_tool": "TT-", "repack": "UR-", "client_yarn_return": "CYR-", "earning_adjustment": "EA-", "debit_note": "DN-", "account_transfer": "AT-", "cash_closing": "DCC-", "final_settlement": "FS-", "cheque_status": "CS-", "ledger_entry": "LE-", "month_lock": "ML-", "opening_stock": "OPN-"}` |
| `offline_login_days` | `3` |
| `pc_duties_mode` | `"offline"` |
| `pc_duties` | `{}` |
| `bana_wastage_posting` | `"beam_finished"` |
| `reused_yarn_cost` | `"source_lot"` |
| `day_start_hour` | `6` |
| `paid_now_needs_payment_permission` | `true` |
| `supplier_limit_warn_at_pct` | `""` |
| `gsm_alert_pct` | `"5"` |
| `beam_pickup_alert_pct` | `"20"` |
| `beam_unwoven_alert_pct` | `"5"` |
| `pick_counter_tolerance_pct` | `"1"` |
| `doffing_over_length_pct` | `"3"` |
| `label_width_mm` | `"50"` |
| `label_height_mm` | `"30"` |
| `over_limit_action` | `"warn"` |
| `offline_over_limit` | `"follow_party"` |
| `sales_tax_pct` | `"0"` |
| `return_charged_to_weaver` | `false` |
| `loom_rpm_defaults` | `{"Normal Power Loom": "144", "Automatic Loom": "144"}` |
| `cost_fields` | `["claim_amount", "claim_expected", "rate", "rate_per_lb", "rate_per_10", "cost_per_lb", "amount", "bill_total", "paid_now", "received_now", "expected_bill", "bill", "cost", "than_cost", "beam_cost", "value", "conversion_amount", "cost_sent", "cost_per_unit", "cost_per_meter", "cloth_cost", "charge", "issue_cost_per_unit", "issue_cost_per_meter", "material_cost"]` |
| `weight_tolerance_pct` | `"1"` |
| `sizing_open_alert_days` | `15` |
| `earning_split_method` | `"shift_meters"` |
| `earning_event` | `"doffing"` |
| `minimum_wage_monthly` | `"40000"` |
| `advance_approval_above` | `"20000"` |
| `attendance_day_values` | `{"Present": "1", "Absent": "0", "Leave": "0", "Half day": "0.5", "Holiday": "1"}` |
| `advance_limit_per_worker` | `"50000"` |
| `overtime_rate_factor` | `"1.0"` |
| `processing_alert_days` | `15` |
| `over_receipt_allowance_pct` | `"3"` |
| `processing_bill_per` | `"issue"` |
| `awaiting_dispatch_alert_days` | `3` |
| `rounding` | `{"money": 2, "lbs": 2, "meters": 1, "pieces": 0}` |
| `label_language` | `"en"` |
| `help_order` | `"en_first"` |
| `log_sensitive_views` | `true` |
