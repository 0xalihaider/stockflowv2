import { type Deps, handle } from "./handler.ts";

function assertEquals(actual: unknown, expected: unknown) {
  const [a, e] = [JSON.stringify(actual), JSON.stringify(expected)];
  if (a !== e) throw new Error(`expected ${e}, got ${a}`);
}

function fake(over: Partial<Deps> = {}) {
  const calls: string[] = [];
  const deps: Deps = {
    emailOf: (name) => Promise.resolve(name === "ali" ? "ali@x.pk" : null),
    claim: () => Promise.resolve(7),
    release: (ticket) => (calls.push(`released ${ticket}`), Promise.resolve()),
    signIn: (email, password) => {
      calls.push(`signIn ${email}`);
      return Promise.resolve(
        email === "ali@x.pk" && password === "pw" ? { access_token: "a", refresh_token: "r" } : "wrong",
      );
    },
    recordFailure: (name) => (calls.push(`failed ${name}`), Promise.resolve()),
    ...over,
  };
  return { deps, calls };
}

async function send(deps: Deps, body: unknown) {
  const req = new Request("http://x/name-sign-in", { method: "POST", body: JSON.stringify(body) });
  const res = await handle(req, deps);
  return [res.status, await res.json()] as const;
}

Deno.test("the right password gives a session, whatever the case of the name", async () => {
  const { deps } = fake();
  assertEquals(await send(deps, { user_name: " Ali ", password: "pw" }), [
    200,
    { status: "ok", access_token: "a", refresh_token: "r" },
  ]);
});

Deno.test("unknown name and wrong password look exactly the same and do the same work", async () => {
  const unknown = fake();
  const wrong = fake();
  const a = await send(unknown.deps, { user_name: "ghost", password: "pw" });
  const b = await send(wrong.deps, { user_name: "ali", password: "no" });
  assertEquals(a, b);
  assertEquals(a, [401, { status: "rejected", reason: "Wrong user name or password" }]);
  assertEquals(unknown.calls.map((c) => c.split(" ")[0]), wrong.calls.map((c) => c.split(" ")[0]));
});

Deno.test("too many failures for one name stops further guesses", async () => {
  const { deps, calls } = fake({ claim: () => Promise.resolve(null) });
  const [status] = await send(deps, { user_name: "ali", password: "pw" });
  assertEquals([status, calls], [429, []]);
});

Deno.test("an outage is not reported as a wrong password", async () => {
  const { deps, calls } = fake({ signIn: () => Promise.resolve("down") });
  const [status] = await send(deps, { user_name: "ali", password: "pw" });
  assertEquals([status, calls], [503, ["released 7"]]);
});

Deno.test("only a wrong password keeps its try", async () => {
  const right = fake();
  await send(right.deps, { user_name: "ali", password: "pw" });
  assertEquals(right.calls, ["signIn ali@x.pk", "released 7"]);
  const wrong = fake();
  await send(wrong.deps, { user_name: "ali", password: "no" });
  assertEquals(wrong.calls, ["signIn ali@x.pk", "failed ali"]);
});

Deno.test("parallel tries are limited by the claim, not by what was recorded", async () => {
  let taken = 0;
  const { deps, calls } = fake({ claim: () => Promise.resolve(++taken > 5 ? null : taken) });
  const all = await Promise.all(Array.from({ length: 20 }, () => send(deps, { user_name: "ali", password: "no" })));
  assertEquals(all.filter(([status]) => status === 401).length, 5);
  assertEquals(calls.filter((c) => c.startsWith("signIn")).length, 5);
});

Deno.test("bad requests", async () => {
  const { deps } = fake();
  for (const body of [{}, { user_name: "ali" }, { user_name: "a@b", password: "pw" }, "x"]) {
    assertEquals((await send(deps, body))[0], 400);
  }
});
