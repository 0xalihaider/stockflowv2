// Status labels and the same-page language switch. Text is never changed, only wrapped.
(function () {
  const labels = [
    [/Fully Verified/, "full"],
    [/Runtime Verified/, "runtime"],
    [/Source Verified/, "source"],
    [/In Progress/, "progress"],
    [/Technical Verification Pending/, "need"],
    [/Needs Verification/, "need"],
    [/Pending Client Approval/, "approval"],
    [/Known Defect/, "defect"],
  ];

  function wrap(node, match, kind) {
    const found = node.splitText(match.index);
    found.splitText(match[0].length);
    const span = document.createElement("span");
    span.className = "sf-badge sf-" + kind;
    found.replaceWith(span);
    span.appendChild(found);
  }

  function badge(node) {
    for (const [pattern, kind] of labels) {
      const match = pattern.exec(node.nodeValue);
      if (match) return wrap(node, match, kind);
    }
  }

  function decorate() {
    const root = document.querySelector(".md-content");
    if (!root) return;
    // table cells that hold only a status (with an optional short note)
    for (const cell of root.querySelectorAll("td")) {
      const text = cell.textContent.trim();
      if (text.length < 60 && labels.some(([p]) => text.search(p) === 0)) {
        const walker = document.createTreeWalker(cell, NodeFilter.SHOW_TEXT);
        const node = walker.nextNode();
        if (node) badge(node);
      }
    }
    // "Status: ..." lines
    for (const strong of root.querySelectorAll("p > strong, li > strong")) {
      if (/status/i.test(strong.textContent) && strong.nextSibling?.nodeType === 3) badge(strong.nextSibling);
    }
  }

  function languageLinks() {
    const here = location.pathname.match(/^\/(en|hi)\/(.*)$/);
    if (!here) return;
    for (const link of document.querySelectorAll("a[hreflang]")) {
      link.href = "/" + link.getAttribute("hreflang") + "/" + here[2];
    }
  }

  document$.subscribe(function () {
    decorate();
    languageLinks();
  });
})();
