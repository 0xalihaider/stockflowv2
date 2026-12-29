# Fields: Beam stock

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `beam_stock.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `beam_no` | Roller holding sized tana | — | — | — | — | — |
| `owner` | Whose goods these are: our own or a job-work client's | — | — | — | — | — |
| `quality` | Cloth quality (recipe) | — | — | — | — | — |
| `lot_no` | Yarn lot(s) used in the beam | — | — | — | — | — |
| `source` | Made by sizing or received ready | — | — | — | — | — |
| `sizing_output` | Entry that brought the beam in | — | — | — | — | — |
| `length` | Tana length on the beam, in meters | — | — | — | — | — |
| `status` | Where the beam is: in store, on loom or finished | — | — | — | — | — |
| `meters_left` | Tana still on the beam, in meters | Calc | — | Beam Length − meters woven × (1 + Tana Crimp) | — | — |
| `expected_cloth` | Cloth the remaining tana should give | Calc | — | Tana left ÷ (1 + Tana Crimp) | — | — |
| `beam_cost` | Cost of the beam | Calc | — | From the monthly cost sheet | — | money |
