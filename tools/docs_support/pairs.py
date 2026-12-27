"""Aligns EN/HI chapters unit by unit (read only). Writes one review file per chapter and a summary.

A unit is a heading, a table row, a list item or a joined paragraph. Units are aligned per #### section.
Identical units are classified instead of listed; differing units are listed for review.
"""

import collections
import csv
import pathlib
import re
import sys

root = pathlib.Path("docs/manual/chapters")
out = pathlib.Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
START = re.compile(r"^\s*(#{3,6} |\||[-*] |\d+\. |!\[|```|<!--)")


def units(text):
    sections, cur, buf, fence = collections.OrderedDict(), "0", [], False
    sections[cur] = []

    def flush():
        if buf:
            sections[cur].append(" ".join(x.strip() for x in buf))
            buf.clear()

    for line in text.split("\n"):
        if line.startswith("```"):
            flush()
            fence = not fence
            continue
        if fence:
            flush()
            sections[cur].append(line.strip())
            continue
        if made := re.match(r"^#### (\d+)\. ", line):
            flush()
            cur = made.group(1)
            sections[cur] = []
            continue
        if not line.strip():
            flush()
        elif START.match(line):
            flush()
            if line.lstrip().startswith(("|", "#", "![")):
                if not line.startswith("|---"):
                    sections[cur].append(line.strip())
            else:
                buf.append(line)
        else:
            buf.append(line)
    flush()
    return sections


def classify(u):
    if u.startswith("!["):
        return "image"
    bare = re.sub(r"`[^`]*`|\*\"[^\"]*\"\*|\[[SRUVN]+\]|\([^)]*\)", " ", u)
    words = re.findall(r"[A-Za-z]{2,}", bare)
    if len(words) < 4:
        return "identifier/code/number"
    if u.startswith("|"):
        cells = [c.strip() for c in u.strip("|").split("|")]
        if all(len(re.findall(r"[A-Za-z]{2,}", c)) <= 6 for c in cells):
            return "table of UI labels/terms"
    if re.search(r"[×÷→]|=| − ", u) and len(words) < 14:
        return "formula/example figures"
    if re.match(r"^\s*(flowchart|graph)\b|-->|-\.", u):
        return "diagram code"
    labels = [w for w in words if w[0].islower() and w not in ("and", "or", "the", "of", "to", "a")]
    if len(labels) <= len(words) * 0.25:
        return "list of UI labels"
    return "REVIEW: identical prose"


summary, rows, totals = [], [], collections.Counter()
for en_path in sorted(root.glob("*.en.md")):
    name = en_path.name[:-6]
    en = units(en_path.read_text(encoding="utf-8"))
    hi = units(en_path.with_name(name + ".hi.md").read_text(encoding="utf-8"))
    body, n_pairs, n_same, mism = [], 0, 0, []
    for sec in sorted(set(en) | set(hi), key=int):
        a, b = en.get(sec, []), hi.get(sec, [])
        if len(a) != len(b):
            mism.append(f"{sec}({len(a)}/{len(b)})")
        head = f"--- section {sec} en={len(a)} hi={len(b)}"
        lines = []
        for i in range(max(len(a), len(b))):
            x = a[i] if i < len(a) else "<none>"
            y = b[i] if i < len(b) else "<none>"
            n_pairs += 1
            if x == y:
                n_same += 1
                kind = classify(x)
                totals[kind] += 1
                if len(x) > 60:
                    rows.append([name, sec, kind, x])
            else:
                lines.append(f"[{i}] E {x}\n[{i}] H {y}")
        if lines:
            body += [head, *lines]
    (out / f"{name}.txt").write_text("\n".join(body) + "\n", encoding="utf-8")
    size = (out / f"{name}.txt").stat().st_size
    summary.append(f"{name}: pairs={n_pairs} identical={n_same} bytes={size} mismatch={','.join(mism) or '-'}")

with (out / "identical_lines.csv").open("w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(["chapter", "section", "class", "line"])
    w.writerows(rows)
print("\n".join(summary))
print(dict(totals))
print("identical long (>60 chars):", len(rows), dict(collections.Counter(r[2] for r in rows)))
