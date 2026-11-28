"""The certification suite's verdict, and the wiring of `make check' (WP-25).

scripts/cert_verdict.py judges a run of test/run_all_cscripts.do from its log,
because Stata's batch mode does not hand the runner's exit status back: the
run passes only when every script the runner registers reported PASS, none
FAIL or SKIP, and the runner's own summary agrees.  The Makefile, the scripts
it calls and the pre-push hook are checked for what they run.
"""
import os
import re
import stat
import subprocess
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
sys.path.insert(0, os.path.join(_ROOT, "scripts"))
import cert_verdict as V  # noqa: E402

_RUNNER = """\
capture noisily {
    do "test_a.cscript"
}
cd "`dashdir'"
capture noisily {
    do "test/test_b.cscript"
}
"""


def _log(results, summary=True):
    """A runner log with one line per (status, script) and its summary."""
    lines = [". display as text \"[ RUN ] ...\""]
    for status, name in results:
        tail = {"PASS": "", "FAIL": "  (rc=9)",
                "SKIP": "  (dependency unavailable)"}[status]
        lines.append("[ %s] %s%s" % (status, name, tail))
    n_pass = sum(1 for s, _ in results if s == "PASS")
    n_skip = sum(1 for s, _ in results if s == "SKIP")
    if summary is True:
        lines.append("ALL TESTS PASSED (%d passed, %d skipped)"
                     % (n_pass, n_skip))
    elif summary:
        lines.append(summary)
    return "\n".join(lines) + "\n"


class TestTheRegisteredScripts:

    def test_both_spellings_of_a_do_are_read(self):
        assert V.registered_scripts(_RUNNER) == ["test_a.cscript",
                                                "test_b.cscript"]

    def test_the_real_runner_registers_every_script_in_test(self):
        with open(os.path.join(_HERE, "run_all_cscripts.do"),
                  encoding="utf-8") as fh:
            names = V.registered_scripts(fh.read())
        on_disk = sorted(f for f in os.listdir(_HERE)
                         if f.endswith(".cscript"))
        assert sorted(names) == on_disk
        assert len(names) == len(set(names))


class TestTheVerdict:

    def test_every_script_passed(self):
        ok, lines = V.verdict(_log([("PASS", "test_a.cscript"),
                                    ("PASS", "test_b.cscript")]), _RUNNER)
        assert ok, lines
        assert lines[-1] == "verdict: PASS"
        assert "2 of 2 registered scripts passed" in lines[0]

    @pytest.mark.parametrize("status", ["FAIL", "SKIP"])
    def test_a_failure_or_a_skip_fails_it(self, status):
        text = _log([("PASS", "test_a.cscript"), (status, "test_b.cscript")],
                    summary="SOME TESTS FAILED")
        ok, lines = V.verdict(text, _RUNNER)
        assert not ok
        word = {"FAIL": "failed", "SKIP": "skipped"}[status]
        assert "  %s: test_b.cscript" % word in lines

    def test_a_skip_fails_it_even_when_the_runner_says_all_passed(self):
        text = _log([("PASS", "test_a.cscript"), ("SKIP", "test_b.cscript")])
        assert "ALL TESTS PASSED (1 passed, 1 skipped)" in text
        ok, _lines = V.verdict(text, _RUNNER)
        assert not ok

    def test_a_script_that_never_reported_fails_it(self):
        text = _log([("PASS", "test_a.cscript")], summary=False)
        ok, lines = V.verdict(text, _RUNNER)
        assert not ok
        assert "  never reported: test_b.cscript" in lines

    def test_a_script_the_runner_does_not_register_fails_it(self):
        text = _log([("PASS", "test_a.cscript"), ("PASS", "test_b.cscript"),
                     ("PASS", "test_c.cscript")])
        ok, lines = V.verdict(text, _RUNNER)
        assert not ok
        assert "  reported but not registered: test_c.cscript" in lines

    def test_a_script_reported_twice_fails_it(self):
        text = _log([("PASS", "test_a.cscript"), ("PASS", "test_a.cscript"),
                     ("PASS", "test_b.cscript")])
        ok, lines = V.verdict(text, _RUNNER)
        assert not ok
        assert "  reported twice: test_a.cscript" in lines

    def test_a_summary_that_disagrees_fails_it(self):
        text = _log([("PASS", "test_a.cscript"), ("PASS", "test_b.cscript")],
                    summary="ALL TESTS PASSED (1 passed, 0 skipped)")
        ok, lines = V.verdict(text, _RUNNER)
        assert not ok
        assert any("summary does not say all 2 passed" in l for l in lines)

    def test_a_runner_that_registers_nothing_fails_it(self):
        ok, lines = V.verdict(_log([]), "* nothing here\n")
        assert not ok
        assert "  the runner registers no script" in lines

    def test_an_echoed_command_is_not_a_result(self):
        text = ('. display as text "[ PASS] test_b.cscript"\n'
                + _log([("PASS", "test_a.cscript")], summary=False))
        ok, lines = V.verdict(text, _RUNNER)
        assert not ok
        assert "  never reported: test_b.cscript" in lines


