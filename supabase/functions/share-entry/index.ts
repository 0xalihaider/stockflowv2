// Deploy: supabase functions deploy share-entry --no-verify-jwt   (whoever opens the link is not signed in)
// SUPABASE_SERVICE_ROLE_KEY is provided by Supabase to the function itself and never leaves the server.
// SHARE_HTML=1 serves HTML instead of SVG; set it only where the project has a custom domain.
import { createClient } from "npm:@supabase/supabase-js@2";
import { handle } from "./handler.ts";

const env = (name: string) => {
  const value = Deno.env.get(name);
  if (!value) throw new Error(`${name} is not set`);
  return value;
};

Deno.serve((req) => {
  const admin = createClient(env("SUPABASE_URL"), env("SUPABASE_SERVICE_ROLE_KEY"), {
    auth: { persistSession: false, autoRefreshToken: false },
  });
  return handle(req, {
    entryOf: async (tokenHash) => {
      const { data, error } = await admin.rpc("sf_shared_entry", { p_token_hash: tokenHash });
      if (error) throw new Error("the entry cannot be read");
      return data;
    },
    signedUrl: async (path) => {
      const { data } = await admin.storage.from("attachments").createSignedUrl(path, 600);
      return data?.signedUrl ?? null;
    },
    html: Deno.env.get("SHARE_HTML") === "1",
  });
});
