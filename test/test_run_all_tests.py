"""scripts/run_all_tests.sh: the whole default suite on at most 12 workers."""

import os
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "scripts", "run_all_tests.sh")


def _dry(**env):
    e = dict(os.environ, DRY_RUN="1")
    for k in ("PYTEST_WORKERS", "DASH_CERT_SESSIONS", "DASH_MAX_WORKERS"):
        e.pop(k, None)
    e.update(env)
    return subprocess.run(["sh", SCRIPT], env=e, capture_output=True,
                          text=True, timeout=30)


class TestTheWorkerBudget:
    def test_the_default_is_twelve_pytest_workers_then_eight_sessions(self):
        # Eight sessions since 11nov2026 (the shard table turns the split
        # scripts' parts so that eight finish together).  Twelve pytest
        # workers since 27nov2026 (the maintainer's ruling; the suite took
        # 464 s against five minutes).
        # old -> new: "-n 8" -> "-n 12"
        r = _dry()
        assert r.returncode == 0, r.stdout + r.stderr
        assert "-n 12" in r.stdout
        assert "DASH_CERT_SESSIONS=8" in r.stdout
        # Flipped (22nov2026, the suite took 1,255 s against five
        # minutes): the batch tier (test_mode_parity.py and the files
        # test_test_tiers.py lists) is make test-batch's and make
        # release's; the pytest leg runs the default tier, whatever the
        # caller's DASH_TEST_TIER.
        # old -> new: "DASH_TEST_TIER=batch" -> "DASH_TEST_TIER=default"
        assert "DASH_TEST_TIER=default" in r.stdout
        assert "DASH_TEST_TIER=batch" not in _dry(
            DASH_TEST_TIER="batch").stdout

    def test_more_than_twelve_pytest_workers_is_refused_and_runs_nothing(self):
        r = _dry(PYTEST_WORKERS="13")
        assert r.returncode == 2
        assert "exceed 12 workers" in r.stdout
        assert "pytest:" not in r.stdout

    def test_twelve_exactly_is_allowed(self):
        r = _dry(PYTEST_WORKERS="12", DASH_CERT_SESSIONS="8")
        assert r.returncode == 0 and "-n 12" in r.stdout

    def test_the_notebook_process_counts_beside_the_sessions(self):
        """The notebook tier's one process runs beside the certification
        sessions, so a limit of 8 has room for 7 sessions, not 8."""
        assert _dry(DASH_MAX_WORKERS="8", PYTEST_WORKERS="8",
                    DASH_CERT_SESSIONS="8").returncode == 2
        assert _dry(DASH_MAX_WORKERS="8", PYTEST_WORKERS="8",
                    DASH_CERT_SESSIONS="7").returncode == 0

    def test_more_than_eight_sessions_is_refused(self):
        r = _dry(PYTEST_WORKERS="1", DASH_CERT_SESSIONS="9")
        assert r.returncode == 2

    def test_a_count_that_is_not_a_number_is_refused(self):
        r = _dry(PYTEST_WORKERS="6; rm -rf /")
        assert r.returncode == 2
        assert "whole numbers" in r.stdout


