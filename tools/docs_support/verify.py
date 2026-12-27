"""Read-only checks of the two manuals: parity, links, images, retention of old text, English left in Hinglish."""

import pathlib
import re
import sys

root = pathlib.Path("docs/manual")
old = pathlib.Path(sys.argv[1])
chapters = sorted(root.glob("chapters/*.en.md"))

bad = []
for en in chapters:
    hi = en.with_name(en.name.replace(".en.md", ".hi.md"))
    a, b = en.read_text(encoding="utf-8"), hi.read_text(encoding="utf-8")
    for label, pattern in (("headings", r"^#{3,6} "), ("images", r"!\["), ("table rows", r"^\|"), ("messages", r"`[^`\n]+: [^`\n]+`")):
        x, y = len(re.findall(pattern, a, re.M)), len(re.findall(pattern, b, re.M))
        if x != y:
            bad.append(f"{en.name[:-6]}: {label} en={x} hi={y}")
print(len(chapters), "chapter pairs; parity differences:", len(bad))
print("\n".join(bad[:40]))

lost = []
for path in sorted(old.glob("*.md")):
    new = (root / "chapters" / path.name).read_text(encoding="utf-8")
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#") and line.strip() not in new:
            lost.append(f"{path.name}: {line[:90]}")
print("old lines missing from new chapters:", len(lost))
print("\n".join(lost[:20]))

for name in ("Complete_Software_Documentation_English.md", "Complete_Software_Documentation_Hinglish.md", "Technical_Mapping.md"):
    text = (root / name).read_text(encoding="utf-8")
    anchors = set(re.findall(r'<a (?:id|name)="([^"]+)"', text))
    for heading in re.findall(r"^#{1,6} (.+)$", text, re.M):
        slug = re.sub(r"[^\w\- ]", "", heading.strip().lower()).replace(" ", "-")
        anchors.add(slug)
    links = re.findall(r"\]\(([^)\s]+)\)", text)
    broken = [x for x in links if not x.startswith("http") and not (
        x[1:] in anchors if x.startswith("#") else (root / x.split("#")[0]).exists())]
    print(name, "headings", len(re.findall(r"^#{1,6} ", text, re.M)), "links", len(links), "broken", len(broken), broken[:8])

en = (root / "Complete_Software_Documentation_English.md").read_text(encoding="utf-8")
hi = (root / "Complete_Software_Documentation_Hinglish.md").read_text(encoding="utf-8")
english = set(en.splitlines())
same = [x for x in hi.splitlines() if x in english and len(re.findall(r"[A-Za-z]{3,}", re.sub(r"`[^`]*`|\([^)]*\)", "", x))) >= 9]
print("long lines identical in both manuals:", len(same))
for x in same[:25]:
    print("  ", x[:170])