#: A runner of three scripts, for the sharded verdict.
_RUNNER3 = _RUNNER + 'capture noisily {\n    do "test_c.cscript"\n}\n'


def _shard(k, n, results, summary=True):
    """A shard's log: its [SHARD] line, its results and its summary."""
    return ("[SHARD] %d/%d: %d of 3 scripts\n" % (k, n, len(results))
            + _log(results, summary))


class TestTheShardedVerdict:
    """WP-30 test performance, C: the logs of N sessions, judged together."""

    def test_every_script_passed_once_across_the_shards(self):
        ok, lines = V.verdict_logs(
            [_shard(1, 2, [("PASS", "test_a.cscript"),
                           ("PASS", "test_c.cscript")]),
             _shard(2, 2, [("PASS", "test_b.cscript")])], _RUNNER3)
        assert ok, lines
        assert lines[0] == ("certification suite: 3 of 3 registered scripts "
                            "passed (2 sessions)")
        assert lines[-1] == "verdict: PASS"

    def test_a_shard_that_ran_nothing_still_judges(self):
        ok, lines = V.verdict_logs(
            [_shard(1, 2, [("PASS", "test_a.cscript"),
                           ("PASS", "test_b.cscript"),
                           ("PASS", "test_c.cscript")]),
             _shard(2, 2, [])], _RUNNER3)
        assert ok, lines

    def test_a_script_in_two_shards_fails_it(self):
        ok, lines = V.verdict_logs(
            [_shard(1, 2, [("PASS", "test_a.cscript"),
                           ("PASS", "test_b.cscript")]),
             _shard(2, 2, [("PASS", "test_b.cscript"),
                           ("PASS", "test_c.cscript")])], _RUNNER3)
        assert not ok
        assert "  reported twice: test_b.cscript" in lines

    def test_a_script_no_shard_ran_fails_it(self):
        ok, lines = V.verdict_logs(
            [_shard(1, 2, [("PASS", "test_a.cscript")]),
             _shard(2, 2, [("PASS", "test_b.cscript")])], _RUNNER3)
        assert not ok
        assert "  never reported: test_c.cscript" in lines

    @pytest.mark.parametrize("status,word", [("FAIL", "failed"),
                                             ("SKIP", "skipped")])
    def test_a_failure_or_a_skip_in_any_shard_fails_it(self, status, word):
        ok, lines = V.verdict_logs(
            [_shard(1, 2, [("PASS", "test_a.cscript"),
                           ("PASS", "test_c.cscript")]),
             _shard(2, 2, [(status, "test_b.cscript")],
                    summary="SOME TESTS FAILED")], _RUNNER3)
        assert not ok
        assert "  %s: test_b.cscript" % word in lines

    def test_a_skip_fails_it_though_the_shard_says_all_passed(self):
        ok, lines = V.verdict_logs(
            [_shard(1, 2, [("PASS", "test_a.cscript"),
                           ("PASS", "test_c.cscript")]),
             _shard(2, 2, [("SKIP", "test_b.cscript")])], _RUNNER3)
        assert not ok
        assert "  skipped: test_b.cscript" in lines

    def test_a_shard_whose_summary_disagrees_fails_it(self):
        ok, lines = V.verdict_logs(
            [_shard(1, 2, [("PASS", "test_a.cscript"),
                           ("PASS", "test_c.cscript")],
                    summary="ALL TESTS PASSED (1 passed, 0 skipped)"),
             _shard(2, 2, [("PASS", "test_b.cscript")])], _RUNNER3)
        assert not ok
        assert any("log 1: the runner's summary does not say its 2" in l
                   for l in lines)

    def test_a_shard_that_stopped_before_its_summary_fails_it(self):
        ok, lines = V.verdict_logs(
            [_shard(1, 2, [("PASS", "test_a.cscript"),
                           ("PASS", "test_c.cscript")]),
             _shard(2, 2, [("PASS", "test_b.cscript")], summary=False)],
            _RUNNER3)
        assert not ok
        assert any(l.startswith("  log 2: the runner's summary") for l in lines)

    @pytest.mark.parametrize("ids", [((1, 2), (1, 2)), ((1, 3), (2, 3)),
                                     ((2, 2), (3, 3))])
    def test_the_shards_must_be_1_to_n_each_once(self, ids):
        (k1, n1), (k2, n2) = ids
        ok, lines = V.verdict_logs(
            [_shard(k1, n1, [("PASS", "test_a.cscript"),
                             ("PASS", "test_c.cscript")]),
             _shard(k2, n2, [("PASS", "test_b.cscript")])], _RUNNER3)
        assert not ok
        assert any("not 1 to 2 of 2" in l for l in lines), lines

    def test_a_star_script_reports_once_in_every_shard(self):
        runner = (_RUNNER3 + "local _cert_shards ///\n"
                  "    test_c.cscript  9.0 0  * * *\n")
        assert V.every_shard_scripts(runner) == ["test_c.cscript"]
        ok, lines = V.verdict_logs(
            [_shard(1, 2, [("PASS", "test_a.cscript"),
                           ("PASS", "test_c.cscript")]),
             _shard(2, 2, [("PASS", "test_b.cscript"),
                           ("PASS", "test_c.cscript")])], runner)
        assert ok, lines
        ok, lines = V.verdict_logs(
            [_shard(1, 2, [("PASS", "test_a.cscript"),
                           ("PASS", "test_c.cscript")]),
             _shard(2, 2, [("PASS", "test_b.cscript")])], runner)
        assert not ok
        assert ("  log 2 never reported test_c.cscript, which runs in every "
                "shard") in lines

    def test_a_log_that_names_no_shard_fails_it(self):
        ok, lines = V.verdict_logs(
            [_log([("PASS", "test_a.cscript"), ("PASS", "test_c.cscript")]),
             _shard(2, 2, [("PASS", "test_b.cscript")])], _RUNNER3)
        assert not ok
        assert "  log 1 names 0 shards, not one" in lines

    def test_only_judges_the_scripts_it_names(self):
        ok, lines = V.verdict(_log([("PASS", "test_b.cscript")]), _RUNNER3,
                              only=["test_b"])
        assert ok, lines
        assert "1 of 1 registered scripts passed" in lines[0]
        ok, lines = V.verdict(_log([("PASS", "test_b.cscript")]), _RUNNER3,
                              only=["test_b", "test_nosuch.cscript"])
        assert not ok
        assert ("  named by --only but not registered: test_nosuch.cscript"
                in lines)


