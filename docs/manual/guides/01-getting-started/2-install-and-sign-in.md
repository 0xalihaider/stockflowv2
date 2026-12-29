# Install and sign in

This page is for the person who sits at the PC. Setting up the server and building the installer is described in
[Deployment](../deployment/index.md).

## Before you start

- A PC with 64-bit Windows 10 or later.
- The file `StockFlow-Setup-<version>.exe` from the person who looks after StockFlow in your factory.
- Your user name or email, and the temporary password that the Owner gave you.
- Internet for the first sign-in.

## Install

1. Close StockFlow if an older version is open.
2. Double-click the setup file.
3. The setup may ask whether to install only for you or for all users. "Only for me" needs no administrator password.
4. Tick **Create a desktop shortcut** if you want one. It is not ticked by default.
5. Press **Install**, then leave **Start StockFlow** ticked and press **Finish**.

!!! warning "Windows may show a blue warning"
    The present installer has no code-signing certificate, so Windows may say that the publisher is unknown. Only continue if
    you received the file from a person you trust.

**Upgrading** is the same: run the newer setup file. Your records are not stored in the program folder, and the
installer does not touch them. When the new version starts, it updates your local database itself, after taking a backup.

## First start and sign-in

1. Start StockFlow. The sign-in window opens and says "The first sign-in on this PC needs internet."
2. Type your **User name or email** and your **Password**. Press **Sign in**.
3. If the Owner gave you a temporary password, a second window asks for your own. Type the new password twice and press
   **Change password**. You cannot go further until this is done.
4. The main window opens. StockFlow starts to download the factory's records in the background. Lists can be short
   until the first download has ended.

The first time an **Owner** signs in online, one more window opens: **Choose what each role may do**. It has eight
tick boxes, for example "A Manager may record payments and receipts". Everything left unticked stays off. All of it can be
changed later in [Roles and Permissions](../../admin/12-2-roles-and-permissions.md). The window returns at the next
sign-in until it has been saved.

## Signing in without internet

After one successful online sign-in, the same person can sign in on the same PC without internet.

- It works for a limited number of days. The setting starts at 3 days.
- Your password is not stored. Only a scrambled check value is kept, in the safe store of the operating system.
- After 5 wrong attempts the PC refuses that person for 15 minutes.
- While you have not changed a temporary password, offline sign-in is not available to you.

See [Offline and sync](../offline-sync/index.md) for what happens to your entries.

## Messages at start and sign-in

| Message | Meaning | What to do |
| --- | --- | --- |
| No server is configured on this PC. Add supabase_url and the publishable key. | The program was installed without its server settings. | Ask the person who installed it. |
| Enter your user name and password | One of the two is empty. | Fill in both. |
| No internet. The first sign-in on this PC needs internet. | You have never signed in here online. | Connect to the internet once. |
| Offline sign-in ran out after 3 days. Connect to the internet to sign in. | Too long without a connection. | Sign in online once. |
| Too many attempts. Wait a few minutes and try again. | Five wrong passwords. | Wait 15 minutes, or sign in online. |
| No internet, and this PC's date is earlier than the last sign-in. Correct the date. | The PC clock is wrong. | Correct the Windows date. |
| This user is inactive. Ask the Owner. | The Owner has deactivated you. | Speak to the Owner. |
| This sign-in has no StockFlow user. Ask the Owner to add you. | The email exists, but not as a StockFlow user. | The Owner adds you under [Users](../../admin/12-1-users.md). |
| StockFlow is already open on this PC. | Only one copy may run on one set of records. | Use the window that is already open. |
| StockFlow cannot open its database and has changed nothing. | The local file is damaged. | Do not delete anything. See [Backup and restore](../backup-restore/index.md). |

## Signing out

Press **Sign out** at the bottom right. Closing the window ends the program. Neither loses entries: saved entries that
have not been sent wait on the PC. They are sent when **the person who made them** next signs in there with internet.

!!! warning "Uninstalling"
    The uninstaller keeps your records unless you answer Yes twice. If entries have not been uploaded, it says how many.
    In that case choose No, open StockFlow and let it upload them first.

## Source and verification

- **Verified** (source read): `packaging/windows/StockFlow.iss`; `src/stockflow/app.py` (`run`, `startup_failure`);
  `src/stockflow/ui/sign_in.py`, `change_password.py`, `setup_dialog.py`, `controller.py`;
  `src/stockflow/services/auth_service.py`, `offline_login.py`; `offline_login_days` in
  `src/stockflow/domain/settings.py`.
- **Not verified**: installing on a clean PC, and signing in to a real server. Neither was done for this guide.
- **Inferred**: the exact Windows warning for an unsigned installer.
