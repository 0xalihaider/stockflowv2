// Sign in by User Name (PD-21). The email behind a name is never sent to anyone who has not proved the password,
// and an unknown name is answered exactly like a wrong password, so names cannot be probed.

export type SignInAnswer = { access_token: string; refresh_token: string } | "wrong" | "limited" | "down";

export interface Deps {
  emailOf(userName: string): Promise<string | null>;
  claim(userName: string): Promise<number | null>; // one of the 5 tries, taken before the password is checked
  release(ticket: number): Promise<void>; // the try was not a wrong password
  signIn(email: string, password: string): Promise<SignInAnswer>;
  recordFailure(userName: string): Promise<void>;
}

const NOBODY = "nobody@invalid.invalid"; // signed in against for unknown names, to take the same time

const answer = (status: number, body: Record<string, unknown>) =>
  new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } });
const rejected = (status: number, reason: string) => answer(status, { status: "rejected", reason });
const LIMITED = "Too many attempts. Wait a few minutes and try again.";

export async function handle(req: Request, deps: Deps): Promise<Response> {
  if (req.method !== "POST") return rejected(405, "POST only");
  const body = await req.json().catch(() => null);
  const name = typeof body?.user_name === "string" ? body.user_name.trim().toLowerCase() : "";
  const password = typeof body?.password === "string" ? body.password : "";
  if (!name || name.includes("@") || !password) return rejected(400, "user name and password are required");

  const ticket = await deps.claim(name);
  if (ticket === null) return rejected(429, LIMITED);
  const email = await deps.emailOf(name);
  const result = await deps.signIn(email ?? NOBODY, password);
  if (result === "down" || result === "limited") await deps.release(ticket);
  if (result === "down") return rejected(503, "The server is busy. Try again.");
  if (result === "limited") return rejected(429, LIMITED);
  if (result === "wrong" || email === null) {
    await deps.recordFailure(name);
    return rejected(401, "Wrong user name or password");
  }
  await deps.release(ticket);
  return answer(200, { status: "ok", access_token: result.access_token, refresh_token: result.refresh_token });
}