class TestTheWiring:
    def test_make_test_all_runs_the_script(self):
        with open(os.path.join(ROOT, "Makefile"), encoding="utf-8") as fh:
            mk = fh.read()
        assert "test-all:\n\t@PYTHON='$(PYTHON)' STATA_BIN='$(STATA_BIN)' " \
               "sh scripts/run_all_tests.sh" in mk

    def test_the_halves_run_one_after_the_other(self):
        # Side by side, pytest's serve tests and the fixed-port
        # certification scripts fought over ports (07oct2026).  The one
        # thing in the background is the notebook tier (27nov2026).
        with open(SCRIPT, encoding="utf-8") as fh:
            sh = fh.read()
        assert sh.count(" &\n") == 1 and sh.count("wait ") == 1
        pytest_leg = sh.index('"$PYTHON" -m pytest test/')
        assert sh[pytest_leg:sh.index("\n", pytest_leg)].endswith(" 2>&1")
        assert pytest_leg < sh.index("run_cert_suite.sh >")

    def test_the_notebook_tier_runs_beside_the_certification_scripts(self):
        """WP-51 TL-1 (PD-51.9): make test-notebook runs after the pytest
        leg, and the run fails when it fails.  Since 27nov2026 it runs
        beside the certification sessions, not before them: it is started
        in the background before they start and waited for after them.
        old -> new: alone between the halves -> beside the second half."""
        r = _dry()
        assert r.returncode == 0, r.stdout + r.stderr
        lines = r.stdout.splitlines()
        heads = [ln.split(":", 1)[0] for ln in lines]
        assert heads == ["pytest", "notebook", "cert"]
        assert lines[1].startswith("notebook: make test-notebook PYTHON=")
        # Flipped (WP-51 Q-5): the leg lists its slow test phases too.
        # old -> new: "notebook: make test-notebook PYTHON=/x/python3.14"
        # Flipped (22nov2026): less test_notebook_frontends.py.
        assert _dry(PYTHON="/x/python3.14").stdout.splitlines()[1] \
            == ('notebook: make test-notebook PYTHON=/x/python3.14 '
                'PYTEST_ARGS="--durations=0 --durations-min=1 '
                '--ignore=test/test_notebook_frontends.py"')
        with open(SCRIPT, encoding="utf-8") as fh:
            sh = fh.read()
        leg = 'make -C "$REPO" test-notebook PYTHON="$PYTHON"'
        assert sh.index('"$PYTHON" -m pytest test/') < sh.index(leg) \
            < sh.index("run_cert_suite.sh >")
        assert '> "$out/notebook.log" 2>&1' in sh
        assert sh.index(leg) < sh.index(") &\nnb_pid=$!") \
            < sh.index("run_cert_suite.sh >") < sh.index('wait "$nb_pid"') \
            < sh.index('scripts/gate_timing.py "$out"')
        assert sh.rstrip("\n").splitlines()[-1] == \
            '[ "$prc" = 0 ] && [ "$nrc" = 0 ] && [ "$crc" = 0 ]'


class TestTheTiming:
    """The gate records where its time goes (the maintainer, 22oct2026:
    the whole suite takes about 33 minutes against the five-minute target)."""

    def test_pytest_reports_its_slowest_tests(self):
        r = _dry()
        assert r.returncode == 0, r.stdout + r.stderr
        assert "--durations=0" in r.stdout
        assert "--durations-min=1" in r.stdout

    def test_the_notebook_leg_reports_its_slowest_tests(self):
        """WP-51 Q-5(b): the notebook leg lists its slow test phases too,
        for scripts/gate_timing.py to rank."""
        line = _dry().stdout.splitlines()[1]
        assert line.startswith("notebook: make test-notebook PYTHON=")
        assert 'PYTEST_ARGS="--durations=0 --durations-min=1 ' in line
        with open(SCRIPT, encoding="utf-8") as fh:
            sh = fh.read()
        assert ('make -C "$REPO" test-notebook PYTHON="$PYTHON" '
                'PYTEST_ARGS="$durs $nb_release_only"') in sh


class TestWhatIsLeftToRelease:
    """22nov2026 (the suite took 1,255 s against five minutes): the notebook
    tier's front-end check, about 87 s, runs at make test-notebook and make
    release, not in the batch-end suite."""

    def test_the_notebook_leg_leaves_the_front_end_check_to_release(self):
        with open(SCRIPT, encoding="utf-8") as fh:
            sh = fh.read()
        assert ('nb_release_only="--ignore=test/test_notebook_frontends.py"'
                in sh)
        assert os.path.exists(os.path.join(ROOT, "test",
                                           "test_notebook_frontends.py"))
        with open(os.path.join(ROOT, "Makefile"), encoding="utf-8") as fh:
            mk = fh.read()
        recipe = mk.split("\ntest-notebook:", 1)[1].split("\n\n", 1)[0]
        assert "--ignore" not in recipe
        release = [ln for ln in mk.splitlines()
                   if ln.startswith("release:") and "=" not in ln]
        assert release and "test-notebook" in release[0].split()

    def test_pytest_writes_every_tests_time(self):
        """Phases under a second hold most of the suite's time (02nov2026:
        1,403 of about 4,900 worker seconds were listed), so pytest also
        writes the per-test report test/suite_timing.py keeps."""
        r = _dry()
        assert "DASH_SUITE_TIMING=" in r.stdout
        with open(SCRIPT, encoding="utf-8") as fh:
            assert 'DASH_SUITE_TIMING="$out/pytest_timing.json"' in fh.read()

    def test_the_timing_report_is_written_beside_the_logs(self):
        with open(SCRIPT, encoding="utf-8") as fh:
            sh = fh.read()
        assert 'scripts/gate_timing.py "$out"' in sh
        assert sh.index('scripts/gate_timing.py "$out"') > \
            sh.index("run_cert_suite.sh >")