#: A runner of three scripts, test_c in the release tier.
_RUNNER_REL = (_RUNNER3 + "local _cert_shards ///\n"
               "    test_c.cscript  9.0 0  1 1 1\n"
               "local _cert_release test_c.cscript\n")


def _tiered(tier, k, n, results, summary=True):
    """A shard's log that names its tier."""
    return "[ TIER] %s\n" % tier + _shard(k, n, results, summary)


class TestTheTiers:
    """The release tier of the certification scripts (22oct2026): the
    closed work packages' truth scripts run in the release gate and at a
    work package's closeout, not in a default run (make cert, make
    test-all).  A default run passes without them and still needs every
    other script exactly once; a release-tier run needs each of them."""

    def test_the_release_list_is_read(self):
        assert V.release_scripts(_RUNNER_REL) == ["test_c.cscript"]
        assert V.release_scripts(_RUNNER3) == []
        assert V.tier_scripts(_RUNNER_REL, "default") == [
            "test_a.cscript", "test_b.cscript"]
        assert V.tier_scripts(_RUNNER_REL, "release") == ["test_c.cscript"]
        assert V.tier_scripts(_RUNNER_REL, "all") == [
            "test_a.cscript", "test_b.cscript", "test_c.cscript"]
        with pytest.raises(ValueError):
            V.tier_scripts(_RUNNER_REL, "nightly")

    def test_the_real_runner_puts_the_closed_truth_scripts_in_release(self):
        with open(os.path.join(_HERE, "run_all_cscripts.do"),
                  encoding="utf-8") as fh:
            text = fh.read()
        # The closed work packages' truth scripts: wp29-wp31 (22oct2026),
        # wp33-wp51 too (22nov2026, make test-all under 5 minutes); and
        # the full qualifier script (28nov2026, the maintainer's ruling;
        # test_qualifier_basic.cscript is the everyday check).
        # old -> new: the truth scripts -> they and test_qualifier_in_stata;
        # and test_option_validation (28nov2026, the same ruling;
        # test_option_validation_basic.cscript is its everyday check).
        assert V.release_scripts(text) == ["test_option_validation.cscript",
                "test_qualifier_in_stata.cscript"] + [
            "test_wp%02d_truth.cscript" % n for n in
            (29, 30, 31, 33, 34, 35, 36, 37, 38, 40, 41, 42, 43, 44, 45, 46,
             47, 49, 51)]
        default = V.tier_scripts(text, "default")
        # old -> new: 67 -> 68: test_wp34_truth.cscript (WP-34 W0)
        # old -> new: 68 -> 69: test_wp35_truth.cscript (WP-35 W0)
        # old -> new: 69 -> 70: test_wp36_truth.cscript (WP-36 W0)
        # old -> new: 70 -> 71: test_wp37_truth.cscript (WP-37 W0)
        # old -> new: 71 -> 72: test_wp38_truth.cscript (WP-38 W0)
        # old -> new: 72 -> 73: test_wp40_truth.cscript (WP-40 W0)
        # old -> new: 73 -> 74: test_wp41_truth.cscript (WP-41 W0)
        # old -> new: 74 -> 75: test_wp42_truth.cscript (WP-42 W0)
        # old -> new: 75 -> 76: test_wp43_truth.cscript (WP-43 W0)
        # old -> new: 76 -> 77: test_wp44_truth.cscript (WP-44 W0)
        # old -> new: 77 -> 78: test_wp45_truth.cscript (WP-45 W0)
        # old -> new: 78 -> 79: test_wp46_truth.cscript (WP-46 W0)
        # old -> new: 79 -> 80: test_wp47_truth.cscript (WP-47 W0)
        # old -> new: 80 -> 81: test_wp49_truth.cscript (WP-49 W0)
        # old -> new: 81 -> 82: test_wp51_truth.cscript (WP-51 W0)
        # old -> new: 82 -> 83: test_notebook.cscript (WP-51 NB-3)
        # old -> new: 83 -> 67: wp33-wp51's 16 truth scripts to release
        # old -> new: 67 -> 63: test_served_suspended.cscript added (87
        # registered, less the 19) and the five scripts wholly about the
        # served application suspended (25nov2026)
        assert len(default) == 63
        assert len(V.tier_scripts(text, "default", served=True)) == 68
        assert set(default) | set(V.release_scripts(text)) | set(
            V.suspended_scripts(text)) == set(V.registered_scripts(text))

    def test_a_default_run_passes_without_the_release_scripts(self):
        logs = [_tiered("default", 1, 2, [("PASS", "test_a.cscript")]),
                _tiered("default", 2, 2, [("PASS", "test_b.cscript")])]
        ok, lines = V.verdict_logs(logs, _RUNNER_REL)
        assert ok, lines
        assert lines[0] == ("certification suite: 2 of 2 registered scripts "
                            "passed (2 sessions)")
        assert "  left to the release tier: test_c.cscript" in lines
        # The tier is the default: the same without naming it.
        assert V.verdict_logs(logs, _RUNNER_REL, tier="default")[0]

    def test_a_default_run_still_needs_every_other_script_once(self):
        ok, lines = V.verdict_logs(
            [_tiered("default", 1, 2, [("PASS", "test_a.cscript")]),
             _tiered("default", 2, 2, [])], _RUNNER_REL)
        assert not ok
        assert "  never reported: test_b.cscript" in lines
        ok, lines = V.verdict_logs(
            [_tiered("default", 1, 2, [("PASS", "test_a.cscript"),
                                       ("PASS", "test_b.cscript")]),
             _tiered("default", 2, 2, [("PASS", "test_b.cscript")])],
            _RUNNER_REL)
        assert not ok
        assert "  reported twice: test_b.cscript" in lines
        ok, lines = V.verdict_logs(
            [_tiered("default", 1, 2, [("PASS", "test_a.cscript")]),
             _tiered("default", 2, 2, [("SKIP", "test_b.cscript")])],
            _RUNNER_REL)
        assert not ok
        assert "  skipped: test_b.cscript" in lines

    def test_a_release_script_in_a_default_run_fails_it(self):
        ok, lines = V.verdict_logs(
            [_tiered("default", 1, 2, [("PASS", "test_a.cscript"),
                                       ("PASS", "test_c.cscript")]),
             _tiered("default", 2, 2, [("PASS", "test_b.cscript")])],
            _RUNNER_REL)
        assert not ok
        assert "  reported but not in the default tier: test_c.cscript" \
            in lines

    def test_a_release_run_needs_each_release_script(self):
        ok, lines = V.verdict_logs(
            [_tiered("release", 1, 2, [("PASS", "test_c.cscript")]),
             _tiered("release", 2, 2, [])], _RUNNER_REL, tier="release")
        assert ok, lines
        assert lines[0] == ("certification suite: 1 of 1 registered scripts "
                            "passed (2 sessions, release tier)")
        ok, lines = V.verdict_logs(
            [_tiered("release", 1, 2, []), _tiered("release", 2, 2, [])],
            _RUNNER_REL, tier="release")
        assert not ok
        assert "  never reported: test_c.cscript" in lines
        ok, lines = V.verdict_logs(
            [_tiered("release", 1, 2, [("PASS", "test_a.cscript"),
                                       ("PASS", "test_c.cscript")]),
             _tiered("release", 2, 2, [])], _RUNNER_REL, tier="release")
        assert not ok
        assert "  reported but not in the release tier: test_a.cscript" \
            in lines

    def test_an_all_run_needs_every_script(self):
        ok, lines = V.verdict_logs(
            [_tiered("all", 1, 2, [("PASS", "test_a.cscript"),
                                   ("PASS", "test_c.cscript")]),
             _tiered("all", 2, 2, [("PASS", "test_b.cscript")])],
            _RUNNER_REL, tier="all")
        assert ok, lines
        ok, lines = V.verdict_logs(
            [_tiered("all", 1, 2, [("PASS", "test_a.cscript")]),
             _tiered("all", 2, 2, [("PASS", "test_b.cscript")])],
            _RUNNER_REL, tier="all")
        assert not ok
        assert "  never reported: test_c.cscript" in lines

    def test_a_log_of_another_tier_fails_it(self):
        ok, lines = V.verdict_logs(
            [_tiered("release", 1, 2, [("PASS", "test_a.cscript")]),
             _tiered("default", 2, 2, [("PASS", "test_b.cscript")])],
            _RUNNER_REL)
        assert not ok
        assert "  log 1 ran the release tier, not the default tier" in lines

    def test_only_picks_by_name_whatever_the_tier(self):
        ok, lines = V.verdict(_log([("PASS", "test_c.cscript")]),
                              _RUNNER_REL, only=["test_c"])
        assert ok, lines


