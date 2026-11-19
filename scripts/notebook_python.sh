#!/bin/sh
# scripts/notebook_python.sh [<python>]: name the Python the notebook tier
# runs under, or refuse (WP-51 PD-51.9).  make test-notebook runs the tests
# marked notebook and notebook_e2e under the project's .venv-notebook,
# built on Stata's Python (/opt/anaconda3/bin) with
#   /opt/anaconda3/bin/python3 -m venv --system-site-packages --without-pip .venv-notebook
# <python> defaults to this checkout's .venv-notebook/bin/python; a worktree,
# which has no .venv-notebook, names the main checkout's (NB_PY=<path>).
# A missing environment, a folder that is no venv, and a venv built on
# another Python are refused on stderr with exit 2, each naming the folder
# and the command that builds it; else the Python is printed on stdout.
set -u
REPO="$(cd "$(dirname "$0")/.." && pwd)"
py="${1:-$REPO/.venv-notebook/bin/python}"
venv="$(dirname "$(dirname "$py")")"
want="/opt/anaconda3/bin"
build="/opt/anaconda3/bin/python3 -m venv --system-site-packages --without-pip"
if [ ! -x "$py" ]; then
    echo "make test-notebook: $py is missing; build it with $build $venv" >&2
    exit 2
fi
if [ ! -f "$venv/pyvenv.cfg" ]; then
    echo "make test-notebook: $venv/pyvenv.cfg is missing, so $venv is not a venv; rebuild it with $build --clear $venv" >&2
    exit 2
fi
home="$(sed -n 's/^home[[:space:]]*=[[:space:]]*//p' "$venv/pyvenv.cfg" | head -1)"
if [ "$home" != "$want" ]; then
    echo "make test-notebook: $venv is built on ${home:-an unknown Python}, not $want (Stata's Python); rebuild it with $build --clear $venv" >&2
    exit 2
fi
printf '%s\n' "$py"
