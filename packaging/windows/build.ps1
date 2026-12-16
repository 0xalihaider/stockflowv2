# Build the Windows installer. Run in PowerShell from the repo root on a Windows build PC.
# Needs: uv (https://docs.astral.sh/uv/), Inno Setup 6 (iscc.exe on PATH).
$ErrorActionPreference = "Stop"
$version = (uv run python -c "import stockflow; print(stockflow.__version__)").Trim()
uv sync --frozen --group build
uv run pytest -q
uv run pyinstaller packaging/pyinstaller/stockflow.spec --noconfirm --clean
iscc packaging\windows\StockFlow.iss "/DAppVersion=$version"
Write-Host "Installer: packaging\windows\Output\StockFlow-Setup-$version.exe"
Write-Host "Now test it on a clean Windows VM (RELEASE_CHECKLIST.md)."
