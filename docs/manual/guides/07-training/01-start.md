# 1. Start the Training Copy

On this page you open an empty StockFlow in its own folder.

## Start it (Windows PowerShell)

1. Open PowerShell in the StockFlow source folder. This is the folder that holds `pyproject.toml`.
2. Copy these lines, paste them and press Enter:

```powershell
$env:STOCKFLOW_HOME = "$HOME\stockflow-training"
$env:STOCKFLOW_DEV_ROLE = "owner"
Remove-Item Env:STOCKFLOW_SUPABASE_URL, Env:STOCKFLOW_SUPABASE_PUBLISHABLE_KEY -ErrorAction SilentlyContinue
uv run stockflow --paths
```

3. Read the answer. Every line must contain `stockflow-training`. If one line shows another folder, stop: the first line was not run in this window.
4. Start the program:

```powershell
uv run stockflow
```

The program opens on the Dashboard, without a sign-in. The bottom right corner says `Owner | Role: owner`.

| Line | What it does |
| --- | --- |
| `STOCKFLOW_HOME` | All data, settings and logs go in this folder and nowhere else |
| `STOCKFLOW_DEV_ROLE` | Opens the screens as this role without a sign-in. You can use `owner`, `manager`, `accountant` or `viewer` |
| `Remove-Item Env:...` | Makes sure that no server is used |

!!! warning "Use the same window"
    These settings live only in this PowerShell window. In a new window, type them again **before** you start the program. Without the first line the program opens its normal data folder.

!!! warning "Do not add `--env-file .env`"
    That would connect the training copy to a server.

## Stop and continue later

Close the program window. To continue, run the lines of "Start it" again. Your entries are still there.

## Start again from zero

Close the program first. Then remove the training folder and start again:

```powershell
$training = "$HOME\stockflow-training"
Remove-Item -Recurse -Force $training
```

!!! warning "Check the folder name"
    This deletes the folder for good. It must be the training folder, never a folder with real data. If you are not sure, do not delete anything: choose a new name in `STOCKFLOW_HOME`, for example `stockflow-training-2`. An empty folder is a new factory.

## How to read the tables

Every exercise has a table with **every** field of the form, in the order of the screen.

| The table says | You do |
| --- | --- |
| `text like this` | Type it, or choose it in the list |
| leave empty | Do nothing |
| leave `Own` | The program already shows this value. Do not change it |
| nothing: the program fills `4,788` | Look at it. It must be the same |
| leave empty: the program fills it | The program puts the value in when you save |
| tick the box | Click the small box |
| closed group: click it to open | The fields are hidden under a heading. Click the heading |

Marks next to a field name:

- **required** (a red star on the screen): you cannot save without it.
- **Auto**: the program fills it. You may type another value.
- **Optional**, or a small note such as *for cheques*: needed only then.

Three more habits:

- **Dates.** A new form shows today. The course happens in November 2026, so change the date first in every entry.
- **Numbers.** Entry numbers such as `BE-0001` count up. They match the course only if you do each exercise once and in order.
- **Questions.** Sometimes the program asks **Save anyway?** and tells you why. The course says when this happens. If it asks at another moment, choose **No** and compare the form with the table.

## The four books

After each exercise a small table shows what the program recorded. There are four books:

| Book | It answers | Plus means |
| --- | --- | --- |
| Stock | How much is where | More goods in that place |
| Party Ledger | Who owes whom | **Debit**: the party owes you more. **Credit**: you owe the party more |
| Cash and Bank Book | How much money you have | **In**: money came. **Out**: money left |
| Worker Ledger (khata) | What you owe each worker | The worker earned. Minus: the worker got money |

In the course, a party balance with a minus sign means **you owe them**.

## What you cannot do without a server

The training copy has no server and nobody is signed in. These things cannot be practised in it:

- Sign in, sign out, change a password, offline sign-in.
- Add users, or give a user a role. The pages **Users** and **Roles and Permissions** need a server.
- Sync: upload, download, a second PC, and the Sync Conflicts screen. All entries stay "Not yet synced".
- Approvals, for example of a large expense or a large advance. The amounts of the course are below the limits.
- The Integrity Check on the server. The check on this PC works.

To see what another role sees, close the program, set `$env:STOCKFLOW_DEV_ROLE = "viewer"` and start it again. Set it back to `owner` for the course.

The program that is installed with the installer ignores `STOCKFLOW_DEV_ROLE`. With it, a trainer must give you a user on a separate **training** server. Never train on the server of the real factory.

## Next

Go to [2. Set up the factory](02-setup.md).

## Source and verification

- `src/stockflow/config.py`, `AppPaths.default`: `STOCKFLOW_HOME` holds `data`, `config` and `logs`.
- `src/stockflow/app.py`, `dev_session` and the option `--paths`.
- **Verified**: `uv run stockflow --paths` and `--check-books` were run with `STOCKFLOW_HOME` set to a new folder and no server. **Not verified**: the PowerShell lines typed by a person, and the window opened with `uv run stockflow`; the course itself was run with the same window class and the same owner session.
