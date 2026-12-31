// The read-only page of a shared Bora Entry. GET only; the token in the link is the whole credential.
export interface Line {
  yarn_type?: string;
  count?: string;
  use?: string;
  lot_no?: string;
  bags?: string;
  weight_lbs?: string;
  weight_unit?: string;
  unit_per_bag?: string;
  unit_weighed?: string;
}

export interface Entry {
  doc_no: string;
  date: string;
  expires_at: string;
  supplier: string | null;
  lines: Line[];
  files: string[];
}

export interface Deps {
  // null = the link does not open (unknown, expired, stopped, cancelled or switched off)
  entryOf: (tokenHash: string) => Promise<Entry | null>;
  // a short-lived read address of a stored file; the file itself is not copied
  signedUrl: (path: string) => Promise<string | null>;
  // HTML needs a custom domain: Supabase serves it as plain text on its own domain, so SVG is the default
  html: boolean;
}

const escape = (value: unknown) =>
  String(value ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);

async function sha256(text: string): Promise<string> {
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

function headers(type: string): HeadersInit {
  return {
    "Content-Type": `${type}; charset=utf-8`,
    "Cache-Control": "no-store",
    "Referrer-Policy": "no-referrer",
    "X-Content-Type-Options": "nosniff",
    "X-Robots-Tag": "noindex, nofollow",
    "Content-Security-Policy": "default-src 'none'; img-src https:; style-src 'unsafe-inline'; form-action 'none'",
  };
}

const plain = (status: number, text: string) => new Response(text, { status, headers: headers("text/plain") });

const day = (iso: string) => iso.slice(0, 10).split("-").reverse().join("-");

export function textRows(entry: Entry): string[] {
  const rows = [`Date: ${day(entry.date)}`];
  if (entry.supplier) rows.push(`Supplier: ${entry.supplier}`);
  entry.lines.forEach((line, index) => {
    rows.push("", `Line ${index + 1}`);
    if (line.yarn_type) rows.push(`Yarn Type: ${line.yarn_type}`);
    if (line.count) rows.push(`Count: ${line.count}s ${line.use ?? ""}`.trim());
    if (line.lot_no) rows.push(`Lot Number: ${line.lot_no}`);
    if (line.bags) rows.push(`Bags: ${line.bags}`);
    if (line.weight_lbs) rows.push(`Weight: ${line.weight_lbs} Pounds`);
    if (line.weight_unit && line.weight_unit !== "lb") {
      if (line.unit_per_bag) rows.push(`Weight/Bag as typed: ${line.unit_per_bag} ${line.weight_unit}`);
      if (line.unit_weighed) rows.push(`Weighed as typed: ${line.unit_weighed} ${line.weight_unit}`);
    }
  });
  rows.push("", `Read only. Link valid until ${day(entry.expires_at)}.`);
  return rows;
}

export interface Shown {
  url: string;
  image: boolean;
}

export function svgPage(entry: Entry, files: Shown[]): string {
  let y = 40;
  const body: string[] = [];
  const text = (value: string, size = 16, weight = 400) =>
    `<text x="20" y="${y}" font-size="${size}" font-weight="${weight}">${escape(value)}</text>`;
  body.push(text(`Bora Entry ${entry.doc_no}`, 22, 700));
  for (const row of textRows(entry)) {
    y += 26;
    if (row) body.push(text(row));
  }
  files.forEach((file, index) => {
    y += 34;
    body.push(`<a href="${escape(file.url)}" target="_blank">${text(`Open receipt ${index + 1}`, 16, 700)}</a>`);
    if (file.image) {
      y += 12;
      body.push(`<image x="20" y="${y}" width="380" height="500" preserveAspectRatio="xMinYMin meet" ` +
        `href="${escape(file.url)}"/>`);
      y += 500;
    }
  });
  const height = y + 30;
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 420 ${height}" width="100%" ` +
    `font-family="sans-serif" fill="#111"><rect width="420" height="${height}" fill="#fff"/>${body.join("")}</svg>`;
}

export function htmlPage(entry: Entry, files: Shown[]): string {
  const rows = textRows(entry).map((row) => row ? `<p>${escape(row)}</p>` : "<hr>").join("");
  const receipts = files.map((file, index) =>
    `<p><a href="${escape(file.url)}">Open receipt ${index + 1}</a></p>` +
    (file.image ? `<img src="${escape(file.url)}" alt="Receipt ${index + 1}" style="max-width:100%">` : "")
  ).join("");
  return `<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">` +
    `<title>Bora Entry ${escape(entry.doc_no)}</title><body style="font-family:sans-serif;max-width:32em;margin:auto">` +
    `<h1>Bora Entry ${escape(entry.doc_no)}</h1>${rows}${receipts}`;
}

export async function handle(req: Request, deps: Deps): Promise<Response> {
  if (req.method !== "GET") return plain(405, "This page can only be read.");
  const token = new URL(req.url).searchParams.get("t") ?? "";
  if (!/^[A-Za-z0-9_-]{43}$/.test(token)) return plain(404, "This link is not valid.");
  let entry: Entry | null;
  try {
    entry = await deps.entryOf(await sha256(token));
  } catch {
    return plain(503, "The entry cannot be shown just now. Try again.");
  }
  if (!entry) return plain(404, "This link has expired, was stopped, or is not valid.");
  const files: Shown[] = [];
  for (const path of entry.files) {
    const url = await deps.signedUrl(path);
    if (url) files.push({ url, image: path.endsWith(".webp") });
  }
  return new Response(deps.html ? htmlPage(entry, files) : svgPage(entry, files), {
    headers: headers(deps.html ? "text/html" : "image/svg+xml"),
  });
}