class TestTheCommandLine:

    def test_tier_on_the_command_line(self, tmp_path):
        runner = tmp_path / "run.do"
        runner.write_text(_RUNNER_REL)
        log = tmp_path / "one.log"
        log.write_text(_log([("PASS", "test_c.cscript")]))
        r = self._run("--tier", "release", str(log), str(runner))
        assert r.returncode == 0, r.stdout
        r = self._run(str(log), str(runner))
        assert r.returncode == 1
        r = self._run("--tier", "nightly", str(log), str(runner))
        assert r.returncode == 2
        assert self._run("--tier").returncode == 2
        r = self._run("--only", "test_c", "--tier", "default", str(log),
                      str(runner))
        assert r.returncode == 0, r.stdout

    def _run(self, *args):
        return subprocess.run(
            [sys.executable, os.path.join(_ROOT, "scripts", "cert_verdict.py"),
             *args], capture_output=True, text=True, timeout=60)

    def test_it_exits_0_on_a_pass_and_1_on_a_failure(self, tmp_path):
        runner = tmp_path / "run.do"
        runner.write_text(_RUNNER)
        good = tmp_path / "good.log"
        good.write_text(_log([("PASS", "test_a.cscript"),
                              ("PASS", "test_b.cscript")]))
        bad = tmp_path / "bad.log"
        bad.write_text(_log([("PASS", "test_a.cscript"),
                             ("FAIL", "test_b.cscript")],
                            summary="SOME TESTS FAILED"))
        r = self._run(str(good), str(runner))
        assert r.returncode == 0 and "verdict: PASS" in r.stdout, r.stdout
        r = self._run(str(bad), str(runner))
        assert r.returncode == 1 and "verdict: FAIL" in r.stdout, r.stdout

    def test_a_missing_log_fails_it(self, tmp_path):
        runner = tmp_path / "run.do"
        runner.write_text(_RUNNER)
        r = self._run(str(tmp_path / "absent.log"), str(runner))
        assert r.returncode == 1
        assert "no log to judge" in r.stdout

    def test_the_wrong_number_of_arguments_is_a_usage_error(self):
        assert self._run().returncode == 2
        assert self._run("only_one.log").returncode == 2
        assert self._run("--only").returncode == 2
        assert self._run("--only", "test_a", "x.log").returncode == 2

    def test_the_shards_logs_are_judged_together(self, tmp_path):
        runner = tmp_path / "run.do"
        runner.write_text(_RUNNER3)
        s1 = tmp_path / "s1.log"
        s1.write_text(_shard(1, 2, [("PASS", "test_a.cscript"),
                                    ("PASS", "test_c.cscript")]))
        s2 = tmp_path / "s2.log"
        s2.write_text(_shard(2, 2, [("PASS", "test_b.cscript")]))
        r = self._run(str(s1), str(s2), str(runner))
        assert r.returncode == 0, r.stdout
        assert "(2 sessions)" in r.stdout and "verdict: PASS" in r.stdout
        r = self._run(str(s1), str(runner))
        assert r.returncode == 1 and "never reported: test_b.cscript" in \
            r.stdout
        r = self._run(str(s1), str(tmp_path / "absent.log"), str(runner))
        assert r.returncode == 1 and "no log to judge" in r.stdout

    def test_only_on_the_command_line(self, tmp_path):
        runner = tmp_path / "run.do"
        runner.write_text(_RUNNER3)
        log = tmp_path / "one.log"
        log.write_text(_log([("PASS", "test_c.cscript")]))
        r = self._run("--only", "test_c.cscript", str(log), str(runner))
        assert r.returncode == 0, r.stdout
        r = self._run(str(log), str(runner))
        assert r.returncode == 1


