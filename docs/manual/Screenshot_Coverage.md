# Screenshot coverage audit

Checked on 27-12-2026 against the files in `screenshots/`. A name in `code` is a captured screenshot of the running application. **Missing** means the state exists in the application but was not captured. N/A means the screen has no such state. No generic or drawn image stands in for a missing one.

**What "captured" means here:** at least one picture of that state for the screen. It does not mean every dropdown,
every warning or every validation message of the screen.

## Totals

| State | Captured | Missing | N/A or not produced |
|---|---|---|---|
| With data | 25 | 0 | 0 |
| Empty state | 25 | 0 | 0 |
| Dropdown open | 25 | 0 | 0 |
| Popup or modal | 12 | 0 | 13 |
| Detail View | 22 | 0 | 3 |
| Validation error | 19 | 0 | 6 |
| Confirmation dialog | 19 | 0 | 6 |
| Role-specific | 25 | 0 | 0 |

## Missing or not produced

- **Popup or modal, not produced:** unpack, waste, than_tools, yarn_use_change, stock_adjustment, opening_stock

## By submodule

| Submodule | With data | Empty state | Dropdown open | Popup or modal | Detail View | Validation error | Confirmation dialog | Role-specific |
|---|---|---|---|---|---|---|---|---|
| operations.bora_entry | `bora_entry_data` | `operations_bora_entry_0` | `bora_entry_dropdown` | `save_anyway_popup` | `bora_entry_detail` | `bora_entry_validation` | `bora_entry_cancel_prompt` | Manager: `role_manager_operations_bora_entry`; Accountant: `role_accountant_operations_bora_entry`; Viewer: `role_viewer_operations_bora_entry` |
| operations.purchase_return | `purchase_return_data` | `operations_purchase_return_0` | `purchase_return_dropdown` | `purchase_return_warning_popup` | `purchase_return_detail` | `purchase_return_validation` | `purchase_return_cancel_prompt` | Manager: `role_manager_operations_purchase_return`; Accountant: `role_accountant_operations_purchase_return`; Viewer: `role_viewer_operations_purchase_return` |
| operations.sizing_input | `sizing_input_data` | `operations_sizing_input_0` | `sizing_input_dropdown` | `sizing_input_warning_popup` | `sizing_input_detail` | `sizing_input_validation` | `sizing_input_cancel_prompt` | Manager: `role_manager_operations_sizing_input`; Accountant: `role_accountant_operations_sizing_input`; Viewer: `role_viewer_operations_sizing_input` |
| operations.sizing_output | `sizing_output_data` | `operations_sizing_output_0`, `operations_sizing_output_1` | `sizing_output_dropdown` | `sizing_output_warning_popup` | `sizing_output_detail` | `sizing_output_validation` | `sizing_output_cancel_prompt` | Manager: `role_manager_operations_sizing_output`; Accountant: `role_accountant_operations_sizing_output`; Viewer: `role_viewer_operations_sizing_output` |
| operations.direct_beam_receipt | `direct_beam_receipt_data` | `operations_direct_beam_receipt_0` | `direct_beam_receipt_dropdown` | `direct_beam_receipt_warning_popup` | `direct_beam_receipt_detail` | `direct_beam_receipt_validation` | `direct_beam_receipt_cancel_prompt` | Manager: `role_manager_operations_direct_beam_receipt`; Accountant: `role_accountant_operations_direct_beam_receipt`; Viewer: `role_viewer_operations_direct_beam_receipt` |
| operations.beam_loading | `beam_loading_data` | `operations_beam_loading_0` | `beam_loading_dropdown` | `beam_finished_dialog`, `beam_transfer_form`, `bana_issue_form` | `beam_loading_detail` | `beam_loading_data`, `beam_transfer_form`, `bana_issue_form` (required field) | `beam_loading_cancel_prompt` | Manager: `role_manager_operations_beam_loading`; Accountant: `role_accountant_operations_beam_loading`; Viewer: `role_viewer_operations_beam_loading` |
| operations.daily_production | `daily_production_grid_data` (rows listed, input cells empty) | `operations_daily_production_0`, `operations_daily_production_1` | `daily_production_dropdown` | `daily_production_warning_popup` | `daily_production_detail` | `daily_production_entries` (required field) | `daily_production_cancel_prompt` | Manager: `role_manager_operations_daily_production`; Accountant: `role_accountant_operations_daily_production`; Viewer: `role_viewer_operations_daily_production` |
| operations.doffing | `doffing_data` | `operations_doffing_0` | `doffing_dropdown` | `doffing_warning_popup` | `doffing_detail` | `doffing_data` (cancel refused: already used) | `doffing_cancel_prompt` | Manager: `role_manager_operations_doffing`; Accountant: `role_accountant_operations_doffing`; Viewer: `role_viewer_operations_doffing` |
| operations.loom_status | `loom_status_data` | `operations_loom_status_0`, `operations_loom_status_1` | `loom_status_dropdown` | N/A | `loom_status_detail` | `loom_status_validation` | `loom_status_cancel_prompt` | Manager: `role_manager_operations_loom_status`; Accountant: `role_accountant_operations_loom_status`; Viewer: `role_viewer_operations_loom_status` |
| operations.job_work_orders | `job_work_orders_data` | `operations_job_work_orders_0` | `job_work_orders_dropdown` | `client_return_form` | `job_work_orders_detail` | `client_return_form` (required field) | `job_work_orders_cancel_prompt` | Manager: `role_manager_operations_job_work_orders`; Accountant: `role_accountant_operations_job_work_orders`; Viewer: `role_viewer_operations_job_work_orders` |
| processing.process_issue | `process_issue_data` | `processing_process_issue_0` | `process_issue_dropdown` | `process_issue_pick_cloth` | `process_issue_detail` | `process_issue_validation` | `process_issue_cancel_prompt` | Manager: `role_manager_processing_process_issue`; Accountant: `role_accountant_processing_process_issue`; Viewer: `role_viewer_processing_process_issue` |
| processing.process_receipt | `process_receipt_data` | `processing_process_receipt_0` | `process_receipt_dropdown` | `process_receipt_warning_popup` | `process_receipt_detail` | `process_receipt_validation` | `process_receipt_cancel_prompt` | Manager: `role_manager_processing_process_receipt`; Accountant: `role_accountant_processing_process_receipt`; Viewer: `role_viewer_processing_process_receipt` |
| processing.inhouse_packing | `inhouse_packing_data` | `processing_inhouse_packing_0` | `inhouse_packing_dropdown` | `inhouse_packing_warning_popup` | `inhouse_packing_detail` | `inhouse_packing_validation` | `inhouse_packing_cancel_prompt` | Manager: `role_manager_processing_inhouse_packing`; Accountant: `role_accountant_processing_inhouse_packing`; Viewer: `role_viewer_processing_inhouse_packing` |
| processing.unpack | `unpack_data` | `processing_unpack_0` | `unpack_dropdown` | Not produced (no warning in this entry type's own code) | `unpack_detail` | `unpack_validation` | `unpack_cancel_prompt` (Cancel entry reason prompt) | Manager: `role_manager_processing_unpack`; Accountant: `role_accountant_processing_unpack`; Viewer: `role_viewer_processing_unpack` |
| processing.processor_stock | `processor_stock_data` | `processing_processor_stock_0` | `processor_stock_dropdown` | N/A | N/A (opens the source screen or none) | N/A (read only) | N/A (read only) | Manager: `role_manager_processing_processor_stock`; Accountant: `role_accountant_processing_processor_stock`; Viewer: `role_viewer_processing_processor_stock` |
| inventory.stock_summary | `inv_stock_summary` | `inventory_stock_summary_0` | `inv_stock_summary_dropdown` | N/A | N/A (opens the source screen or none) | N/A (read only) | N/A (read only) | Manager: `role_manager_inventory_stock_summary`; Accountant: `role_accountant_inventory_stock_summary`; Viewer: `role_viewer_inventory_stock_summary` |
| inventory.yarn_stock | `inv_yarn_stock` | `inventory_yarn_stock_0` | `inv_yarn_stock_dropdown` | N/A | `inv_yarn_stock_detail` | N/A (read only) | N/A (read only) | Manager: `role_manager_inventory_yarn_stock`; Accountant: `role_accountant_inventory_yarn_stock`; Viewer: `role_viewer_inventory_yarn_stock` |
| inventory.beam_stock | `inv_beam_stock` | `inventory_beam_stock_0` | `inv_beam_stock_dropdown` | N/A | `inv_beam_stock_detail` | N/A (read only) | N/A (read only) | Manager: `role_manager_inventory_beam_stock`; Accountant: `role_accountant_inventory_beam_stock`; Viewer: `role_viewer_inventory_beam_stock` |
| inventory.grey_cloth_stock | `inv_grey_cloth_stock`, `inv_grey_cloth_stock_packed`, `inv_grey_cloth_stock_printed`, `inv_grey_cloth_stock_fents`, `inv_grey_cloth_stock_where_is` | `inventory_grey_cloth_stock_0`, `inventory_grey_cloth_stock_1`, `inventory_grey_cloth_stock_2`, `inventory_grey_cloth_stock_3`, `inventory_grey_cloth_stock_4` | `inv_grey_cloth_stock_dropdown` | N/A | `inv_grey_cloth_stock_detail` | N/A (read only) | N/A (read only) | Manager: `role_manager_inventory_grey_cloth_stock`; Accountant: `role_accountant_inventory_grey_cloth_stock`; Viewer: `role_viewer_inventory_grey_cloth_stock` |
| inventory.waste | `inv_waste`, `inv_waste_disposal` | `inventory_waste_0`, `inventory_waste_1` | `inv_waste_dropdown` | Not produced (no warning in this entry type's own code) | `inv_waste_detail` | `inv_waste_disposal` (required field) | `inv_waste_cancel_prompt` | Manager: `role_manager_inventory_waste`; Accountant: `role_accountant_inventory_waste`; Viewer: `role_viewer_inventory_waste` |
| inventory.than_tools | `inv_than_tools` | `inventory_than_tools_0` | `inv_than_tools_dropdown` | Not produced (no warning in this entry type's own code) | `inv_than_tools_detail` | `inv_than_tools` (required field) | `inv_than_tools_cancel_prompt` | Manager: `role_manager_inventory_than_tools`; Accountant: `role_accountant_inventory_than_tools`; Viewer: not in menu |
| inventory.yarn_use_change | `inv_yarn_use_change` | `inventory_yarn_use_change_0` | `inv_yarn_use_change_dropdown` | Not produced (no warning in this entry type's own code) | `inv_yarn_use_change_detail` | `inv_yarn_use_change` (required field) | `inv_yarn_use_change_cancel_prompt` | Manager: `role_manager_inventory_yarn_use_change`; Accountant: `role_accountant_inventory_yarn_use_change`; Viewer: not in menu |
| inventory.stock_adjustment | `inv_stock_adjustment` | `inventory_stock_adjustment_0` | `inv_stock_adjustment_dropdown` | Not produced (no warning in this entry type's own code) | `inv_stock_adjustment_detail` | `inv_stock_adjustment` (required field) | `inv_stock_adjustment_cancel_prompt` | Manager: not in menu; Accountant: `role_accountant_inventory_stock_adjustment`; Viewer: not in menu |
| inventory.opening_stock | `inv_opening_stock`, `inv_opening_stock_2__beams`, `inv_opening_stock_3__grey_cloth`, `inv_opening_stock_3__printed__packed__fents`, `inv_opening_stock_4__waste`, `inv_opening_stock_5__parties_and_bills`, `inv_opening_stock_6__cash_and_bank`, `inv_opening_stock_7__workers` | `inventory_opening_stock_0`, `inventory_opening_stock_1`, `inventory_opening_stock_2`, `inventory_opening_stock_3`, `inventory_opening_stock_4`, `inventory_opening_stock_5`, `inventory_opening_stock_6`, `inventory_opening_stock_7` | `inv_opening_stock_dropdown` | Not produced (no warning in this entry type's own code) | `inv_opening_stock_detail` | `inv_opening_stock` and its yarn, beams, cloth and waste tabs (required field or no line) | `inv_opening_stock_cancel_prompt` | Manager: not in menu; Accountant: `role_accountant_inventory_opening_stock`; Viewer: not in menu |
| inventory.movement_history | `inv_movement_history` | `inventory_movement_history_0` | `inv_movement_history_dropdown` | N/A | N/A (opens the source screen or none) | N/A (read only) | N/A (read only) | Manager: `role_manager_inventory_movement_history`; Accountant: `role_accountant_inventory_movement_history`; Viewer: `role_viewer_inventory_movement_history` |

## Notes

- **How the gaps were captured:** `tools/docs_capture_gaps.py`, on throwaway databases. Every box was closed with Cancel or No.
- **Warning popups:** the warning text comes from the real service. For some screens a saved entry was re-saved from the form; for others a new entry was sent to the service with one changed value and the screen's own box showed the warning. The values were not typed by hand.
- **Not produced popups:** unpack, waste, than tools, use change, stock adjustment and opening stock have no warning in their own service code. The shared warnings (approval for a Manager, supplier limit on a bill) were not reproduced for them.
- **Role-specific:** one picture of each screen's first view per role (Manager, Accountant, Viewer) with the built-in default permissions. Custom roles, hidden fields and role-specific Detail Views or popups are not covered.
- **Validation errors:** one refusal per screen (mostly an empty form). The other messages have no picture.
- **Confirmation dialog:** the Cancel entry *Reason* prompt.
- **Where they are:** the new gap and role pictures are in `screenshots/`. The manuals embed only the defect pictures and the Unpack reason prompt.
- **Empty states:** `<module>_<screen>_N` shots taken by `tools/gen_docs.py` on an empty database.
- **Identical pictures:** the *Reason* prompt looks the same on every screen, so the `*_cancel_prompt` files are
  identical. Six Inventory `*_dropdown` files are the same owner list. They do not tell the screens apart.
- **Rechecked on 27-12-2026:** the 25 *With data* pictures were looked at as thumbnails; each shows rows or values.
- **Windows dialogs** (file picker, printer): not captured; they belong to Windows.
