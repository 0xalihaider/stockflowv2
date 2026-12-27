"""Validate the StockFlow skills pack.

Run from anywhere:  python -I tools/validate_pack.py [pack_root]
Checks:
  1. SKILL.md frontmatter (name = folder, description present, <= 1024 chars, no angle brackets)
  2. Required SKILL.md sections and size (< 500 lines)
  3. Every referenced file exists (references/*, scripts/*, root docs)
  4. Formula coverage: F-01..F-50 (PRD v3 Part 16) in FORMULAS_REFERENCE.md and in the oracle
  5. Every rule ID cited anywhere is defined in a rule file (CC-xx corner cases: in PRD v3 Part 17)
  6. Eval files: >= 5 scenarios per skill, rule_refs defined, oracle_checks pass
  7. PRD fidelity: permission table (Part 14 sec 10.2) and Part 20 questions copied verbatim;
     no file outside docs/ points at the archived PRD v2 as the current PRD
  8. Contradiction probes: settings values consistent, forbidden statements absent
Exit code 0 = all checks passed.
"""

import importlib.util
import json
import re
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
SKILLS = ROOT / ".claude" / "skills"
PRD = ROOT / "docs" / "prd" / "StockFlow-PRD-v3.md"  # PRD v3 (21 Dec 2026); v2 is in docs/prd/archive/
FORMULA_COUNT = 50  # F-01 .. F-50 (PRD v3 Part 16)
PART20_QUESTIONS = 19  # PRD v3 Part 20: 10 still open from v2 + 9 new
EXPECTED_SKILLS = [
    "stockflow-domain-expert",
    "stockflow-transaction-integrity",
    "stockflow-offline-sync",
    "stockflow-security-engineer",
    "stockflow-desktop-architect",
    "stockflow-qa-engineer",
    "stockflow-release-engineer",
    "stockflow-performance-engineer",
    "stockflow-feature-builder",
]
# Generic (product-neutral) skills shipped with the starter. They use their own IDs (LF-xx, EF-xx,
# invoice numbers), so the StockFlow rule-ID check skips them; their structure is checked below.
GENERIC_SKILLS = [
    "loom-management-expert",
    "manufacturing-erp-business-logic-expert",
    "desktop-erp-architecture-expert",
]
ROOT_DOCS = [
    "CLAUDE.md",
    "BUSINESS_RULES.md",
    "FORMULAS_REFERENCE.md",
    "INVENTORY_RULES.md",
    "FINANCIAL_RULES.md",
    "OFFLINE_SYNC_RULES.md",
    "PERMISSIONS_REFERENCE.md",
    "PRODUCTION_QA_CHECKLIST.md",
    "RELEASE_CHECKLIST.md",
    "SKILLS_README.md",
    "OPEN_QUESTIONS.md",
]
REQUIRED_SECTIONS = [
    "## When to use",
    "## Required reading",
    "## Mandatory rules",
    "## Procedure",
    "## Validation checklist",
    "## Failure prevention",
    "## Definition of Done",
    "PRD",
]
RULE_FILES = [
    "BUSINESS_RULES.md",
    "INVENTORY_RULES.md",
    "FINANCIAL_RULES.md",
    "OFFLINE_SYNC_RULES.md",
    "PERMISSIONS_REFERENCE.md",
    "OPEN_QUESTIONS.md",
    "FORMULAS_REFERENCE.md",
]
ID_RE = re.compile(
    r"\b(BR-\d{2}|INV-(?:R|E)?\d{1,2}|FIN-E?\d{1,2}|SYNC-\d{2}|PERM-E?\d{1,2}|OQ-\d{2}|PD-\d{2}|EQ-\d{2}|F-\d{2}|CC-\d{2})\b"
)

results = []


def check(name, ok, detail=""):
    results.append((name, ok, detail))


def all_text_files():
    for p in ROOT.rglob("*"):
        rel = p.relative_to(ROOT).parts
        if rel and rel[0] in {".venv", "build", "dist", ".git", ".pytest_cache", ".ruff_cache", ".mypy_cache"}:
            continue
        # the manuals quote test invoice numbers that look like inventory rule IDs
        if p.is_file() and p.suffix in {".md", ".json", ".py"} and not any(d in p.as_posix() for d in ("docs/prd", "docs/manual")):
            yield p