def _read(*parts):
    with open(os.path.join(_ROOT, *parts), encoding="utf-8") as fh:
        return fh.read()


def _recipe(makefile, target):
    """The recipe lines of *target* in *makefile*."""
    m = re.search(r"^%s:[^\n]*\n((?:\t[^\n]*\n?)*)" % re.escape(target),
                  makefile, re.M)
    assert m, "the Makefile has no %s target" % target
    return m.group(1)


class TestMakeCheckIsWired:

    def test_check_runs_both_pytest_targets_then_the_certification_suite(self):
        mk = _read("Makefile")
        m = re.search(r"^check:([^\n]*)$", mk, re.M)
        assert m and m.group(1).split() == ["test", "test-dev", "cert"]

    @pytest.mark.parametrize("target,tier", [("cert-release", "release"),
                                             ("cert-all", "all")])
    def test_the_release_tier_has_its_own_targets(self, target, tier):
        recipe = _recipe(_read("Makefile"), target)
        assert "scripts/run_cert_suite.sh" in recipe
        assert "DASH_CERT_TIER=%s" % tier in recipe
        # make cert runs the default tier: it names none.
        assert "DASH_CERT_TIER" not in _recipe(_read("Makefile"), "cert")

    def test_the_runner_hands_the_tier_to_stata_and_the_verdict(self):
        script = _read("scripts", "run_cert_suite.sh")
        assert 'tier="${DASH_CERT_TIER:-default}"' in script
        assert script.count('DASH_CERT_TIER="$tier"') == 2
        assert script.count('--tier "$tier"') == 2

    def test_test_is_strict_under_statas_python(self):
        recipe = _recipe(_read("Makefile"), "test")
        assert "scripts/stata_python_exec.sh" in recipe
        assert "DASH_STRICT=1 DASH_BASELINE=stata" in recipe
        assert "-m pytest test/" in recipe

    def test_test_dev_is_strict_under_the_development_interpreter(self):
        # Flipped: WP-31 I6 (S60) -- the strictness and baseline are make
        # variables so the Linux CI job (no Stata, node or Chrome; Python
        # 3.11) can run it unstrict on py311; their defaults keep it strict
        # on dev here.
        mk = _read("Makefile")
        recipe = _recipe(mk, "test-dev")
        assert ("DASH_STRICT=$(DEV_STRICT) DASH_BASELINE=$(DEV_BASELINE)"
                in recipe)
        assert re.search(r"^DEV_STRICT\s*\?= 1$", mk, re.M)
        assert re.search(r"^DEV_BASELINE \?= dev$", mk, re.M)
        assert "-m pytest test/" in recipe

    def test_cert_runs_the_suite_and_its_verdict(self):
        assert "scripts/run_cert_suite.sh" in _recipe(_read("Makefile"),
                                                      "cert")
        script = _read("scripts", "run_cert_suite.sh")
        assert "scripts/cert_verdict.py" in script
        assert "test/run_all_cscripts.do" in script

    @pytest.mark.parametrize("name", ["run_cert_suite.sh",
                                      "stata_python_exec.sh",
                                      "stata_slot.sh",
                                      "run_release_gate.sh"])
    def test_stata_runs_only_through_the_console_binary(self, name):
        # WP-30 P1.34: every runner starts Stata through the one wrapper,
        # which names the console binary (STATA_BIN) and picks the slice.
        script = _read("scripts", name)
        assert 'sh "$REPO/scripts/stata_batch.sh" -b do' in script, name
        assert 'REPO="$(cd "$(dirname "$0")/.." && pwd)"' in script, name
        assert 'STATATMP="$dir/tmp/"' in script
        assert '"$STATA"' not in script
        assert "StataMP.app" not in script and "open -a" not in script
        assert "STATA_BIN:-/usr/local/bin/stata-mp" in _read(
            "scripts", "stata_batch.sh")

    def test_the_hook_runs_make_check_and_is_executable(self):
        path = os.path.join(_ROOT, "scripts", "git-hooks", "pre-push")
        assert "exec make check" in _read("scripts", "git-hooks", "pre-push")
        assert os.stat(path).st_mode & stat.S_IXUSR
        assert "core.hooksPath scripts/git-hooks" in _recipe(
            _read("Makefile"), "hooks")


