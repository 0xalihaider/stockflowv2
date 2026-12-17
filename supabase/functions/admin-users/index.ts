// Deploy: supabase functions deploy admin-users
// SUPABASE_SERVICE_ROLE_KEY is provided by Supabase to the function itself. It never leaves the server:
// do not copy it into the app, its config, the installer or this repository (PERM-E4).
import { createClient } from "npm:@supabase/supabase-js@2";
import { handle, type RpcAnswer } from "./handler.ts";

const env = (name: string) => {
  const value = Deno.env.get(name);
  if (!value) throw new Error(`${name} is not set`);
  return value;
};
const options = { auth: { persistSession: false, autoRefreshToken: false } };

Deno.serve((req) => {
  const url = env("SUPABASE_URL");
  const admin = createClient(url, env("SUPABASE_SERVICE_ROLE_KEY"), options);
  const asCaller = (token: string) =>
    createClient(url, env("SUPABASE_ANON_KEY"), { ...options, global: { headers: { Authorization: `Bearer ${token}` } } });
  const callerRpc = async (token: string, rpc: string, args: Record<string, unknown>): Promise<RpcAnswer> => {
    const { data, error } = await asCaller(token).rpc(rpc, args);
    return error ? { status: "rejected", reason: error.message } : data as RpcAnswer;
  };
  return handle(req, {
    callerRpc,
    // any sf_admin_* function answers "ok" only to an active Owner
    isOwner: async (token) => (await callerRpc(token, "sf_admin_setup_state", {})).status === "ok",
    createAuthUser: async (email, password) => {
      const { data, error } = await admin.auth.admin.createUser({ email, password, email_confirm: true });
      return error ? { error: error.message } : { id: data.user.id };
    },
    deleteAuthUser: async (id) => {
      await admin.auth.admin.deleteUser(id);
    },
    setPassword: async (id, password) => {
      const { error } = await admin.auth.admin.updateUserById(id, { password });
      return error ? { error: error.message } : {};
    },
  });
});