# 1-3 skills structure
for s in EXPECTED_SKILLS:
    d = SKILLS / s
    md = d / "SKILL.md"
    check(f"{s}: SKILL.md exists", md.exists())
    if not md.exists():
        continue
    text = md.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    check(f"{s}: frontmatter present", bool(m))
    if m:
        fm = dict(line.split(":", 1) for line in m.group(1).splitlines() if ":" in line)
        name = fm.get("name", "").strip()
        desc = fm.get("description", "").strip()
        check(f"{s}: name matches folder", name == s, name)
        check(
            f"{s}: description 1..1024 chars, no angle brackets",
            0 < len(desc) <= 1024 and "<" not in desc and ">" not in desc,
            f"{len(desc)} chars",
        )
    lines = text.count("\n")
    check(f"{s}: SKILL.md under 500 lines", lines < 500, f"{lines} lines")
    for sec in REQUIRED_SECTIONS:
        check(f"{s}: has '{sec}'", sec in text)
    refs = list((d / "references").glob("*.md"))
    check(f"{s}: has >= 2 reference files", len(refs) >= 2, str(len(refs)))
    for ref in re.findall(r"`((?:references|scripts)/[\w\-.]+)`", text):
        check(f"{s}: link {ref} exists", (d / ref).exists())
    for doc in re.findall(r"`([A-Z_]+\.md)`", text):
        check(f"{s}: root doc {doc} exists", (ROOT / doc).exists())

for doc in ROOT_DOCS:
    check(f"root doc {doc} exists", (ROOT / doc).exists())
check("PRD copy present", PRD.exists())

# 4 formula coverage
formulas = (ROOT / "FORMULAS_REFERENCE.md").read_text(encoding="utf-8")
oracle_path = SKILLS / "stockflow-domain-expert" / "scripts" / "formula_oracle.py"
oracle_src = oracle_path.read_text(encoding="utf-8")
prd_text = PRD.read_text(encoding="utf-8")
for n in range(1, FORMULA_COUNT + 1):
    fid = f"F-{n:02d}"
    check(f"{fid} in PRD", fid in prd_text)
    check(f"{fid} in FORMULAS_REFERENCE", f"| {fid} |" in formulas)
    check(f"{fid} implemented in oracle", f"def f{n:02d}_" in oracle_src)
spec = importlib.util.spec_from_file_location("formula_oracle", oracle_path)
oracle = importlib.util.module_from_spec(spec)
spec.loader.exec_module(oracle)
try:
    oracle.run_checks()
    check("oracle: all PRD examples pass", True)
except AssertionError as e:
    check("oracle: all PRD examples pass", False, str(e))

# 5 rule ids
defined = set()
for rf in RULE_FILES:
    t = (ROOT / rf).read_text(encoding="utf-8")
    for m in re.finditer(r"^\|\s*(?:\*\*)?([A-Z]+-(?:[A-Z])?\d{1,2})(?:\*\*)?\s*(?:\*\*\[ENG\]\*\*)?\s*\|", t, re.M):
        defined.add(m.group(1))
for n in range(1, FORMULA_COUNT + 1):
    defined.add(f"F-{n:02d}")
# Corner cases CC-01.. are defined by the PRD itself (Part 17 tables), not by a rule file.
defined.update(re.findall(r"^\| (CC-\d{2}) \|", prd_text, re.M))
check("PRD Part 17 defines CC-01..CC-74", all(f"CC-{n:02d}" in defined for n in range(1, 75)))
cited = {}
for p in all_text_files():
    if any(f"/skills/{g}/" in p.as_posix() for g in GENERIC_SKILLS):
        continue
    for m in ID_RE.finditer(p.read_text(encoding="utf-8")):
        cited.setdefault(m.group(1), set()).add(p.relative_to(ROOT).as_posix())
undefined = {k: sorted(v) for k, v in cited.items() if k not in defined}
check("every cited rule ID is defined", not undefined, json.dumps(undefined)[:800])
prd_oq = re.findall(r"^\d{1,2}\. (.+)$", prd_text.split("# Part 20.")[1].split("---")[0], re.M)
check(f"Part 20 has {PART20_QUESTIONS} questions", len(prd_oq) == PART20_QUESTIONS, str(len(prd_oq)))


