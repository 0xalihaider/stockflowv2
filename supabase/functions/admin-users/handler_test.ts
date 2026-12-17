import { type Deps, handle } from "./handler.ts";

function assertEquals(actual: unknown, expected: unknown) {
  const [a, e] = [JSON.stringify(actual), JSON.stringify(expected)];
  if (a !== e) throw new Error(`expected ${e}, got ${a}`);
}

type Call = [string, unknown];

function fake(over: Partial<Deps> = {}): { deps: Deps; calls: Call[] } {
  const calls: Call[] = [];
  const deps: Deps = {
    isOwner: (token) => Promise.resolve(token === "owner-token"),
    createAuthUser: (email) => (calls.push(["create", email]), Promise.resolve({ id: "new-id" })),
    deleteAuthUser: (id) => (calls.push(["delete", id]), Promise.resolve()),
    setPassword: (id) => (calls.push(["password", id]), Promise.resolve({})),
    callerRpc: (_token, rpc, args) => (calls.push([rpc, args]), Promise.resolve({ status: "applied" })),
    ...over,
  };
  return { deps, calls };
}

async function send(deps: Deps, body: unknown, token: string | null = "owner-token", method = "POST") {
  const headers: Record<string, string> = { "content-type": "application/json" };
  if (token) headers.authorization = `Bearer ${token}`;
  const init = method === "POST" ? { method, headers, body: JSON.stringify(body) } : { method, headers };
  const res = await handle(new Request("http://x/admin-users", init), deps);
  return [res.status, await res.json()] as const;
}

const create = { action: "create", email: "new@x.pk", password: "temp-pass", full_name: "New", user_name: "new1", role: "manager" };
const reset = { action: "reset_password", user_id: "u2", password: "temp-pass", reason: "forgot it" };

Deno.test("only the Owner may call it, and nothing happens for anyone else", async () => {
  for (const token of ["manager-token", null]) {
    for (const body of [create, reset]) {
      const { deps, calls } = fake();
      const [status, answer] = await send(deps, body, token);
      assertEquals([status, answer.status, calls], [403, "rejected", []]);
    }
  }
});

Deno.test("create: sign-in first, then the StockFlow user as the Owner", async () => {
  const { deps, calls } = fake();
  const [status, answer] = await send(deps, create);
  assertEquals([status, answer], [200, { status: "applied", user_id: "new-id" }]);
  assertEquals(calls, [
    ["create", "new@x.pk"],
    ["sf_admin_link_user", { p_email: "new@x.pk", p_full_name: "New", p_user_name: "new1", p_role: "manager", p_phone: "" }],
  ]);
});

Deno.test("create: a refused StockFlow user removes the sign-in it just made", async () => {
  const { deps, calls } = fake({ callerRpc: () => Promise.resolve({ status: "rejected", reason: "this user name is taken" }) });
  const [status, answer] = await send(deps, create);
  assertEquals([status, answer], [200, { status: "rejected", reason: "this user name is taken" }]);
  assertEquals(calls, [["create", "new@x.pk"], ["delete", "new-id"]]);
});

Deno.test("create: an email that already has a sign-in is reported and nothing is deleted", async () => {
  const { deps, calls } = fake({ createAuthUser: () => Promise.resolve({ error: "email already registered" }) });
  const [, answer] = await send(deps, create);
  assertEquals([answer, calls], [{ status: "rejected", reason: "email already registered" }, []]);
});

Deno.test("reset: audited and flagged before the password changes", async () => {
  const { deps, calls } = fake();
  const [, answer] = await send(deps, reset);
  assertEquals(answer, { status: "applied" });
  assertEquals(calls, [["sf_admin_password_reset", { p_user_id: "u2", p_reason: "forgot it" }], ["password", "u2"]]);
});

Deno.test("reset: a refusal from the database changes no password", async () => {
  const { deps, calls } = fake({ callerRpc: () => Promise.resolve({ status: "rejected", reason: "no such user" }) });
  const [, answer] = await send(deps, reset);
  assertEquals([answer, calls], [{ status: "rejected", reason: "no such user" }, []]);
});

Deno.test("bad requests", async () => {
  const { deps, calls } = fake();
  for (const body of [{ action: "drop" }, { ...create, email: "" }, { ...reset, password: 5 }, "text"]) {
    const [status] = await send(deps, body);
    assertEquals(status, 400);
  }
  assertEquals((await send(deps, null, "owner-token", "GET"))[0], 405);
  assertEquals(calls, []);
});
