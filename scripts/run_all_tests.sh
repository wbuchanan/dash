#!/bin/sh
# Run the batch-end test suite -- pytest's default tier under the
# Stata's Python, then the notebook tier (make test-notebook: one
# process under .venv-notebook's Python, WP-51) less its front-end check,
# beside the certification scripts' default tier -- never using more than
# DASH_MAX_WORKERS (12, this machine's cores; 8 until 27nov2026) processes
# at once.  Since 22nov2026, when it took
# 1,255 s against the five-minute target, the batch tier (make test-batch:
# test_mode_parity.py and the files marked batch),
# test_notebook_frontends.py (one module fixture of about 87 s:
# JupyterLab's and Notebook 7's front-end check) and the closed work
# packages' truth scripts (make cert-release) run at release (make
# release), not here.  Workers: PYTEST_WORKERS pytest workers (default 12),
# then DASH_CERT_SESSIONS Stata sessions (default 8 since 11nov2026; 3
# before, 717 s against 353 s) with the notebook tier's one process beside
# them (27nov2026, on the maintainer's ruling, when the suite took 464 s
# against the five-minute rule: measured that day, 12 pytest workers held
# 16 GB at their peak and left 46 GB free, the Python leg took 154 s
# against 161 s on 8, and the notebook tier beside the sessions took 53 s
# against 43 s alone without slowing them).
# pytest and the sessions run one after the other: run side by side (measured 07oct2026, 6 + 2
# workers) pytest's serve tests and the certification scripts that serve on
# fixed ports fought over ports and CPU, and seven serve tests failed; again
# on 11nov2026 (7 + 5) six serve tests timed out, and the run took 900 s
# against about 930 s one after the other -- the machine is busy on every
# core either way.  The notebook tier serves nothing on a fixed port and
# is one process, so it shares the sessions' time.  The run fails if any of the three legs failed.
# Their logs are kept in a fresh folder under TMPDIR, named at the end.
# pytest lists every test phase of a second or more, writes every test's
# time to pytest_timing.json (test/suite_timing.py), and
# scripts/gate_timing.py ranks them, with each cert script's wall time, in
# timing.txt.  DRY_RUN=1 prints the three commands and runs nothing.  The release tier
# (make test-release) is not part of it.
set -u
REPO="$(cd "$(dirname "$0")/.." && pwd)"
PYTHON="${PYTHON:-/Users/billy/anaconda3/bin/python}"
base="${DASH_BASELINE:-stata}"
max="${DASH_MAX_WORKERS:-12}"
pw="${PYTEST_WORKERS:-12}"
cs="${DASH_CERT_SESSIONS:-8}"
for v in "$max" "$pw" "$cs"; do
    case "$v" in
        ''|*[!0-9]*) echo "run_all_tests: worker counts must be whole numbers"; exit 2 ;;
    esac
done
if [ "$pw" -lt 1 ] || [ "$cs" -lt 1 ] || [ "$cs" -gt 8 ]; then
    echo "run_all_tests: PYTEST_WORKERS must be at least 1 and DASH_CERT_SESSIONS 1 to 8"
    exit 2
fi
# The notebook tier's one process runs beside the sessions.
if [ "$pw" -gt "$max" ] || [ $(( cs + 1 )) -gt "$max" ]; then
    echo "run_all_tests: $pw pytest workers, or $cs Stata sessions and the notebook tier, exceed $max workers"
    exit 2
fi
durs="--durations=0 --durations-min=1"
# The notebook tier's files left to make test-notebook and make release.
nb_release_only="--ignore=test/test_notebook_frontends.py"
pytest_cmd="DASH_SUITE_TIMING=<log folder>/pytest_timing.json DASH_STRICT=1 DASH_BASELINE=$base DASH_TEST_TIER=default FULL_SUITE_RERUN=1 $PYTHON -m pytest test/ -q -p no:cacheprovider -n $pw $durs"
cert_cmd="DASH_CERT_SESSIONS=$cs sh scripts/run_cert_suite.sh"
nb_cmd="make test-notebook PYTHON=$PYTHON PYTEST_ARGS=\"$durs $nb_release_only\""
if [ "${DRY_RUN:-}" = 1 ]; then
    echo "pytest: $pytest_cmd"
    echo "notebook: $nb_cmd"
    echo "cert:   $cert_cmd"
    exit 0
fi
# Earlier runs' logs (and the cert suite's working folders, about 1.4 GB
# each) are kept for reading, then swept once they are a day old.
find "${TMPDIR:-/tmp}" -maxdepth 1 \( -name 'dash_all_tests.*' -o -name 'dash_cert.*' \) \
    -type d -mtime +0 -exec rm -rf {} + 2>/dev/null
out="$(mktemp -d "${TMPDIR:-/tmp}/dash_all_tests.XXXXXX")" || exit 1
cd "$REPO" || exit 2
start=$(date +%s)
t0=$(date +%s)
DASH_SUITE_TIMING="$out/pytest_timing.json" DASH_STRICT=1 DASH_BASELINE="$base" DASH_TEST_TIER=default FULL_SUITE_RERUN=1 "$PYTHON" -m pytest test/ -q -p no:cacheprovider -n "$pw" $durs > "$out/pytest.log" 2>&1
echo "rc=$? wall=$(( $(date +%s) - t0 ))" > "$out/pytest.rc"
# WP-51 (PD-51.9): the notebook tier, in one process, beside the
# certification sessions (27nov2026).
# Its slow test phases are listed too, for gate_timing.py (WP-51 Q-5).
(
    t0=$(date +%s)
    make -C "$REPO" test-notebook PYTHON="$PYTHON" PYTEST_ARGS="$durs $nb_release_only" > "$out/notebook.log" 2>&1
    echo "rc=$? wall=$(( $(date +%s) - t0 ))" > "$out/notebook.rc"
) &
nb_pid=$!
t0=$(date +%s)
DASH_CERT_SESSIONS="$cs" PYTHON="$PYTHON" sh scripts/run_cert_suite.sh > "$out/cert.log" 2>&1
echo "rc=$? wall=$(( $(date +%s) - t0 ))" > "$out/cert.rc"
wait "$nb_pid"
total=$(( $(date +%s) - start ))
# Where the time went (22oct2026): pytest's slow tests and each cert
# script's wall time, ranked, in $out/timing.txt.
"$PYTHON" scripts/gate_timing.py "$out" > /dev/null 2>&1
prc=$(sed -n 's/^rc=\([0-9]*\).*/\1/p' "$out/pytest.rc")
nrc=$(sed -n 's/^rc=\([0-9]*\).*/\1/p' "$out/notebook.rc")
crc=$(sed -n 's/^rc=\([0-9]*\).*/\1/p' "$out/cert.rc")
echo "pytest ($pw workers): $(tail -1 "$out/pytest.log" | tr -d '=') [$(cat "$out/pytest.rc")]"
echo "notebook (1 process, beside cert): $(tail -1 "$out/notebook.log" | tr -d '=') [$(cat "$out/notebook.rc")]"
echo "cert ($cs sessions): $(grep -E '^verdict' "$out/cert.log" | tail -1) [$(cat "$out/cert.rc")]"
echo "whole suite: ${total} s wall, at most $max workers at once; logs in $out"
[ -f "$out/timing.txt" ] && echo "timing: $out/timing.txt"
[ "$prc" = 0 ] && [ "$nrc" = 0 ] && [ "$crc" = 0 ]
