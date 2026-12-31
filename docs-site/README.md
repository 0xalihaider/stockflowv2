# StockFlow documentation website

A local, static website built with [Zensical](https://zensical.org/docs/) from `docs/manual/`. Nothing is published or
uploaded. It has its own environment (`docs-site/.venv`) and does not touch the application's dependencies.

## Requirements

[uv](https://docs.astral.sh/uv/). It installs Python and the pinned packages (`uv.lock`) on the first run, which
needs internet once. After that the site works offline.

## Start

| Windows              | Linux               |
| -------------------- | ------------------- |
| `docs-site\docs.cmd` | `docs-site/docs.sh` |

15674ytu8t
The browser opens at <http://localhost:8000>. Stop with **Ctrl+C** in that terminal.

## Build and check

| Windows                    | Linux                     |
| -------------------------- | ------------------------- |
| `docs-site\docs.cmd build` | `docs-site/docs.sh build` |

Output goes to `build/docs-site/site/`. `check.py` fails on a broken link or anchor, a missing image, an external resource,
a heading, table row, image or text of the manuals that is not on the site, or a missing section 1 to 16.
Serve it through a web server; opening the files directly breaks search.

## After the documentation changes

With the server running, run this in a second terminal and refresh the browser:

```
cd docs-site
uv run python sync.py
```

The start and build commands run it for you.

## What to edit

| Edit                                                                                     | Do not edit (generated)          |
| ---------------------------------------------------------------------------------------- | -------------------------------- |
| `docs/manual/` (the content), `sync.py`, `check.py`, `zensical.template.toml`, `assets/` | everything in `build/docs-site/` |

Guides are in `docs/manual/guides/<NN-section>/`; the number sets the menu order and they are English only. Pages marked "Generated page" come from `uv run python tools/docs_reference.py` (run it from the repository root).

A new register file in `docs/manual/` must be added to `REGISTERS` in `sync.py`; until then `sync.py` warns about it.

`vendor/` holds Mermaid (diagrams) and GLightbox (image zoom) with their licences, so that the theme does not load
them from a public CDN.

## Differences between the website and the Markdown files

- One page per screen; heading levels are moved up; blank lines are added before some lists and tables.
- A "Related screens" box follows section 10. It links only the screens that section names.
- Status words get a coloured label. The words are unchanged.
- Technical Mapping, Developer Checklist, QA Report and Screenshot Coverage exist only in English and appear in both
  languages.

## Limits

- One search covers both languages; each result shows **English** or **Hinglish**. The search box itself is English.
- Not on the site: `Audit_identical_lines.csv`, `logs/`, and the build inputs (`base_chapters/`, `additions/`,
  `chapters/`, `_handwritten_*.md`), whose text reaches the site through the two manuals.
- `docs/manual/` is not yet committed to git, so another computer cannot build the site from the repository alone.

## Troubleshooting

| Problem                                  | Fix                                                                                                                      |
| ---------------------------------------- | ------------------------------------------------------------------------------------------------------------------------ |
| Port 8000 is in use                      | `uv run zensical serve -a localhost:8001 -f ../build/docs-site/zensical.toml` (the language menu and checks expect 8000) |
| `VIRTUAL_ENV ... does not match` warning | Harmless; the start scripts clear it                                                                                     |
| A page is old                            | Run `uv run python sync.py`, then reload with Ctrl+F5                                                                    |
| `split pages do not add up`              | The manual's heading structure changed; adjust `split_manual()` in `sync.py`                                             |
| Environment broken                       | Delete `docs-site/.venv` and start again                                                                                 |
