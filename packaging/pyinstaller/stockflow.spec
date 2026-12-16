# PyInstaller spec for StockFlow (onedir: fast start, no temp extraction, friendlier to antivirus).
# Build:  uv run --group build pyinstaller packaging/pyinstaller/stockflow.spec --noconfirm
# Output: dist/StockFlow/StockFlow(.exe)  -> wrapped by the Inno Setup script on Windows.
# PyInstaller is not a cross-compiler: build the Windows app on Windows, the Linux app on Linux.
from pathlib import Path

ROOT = Path(SPECPATH).resolve().parents[1]
SRC = ROOT / "src"

a = Analysis(
    [str(SRC / "stockflow" / "__main__.py")],
    pathex=[str(SRC)],
    datas=[(str(SRC / "stockflow" / "infrastructure" / "db" / "migrations"), "stockflow/infrastructure/db/migrations")],
    hiddenimports=["keyring.backends.Windows", "keyring.backends.SecretService"],
    excludes=["tkinter", "mypy", "pytest", "ruff", "pytestqt", "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "PySide6.Qt3DCore",
              "PySide6.QtQuick", "PySide6.QtQml", "PySide6.QtMultimedia"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="StockFlow",
    console=False,          # windowed app; logs go to the per-user log folder
    icon=None,              # set to packaging/windows/stockflow.ico when the icon exists
    version=None,           # optional Windows version resource file
)
coll = COLLECT(exe, a.binaries, a.datas, name="StockFlow")
