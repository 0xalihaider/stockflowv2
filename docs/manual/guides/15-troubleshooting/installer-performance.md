# Installer and speed

## Windows protected your PC

- **Symptom:** a blue SmartScreen window when the installer starts.
- **Cause:** the installer has no paid signature.
- **Diagnose:** compare the checksum with the one you were given: `Get-FileHash <file> -Algorithm SHA256`.
- **Safe repair:** if it is the same, **More info > Run anyway**.
- **Do not:** go on if the checksum differs or nobody gave you one. Do not switch SmartScreen or the antivirus off.
- **Who:** the technical person.

## The installer says StockFlow is running

- **Cause:** the installer waits until the program is closed, so that no file is in use.
- **Safe repair:** close StockFlow in every Windows account on this PC, then press **Retry**. If no window is visible, restart
  Windows.
- **Do not:** end it in Task Manager while something is being saved.

## The new installer connected the PC to another server

- **Symptoms:** lists are empty; sign-in fails for everybody; the start message about "another server".
- **Cause:** an installer made for another server was run. Development, test and production installers can have the **same
  file name**, and the build script's installer always replaces the real program.
- **Diagnose:** look at `server=` in the log, or at
  `%LOCALAPPDATA%\Programs\StockFlow\_internal\stockflow\release.toml`.
- **Safe repair:**
    1. Do not enter anything. Close the program.
    2. Copy `%LOCALAPPDATA%\StockFlow` to another disk.
    3. If the wrong program was **not started**, install the right installer of the same version as before.
    4. If it **was started**, compare versions. The database may have been upgraded; then an older program refuses it. Install
       the right server's installer of the newer version, or [roll back](../deployment/upgrade-rollback-uninstall.md).
- **Do not:** uninstall with deleting data, or install an older version directly over a newer one.
- **Who:** the technical person.

## Installation fails or the program is incomplete

- **Causes:** full disk, antivirus removed a file, the file was damaged in the download.
- **Safe repair:** check the checksum, free some space, look at the antivirus history, and run the same installer again. Data is
  not touched.

## The program is slow

First find out **what** is slow.

| What | Known behaviour | What helps |
| --- | --- | --- |
| First opening of Opening Stock or Grey Cloth Stock | 2 to 3 seconds with 5,000 entries, once after each start | Wait; do not click again |
| Many screens open for a long time | Each opened page stays in memory: over 500 MB after opening every page in a test with 5,000 entries | Close and start the program at midday; more memory in the PC |
| Everything, on one PC only | Other programs, a full or failing disk, antivirus | Task Manager: look at memory and disk. Keep some free disk space. Test the disk |
| Everything, on every PC | More data than was tested | Support, with numbers: how many entries, which screen, how many seconds |
| Photos | Slow internet | Upload runs in the background; go on working |
| Long lists | The stock lists read much data at once | Use a filter or a shorter period in reports |

- **Do not:** delete old entries or the database to make it faster. Do not move the database to a network drive.
- **What was measured:** 5,000 entries on a developer's PC. Nothing was measured on factory PCs (**Not verified**).

## The window freezes

- **Safe repair:** wait two minutes. If it stays, end StockFlow in Task Manager and start it again. A save is all or nothing: an
  entry is either complete in the list or not there. **Check the list** before you enter it again.
- **Who:** support, with the time, the screen and the log.

## Source and verification

- `packaging/windows/StockFlow.iss` (`AppMutex`, `AppId`), `packaging/windows/build.ps1`, `src/stockflow/app.py`
- `src/stockflow/infrastructure/db/connection.py`: `transaction`
- Measurements: `docs/qa/Final_Verification_2026-12-29.md`, reported there and not repeated
