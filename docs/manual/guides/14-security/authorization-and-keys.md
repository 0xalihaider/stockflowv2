# Authorization and keys

**Authorization** means deciding what a signed-in person may do. In StockFlow the server decides.

## The path of one entry

```mermaid
sequenceDiagram
    participant U as User
    participant P as StockFlow on the PC
    participant S as Server function
    participant D as Database
    U->>P: Press Save
    P->>P: Check role, fields, rules
    P->>P: Save locally and put in the queue
    P->>S: Send at the next sync, with the user's token
    S->>S: Who is this? Active? Which role?
    S->>S: Check feature, permission, fields, month, stock
    alt allowed
        S->>D: Write everything in one step
        S-->>P: Accepted
    else refused
        S-->>P: Refused, with the reason
        P->>P: Show in Sync Conflicts
    end
```

## How the server protects the data

| Protection | What it does |
| --- | --- |
| Row Level Security (RLS) | The database itself filters the rows each person may read |
| No direct writing | A signed-in user may only call functions. They cannot write to a table. |
| Checked functions | Every writing function asks for the user, the role and the right |
| One request, one entry | Each entry has its own id. Sending it twice does not save it twice. |
| Author check | An entry is sent by its own author only |
| Append-only log | The Audit Log on the server refuses changes and deletions |
| Private file store | Photos and PDFs can be read only with View on their screen. Nobody can change or delete them through the app. |

A visitor who is not signed in can call only one database function: the one that records a failed login. The sign-in service itself is separate.

## Keys

A **key** is a long text that identifies a program to the server.

| Key | Where it belongs | What it can do |
| --- | --- | --- |
| Publishable key | On every PC, in the configuration | Only opens the door to the sign-in. All rights come from the user. It is not a secret. |
| Secret or service_role key | Only on the server, in the settings of its functions | Ignores all rights. **Never on a PC.** |

StockFlow refuses to start when a secret key is configured on a PC.

Two server functions use the secret key: `admin-users`, which adds users and resets passwords, and `name-sign-in`. `admin-users` first checks that the caller is an Owner.

!!! danger "If the secret key leaks"

    Replace it in the Supabase dashboard at once. Changing passwords does not help, because the key does not need a password.

## Who stands above StockFlow

Anyone with full access to the Supabase project can read and change everything, outside all rules of this guide. Limit that access to one or two trusted people.

## Source and verification

- **Verified** by reading: `config.py` (`assert_client_safe_key`), `infrastructure/supabase_gateway.py`, `supabase/functions/`, and the policies and grants in `supabase/migrations/` (20261217, 20261222, 20270101, 20270111, 20270112, 20270201).
- **Verified** by running: the test that refuses a secret key passed on 29 December 2026.
- **Not verified**: the settings of a real Supabase project.
