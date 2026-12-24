#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
if command -v uv >/dev/null 2>&1; then
    runner=uv
elif [ -x /tmp/toptest-tools/bin/uv ] && [ -O /tmp/toptest-tools ]; then
    runner=/tmp/toptest-tools/bin/uv
else
    python3 -m venv .venv
    .venv/bin/python -m pip install uv
    runner=.venv/bin/uv
fi
exec "$runner" run --python 3.12 --with-requirements requirements.txt python main.py
