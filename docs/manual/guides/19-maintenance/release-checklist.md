# Release documentation checklist

Use this for every new version, next to `RELEASE_CHECKLIST.md`, which covers the program itself.

## 1. Collect the changes

- [ ] List the changed files since the last release: `git diff --stat <last version tag>`.
- [ ] Mark every row of the [update table](index.md#what-to-update-when-code-changes) that applies.
- [ ] Read the `CHANGELOG.md` entries. Each change that a user can notice is written in plain words.

## 2. Update the text

- [ ] Changed screens: fields, checks, messages and effects in the English chapter.
- [ ] The same in the Hinglish chapter.
- [ ] New screenshots of changed screens, taken on demo data only.
- [ ] Guides for the changed subjects.
- [ ] Training examples: calculate every figure again if a formula or posting changed.
- [ ] Known defects: remove what is repaired, add what is new.
- [ ] Version numbers and counts, for example the database version in [Local database](../architecture/local-database.md).

## 3. Privacy

- [ ] No password, key, e-mail address, server address or real customer name in text or pictures.
- [ ] Demo data is marked DEMO DATA.

## 4. Check

- [ ] `uv run python tools/docs_reference.py` was run, and it names no menu entry without a chapter.
- [ ] `uv run python -I tools/docs_check_refs.py` reports 0 problems.
- [ ] `docs-site\docs.cmd build` (or `docs-site/docs.sh build`) reports 0 problems.
- [ ] The website was opened. Changed pages, tables, diagrams and the search were looked at.
- [ ] A person who did not write the change followed one changed procedure using only the website.

## 5. Record

- [ ] The [verification report](../verification/index.md) says what was checked for this version and what was not.
- [ ] `docs/plan/STATUS.md` is current. Remove or mark statements that are no longer true.
- [ ] The documentation is committed together with the code it describes.

## Regular care

| How often | Task |
| --- | --- |
| Each change | The update table |
| Each release | This checklist |
| Every three months | Pick five pages, follow them step by step on demo data, and correct them |
| When a user asks a question that the website should have answered | Add the answer, and link it from [Troubleshooting](../troubleshooting/index.md) |

## Source and verification

- `RELEASE_CHECKLIST.md`, `CHANGELOG.md`
- `tools/docs_reference.py`, `tools/docs_check_refs.py`, `docs-site/check.py`
- This checklist is a recommendation written for this manual. **Not verified**: it has not been used for a release yet.
