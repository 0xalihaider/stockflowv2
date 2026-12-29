# Working on this website

This website is made from Markdown files. *Markdown* is plain text with simple marks, such as `#` for a heading. The tool that
builds the pages is **Zensical**. Nothing is published: the site runs on your own PC.

## Start and build

| | Windows | Linux |
| --- | --- | --- |
| Read and preview at `http://localhost:8000` | `docs-site\docs.cmd` | `docs-site/docs.sh` |
| Build and check | `docs-site\docs.cmd build` | `docs-site/docs.sh build` |

The first start installs Zensical and needs internet once. Stop the preview with **Ctrl+C**.
After you change a file while the preview runs, open a second terminal:

```bash
cd docs-site
uv run python sync.py
```

Then reload the page.

## How it is put together

```mermaid
flowchart LR
    A[Two complete manuals: English and Hinglish] --> S[sync.py]
    B[guides folder] --> S
    C[Registers: decisions, defects, QA] --> S
    R[docs_reference.py] -->|writes generated pages| B
    S --> D[build/docs-site/content]
    D --> Z[Zensical]
    Z --> E[build/docs-site/site]
    E --> K[check.py]
```

| You want to change | Edit |
| --- | --- |
| A guide like this one | `docs/manual/guides/<number>-<name>/<page>.md` |
| A screen chapter | `docs/manual/Complete_Software_Documentation_English.md`, and the Hinglish file |
| A page marked *Generated page* | The code it comes from, then run `tools/docs_reference.py` |
| Menu order of the guides | The number at the start of the folder name |
| Colours and small styles | `docs-site/assets/stockflow.css` |
| Site settings | `docs-site/zensical.template.toml` |
| A picture | `docs/manual/screenshots/` |

Never edit anything in `build/`. It is written again at each build.

!!! danger "Do not run tools/gen_docs.py casually"

    It builds both complete manuals again and **overwrites** them, with the screenshots. Corrections that were typed
    directly into the manuals would be lost. Compare with Git first if you ever need it.

## Rules for a guide page

1. Exactly one line starts with a single `#`. It becomes the menu title, so keep it short.
2. Leave a blank line before every list and table.
3. Each folder needs an `index.md`.
4. End with `## Source and verification` and name the files and functions that the page rests on.
5. Use invented names in examples and mark them DEMO DATA. Never write keys, passwords, customer names or the server address.
6. Say what is **Verified**, **Inferred**, **Not verified**, **Planned** or **Retired**.

### Links

A guide is placed at `en/guides/<folder without its number>/<page>.md`.

| Link to | Write |
| --- | --- |
| Page in the same folder | `[Text](page.md)` |
| Another guide | `[Text](../offline-sync/index.md)` |
| A screen chapter | `[Text](../../admin/12-8-settings.md)` |
| A picture | `![What it shows]` and directly after it `(screenshots/admin_settings_0.png)` |

Look in `build/docs-site/content/en/` for exact names of screen chapters. A broken link makes the check fail.

## The checks

| Command (from the project folder) | Finds |
| --- | --- |
| `docs-site\docs.cmd build` | Broken links and pictures, lost text of the manuals, missing sections |
| `uv run python tools/docs_reference.py --check` | Generated pages that no longer match the code, menu entries without a chapter |
| `uv run python -I tools/docs_check_refs.py` | Files and functions named in *Source and verification* that no longer exist |

None of them can tell whether a sentence is true. Only reading the code or trying the program can.

## Source and verification

- `docs-site/sync.py`: `split_manual()`, `guide_pages()`, `relink()`
- `docs-site/check.py`: `main()`
- `docs-site/docs.cmd`, `docs-site/docs.sh`, `docs-site/zensical.template.toml`, `docs-site/README.md`
- `tools/docs_reference.py`, `tools/docs_check_refs.py`, `tools/gen_docs.py`
- **Verified by running**: `tools/docs_reference.py --check` and `tools/docs_check_refs.py`; the build result is in the
  [verification report](../verification/index.md).
