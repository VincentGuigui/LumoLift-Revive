#!/bin/bash
# macOS counterpart to run.ps1: set up .venv if needed, then start the app.
set -euo pipefail

project_root="$(cd "$(dirname "$0")/.." && pwd)"
venv_python="$project_root/.venv/bin/python"

new_enough() {
    "$1" -c 'import sys; sys.exit(sys.version_info < (3, 10))' >/dev/null 2>&1
}

has_tkinter() {
    "$1" -c 'import tkinter' >/dev/null 2>&1
}

if [ ! -x "$venv_python" ]; then
    # Prefer a Python that already has tkinter; otherwise take any 3.10+.
    chosen=""
    for candidate in python3 python3.14 python3.13 python3.12 python3.11 python3.10; do
        command -v "$candidate" >/dev/null 2>&1 || continue
        new_enough "$candidate" || continue
        if has_tkinter "$candidate"; then
            chosen="$candidate"
            break
        fi
        chosen="${chosen:-$candidate}"
    done
    if [ -z "$chosen" ]; then
        echo "Python 3.10 or newer was not found. Install it from https://www.python.org/downloads/" >&2
        exit 1
    fi
    "$chosen" -m venv "$project_root/.venv"
fi

if ! new_enough "$venv_python"; then
    echo "$project_root/.venv needs Python 3.10 or newer. Remove .venv and run this again." >&2
    exit 1
fi

# -I keeps the current folder off the import path, so only an installed package counts.
if ! "$venv_python" -I -c 'import bleak, lumolift' >/dev/null 2>&1; then
    "$venv_python" -m pip install -e "$project_root"
fi

if ! has_tkinter "$venv_python"; then
    version="$("$venv_python" -c 'import sys; print("%d.%d" % sys.version_info[:2])')"
    echo "This Python has no tkinter. With Homebrew Python run: brew install python-tk@$version" >&2
    echo "Or install Python from https://www.python.org/downloads/, remove .venv and run this again." >&2
    exit 1
fi

exec "$venv_python" -m lumolift
