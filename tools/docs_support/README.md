# Documentation build

One command, from the project root:

```
uv run python tools/docs_support/build.py
```

It stops at the first failing step. `verify.py` and `pairs.py` print their results; read them.

## Inputs (all inside the project)

| Path | What it is |
| --- | --- |
| `docs/manual/base_chapters/` | The older submodule chapters. A copy of `%USERPROFILE%\\stockflow-docs-backup-20261227\\chapters`, made on 27-12-2026. The original is kept |
| `docs/manual/additions/` | The added text per submodule |
| `docs/manual/chapters/module_*.md` | Module introductions. The text above `<!-- module-extension -->` is written by hand and exists only there |
| `docs/manual/_handwritten_*.md`, `tools/docs_hinglish.tsv` | Other handwritten text |
| `tools/docs_support/defects.py` | The P1 and P2 defect texts, both languages |
| `public/branding.json`, `public/assets/` | Factory name, logo and colours used in the text and screenshots. The build stops without the JSON file |
| `src/`, `tests/`, `supabase/` | The application and its fixtures: the manuals are generated from them |

Do not edit `docs/manual/chapters/<module>.<screen>.*.md`: the build overwrites them.

## What changes between two builds

The manual and chapter text rebuilds byte-identical (checked on 27-12-2026 in a clean copy). Some screenshots differ
in small areas: today's date and time in form fields, and a menu highlight under the mouse pointer. `Last Verified
Date` is the constant `LAST_VERIFIED` in `tools/gen_docs.py`; change it only after checking the text again.

`Known_Defects_Summary*.md`, `Client_Business_Decisions*.md`, `Business_Decision_Register*.md`,
`Developer_Verification_Checklist.md` and `Documentation_QA_Report.md` are written by hand and the build does not
touch them.

## Not part of the build

- Screenshots of data and states: `tools/docs_scenarios.py`, `docs_processing.py`, `docs_inventory.py`,
  `docs_capture_prompt.py`, `docs_capture_gaps.py <result.json>`.
- Evidence: `tools/docs_probe_mapping.py`, `tools/docs_sweep_raw_ids.py`.
- `make_inv.py <folder>` wrote the Inventory files in `additions/`. Running it again overwrites them.

The documentation folders, `public/` and `tools/docs_*` are not committed to git yet, so another computer cannot rebuild from
the repository alone.