#: A runner of three scripts, test_c suspended (wholly about the served
#: application).
_RUNNER_SUS = _RUNNER3 + "local _cert_suspended test_c.cscript\n"


def _served(kind, text, susp=()):
    """A log that says which kind of run it is and names each script it
    left out as suspended."""
    return ("[SERVED] %s\n" % kind
            + "".join("[ SUSP] %s  (the served application is suspended; "
                      "not run, not passed)\n" % s for s in susp) + text)


class TestTheSuspendedScripts:
    """The served application is suspended (25nov2026): the scripts wholly
    about it (the runner's ``local _cert_suspended`` line) run in no tier
    unless DASH_SERVED_TESTS is 1.  A run without it is judged without
    them, and a suspension is never a pass: each must say [ SUSP], the
    report names them, and one that reports a result fails the run."""

    def test_the_suspended_list_is_read(self):
        assert V.suspended_scripts(_RUNNER_SUS) == ["test_c.cscript"]
        assert V.suspended_scripts(_RUNNER3) == []
        assert V.tier_scripts(_RUNNER_SUS, "default") == [
            "test_a.cscript", "test_b.cscript"]
        assert V.tier_scripts(_RUNNER_SUS, "all") == [
            "test_a.cscript", "test_b.cscript"]
        assert V.tier_scripts(_RUNNER_SUS, "all", served=True) == [
            "test_a.cscript", "test_b.cscript", "test_c.cscript"]

    def test_the_real_runner_suspends_the_five_served_scripts(self):
        with open(os.path.join(_HERE, "run_all_cscripts.do"),
                  encoding="utf-8") as fh:
            text = fh.read()
        assert V.suspended_scripts(text) == [
            "test_e2e_serve.cscript", "test_serve_browser.cscript",
            "test_serve_launch.cscript", "test_serve_options.cscript",
            "test_server_build.cscript"]
        # The one active test of the served application is not among them.
        for tier in ("default", "all"):
            assert "test_served_suspended.cscript" in V.tier_scripts(
                text, tier)
            assert not set(V.suspended_scripts(text)) & set(
                V.tier_scripts(text, tier))
        assert set(V.suspended_scripts(text)) <= set(
            V.tier_scripts(text, "all", served=True))

    def test_a_run_passes_without_them_and_says_so(self):
        log = _served("suspended", _log([("PASS", "test_a.cscript"),
                                         ("PASS", "test_b.cscript")]),
                      ["test_c.cscript"])
        ok, lines = V.verdict(log, _RUNNER_SUS)
        assert ok, lines
        assert lines[0] == ("certification suite: 2 of 2 registered scripts "
                            "passed")
        named = [ln for ln in lines if ln.startswith("  suspended, not run")]
        assert len(named) == 1 and named[0].endswith(": test_c.cscript")
        assert "not passed" in named[0]

    def test_a_suspension_must_be_said(self):
        ok, lines = V.verdict(_log([("PASS", "test_a.cscript"),
                                    ("PASS", "test_b.cscript")]), _RUNNER_SUS)
        assert not ok
        assert ("  suspended but never said so ([ SUSP]): test_c.cscript"
                in lines)

    def test_a_suspended_script_that_reports_fails_the_run(self):
        for status in ("PASS", "FAIL", "SKIP"):
            log = _served("suspended", _log(
                [("PASS", "test_a.cscript"), ("PASS", "test_b.cscript"),
                 (status, "test_c.cscript")]), ["test_c.cscript"])
            ok, lines = V.verdict(log, _RUNNER_SUS)
            assert not ok, status
            assert ("  reported but not in the default tier: test_c.cscript"
                    in lines), lines

    def test_a_suspension_said_twice_or_of_another_script_fails(self):
        both = [("PASS", "test_a.cscript"), ("PASS", "test_b.cscript")]
        ok, lines = V.verdict_logs(
            [_served("suspended", _shard(1, 2, both[:1]), ["test_c.cscript"]),
             _served("suspended", _shard(2, 2, both[1:]), ["test_c.cscript"])],
            _RUNNER_SUS)
        assert not ok
        assert "  said suspended twice: test_c.cscript" in lines
        ok, lines = V.verdict(_served("suspended", _log(both[:1]),
                                      ["test_c.cscript", "test_b.cscript"]),
                              _RUNNER_SUS)
        assert not ok
        assert ("  said suspended but not suspended in this run: "
                "test_b.cscript" in lines)

    def test_switched_on_they_are_judged_like_any_other(self):
        three = [("PASS", "test_a.cscript"), ("PASS", "test_b.cscript"),
                 ("PASS", "test_c.cscript")]
        ok, lines = V.verdict(_served("active", _log(three)), _RUNNER_SUS,
                              served=True)
        assert ok, lines
        assert not [ln for ln in lines if "suspended" in ln]
        ok, lines = V.verdict(_served("active", _log(three[:2])),
                              _RUNNER_SUS, served=True)
        assert not ok
        assert "  never reported: test_c.cscript" in lines
        # Switched on, nothing may say it is suspended.
        ok, lines = V.verdict(_served("active", _log(three),
                                      ["test_c.cscript"]),
                              _RUNNER_SUS, served=True)
        assert not ok

    def test_a_log_of_the_other_kind_fails_the_run(self):
        three = [("PASS", "test_a.cscript"), ("PASS", "test_b.cscript"),
                 ("PASS", "test_c.cscript")]
        ok, lines = V.verdict(_served("suspended", _log(three[:2]),
                                      ["test_c.cscript"]),
                              _RUNNER_SUS, served=True)
        assert not ok
        assert any("ran with the served application's tests suspended"
                   in ln for ln in lines), lines
        ok, lines = V.verdict(_served("active", _log(three)), _RUNNER_SUS)
        assert not ok
        assert any("ran with the served application's tests active"
                   in ln for ln in lines), lines

    def test_only_does_not_run_a_suspended_script(self):
        log = _served("suspended", _log([("PASS", "test_a.cscript")]),
                      ["test_c.cscript"])
        ok, lines = V.verdict(log, _RUNNER_SUS, only=["test_a", "test_c"])
        assert ok, lines
        assert "1 of 1 registered scripts passed" in lines[0]
        # Only suspended scripts named: nothing ran, which is not a pass.
        ok, lines = V.verdict(_served("suspended", _log([]),
                                      ["test_c.cscript"]),
                              _RUNNER_SUS, only=["test_c"])
        assert not ok
        assert "  the run has no script to judge" in lines

    def test_the_switch_is_one_and_nothing_else(self):
        assert V.served_switch_on({"DASH_SERVED_TESTS": "1"})
        for v in ("", "0", "yes", "true", " 1", "11"):
            assert not V.served_switch_on({"DASH_SERVED_TESTS": v}), v
        assert not V.served_switch_on({})

    def test_the_command_line_reads_the_switch(self, tmp_path, monkeypatch,
                                               capsys):
        runner = tmp_path / "run_all_cscripts.do"
        runner.write_text(_RUNNER_SUS)
        off = tmp_path / "off.log"
        off.write_text(_served("suspended", _log(
            [("PASS", "test_a.cscript"), ("PASS", "test_b.cscript")]),
            ["test_c.cscript"]))
        on = tmp_path / "on.log"
        on.write_text(_served("active", _log(
            [("PASS", "test_a.cscript"), ("PASS", "test_b.cscript"),
             ("PASS", "test_c.cscript")])))
        monkeypatch.delenv("DASH_SERVED_TESTS", raising=False)
        assert V.main(["cert_verdict.py", str(off), str(runner)]) == 0
        assert V.main(["cert_verdict.py", str(on), str(runner)]) == 1
        assert V.main(["cert_verdict.py", "--served", str(on),
                       str(runner)]) == 0
        monkeypatch.setenv("DASH_SERVED_TESTS", "1")
        assert V.main(["cert_verdict.py", str(on), str(runner)]) == 0
        assert V.main(["cert_verdict.py", str(off), str(runner)]) == 1
        capsys.readouterr()
