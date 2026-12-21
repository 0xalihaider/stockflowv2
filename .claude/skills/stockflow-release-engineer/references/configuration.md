# Configuration Management

## Layers (lowest to highest priority)

1. **Built-in defaults** in code (no secrets).
2. **Release config** shipped with the installer: Supabase URL and anon/publishable key for the client's production project, minimum server schema version.
3. **Per-user config file** (`platformdirs.user_config_dir("StockFlow")/config.toml`): UI preferences, last folders, device id.
4. **Business Settings** (PRD v3 Part 14 §10.8), **feature switches** (§10.4), **Field Visibility rules** (§10.3) and **edited Field Help** (§10.5) live in the **database** (synced), edited only by the Owner, never in local files. Shipped default help text is part of the app bundle so the pop-up works offline; the database copy holds the Owner's edits. Per-user language for labels and help order is a user setting (§10.1).

## Rules

- Business values (bag weight, crimps, wastage, alerts, shifts, efficiency targets, pick unit, working days, overdue days, large expense limit, Manager same-day edit, overhead sharing, number prefixes, and since v3 weighed-vs-bill tolerance, sizing open-order alert, contract earning split and event, minimum wage, advance approval and limit, OT factor, processing alert days, over-receipt %, processor bill basis, awaiting-dispatch alert, rounding per unit) come from Settings in the DB. They must survive upgrades and are covered by backups.
- Environment separation: dev, staging, production Supabase projects. The release config is selected at build time; a production build cannot point at dev.
- Secrets: tokens in OS keyring; no passwords in config; service_role never on client machines.
- Device id: random UUID generated on first run, stored in per-user config; used in sync and audit.
- Logs: rotating files in the per-user log folder; no payload bodies with salaries or tokens.