# 6 evals
def _arg(a):
    if isinstance(a, list):
        return [_arg(x) for x in a]
    if isinstance(a, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", a):
        return date.fromisoformat(a)
    return a


eval_total = 0
for s in EXPECTED_SKILLS:
    ef = SKILLS / s / "evals" / "evals.json"
    check(f"{s}: evals.json exists", ef.exists())
    if not ef.exists():
        continue
    data = json.loads(ef.read_text(encoding="utf-8"))
    check(f"{s}: evals skill_name matches", data.get("skill_name") == s)
    ev = data.get("evals", [])
    eval_total += len(ev)
    check(f"{s}: >= 5 eval scenarios", len(ev) >= 5, str(len(ev)))
    skill_md = (SKILLS / s / "SKILL.md").read_text(encoding="utf-8")
    reach = skill_md + "".join(r.read_text(encoding="utf-8") for r in (SKILLS / s / "references").glob("*.md"))
    for doc in set(re.findall(r"`([A-Z_]+\.md)`", skill_md)):
        if (ROOT / doc).exists():
            reach += (ROOT / doc).read_text(encoding="utf-8")
    for e in ev:
        unreachable = [r for r in e.get("rule_refs", []) if not re.search(rf"\b{re.escape(r)}\b", reach)]
        check(
            f"{s} eval {e['id']}: rules reachable from the skill's required reading", not unreachable, str(unreachable)
        )
        bad = [r for r in e.get("rule_refs", []) if r not in defined]
        check(f"{s} eval {e['id']}: rule_refs defined", not bad, str(bad))
        check(f"{s} eval {e['id']}: has expectations", bool(e.get("expectations")))
        for fn, args, expected in e.get("oracle_checks", []):
            got = getattr(oracle, fn)(*[_arg(a) for a in args])
            if isinstance(got, date):
                ok = got.isoformat() == expected
            elif isinstance(got, str):
                ok = got == expected
            else:
                ok = abs(Decimal(got) - Decimal(expected)) <= Decimal("0.01")
            check(f"{s} eval {e['id']}: oracle {fn}{tuple(args)} = {expected}", ok, str(got))


# 7 PRD fidelity
def table_rows(text, start_marker, end_marker):
    seg = text.split(start_marker, 1)[1].split(end_marker, 1)[0]
    return [l.strip() for l in seg.splitlines() if l.startswith("|")]


prd_perm = table_rows(prd_text, "A = Add · V = View", "**Custom roles:**")
ref_perm = table_rows(
    (ROOT / "PERMISSIONS_REFERENCE.md").read_text(encoding="utf-8"), "## 2. Permission table", "## 3."
)
check(
    "permission table copied verbatim from PRD",
    prd_perm == ref_perm,
    f"prd {len(prd_perm)} rows vs ref {len(ref_perm)} rows",
)
oq_text = (ROOT / "OPEN_QUESTIONS.md").read_text(encoding="utf-8")


def question(q):
    """The question as asked: text up to and including the first '?', markup removed."""
    plain = re.sub(r"[*`]", "", q).strip()
    return plain[: plain.index("?") + 1] if "?" in plain else plain


oq_plain = re.sub(r"\s+", " ", re.sub(r"[*`]", "", oq_text))
for i, q in enumerate(prd_oq, 1):
    asked = re.sub(r"\s+", " ", question(q))
    check(f"Part 20 Q{i} copied into OPEN_QUESTIONS.md", asked in oq_plain, asked[:70])

# 7a the archived PRD v2 is history, not a source: only docs/ and CLAUDE.md history lines may name it
stale = []
for p in all_text_files():
    rel = p.relative_to(ROOT).as_posix()
    if rel.startswith("docs/") or p.name in ("validate_pack.py", "EVAL_RESULTS.md"):
        continue
    for line in p.read_text(encoding="utf-8").splitlines():
        if "StockFlow-PRD-v2" in line and "archive" not in line:
            stale.append(f"{rel}: {line.strip()[:100]}")
check("no file cites docs/prd/StockFlow-PRD-v2.md as the current PRD", not stale, "; ".join(stale[:5]))

# 7b generic skills: frontmatter and referenced files
for g in GENERIC_SKILLS:
    md = SKILLS / g / "SKILL.md"
    check(f"{g}: SKILL.md exists", md.exists())
    if not md.exists():
        continue
    gt = md.read_text(encoding="utf-8")
    fm = re.match(r"---\nname: (.+)\ndescription: (.+?)\n---", gt, re.S)
    check(f"{g}: frontmatter name matches folder", bool(fm) and fm.group(1).strip() == g)
    check(
        f"{g}: description <= 1024 chars, no angle brackets",
        bool(fm) and len(fm.group(2)) <= 1024 and "<" not in fm.group(2) and ">" not in fm.group(2),
    )
    for ref in sorted(set(re.findall(r"`((?:references|scripts)/[\w./-]+)`", gt))):
        check(f"{g}: {ref} exists", (SKILLS / g / ref).exists())

# 8 contradiction probes
# eval prompts (and EVAL_RESULTS.md, which quotes them) deliberately contain bad requests; this validator contains the patterns
corpus = {
    p.relative_to(ROOT).as_posix(): p.read_text(encoding="utf-8")
    for p in all_text_files()
    if p.name not in ("evals.json", "validate_pack.py", "EVAL_RESULTS.md")
}


def probe_absent(name, pattern, allow=None):
    hits = []
    for f, t in corpus.items():
        for m in re.finditer(pattern, t, re.I):
            line = t[t.rfind("\n", 0, m.start()) + 1 : t.find("\n", m.end())]
            if allow and re.search(allow, line, re.I):
                continue
            hits.append(f"{f}: {line.strip()[:120]}")
    check(name, not hits, "; ".join(hits[:5]))


probe_absent(
    "no file recommends synchronous=OFF",
    r"synchronous\s*=\s*OFF",
    allow=r"refuse|never|wrong|shortcut|risks|loses|tempting",
)
probe_absent("no file allows last-write-wins", r"last[- ]write[- ]wins", allow=r"\bno\b|never|not|silent")
probe_absent(
    "service_role only mentioned as forbidden/server-side",
    r"service_role",
    allow=r"never|no |not|only|refuse|server|without|grep|secret|scan|\bkey\b.*(dashboard|ci)",
)
probe_absent("no file recommends float for money", r"use (a )?float|REAL column", allow=r"never|not")
probe_absent(
    "no Tkinter migration assumed", r"must (be )?migrate|migrate to PySide6 (now|first)", allow=r"not|don't|do not"
)
probe_absent(
    "no stock column as truth",
    r"(store|keep) current stock (in|as) a column",
    allow=r"not|instead|wrong|violates|tempting",
)
probe_absent(
    "Manager edit never granted without same-day setting",
    r"Manager (can|may) edit",
    allow=r"same day|same-day|own entr",
)
for label, pattern in [
    ("bag weight 100 lbs", r"(?:bag weight|lbs per bag|weight per bag)[^\n]{0,40}?(\d+)\s*lbs"),
    ("sizing alert", r"sizing (?:wastage )?alert[^\n]{0,15}?(\d+)\s*%"),
    ("bana alert", r"bana (?:wastage )?alert[^\n]{0,15}?(\d+)\s*%"),
    ("image max side", r"max(?:imum)? side[^\n]{0,10}?(\d{3,4})"),
    ("JPEG quality", r"JPEG (?:quality )?(\d{2})\b"),
    ("WebP quality", r"WebP (?:quality )?(\d{2})\b"),
]:
    vals = set()
    for t in corpus.values():
        vals.update(re.findall(pattern, t, re.I))
    check(f"consistent value: {label}", len(vals) <= 1, str(sorted(vals)))

# report
failed = [r for r in results if not r[1]]
for name, ok, detail in results:
    if not ok:
        print(f"FAIL  {name}  {detail}")
print(
    f"\n{len(results) - len(failed)}/{len(results)} checks passed; {eval_total} eval scenarios; "
    f"{len(defined)} rule IDs defined; {len(cited)} distinct IDs cited"
)
sys.exit(1 if failed else 0)
