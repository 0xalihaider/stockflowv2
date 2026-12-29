# Feature Control

A **feature switch** turns a part of StockFlow on or off for the whole company. Switching off never deletes anything. Old entries stay readable.

![The Feature Control screen](screenshots/admin_feature_control_0.png)

The full list, with what happens when each one is off, is on [Switches and shipped defaults](switches-and-settings.md).

## The two tables

- **Features**: the normal switches. Seventeen are on by default. Payment authorization is off.
- **Old (version 2) behaviour**: ways of working that the present version replaced. They are off and should stay off, unless you are told otherwise.

## Switch a feature on

1. Select it and press the button to turn it on.
2. Ask everybody to sign in again. Menus change at the next sign-in.

## Switch a feature off

1. You must be online.
2. Select it and press **Check**. StockFlow lists open records that stop the change.
3. Finish or cancel those records.
4. Turn it off.
5. Ask everybody to sign in again.

| Feature | What stops you from switching it off |
| --- | --- |
| Processing | Cloth at a processor, or printed or packed stock |
| Job work | Client-owned stock |
| Multi-unit packed goods | Packed stock |
| Contract pay | Contract workers with a balance |
| Cheques | Cheques that are Pending or Deposited |
| Dispatch Gatepass | Sold goods that still wait for dispatch |

Switching off Processing also takes away In-house Packing, because it depends on it.

## Which features should I use?

| Your factory | Suggestion |
| --- | --- |
| Sells only grey cloth | Processing off |
| Weaves only its own yarn | Job work off |
| Pays only monthly salaries | Contract pay off |
| Does not record each shift | Daily Production off. Efficiency reports then disappear. |
| Wants a signed paper before money leaves | Payment authorization on. Train the staff first. |

## Good to know

- An entry made on a PC that did not yet know about a switch-off is refused by the server. It appears in Sync Conflicts.
- Saved entries of a switched-off feature can still be read and cancelled.
- `legacy_gatepasses` exists in the program but is deliberately not shown on this screen.

!!! note "Two old switches do nothing"

    **Weaver pay from Daily Production** and **B-grade deduction** can be turned on, but no part of the program reads them. The working choice for pay from production is the setting **Contract earning event**.

## Source and verification

- **Verified** by reading: `domain/features.py`, `services/feature_service.py`, `ui/pages/feature_control.py`; migrations 20270121, 20270122, 20270123.
- The two switches without effect were found by searching the whole `src/` and `supabase/` folders.
- **Inferred**: opening a blocking cheque by double-click may open the wrong kind of record. Use the Cheque Register instead.
