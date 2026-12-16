#!/usr/bin/env bash
# Build the Linux app folder (dist/StockFlow) and a tarball. Build on the OLDEST distro you support (glibc).
set -euo pipefail
cd "$(dirname "$0")/../.."
version=$(uv run python -c "import stockflow; print(stockflow.__version__)")
uv sync --frozen --group build
QT_QPA_PLATFORM=offscreen uv run pytest -q
uv run pyinstaller packaging/pyinstaller/stockflow.spec --noconfirm --clean
tar -C dist -czf "dist/StockFlow-${version}-linux-x86_64.tar.gz" StockFlow
echo "Built dist/StockFlow-${version}-linux-x86_64.tar.gz"
