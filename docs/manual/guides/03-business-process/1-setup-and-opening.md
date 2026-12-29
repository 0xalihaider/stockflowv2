# 1. Setup and opening

## Order of setup

```mermaid
flowchart LR
    A["Settings and<br/>feature switches"] --> B["Accounts and<br/>expense heads"]
    B --> C["Parties"]
    C --> D["Qualities"]
    D --> E["Employees and<br/>rate card"]
    E --> F["Looms"]
    F --> G["Opening stock"]
    G --> H["First day of<br/>normal entries"]
```

The order matters. A loom names its weavers, so employees come first. Opening cloth names a quality, so qualities come first.

## Masters

| | |
| --- | --- |
| Problem | Without fixed names, the same supplier is written in three ways and gets three balances. |
| Input | Your paper records. See [Masters and documents](../erp-fundamentals/1-masters-and-documents.md). |
| Save writes | One row in the master's own table: `party`, `quality`, `loom`, `employee` (pay in `employee_pay`), `account`, `expense_head`, `process_type`, `design`, `packing_spec`, `rate_card` or `list_item`. No stock. |
| Next | The name can be chosen in every form. |
| Edit or cancel | Editing changes the name everywhere, also on old entries. Figures already saved in old entries do not change. A master is deactivated, not cancelled. |
| Seen in | Every list and report that shows the name |

### What a quality calculates

You type the recipe: counts, ends per inch (EPI), picks per inch (PPI) and width. StockFlow makes the name, for example
`30×30 / 76×68 / 63"`, and works out the total ends and the yarn needed per metre. Later entries compare the real use with these
figures. The formulas are explained in [Quality Master](../../masters/10-2-quality-master.md).

### Opening balances

The opening balance of a party, an account or a worker is a field of that master.

| Master | Opening balance means |
| --- | --- |
| Party | Receivable (they owe us) or Payable (we owe them) |
| Account | The money in it on the opening date |
| Employee | What we owed the worker, or what the worker owed us |

For a party and a worker you need the right to make manual ledger entries. A later change asks for a reason.

## Opening Stock

| | |
| --- | --- |
| Problem | On the first day the factory already has yarn, beams and cloth that no StockFlow entry explains. |
| Input | A physical count, typed by the Owner in [Opening Stock](../../inventory/6-9-opening-stock.md). Separate tabs hold yarn, beams, thans, printed, packed and fent lots, and waste. |
| Save writes | `stock_movement` lines of the type "opening". No bill, no ledger line. |
| Next | The stock behaves like any other: it can be sized, loaded, processed or sold. |
| Edit or cancel | Possible until the stock is used, or until Opening Stock is closed. |
| Seen in | All stock screens and stock value |

!!! warning "Opening Stock closes"
    It accepts nothing more once any month has been locked, or when the Owner has closed it in Settings. Later differences need a
    [Stock Adjustment](../../inventory/6-8-stock-adjustment.md).

A beam that was on a loom on the first day is entered as an opening beam, and then loaded with
[Beam Loading](../../operations/4-6-beam-loading.md).

## Source and verification

- **Verified** (source read): `src/stockflow/services/masters.py`, `party_service.py`,
  `src/stockflow/services/ops/opening.py`.
- **Verified** (run): opening yarn, beams, thans, lots and waste each wrote only "opening" stock lines.
- **Inferred**: loading an opening beam to show that it is already on a loom. The code allows it; no separate field for a beam
  that is already on a loom was found.
