@echo off
rem Start the StockFlow documentation at http://localhost:8000  (Ctrl+C stops it)
setlocal
set VIRTUAL_ENV=
cd /d "%~dp0"
uv run python sync.py || exit /b 1
if "%1"=="build" (
  uv run zensical build --clean -f ..\build\docs-site\zensical.toml || exit /b 1
  uv run python check.py
) else (
  uv run zensical serve -o -f ..\build\docs-site\zensical.toml
)
