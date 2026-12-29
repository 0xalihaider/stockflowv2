# Build the Windows installer. Run in PowerShell from the repo root on a Windows build PC.
# Needs: uv (https://docs.astral.sh/uv/), Inno Setup 6.
#
# The installer connects to the server named in -EnvFile (STOCKFLOW_SUPABASE_URL and
# STOCKFLOW_SUPABASE_PUBLISHABLE_KEY; nothing else from that file is packaged). Branding comes from public/.
#   packaging/windows/build.ps1 -EnvFile .env            # development build
#   packaging/windows/build.ps1 -EnvFile .env.production
param([string]$EnvFile = ".env", [switch]$SkipTests)
$ErrorActionPreference = "Stop"

# Windows PowerShell 5.1 carries on after a failing tool, so every exit code is checked.
function Assert-Ok($step) { if ($LASTEXITCODE -ne 0) { throw "$step failed (exit $LASTEXITCODE)" } }

if ($PSBoundParameters.ContainsKey("EnvFile") -and -not (Test-Path $EnvFile)) { throw "no such file: $EnvFile" }
if (-not $PSBoundParameters.ContainsKey("EnvFile") -and (Test-Path $EnvFile)) {
    throw "say which server this installer is for: -EnvFile .env.production (or -EnvFile .env for a development build)"
}
$iscc = (Get-Command iscc -ErrorAction SilentlyContinue).Source
if (-not $iscc) {
    $iscc = "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe", "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe" |
        Where-Object { Test-Path $_ } | Select-Object -First 1
}
if (-not $iscc) { throw "Inno Setup 6 (iscc.exe) not found" }

uv sync --frozen --group build
Assert-Ok "uv sync"
$version = (uv run python -c "import stockflow; print(stockflow.__version__)").Trim()
Assert-Ok "reading the version"
if (-not $SkipTests) {
    uv run pytest -q
    Assert-Ok "tests"
}

$release = "src\stockflow\release.toml"
Remove-Item $release -ErrorAction SilentlyContinue   # an earlier build's server must never be packaged
try {
    if (Test-Path $EnvFile) {
        # uv splits --env-file at spaces and reads a backslash as an escape
        $envPath = (Resolve-Path $EnvFile).Path.Replace('\', '/').Replace(' ', '\ ')
        uv run --env-file $envPath python tools/release_config.py
        Assert-Ok "connection settings"
        if (-not (Test-Path $release)) {
            throw "$EnvFile does not set STOCKFLOW_SUPABASE_URL and STOCKFLOW_SUPABASE_PUBLISHABLE_KEY"
        }
    }
    else {
        uv run python tools/release_config.py   # CI: variables of the shell, or an offline-only build
        Assert-Ok "connection settings"
        if (-not (Test-Path $release)) { Write-Warning "no server configured: this installer works offline only" }
    }
    uv run pyinstaller packaging/pyinstaller/stockflow.spec --noconfirm --clean
    Assert-Ok "pyinstaller"
}
finally {
    Remove-Item $release -ErrorAction SilentlyContinue   # source runs take their settings from the env file
}
# P14-13: signs when STOCKFLOW_SIGN_PFX (a certificate file) and STOCKFLOW_SIGN_PASSWORD are set
function Sign($file) {
    if ($env:STOCKFLOW_SIGN_PFX) {
        signtool sign /f $env:STOCKFLOW_SIGN_PFX /p $env:STOCKFLOW_SIGN_PASSWORD /fd SHA256 /tr http://timestamp.digicert.com /td SHA256 $file
    }
}
Sign "dist\StockFlow\StockFlow.exe"
& $iscc packaging\windows\StockFlow.iss "/DAppVersion=$version"
Assert-Ok "Inno Setup"
$setup = "packaging\windows\Output\StockFlow-Setup-$version.exe"
if (-not (Test-Path $setup)) { throw "installer was not created: $setup" }
Sign $setup
(Get-FileHash $setup -Algorithm SHA256).Hash + "  " + (Split-Path $setup -Leaf) | Set-Content "$setup.sha256"
Write-Host "Installer: $setup"
Write-Host "Now test it on a clean Windows VM (RELEASE_CHECKLIST.md)."
