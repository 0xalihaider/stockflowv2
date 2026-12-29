# Screen tour

![The main window with the Dashboard open](screenshots/dashboard_0.png)

The main window has three parts.

| Part | Where | What it does |
| --- | --- | --- |
| Menu | Left | Modules, and the screens inside them. The factory or program name is above it. |
| Page | Middle and right | The screen you opened. |
| Status bar | Bottom | Connection, waiting entries, your name, and **Sign out** |

## The menu

- Click a module to open it. Its first screen is shown at once.
- Click a screen name to open that screen.
- You see only the screens that your role allows and that are switched on.
- A change to your permissions or to the feature switches changes the menu at your **next sign-in**.

## The status bar

The left side looks like this: `Online | Not yet synced: 0`.

| Text | Meaning |
| --- | --- |
| **Online** | The server answered at the last sync. |
| **Offline** | The server cannot be reached. Keep working. |
| **Local only** | No server is configured for this program. |
| **Not yet synced: 4** | Four saves are on this PC and not yet on the server. |
| **Needs attention: 1 rejected, 0 conflicts** | The server refused one entry. The Owner must settle it. |
| Your name and role | Who is signed in. "Offline sign-in" is added when you signed in without internet. |

The Owner can also see these two buttons. Each appears only when there is something to do.

- **Approvals (2)**: two entries wait for a decision. The Dashboard has a card for them too. See
  [Record statuses](../business-process/record-statuses.md).
- **Sync conflicts (1)**: one entry was refused or clashed with another PC. See [Offline and sync](../offline-sync/index.md).

## The usual shape of a screen

Most entry and master screens have two sides.

- **Left**: the list of saved records.
- **Right**: the form, to add a new one or change the chosen one.

A third panel, **Quality information**, appears beside entry forms once the cloth quality is known. On a narrow window
the parts are placed under each other. If your role can only look, the form is not shown.

![Bora Entry: the list on the left and the form on the right](screenshots/bora_entry_data.png)

!!! note "Screenshots can look slightly different"
    Some pictures were taken before the forms were divided into headed sections. The fields are the same.

Other screens have their own shape: the [Dashboard](../../dashboard/3-1-dashboard.md) has cards, the
[Loom Status Board](../../operations/4-9-loom-status-board.md) has one tile per loom, and stock screens and reports are
one large table.

![The Loom Status Board: one tile for each loom](screenshots/loom_status_data.png)

## Source and verification

- **Verified** (source read): `src/stockflow/ui/main_window.py`, `src/stockflow/ui/pages/document_page.py`,
  `src/stockflow/ui/pages/master_page.py`.
- **Not verified**: the present look of every screen. The pictures come from the existing manual.
