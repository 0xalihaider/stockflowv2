import pathlib

import re, glob, os
os.chdir(pathlib.Path(__file__).resolve().parents[2] / "docs" / "manual")
bad = []
files = sorted(glob.glob("chapters/*.md"))
subs = [f for f in files if not os.path.basename(f).startswith("module_")]
print("chapter files", len(files), "submodule files", len(subs))
def tables(t):
    block = []
    for line in t.split("\n") + [""]:
        if line.startswith("|"): block.append(line)
        elif block:
            yield block; block = []
ntab = nimg = 0
for f in files + ["Complete_Software_Documentation_English.md", "Complete_Software_Documentation_Hinglish.md", "Technical_Mapping.md", "Business_Decision_Register.md", "Screenshot_Coverage.md"]:
    t = open(f, encoding="utf-8").read()
    code = re.sub(r"```.*?```", "", t, flags=re.S)
    for tb in tables(code):
        ntab += 1
        cols = {len(re.split(r"(?<!\\)\|", row.strip())) for row in tb}
        if len(cols) != 1 or len(tb) < 2 or not re.match(r"^\|[\s:|-]+\|?$", tb[1]): bad.append((f, "table", tb[0][:60], sorted(cols)))
    for img in re.findall(r"!\[[^\]]*\]\(([^)]+)\)", t):
        nimg += 1
        base = os.path.dirname(f) if f.startswith("chapters") and os.path.isdir(os.path.join(os.path.dirname(f), "screenshots")) else "."
        if not os.path.exists(os.path.join(base, img)): bad.append((f, "image", img))
for f in subs:
    nums = [int(n) for n in re.findall(r"^#### (\d+)\. ", open(f, encoding="utf-8").read(), re.M)]
    if nums != list(range(1, 17)): bad.append((f, "sections", nums))
    for n in re.findall(r"\b[Ss]ection (\d+)", open(f, encoding="utf-8").read()):
        if int(n) > 16: bad.append((f, "section ref", n))
reg = open("Business_Decision_Register.md", encoding="utf-8").read()
for name in ("English", "Hinglish"):
    t = open(f"Complete_Software_Documentation_{name}.md", encoding="utf-8").read()
    refs = sorted(set(re.findall(r"\bPD-\d+\b|\bF[1-7]\b", t)))
    print(name, "decision refs:", refs, "not in register:", [r for r in refs if not re.search(rf"\b{r}\b", reg)])
    print(name, "mapping refs:", t.count("Technical_Mapping.md"), "section 2a refs:", t.count("section 2a"))
print("2a present:", "## 2a. " in open("Technical_Mapping.md", encoding="utf-8").read())
print("tables", ntab, "image refs", nimg, "problems", len(bad))
for b in bad[:25]: print(b)
