# Build the Windows installer. Run in PowerShell from the repo root on a Windows build PC.
# Needs: uv (https://docs.astral.sh/uv/), Inno Setup 6 (iscc.exe on PATH).
$ErrorActionPreference = "Stop"
$PSNativeCommandUseErrorActionPreference = $true   # PowerShell 7.3+: a failing tool stops the build
$version = (uv run python -c "import stockflow; print(stockflow.__version__)").Trim()
uv sync --frozen --group build
uv run pytest -q
uv run pyinstaller packaging/pyinstaller/stockflow.spec --noconfirm --clean
iscc packaging\windows\StockFlow.iss "/DAppVersion=$version"
$setup = "packaging\windows\Output\StockFlow-Setup-$version.exe"
if (-not (Test-Path $setup)) { throw "installer was not created: $setup" }
Write-Host "Installer: $setup"
Write-Host "Now test it on a clean Windows VM (RELEASE_CHECKLIST.md)."
