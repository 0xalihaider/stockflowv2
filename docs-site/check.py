"""Check the built website against docs/manual/.

    uv run python check.py        (after: python sync.py, zensical build)
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

from sync import BUILD, LANGS, MANUAL, headings

SITE = BUILD / "site"


class Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.ids: set[str] = set()
        self.links: list[str] = []
        self.images: list[str] = []
        self.external: list[str] = []
        self.count: Counter[str] = Counter()
        self.h2: list[str] = []
        self.article = 0
        self.heading: list[str] | None = None
        self.text: list[str] = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.add(a["id"])
        if tag == "article":
            self.article = 1
        if tag == "a" and a.get("href"):
            self.links.append(a["href"])
        if tag in ("script", "img", "link"):
            url = a.get("src") or (a.get("href") if a.get("rel") in ("stylesheet", "preconnect") else None)
            if url and url.startswith(("http:", "https:", "//")):
                self.external.append(url)
            elif url and tag == "img":
                self.images.append(url)
            elif url:
                self.links.append(url)
        if self.article:
            self.count[tag] += 1
            if tag == "h2":
                self.heading = []

    def handle_endtag(self, tag):
        if tag == "article":
            self.article = 0
        if tag == "h2" and self.heading is not None:
            self.h2.append("".join(self.heading).rstrip("¶ "))
            self.heading = None

    def handle_data(self, data):
        if self.article:
            self.text.append(data)
            if self.heading is not None:
                self.heading.append(data)


def source_counts(lines: list[str]) -> Counter[str]:
    """Headings, table rows and images that the pages must show."""
    out: Counter[str] = Counter(headings=sum(1 for _ in headings(lines)))
    fence = False
    table_line = 0
    for line in lines:
        if line.startswith("```"):
            fence = not fence
        elif not fence:
            table_line = table_line + 1 if line.startswith("|") else 0
            out["rows"] += table_line not in (0, 2)  # line 2 of a table is the separator
            out["images"] += len(re.findall(r"!\[[^\]]*\]\(", line))
    return out


def main() -> int:
    pages = {}
    for path in SITE.rglob("*.html"):
        page = Page()
        page.feed(path.read_text(encoding="utf-8"))
        url = "/" + path.relative_to(SITE).as_posix().removesuffix("index.html")
        pages[url] = page

    problems: list[str] = []
    checked = 0
    for url, page in pages.items():
        if url == "/404.html":
            continue
        problems += [f"{url}: external resource {u}" for u in page.external]
        for link in page.links + page.images:
            parts = urlsplit(urljoin("http://localhost:8000" + url, link))
            if parts.netloc != "localhost:8000":
                continue
            checked += 1
            target = unquote(parts.path)
            file = SITE / target.lstrip("/")
            if not file.exists():
                problems.append(f"{url}: broken link {link}")
            elif parts.fragment and target in pages and unquote(parts.fragment) not in pages[target].ids:
                problems.append(f"{url}: missing anchor {link}")

    for lang, (label, name, _) in LANGS.items():
        lines = (MANUAL / name).read_text(encoding="utf-8").split("\n")
        want = source_counts(lines)
        mine = [p for u, p in pages.items()
                if u.startswith(f"/{lang}/") and "/registers/" not in u and "/guides/" not in u and u != f"/{lang}/"]
        got = Counter(
            headings=sum(p.count[f"h{n}"] for p in mine for n in range(1, 7)),
            rows=sum(p.count["tr"] for p in mine),
            images=sum(p.count["img"] for p in mine),
        )
        for key in ("headings", "rows", "images"):
            if got[key] != want[key]:
                problems.append(f"{label}: {key}: manual has {want[key]}, website has {got[key]}")
        # the 25 screens of Operations, Processing and Inventory carry sections 1 to 16
        screens = [(u, p) for u, p in pages.items()
                   if re.match(rf"/{lang}/(operations|processing|inventory)/\d+-\d+-", u)]
        for url, page in screens:
            numbers = [int(m[1]) for h in page.h2 if (m := re.match(r"(\d+)\. ", h))]
            if numbers[:16] != list(range(1, 17)):
                problems.append(f"{url}: sections are {numbers}")
        if len(screens) != 25:
            problems.append(f"{label}: {len(screens)} screen chapters, expected 25")
        # every source line of text must be on some page
        shown = re.sub(r"\W+", "", " ".join("".join(p.text) for u, p in pages.items() if u.startswith(f"/{lang}/")))
        lost = []
        fence = False
        for line in lines:
            if line.startswith("```"):
                fence = not fence
                continue
            if fence or line.startswith("<!--") or re.search(r"!\[|\]\(|^\|[\s:|-]+$", line):
                continue
            for cell in re.split(r"(?<!\\)\|", line):
                plain = re.sub(r"^\s*(#{1,6}|[-+>]|\d+\.)\s+", "", cell)
                plain = re.sub(r"\W+", "", plain.replace("*", "").replace("_", "_"))
                if len(plain) > 3 and plain not in shown:
                    lost.append(cell.strip()[:80])
        if lost:
            problems.append(f"{label}: {len(lost)} texts not found on the website, first: {lost[:5]}")
        print(f"{label}: headings {got['headings']}, table rows {got['rows']}, images {got['images']}, "
              f"screen chapters {len(screens)}")

    search = json.loads((SITE / "search.json").read_text(encoding="utf-8"))
    for lang in LANGS:
        found = [i for i in search["items"] if i.get("location", "").startswith(f"{lang}/") and "Bora" in str(i)]
        if not found:
            problems.append(f"search index has no {lang} entry for Bora")

    print(f"pages {len(pages)}, internal links and images checked {checked}, problems {len(problems)}")
    for problem in problems[:40]:
        print("  " + problem)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
