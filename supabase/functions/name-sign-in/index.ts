// Deploy: supabase functions deploy name-sign-in --no-verify-jwt   (the caller is not signed in yet)
// SUPABASE_SERVICE_ROLE_KEY is provided by Supabase to the function itself and never leaves the server.
import { createClient } from "npm:@supabase/supabase-js@2";
import { handle } from "./handler.ts";

const env = (name: string) => {
  const value = Deno.env.get(name);
  if (!value) throw new Error(`${name} is not set`);
  return value;
};
const options = { auth: { persistSession: false, autoRefreshToken: false } };

Deno.serve((req) => {
  const url = env("SUPABASE_URL");
  const admin = createClient(url, env("SUPABASE_SERVICE_ROLE_KEY"), options);
  const visitor = createClient(url, env("SUPABASE_ANON_KEY"), options);
  return handle(req, {
    emailOf: async (name) => {
      // user names hold no '@'; escape the two LIKE wildcards so the name is matched literally
      const literal = name.replace(/[\\%_]/g, "\\$&");
      const { data } = await admin.from("app_user").select("user_id").ilike("user_name", literal).maybeSingle();
      if (!data) return null;
      const found = await admin.auth.admin.getUserById(data.user_id);
      return found.data.user?.email ?? null;
    },
    tooManyFailures: async (name) => {
      const since = new Date(Date.now() - 15 * 60 * 1000).toISOString();
      const { count } = await admin.from("audit_log").select("id", { count: "exact", head: true })
        .eq("action", "Failed login").eq("entity_id", name).gt("at", since);
      return (count ?? 0) >= 5;
    },
    signIn: async (email, password) => {
      const { data, error } = await visitor.auth.signInWithPassword({ email, password });
      if (data.session) {
        return { access_token: data.session.access_token, refresh_token: data.session.refresh_token };
      }
      if (error?.status === 429) return "limited";
      return error?.status && error.status < 500 ? "wrong" : "down";
    },
    recordFailure: async (name) => {
      await visitor.rpc("sf_record_failed_login", { identifier: name });
    },
  });
});
