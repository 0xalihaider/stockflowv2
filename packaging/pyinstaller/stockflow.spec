# PyInstaller spec for StockFlow (onedir: fast start, no temp extraction, friendlier to antivirus).
# Build:  uv run --group build pyinstaller packaging/pyinstaller/stockflow.spec --noconfirm
# Output: dist/StockFlow/StockFlow(.exe)  -> wrapped by the Inno Setup script on Windows.
# PyInstaller is not a cross-compiler: build the Windows app on Windows, the Linux app on Linux.
from pathlib import Path

ROOT = Path(SPECPATH).resolve().parents[1]
SRC = ROOT / "src"
RELEASE = SRC / "stockflow" / "release.toml"  # written by tools/release_config.py, never committed
VERSION = next(
    line.split('"')[1] for line in (SRC / "stockflow" / "__init__.py").read_text().splitlines() if "__version__" in line
)
ICON = ROOT / "packaging" / "windows" / "stockflow.ico"


def version_file():
    """The Windows version resource, so the exe shows the same version as the installer."""
    parts = tuple(int(x) for x in VERSION.split(".")) + (0,)
    target = ROOT / "build" / "version_info.txt"
    target.parent.mkdir(exist_ok=True)
    target.write_text(
        f"VSVersionInfo(ffi=FixedFileInfo(filevers={parts}, prodvers={parts}), kids=[StringFileInfo([StringTable("
        f"'040904B0', [StringStruct('ProductName', 'StockFlow'), StringStruct('FileVersion', '{VERSION}'), "
        f"StringStruct('ProductVersion', '{VERSION}')])]), VarFileInfo([VarStruct('Translation', [1033, 1200])])])"
    )
    return str(target)

a = Analysis(
    [str(SRC / "stockflow" / "__main__.py")],
    pathex=[str(SRC)],
    datas=[(str(SRC / "stockflow" / "infrastructure" / "db" / "migrations"), "stockflow/infrastructure/db/migrations"), (str(ROOT / "public"), "public")]
    + ([(str(RELEASE), "stockflow")] if RELEASE.exists() else []),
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
    icon=str(ICON) if ICON.exists() else None,
    version=version_file(),
)
coll = COLLECT(exe, a.binaries, a.datas, name="StockFlow")
