// Create a sign-in or reset a password (PRD Part 12 §9.1, PERM-03, PERM-04). Owner only.
// Pure logic: everything that needs a key or the network is passed in, so it can be tested.

export interface RpcAnswer {
  status: string;
  reason?: string;
}

export interface Deps {
  isOwner(token: string): Promise<boolean>; // asked with the caller's own token
  createAuthUser(email: string, password: string): Promise<{ id?: string; error?: string }>;
  deleteAuthUser(id: string): Promise<void>; // only for a sign-in this request has just created
  setPassword(id: string, password: string): Promise<{ error?: string }>;
  callerRpc(token: string, rpc: string, args: Record<string, unknown>): Promise<RpcAnswer>;
}

const answer = (status: number, body: Record<string, unknown>) =>
  new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } });
const rejected = (reason: string, status = 200) => answer(status, { status: "rejected", reason });

function texts(body: Record<string, unknown>, ...names: string[]): string[] | null {
  const values = names.map((n) => body[n]);
  return values.every((v) => typeof v === "string" && v.trim() !== "") ? values as string[] : null;
}

export async function handle(req: Request, deps: Deps): Promise<Response> {
  if (req.method !== "POST") return rejected("POST only", 405);
  const token = req.headers.get("authorization")?.replace(/^Bearer\s+/i, "") ?? "";
  if (!token || !(await deps.isOwner(token))) return rejected("PERM: only the Owner manages users", 403);
  const body = await req.json().catch(() => null);
  if (typeof body !== "object" || body === null) return rejected("bad request", 400);

  if (body.action === "create") {
    const fields = texts(body, "email", "password", "full_name", "role");
    if (!fields) return rejected("email, password, full name and role are required", 400);
    const [email, password, fullName, role] = fields;
    const made = await deps.createAuthUser(email.trim(), password);
    if (!made.id) return rejected(made.error ?? "could not create the sign-in");
    const linked = await deps.callerRpc(token, "sf_admin_link_user", {
      p_email: email.trim(),
      p_full_name: fullName,
      p_user_name: typeof body.user_name === "string" ? body.user_name : "",
      p_role: role,
      p_phone: typeof body.phone === "string" ? body.phone : "",
    });
    if (linked.status !== "applied") {
      await deps.deleteAuthUser(made.id);
      return rejected(linked.reason ?? "refused");
    }
    return answer(200, { status: "applied", user_id: made.id });
  }

  if (body.action === "reset_password") {
    const fields = texts(body, "user_id", "password", "reason");
    if (!fields) return rejected("user, password and reason are required", 400);
    const [userId, password, reason] = fields;
    // first the database: it checks the user, records who did it and makes them change the password
    const noted = await deps.callerRpc(token, "sf_admin_password_reset", { p_user_id: userId, p_reason: reason });
    if (noted.status !== "applied") return rejected(noted.reason ?? "refused");
    const set = await deps.setPassword(userId, password);
    return set.error ? rejected(set.error) : answer(200, { status: "applied" });
  }

  return rejected("unknown action", 400);
}
