# Configuration Management

## Layers (lowest to highest priority)

1. **Built-in defaults** in code (no secrets).
2. **Release config** shipped with the installer: Supabase URL and anon/publishable key for the client's production project, minimum server schema version.
3. **Per-user config file** (`platformdirs.user_config_dir("StockFlow")/config.toml`): UI preferences, last folders, device id.
4. **Business Settings** (PRD Part 12 §9.4) live in the **database** (synced), edited only by the Owner, never in local files.

## Rules

- Business values (bag weight, crimps, wastage, alerts, shifts, efficiency targets, pick unit, working days, overdue days, large expense limit, Manager same-day edit, overhead sharing, number prefixes) come from Settings in the DB. They must survive upgrades and are covered by backups.
- Environment separation: dev, staging, production Supabase projects. The release config is selected at build time; a production build cannot point at dev.
- Secrets: tokens in OS keyring; no passwords in config; service_role never on client machines.
- Device id: random UUID generated on first run, stored in per-user config; used in sync and audit.
- Logs: rotating files in the per-user log folder; no payload bodies with salaries or tokens.
