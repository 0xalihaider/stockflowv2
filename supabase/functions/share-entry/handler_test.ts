import { type Deps, type Entry, handle } from "./handler.ts";

function assert(value: unknown, message = "assertion failed") {
  if (!value) throw new Error(message);
}

const TOKEN = "a".repeat(43);
const ENTRY: Entry = {
  doc_no: "BE-0001",
  date: "2026-12-30",
  expires_at: "2027-01-06T10:00:00+00:00",
  supplier: "Mills <script>",
  lines: [{ yarn_type: "PV", count: "30", use: "Tana", lot_no: "L&1", bags: "5", weight_lbs: "500" }],
  files: ["bora_entry/11111111-1111-1111-1111-111111111111/" + "0".repeat(64) + ".webp"],
};

function deps(over: Partial<Deps> = {}) {
  const signed: string[] = [];
  const all: Deps = {
    entryOf: () => Promise.resolve(ENTRY),
    signedUrl: (path) => (signed.push(path), Promise.resolve("https://x/sign/f?token=1&a=2")),
    html: false,
    ...over,
  };
  return { all, signed };
}

const get = (all: Deps, query = `?t=${TOKEN}`, method = "GET") =>
  handle(new Request(`http://x/share-entry${query}`, { method }), all);

Deno.test("a good link shows the entry, escaped, with the stored receipt", async () => {
  const { all, signed } = deps();
  const res = await get(all);
  const page = await res.text();
  assert(res.status === 200 && res.headers.get("content-type")?.startsWith("image/svg+xml"));
  assert(res.headers.get("cache-control") === "no-store");
  assert(page.includes("BE-0001") && page.includes("Date: 30-12-2026") && page.includes("L&#38;1") && !page.includes("<script>"));
  assert(page.includes("sign/f?token=1&#38;a=2"), "the signed address");
  assert(signed.length === 1 && signed[0] === ENTRY.files[0], "the existing object is read");
});

Deno.test("HTML where the project has a custom domain", async () => {
  const res = await get(deps({ html: true }).all);
  assert(res.headers.get("content-type")?.startsWith("text/html"));
  assert((await res.text()).includes("<h1>Bora Entry BE-0001</h1>"));
});

Deno.test("the token is looked up by its hash only", async () => {
  let asked = "";
  await (await get(deps({ entryOf: (hash) => (asked = hash, Promise.resolve(null)) }).all)).text();
  assert(/^[0-9a-f]{64}$/.test(asked) && !asked.includes(TOKEN));
});

Deno.test("expired, stopped, malformed and write requests are refused", async () => {
  const gone = deps({ entryOf: () => Promise.resolve(null) });
  for (const [res, status] of [
    [await get(gone.all), 404],
    [await get(deps().all, "?t=short"), 404],
    [await get(deps().all, ""), 404],
    [await get(deps().all, `?t=${TOKEN}`, "POST"), 405],
    [await get(deps({ entryOf: () => Promise.reject(new Error("down")) }).all), 503],
  ] as const) {
    assert(res.status === status, `${res.status} for ${status}`);
    assert(!(await res.text()).includes("BE-0001"));
  }
  assert(gone.signed.length === 0);
});
