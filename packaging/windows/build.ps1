# Build the Windows installer. Run in PowerShell from the repo root on a Windows build PC.
# Needs: uv (https://docs.astral.sh/uv/), Inno Setup 6 (iscc.exe on PATH).
$ErrorActionPreference = "Stop"
$PSNativeCommandUseErrorActionPreference = $true   # PowerShell 7.3+: a failing tool stops the build
$version = (uv run python -c "import stockflow; print(stockflow.__version__)").Trim()
uv sync --frozen --group build
uv run pytest -q
uv run python tools/release_config.py
uv run pyinstaller packaging/pyinstaller/stockflow.spec --noconfirm --clean
# P14-13: signs when STOCKFLOW_SIGN_PFX (a certificate file) and STOCKFLOW_SIGN_PASSWORD are set
function Sign($file) {
    if ($env:STOCKFLOW_SIGN_PFX) {
        signtool sign /f $env:STOCKFLOW_SIGN_PFX /p $env:STOCKFLOW_SIGN_PASSWORD /fd SHA256 /tr http://timestamp.digicert.com /td SHA256 $file
    }
}
Sign "dist\StockFlow\StockFlow.exe"
iscc packaging\windows\StockFlow.iss "/DAppVersion=$version"
$setup = "packaging\windows\Output\StockFlow-Setup-$version.exe"
if (-not (Test-Path $setup)) { throw "installer was not created: $setup" }
Sign $setup
(Get-FileHash $setup -Algorithm SHA256).Hash + "  " + (Split-Path $setup -Leaf) | Set-Content "$setup.sha256"
Write-Host "Installer: $setup"
Write-Host "Now test it on a clean Windows VM (RELEASE_CHECKLIST.md)."
