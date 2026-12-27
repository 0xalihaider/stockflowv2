#!/bin/sh
# ./docs.sh         start at http://localhost:8000 (Ctrl+C stops it)
# ./docs.sh build   build into site/ and check it
set -e
unset VIRTUAL_ENV
cd "$(dirname "$0")"
uv run python sync.py
if [ "$1" = build ]; then
  uv run zensical build --clean -f ../build/docs-site/zensical.toml
  uv run python check.py
else
  uv run zensical serve -o -f ../build/docs-site/zensical.toml
fi
