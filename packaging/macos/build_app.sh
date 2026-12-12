#!/bin/bash
# Build "dist/Lumo Lift.app" for the Mac this script runs on.
set -euo pipefail

project_root="$(cd "$(dirname "$0")/../.." && pwd)"
venv_python="$project_root/.venv/bin/python"

if [ ! -x "$venv_python" ]; then
    echo "Run python/run.sh once first to create .venv." >&2
    exit 1
fi

if ! "$venv_python" -c 'import tkinter' >/dev/null 2>&1; then
    echo "This Python has no tkinter. See the macOS section of APP.md." >&2
    exit 1
fi

if ! "$venv_python" -c 'import PyInstaller' >/dev/null 2>&1; then
    "$venv_python" -m pip install 'pyinstaller>=6,<7'
fi

"$venv_python" -m PyInstaller --noconfirm --clean \
    --distpath "$project_root/dist" \
    --workpath "$project_root/build" \
    "$project_root/packaging/macos/lumolift.spec"

echo "Built: $project_root/dist/Lumo Lift.app"
