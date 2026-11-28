"""The certification suite split into shards (WP-30 test performance, C).

test/run_all_cscripts.do runs every script in one Stata session; with
DASH_CERT_SHARD=k/N only the scripts of shard k of N, from the shard table
scripts/cert_shards.py writes between its ``shards`` markers, and with
DASH_CERT_ONLY only the scripts it names.  scripts/run_cert_suite.sh runs N
sessions side by side (test_runner_portability.py) and
scripts/cert_verdict.py judges their logs together (test_cert_verdict.py).

These tests hold the table to its rules -- every registered script has a
row; the scripts that serve on a fixed port are marked, and share a shard
for every N; each N's assignment is the balanced one for the seconds -- and
the runner to running a block only when its script is selected.
"""
import os
import re
import shutil
import subprocess
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
sys.path.insert(0, os.path.join(_ROOT, "scripts"))

import cert_shards as S  # noqa: E402
import cert_verdict as V  # noqa: E402


def _runner():
    with open(S.RUNNER, encoding="utf-8") as fh:
        return fh.read()


class TestTheRealTable:

    def test_the_table_has_no_problem(self):
        assert S.check(_runner()) == []

    def test_the_table_holds_under_python_311s_float_sum(self, monkeypatch):
        """Python 3.12 made sum() of floats compensated; 3.11 adds left to
        right.  On 3.11 the check read the table written under 3.14 as
        unbalanced for N=5 (GitHub's runner, 15nov2026)."""
        def left_to_right(values, start=0):
            for v in values:
                start = start + v
            return start
        monkeypatch.setattr(S, "sum", left_to_right, raising=False)
        assert S.check(_runner()) == []

    def test_every_registered_script_has_one_row(self):
        rows = S.read_table(_runner())
        names = [r[0] for r in rows]
        assert sorted(names) == sorted(V.registered_scripts(_runner()))
        assert len(names) == len(set(names)) == 89  # 88 -> 89: test_option_validation_basic.cscript (the everyday option-value checks, 28nov2026); 87 -> 88: test_qualifier_basic.cscript (the everyday qualifier checks, 28nov2026); 86 -> 87: test_served_suspended.cscript (the served application suspended, 25nov2026); 85 -> 86: test_notebook.cscript (WP-51 NB-3); 84 -> 85: test_wp51_truth.cscript (WP-51 W0); 83 -> 84: test_wp49_truth.cscript (WP-49 W0); 82 -> 83: test_wp47_truth.cscript (WP-47 W0); 81 -> 82: test_wp46_truth.cscript (WP-46 W0); 80 -> 81: test_wp45_truth.cscript (WP-45 W0); 79 -> 80: test_wp44_truth.cscript (WP-44 W0); 78 -> 79: test_wp43_truth.cscript (WP-43 W0); 77 -> 78: test_wp42_truth.cscript (WP-42 W0); 76 -> 77: test_wp41_truth.cscript (WP-41 W0); 75 -> 76: test_wp40_truth.cscript (WP-40 W0); 74 -> 75: test_wp38_truth.cscript (WP-38 W0); 73 -> 74: test_wp37_truth.cscript (WP-37 W0); 72 -> 73: test_wp36_truth.cscript (WP-36 W0); 71 -> 72: test_wp35_truth.cscript (WP-35 W0); 70 -> 71: test_wp34_truth.cscript (WP-34 W0); 68 -> 69: test_wp31_truth.cscript (WP-31 S01); 69 -> 70: test_wp33_truth.cscript (WP-33 33-01)

    def test_the_fixed_port_scripts_share_a_shard_for_every_n(self):
        rows = S.read_table(_runner())
        port = [r for r in rows if r[2]]
        # Measured 07oct2026 with the rule in cert_shards.py: the eight
        # scripts that run dash serve on 5006, 5097, 5098 or 5099.
        # eight -> nine: test_served_suspended.cscript (25nov2026) names
        # port(5006) on the dash serve it shows is refused; the rule reads
        # the text, and the mark only keeps it in the others' shard.  The
        # marks say what each script would do with the served application's
        # tests switched on (their dash serve lines stay in the text).
        assert sorted(r[0] for r in port) == [
            "test_bug_regressions.cscript", "test_e2e_serve.cscript",
            "test_env_guards.cscript", "test_help_claims_4.cscript",
            "test_render_locate.cscript", "test_serve_browser.cscript",
            "test_serve_launch.cscript", "test_served_suspended.cscript",
            "test_wp29_truth.cscript"]
        for n in S.COUNTS:
            assert len({r[3][n] for r in port}) == 1, n

    def test_every_shard_is_used_and_the_loads_are_balanced(self):
        # Flipped: the release tier (22oct2026) -- the balance that matters
        # is the default tier's, which make cert and make test-all run; the
        # release-tier scripts are placed on top of it.  So are the
        # suspended scripts (28nov2026): they do not run, and counted as
        # if they did they left one session of eight half idle.
        rows = S.read_table(_runner())
        release = set(S.read_release(_runner())) | set(
            S.read_suspended(_runner()))
        rows = [r for r in rows if r[0] not in release]
        seconds = {r[0]: r[1] for r in rows}
        port = {r[0] for r in rows if r[2]}
        every = {r[0] for r in rows if S.is_every(r[3][2])}
        units = [sum(seconds[s] for s in port)] + [
            v for s, v in seconds.items() if s not in port | every]
        for n in S.COUNTS:
            shards = {r[0]: r[3][n] for r in rows}
            assert {v for v in shards.values() if not S.is_every(v)} == \
                set(range(1, n + 1))
            # The split scripts' parts, turned as the table says
            # (11nov2026), counted where they run.
            parts = S.parts_of(seconds, every, n, S._cscript_text)
            ld = S.loads(seconds, shards, n, parts)
            assert abs(sum(ld) - sum(seconds.values())) < 1e-6
            # Within a tenth of the best a shard can do: the even share,
            # or the longest single script or part where that is longer.
            longest = max(units + [v for p in parts.values() for v in p])
            best = max(sum(ld) / n, longest)
            assert max(ld) <= 1.1 * best, (n, ld)

    def test_the_closed_truth_scripts_are_the_release_tier(self):
        # wp29-wp31 (22oct2026); wp33-wp51 too (22nov2026); and the full
        # qualifier script (28nov2026, the maintainer's ruling: about 95 s
        # of every run; test_qualifier_basic.cscript is the everyday check).
        # old -> new: the truth scripts -> they and test_qualifier_in_stata;
        # and test_option_validation (28nov2026, the same ruling;
        # test_option_validation_basic.cscript is its everyday check).
        assert S.read_release(_runner()) == ["test_option_validation.cscript",
                "test_qualifier_in_stata.cscript"] + [
            "test_wp%02d_truth.cscript" % n for n in
            (29, 30, 31, 33, 34, 35, 36, 37, 38, 40, 41, 42, 43, 44, 45, 46,
             47, 49, 51)]

    def test_three_default_sessions_finish_close_together(self):
        # The batch-end gate runs three sessions: their loads within 5 % of
        # each other, so that none waits long on another.
        rows = S.read_table(_runner())
        release = set(S.read_release(_runner())) | set(
            S.read_suspended(_runner()))
        seconds = {r[0]: r[1] for r in rows if r[0] not in release}
        shards = {r[0]: r[3][3] for r in rows if r[0] not in release}
        ld = S.loads(seconds, shards, 3)
        assert max(ld) <= 1.05 * min(ld), ld


    def test_the_wp30_script_runs_in_every_shard_split_by_its_blocks(self):
        rows = {r[0]: r[3] for r in S.read_table(_runner())}
        assert all(S.is_every(v)
                   for v in rows["test_wp30_truth.cscript"].values())
        assert set(rows["test_wp30_truth.cscript"]) == set(S.COUNTS)
        # ["test_wp30_truth.cscript"] -> plus test_wp31_truth.cscript:
        # WP-31 S01 adds the second script that splits itself; plus
        # test_wp33_truth.cscript: WP-33 33-01 adds the third.
        # old -> new: plus test_wp34_truth.cscript (WP-34 W0), ... plus
        # wp35 to wp49 (WP-35 to WP-49 W0).
        # Flipped (WP-50 50-02): the starred scripts were wp30, wp31 and
        # every template-made truth script; that was wrong because a short
        # template-made truth script now runs whole (A-3, D-50-02.b): under
        # the split rule (SPLIT_MIN 228.0 s, 13nov2026) none of wp33..wp49
        # reaches it, so only the two that cannot run whole stay starred.
        # old -> new: 18 -> 2 starred scripts: WP-50 50-02 split rule.
        assert [s for s, k in rows.items()
                if any(S.is_every(v) for v in k.values())] == [
            "test_wp30_truth.cscript", "test_wp31_truth.cscript"]
        with open(S.WP30, encoding="utf-8") as fh:
            text = fh.read()
        secs = S.wp30_seconds(text)
        ids = set(re.findall(r"^\* ==== (S\d+) ", text, re.M))
        assert ids == {"S%02d" % i for i in range(1, 58)}
        for n in S.COUNTS:
            parts = S.wp30_parts(text, n)
            # Every block in exactly one part; every part a timed block.
            assert set(parts) == ids
            assert {k for b, k in parts.items() if secs.get(b, 0) > 0} == \
                set(range(1, n + 1)), n
            ld = [sum(secs.get(b, 0) for b in parts if parts[b] == k)
                  for k in range(1, n + 1)]
            assert max(ld) <= 1.1 * min(ld), (n, ld)


class TestTheRules:

    @pytest.mark.parametrize("text,serves", [
        ("dash serve, port(5098) timeout(1) nobrowser\n", True),
        ("capture noisily dash serve, port(5097) timeout(1)\n", True),
        ("capture dash serve\n", True),
        ("    dash serve, nobrowser timeout(1)\n", True),
        ("quietly _dash_serve, nobrowser\n", True),
        ("dash serve, port( 05006 )\n", True),
        ("dash serve, ///\n    port(5099) nobrowser\n", True),
        ("capture dash serve, port(1234;)\n", False),
        ("capture noisily dash serve, port(${hc4_port}) timeout(1)\n", False),
        ("_dash_serve_spec, specpath(a) datapath(b) port(5006)\n", False),
        ('display "dash serve, port(5006)"\n', False),
        ("// dash serve, port(5006)\n", False),
        ("* dash serve\n", False),
        ("foreach p in dash _dash_plot ///\n    _dash_serve {\n", False),
    ])
    def test_what_serves_on_a_fixed_port(self, text, serves):
        assert S.serves_on_a_fixed_port(text) is serves

    @pytest.mark.parametrize("text,splits", [
        ("local w30_sh : environment DASH_CERT_SHARD\n", True),
        ("    local k : env DASH_CERT_SHARD\n", True),
        ("// local k : env DASH_CERT_SHARD\n", False),
        ("local k : env DASH_CERT_SHARDS\n", False),
        ('display "DASH_CERT_SHARD"\n', False),
    ])
    def test_what_splits_itself(self, text, splits):
        assert S.splits_itself(text) is splits

    def test_a_split_script_is_in_every_shard_its_seconds_shared(self):
        seconds = {"a": 10, "w": 6, "b": 4, "c": 2}
        got = S.assign(seconds, set(), 2, {"w"})
        # w (3 a shard) first; a (10) to 1, b (4) to 2, c (2) to 2.
        assert got == {"w": "*", "a": 1, "b": 2, "c": 2}
        assert S.loads(seconds, got, 2) == [13, 9]

    def test_the_release_tier_is_placed_on_the_default_balance(self):
        seconds = {"a": 10, "b": 8, "c": 6, "p": 3, "q": 2, "r": 20,
                   "w": 12, "x": 7}
        port, every, release = {"p", "q"}, {"w"}, {"r", "w", "x", "q"}
        got = S.assign(seconds, port, 2, every, release)
        # The default tier (a, b, c, p) as if alone ...
        assert {s: got[s] for s in "abcp"} == S.assign(
            {s: seconds[s] for s in "abcp"}, {"p"}, 2)
        # ... then the release tier on top: w in every shard, q with the
        # fixed-port unit's p, r and x longest first onto the lighter.
        assert got["w"] == S.EVERY and got["q"] == got["p"]
        assert got == {"a": 1, "b": 2, "c": 2, "p": 1, "w": "*", "q": 1,
                       "r": 2, "x": 1}
        # No release tier: the assignment as before.
        assert S.assign(seconds, port, 2, every) == S.assign(
            seconds, port, 2, every, frozenset())

    def test_logical_lines(self):
        text = ("* a comment\nlocal a 1 // note\nlocal b ///\n  2 ///\n"
                "  3\n// gone\n")
        assert S.logical_lines(text) == ["local a 1", "local b 2 3"]

    def test_assign_is_longest_first_onto_the_least_loaded(self):
        seconds = {"a": 10, "b": 8, "c": 6, "d": 5, "e": 1}
        assert S.assign(seconds, set(), 2) == {"a": 1, "b": 2, "c": 2,
                                                "d": 1, "e": 2}
        assert S.loads(seconds, S.assign(seconds, set(), 2), 2) == [15, 15]

    def test_the_fixed_port_scripts_are_one_unit(self):
        seconds = {"a": 10, "p": 4, "q": 4, "c": 6}
        got = S.assign(seconds, {"p", "q"}, 2)
        assert got["p"] == got["q"]
        # a (10) to 1, p and q (8 together) to 2, c (6) to 2, the lighter.
        assert got == {"a": 1, "p": 2, "q": 2, "c": 2}

    def test_ties_go_to_the_lowest_shard_and_by_name(self):
        assert S.assign({"b": 1, "a": 1}, set(), 3) == {"a": 1, "b": 2}

    def test_seconds_from_a_timed_log(self):
        log = ("[ TIME] test_a.cscript timer=    2.500s wall=     3s\n"
               "[ TIME] test_b.cscript timer=        .s wall=     8s\n"
               ". display as text \"[ TIME] test_c.cscript timer=\"\n"
               # A split script, timed in two shards' logs: their sum.
               "[ TIME] test_b.cscript timer=    1.000s wall=     1s\n")
        assert S.seconds_from_log(log) == {"test_a.cscript": 2.5,
                                           "test_b.cscript": 9.0}

    def test_the_table_reads_back(self):
        seconds = {"test_a.cscript": 3.0, "test_b.cscript": 1.5,
                   "test_p.cscript": 2.0}
        text = (S.render_table(seconds, {"test_p.cscript"}, "a run")
                + S.END + "\n")
        rows = S.read_table(text)
        assert [r[0] for r in rows] == sorted(seconds)
        assert {r[0]: r[1] for r in rows} == seconds
        assert [r[0] for r in rows if r[2]] == ["test_p.cscript"]
        for n in S.COUNTS:
            assert {r[0]: r[3][n] for r in rows} == S.assign(
                seconds, {"test_p.cscript"}, n)
        assert "// Seconds: a run" in text
        # Every row but the last continues the local.
        body = [l for l in text.splitlines() if l.startswith("    test_")]
        assert all(l.endswith(" ///") for l in body[:-1])
        assert not body[-1].endswith("///")

    def test_the_release_list_reads_back(self):
        seconds = {"test_a.cscript": 3.0, "test_b.cscript": 1.5,
                   "test_r.cscript": 9.0}
        text = (S.render_table(seconds, set(), "a run",
                               release={"test_r.cscript"}) + S.END + "\n")
        assert S.read_release(text) == ["test_r.cscript"]
        assert "local _cert_release test_r.cscript" in text
        assert [r[0] for r in S.read_table(text)] == sorted(seconds)
        for n in S.COUNTS:
            assert {r[0]: r[3][n] for r in S.read_table(text)} == S.assign(
                seconds, set(), n, frozenset(), {"test_r.cscript"})
        # No release tier, no line.
        assert "_cert_release" not in S.render_table(seconds, set(), "a run")

    def test_the_suspended_list_reads_back(self):
        # The served application's scripts (25nov2026): named under the
        # table.  Flipped 28nov2026: placed as the release tier's are, on
        # top of the scripts that run, not like any other -- placed as if
        # they ran they left one of eight sessions half idle.
        # old -> new: the table of the same seconds with no suspended
        # script -> the table that places test_s.cscript after the others.
        seconds = {"test_a.cscript": 3.0, "test_b.cscript": 1.5,
                   "test_s.cscript": 9.0}
        text = (S.render_table(seconds, set(), "a run",
                               suspended={"test_s.cscript"}) + S.END + "\n")
        assert S.read_suspended(text) == ["test_s.cscript"]
        assert "local _cert_suspended test_s.cscript" in text
        plain = S.render_table(seconds, set(), "a run")
        assert "_cert_suspended" not in plain
        for n in S.COUNTS:
            assert {r[0]: r[3][n] for r in S.read_table(text)} == S.assign(
                seconds, set(), n, frozenset(), {"test_s.cscript"})
        # The scripts that run are balanced as if they were alone.
        alone = S.assign({"test_a.cscript": 3.0, "test_b.cscript": 1.5},
                         set(), 2)
        got = {r[0]: r[3][2] for r in S.read_table(text)}
        assert {k: got[k] for k in alone} == alone

    def test_a_runner_without_one_table_is_refused(self):
        with pytest.raises(ValueError):
            S.read_table("no table here")
        assert S.check("no table here") == ["the runner has no single "
                                            "shard table"]


class TestTheCommandLine:

    def _tree(self, tmp_path):
        """A copy of the scripts, a runner of three scripts and the
        scripts themselves, one serving on 5098."""
        (tmp_path / "scripts").mkdir()
        for f in ("cert_shards.py", "cert_verdict.py"):
            shutil.copy(os.path.join(_ROOT, "scripts", f),
                        tmp_path / "scripts" / f)
        test = tmp_path / "test"
        test.mkdir()
        blocks = "".join('capture noisily {\n    do "%s"\n}\n' % s for s in
                         ("test_a.cscript", "test_b.cscript",
                          "test_p.cscript"))
        (test / "run_all_cscripts.do").write_text(
            "* runner\n" + S.BEGIN + "\n" + S.END + "\n" + blocks)
        (test / "test_a.cscript").write_text("dash scatter mpg weight\n")
        (test / "test_b.cscript").write_text("display 1\n")
        (test / "test_p.cscript").write_text(
            "capture dash serve, port(5098) nobrowser\n")
        log = tmp_path / "timed.log"
        log.write_text("[ TIME] test_a.cscript timer=   10.000s wall=  10s\n"
                       "[ TIME] test_b.cscript timer=    1.000s wall=   1s\n"
                       "[ TIME] test_p.cscript timer=    4.000s wall=   4s\n")
        return tmp_path, log

    def _run(self, tree, *args):
        return subprocess.run(
            [sys.executable, str(tree / "scripts" / "cert_shards.py"), *args],
            capture_output=True, text=True, timeout=60)

    def test_write_then_check(self, tmp_path):
        tree, log = self._tree(tmp_path)
        r = self._run(tree, "check")
        assert r.returncode == 1 and "no row for" in r.stdout
        r = self._run(tree, "write", str(log), "the test's run")
        assert r.returncode == 0, r.stdout + r.stderr
        r = self._run(tree, "check")
        assert r.returncode == 0, r.stdout
        text = (tree / "test" / "run_all_cscripts.do").read_text()
        rows = S.read_table(text)
        assert [(r[0], r[1], r[2]) for r in rows] == [
            ("test_a.cscript", 10.0, False), ("test_b.cscript", 1.0, False),
            ("test_p.cscript", 4.0, True)]
        assert text.endswith('do "test_p.cscript"\n}\n')
        r = self._run(tree, "show")
        assert r.returncode == 0 and "N=2: 1: 10 s  2: 5 s" in r.stdout

    def test_check_finds_a_hand_edited_shard(self, tmp_path):
        tree, log = self._tree(tmp_path)
        assert self._run(tree, "write", str(log)).returncode == 0
        path = tree / "test" / "run_all_cscripts.do"
        text = path.read_text()
        bad = re.sub(r"(test_b\.cscript\s+1\.0 0  )(\d)", lambda m: m.group(1)
                     + ("1" if m.group(2) == "2" else "2"), text)
        assert bad != text
        path.write_text(bad)
        r = self._run(tree, "check")
        assert r.returncode == 1
        assert "not the balanced assignment" in r.stdout

    def test_rebalance_places_a_hand_edited_table_again(self, tmp_path):
        tree, log = self._tree(tmp_path)
        assert self._run(tree, "write", str(log)).returncode == 0
        path = tree / "test" / "run_all_cscripts.do"
        good = path.read_text()
        bad = re.sub(r"(test_b\.cscript\s+1\.0 0  )(\d)", lambda m: m.group(1)
                     + ("1" if m.group(2) == "2" else "2"), good)
        path.write_text(bad)
        assert self._run(tree, "check").returncode == 1
        r = self._run(tree, "rebalance")
        assert r.returncode == 0 and "placed the table" in r.stdout
        assert self._run(tree, "check").returncode == 0
        assert path.read_text() == good

    def test_check_finds_a_wrong_port_mark(self, tmp_path):
        tree, log = self._tree(tmp_path)
        assert self._run(tree, "write", str(log)).returncode == 0
        (tree / "test" / "test_b.cscript").write_text("dash serve\n")
        r = self._run(tree, "check")
        assert r.returncode == 1 and "fixed-port marks" in r.stdout

    def test_check_finds_a_wrong_every_mark(self, tmp_path):
        tree, log = self._tree(tmp_path)
        (tree / "test" / "test_b.cscript").write_text(
            "local k : environment DASH_CERT_SHARD\n")
        assert self._run(tree, "write", str(log)).returncode == 0
        path = tree / "test" / "run_all_cscripts.do"
        assert re.search(r"test_b\.cscript\s+1\.0 0  \* \* \* \* \* \* \* ///$",
                         path.read_text(), re.M)
        assert self._run(tree, "check").returncode == 0
        (tree / "test" / "test_b.cscript").write_text("display 1\n")
        r = self._run(tree, "check")
        assert r.returncode == 1 and "* marks" in r.stdout

    def test_write_keeps_the_release_tier_and_its_seconds(self, tmp_path):
        # A default run times no release-tier script: write keeps the
        # list and those scripts' seconds from the table it replaces.
        tree, log = self._tree(tmp_path)
        assert self._run(tree, "write", str(log)).returncode == 0
        path = tree / "test" / "run_all_cscripts.do"
        path.write_text(path.read_text().replace(
            S.END, "local _cert_release test_a.cscript\n" + S.END))
        log.write_text("[ TIME] test_b.cscript timer=    2.000s wall=   2s\n"
                       "[ TIME] test_p.cscript timer=    5.000s wall=   5s\n")
        r = self._run(tree, "write", str(log))
        assert r.returncode == 0, r.stdout + r.stderr
        text = path.read_text()
        assert S.read_release(text) == ["test_a.cscript"]
        assert {r[0]: r[1] for r in S.read_table(text)} == {
            "test_a.cscript": 10.0, "test_b.cscript": 2.0,
            "test_p.cscript": 5.0}
        assert self._run(tree, "check").returncode == 0
        r = self._run(tree, "show")
        assert "N=2 default: 1: 5 s  2: 2 s" in r.stdout, r.stdout

    def test_check_finds_a_release_script_the_runner_does_not_run(
            self, tmp_path):
        tree, log = self._tree(tmp_path)
        assert self._run(tree, "write", str(log)).returncode == 0
        path = tree / "test" / "run_all_cscripts.do"
        path.write_text(path.read_text().replace(
            S.END, "local _cert_release test_z.cscript\n" + S.END))
        r = self._run(tree, "check")
        assert r.returncode == 1
        assert "the release tier names a script the runner does not run: " \
            "test_z.cscript" in r.stdout

    def test_write_needs_every_script_timed(self, tmp_path):
        tree, log = self._tree(tmp_path)
        log.write_text("[ TIME] test_a.cscript timer=   10.000s wall=  10s\n")
        r = self._run(tree, "write", str(log))
        assert r.returncode == 1 and "times no run of" in r.stdout

    def test_usage(self, tmp_path):
        tree, _ = self._tree(tmp_path)
        assert self._run(tree).returncode == 2
        assert self._run(tree, "bogus").returncode == 2


class TestTheRunnerRunsOnlyItsShard:
    """The runner's text: the selection reads the two settings by value and
    refuses a bad one before anything runs, and every script's block runs
    only when that script is selected."""

    def test_every_block_is_guarded_by_its_own_name(self):
        src = _runner()
        lines = src.splitlines()
        for name in V.registered_scripts(src):
            i = next(j for j, l in enumerate(lines)
                     if re.match(r'^\s*do "(?:test/)?%s"\s*$' % re.escape(name),
                                 l))
            guard = 'local _cert_go : list posof "%s" in _cert_run' % name
            g = max(j for j in range(i) if lines[j].startswith(
                "local _cert_go : list posof"))
            assert lines[g] == guard, (name, lines[g])
            assert lines[g + 1] == "if `_cert_go' {", name
            assert lines[g + 2] == 'display as text "[ RUN ] %s"' % name

    def test_each_guard_closes_after_its_verdict(self):
        src = _runner()
        for name in V.registered_scripts(src):
            fail = '    display as error "[ FAIL] %s  (rc=`rc\')"' % name
            assert src.count(fail) == 1, name
            tail = src[src.index(fail):].split("\n")[1:4]
            assert tail == ["    local n_fail = `n_fail' + 1", "}", "}"], \
                (name, tail)

    def test_the_settings_are_read_and_checked_by_value_first(self):
        src = _runner()
        sel = src[src.index("// ---- selection: begin"):
                  src.index("// ---- selection: end ----")]
        assert "local _cert_sh : environment DASH_CERT_SHARD" in sel
        assert '"^[1-8]/[1-8]$"' in sel
        assert "local _cert_only : environment DASH_CERT_ONLY" in sel
        assert '"^[ A-Za-z0-9_.]*$"' in sel
        # Checked in Mata, on the local's value, before either is expanded.
        assert sel.index('st_local("_cert_sh")') < sel.index('"`_cert_sh\'"')
        assert sel.index('st_local("_cert_only")') < \
            sel.index('"`_cert_only\'"')
        # 3 -> 4: the release tier's DASH_CERT_TIER is checked the same way
        assert sel.count("exit 198") == 4
        assert "local _cert_tier : environment DASH_CERT_TIER" in sel
        assert '"^(default|release|all)?$"' in sel
        assert sel.index('st_local("_cert_tier")') < \
            sel.index('"`_cert_tier\'"')
        # Before the first script.
        assert src.index("// ---- selection: end ----") < \
            src.index('display as text "[ RUN ]')

    def test_the_tier_picks_the_scripts_unless_only_names_them(self):
        sel = _runner()
        sel = sel[sel.index("// ---- selection: begin"):
                  sel.index("// ---- selection: end ----")]
        assert 'if "`_cert_tier\'" == "default" local _cert_run : list ' \
            "_cert_run - _cert_release" in sel
        assert 'if "`_cert_tier\'" == "release" local _cert_run : list ' \
            "_cert_run & _cert_release" in sel
        # DASH_CERT_ONLY picks by name from every script, whatever the tier.
        assert sel.index('if "`_cert_only\'" != "" {') < sel.index(
            'if "`_cert_tier\'" == "default"')
        assert 'display as text "[ TIER] `_cert_tier\'"' in _runner()

    def test_a_star_row_runs_in_every_shard(self):
        sel = _runner()
        # "*" or "*r" (a split script's parts turned, 11nov2026).
        assert ('    if substr("`_cert_at\'", 1, 1) == "*" | '
                '"`_cert_at\'" == "`_cert_k\'" '
                "local _cert_run `_cert_run' `_cert_s'") in sel

    def test_the_log_says_which_shard_and_plan(self):
        src = _runner()
        assert ('display as text "[SHARD] `_cert_k\'/`_cert_N\': '
                '`_cert_nrun\' of `_cert_nall\' scripts"') in src
        assert src.index("[SHARD]") < src.index('display as text "[ RUN ]')
        # A shard with nothing planned (a DASH_CERT_ONLY subset) passes.
        assert "else if `n_pass' == 0 & `_cert_nrun' > 0 {" in src


class TestTheTableIsOneStataCommand:
    """Batch 34.1's gate (22oct2026): a row added after the table's last
    row, which had no `///', made Stata read the new row as a command
    (r(199)) and no certification script ran; the Python reader took it."""

    def test_every_row_but_the_last_continues_the_command(self):
        assert S.continuation_problems(_runner()) == []

    def test_a_row_after_an_unfinished_last_row_is_named(self):
        text = (S.BEGIN + "\nlocal _cert_shards ///\n"
                "    test_a.cscript    1.0 0  1 1 1 ///\n"
                "    test_b.cscript    1.0 0  1 1 1\n"
                "    test_c.cscript    1.0 0  1 1 1\n" + S.END + "\n")
        assert S.continuation_problems(text) == [
            "test_b.cscript's row ends the table's command, but "
            "test_c.cscript's row follows it"]
        good = text.replace("1 1 1\n    test_c", "1 1 1 ///\n    test_c")
        assert S.continuation_problems(good) == []
        bad = good.replace("test_c.cscript    1.0 0  1 1 1\n",
                           "test_c.cscript    1.0 0  1 1 1 ///\n")
        assert S.continuation_problems(bad) == [
            "the table's last row, test_c.cscript's, continues "
            "into the next line"]


class TestTheSplitScriptsAreTurned:
    """11nov2026: every split script's part 1 is its longest, and with
    eight sessions all of them ran in session 1 (542 s, session 8 168 s).
    The table turns each script's parts so that the sessions even out."""

    def test_the_parts_are_the_scripts_own_rule(self):
        text = ("local w99_secs S00 1 S01 9 S02 23 S03 29\n"
                "    sec = J(rows(ids), 1, 1)\n"
                "* ==== S00 a ====\n* ==== S01 b ====\n"
                "* ==== S02 c ====\n* ==== S03 d ====\n* ==== S04 e ====\n")
        # Longest first onto the least loaded part; S04 is not listed and
        # counts the script's default, 1 s.
        assert S.split_parts(text, 2) == [31.0, 32.0]
        assert S.split_parts(text, 3) == [29.0, 23.0, 11.0]
        assert S.split_parts(text, 8) == [29.0, 23.0, 9.0, 1.0, 1.0,
                                          0.0, 0.0, 0.0]
        # Scaled to the table's seconds.
        assert S.split_parts(text, 3, 126.0) == [58.0, 46.0, 22.0]
        # No blocks: an even share.
        assert S.split_parts("", 4, 8.0) == [2.0] * 4

    def test_the_real_scripts_parts_cover_their_seconds(self):
        rows = S.read_table(_runner())
        seconds = {r[0]: r[1] for r in rows}
        every = {r[0] for r in rows if S.is_every(r[3][2])}
        for n in S.COUNTS:
            for s, p in S.parts_of(seconds, every, n, S._cscript_text).items():
                assert len(p) == n
                assert abs(sum(p) - seconds[s]) < 1e-6, (s, n)

    def test_a_turn_puts_the_longest_part_on_the_least_loaded_session(self):
        r, load = S._turn([10.0, 0.0, 0.0], [5.0, 1.0, 0.0], 3)
        assert r == 1 and load == [10.0, 5.0, 1.0]
        # Equal loads: no turn.
        assert S._turn([0.0, 0.0], [3.0, 1.0], 2) == (0, [3.0, 1.0])

    def test_two_like_scripts_are_turned_apart(self):
        seconds = {"test_a.cscript": 10.0, "test_b.cscript": 10.0}
        parts = {"test_a.cscript": [10.0, 0.0],
                 "test_b.cscript": [10.0, 0.0]}
        out = S.assign(seconds, set(), 2, set(seconds), frozenset(), parts)
        assert sorted(out.values()) == ["*", "*1"]
        assert S.loads(seconds, out, 2, parts) == [10.0, 10.0]
        # Without the parts, the old even share.
        out = S.assign(seconds, set(), 2, set(seconds))
        assert out == {"test_a.cscript": "*", "test_b.cscript": "*"}
        assert S.loads(seconds, out, 2) == [10.0, 10.0]

    def test_a_turned_row_reads_back(self):
        seconds = {"test_a.cscript": 10.0, "test_b.cscript": 10.0,
                   "test_c.cscript": 4.0}
        every = {"test_a.cscript", "test_b.cscript"}
        texts = {s: "* ==== S00 x ====\n* ==== S01 y ====\n"
                    "local w1_secs S00 9 S01 1\n" for s in every}
        text = (S.render_table(seconds, set(), "a run", every,
                               text_of=texts.__getitem__) + S.END + "\n")
        rows = {r[0]: r[3] for r in S.read_table(text)}
        assert set(rows) == set(seconds)
        # Like parts, so one of the two is turned for every N.
        for n in S.COUNTS:
            assert {rows["test_a.cscript"][n], rows["test_b.cscript"][n]} \
                != {S.EVERY}, n
            assert S.is_every(rows["test_a.cscript"][n])
            assert 0 <= S.turn_of(rows["test_b.cscript"][n]) < n
        assert V.every_shard_scripts(text) == ["test_a.cscript",
                                               "test_b.cscript"]

    def test_every_split_script_asks_for_its_turned_part(self):
        helpers = open(os.path.join(_HERE, "cert_helpers.do")).read()
        assert "program define cert_split_part, rclass" in helpers
        assert "return(mod(k - 1 - r + n, n) + 1)" in helpers
        rows = S.read_table(_runner())
        # Flipped (WP-50 50-02): the scripts were the starred rows; that was
        # wrong because a short template-made truth script now runs whole
        # (A-3, D-50-02.b) and is not starred, yet still asks for its part
        # (its part is every block).  Now: every script that splits itself.
        every = sorted(r[0] for r in rows
                       if S.splits_itself(S._cscript_text(r[0])))
        assert len(every) >= 16
        for name in every + ["templates/wp_truth_template.cscript"]:
            text = open(os.path.join(_HERE, name)).read()
            m = re.search(r'^cert_split_part "(test_wp[\w@]+_truth\.cscript)"'
                          r" `(w[\w@]+)_k' `\2_N'\nlocal \2_p = r\(part\)\n"
                          r'mata: _\2_part\("\1", st_local\("\2_secs"\), '
                          r"`\2_p', `\2_N'\)$", text, re.M)
            assert m, name
            if not name.startswith("templates/"):
                assert m.group(1) == name
            # After cert_helpers.do is loaded.
            assert text.index('do "cert_helpers.do"') < m.start(), name


# ---------------------------------------------------------------------------
# WP-50 50-02: the split rule, the block seconds and add
# ---------------------------------------------------------------------------

#: A template-made truth script's text, as the rule reads it: it splits
#: itself and can run whole.
_WHOLE_TEXT = ("local w47_sh : environment DASH_CERT_SHARD\n"
               'mata: st_local("w47_whole", strofreal(_w47_whole('
               '"run_all_cscripts.do", "test_wp47_truth.cscript", 2)))\n')
#: test_wp30_truth.cscript's kind: it splits itself and cannot run whole.
_SPLIT_TEXT = "local w30_sh : environment DASH_CERT_SHARD\n"


class TestTheSplitRule:

    def test_split_min(self):
        # Half of one session's balanced load over the gate's 8 sessions.
        assert S.SESSIONS == 8 and S.SPLIT_SHARE == 0.5
        assert S.split_min({"a": 600, "b": 300, "c": 300}) == 75.0

    def test_the_sessions_are_the_gates(self):
        # SESSIONS is scripts/run_all_tests.sh's DASH_CERT_SESSIONS default.
        with open(os.path.join(_ROOT, "scripts", "run_all_tests.sh"),
                  encoding="utf-8") as fh:
            m = re.search(r'^cs="\$\{DASH_CERT_SESSIONS:-(\d+)\}"$',
                          fh.read(), re.M)
        assert m and int(m.group(1)) == S.SESSIONS

    def test_what_runs_whole(self):
        assert S.runs_whole(_WHOLE_TEXT)
        assert not S.runs_whole(_SPLIT_TEXT)
        assert not S.runs_whole("_w47_whole_x(1)\n")

    def test_a_short_whole_capable_script_runs_whole(self):
        texts = {"test_a.cscript": "display 1\n",
                 "test_short.cscript": _WHOLE_TEXT,
                 "test_long.cscript": _WHOLE_TEXT,
                 "test_w30.cscript": _SPLIT_TEXT}
        seconds = {"test_a.cscript": 100.0, "test_short.cscript": 10.0,
                   "test_long.cscript": 60.0, "test_w30.cscript": 5.0}
        # 175 s over 8 sessions: SPLIT_MIN 10.9 s.
        assert S.split_min(seconds) == 0.5 * 175.0 / 8
        every = S.starred_by_rule(seconds, texts.get)
        assert every == {"test_long.cscript", "test_w30.cscript"}
        text = (S.render_table(seconds, set(), "a run", every)
                + S.END + "\n")
        rows = {r[0]: r[3] for r in S.read_table(text)}
        for n in S.COUNTS:
            assert isinstance(rows["test_short.cscript"][n], int), n
            assert S.is_every(rows["test_long.cscript"][n]), n
            assert S.is_every(rows["test_w30.cscript"][n]), n
        # A script that cannot be read is not starred.
        assert S.starred_by_rule(seconds, {}.get) == set()

    def test_every_starred_part_has_a_block(self):
        three = "".join("* ==== S%02d x ====\n" % i for i in range(3))
        probs = S.parts_check(three, {"S00": 9}, "test_x.cscript")
        assert probs == ["test_x.cscript: a part of %d has no block "
                         "(3 blocks)" % n for n in (4, 5, 6, 7, 8)]
        eight = "".join("* ==== S%02d x ====\n" % i for i in range(8))
        assert S.parts_check(eight, {}, "test_x.cscript") == []

    def test_the_real_table_follows_the_rule(self):
        rows = S.read_table(_runner())
        seconds = {r[0]: r[1] for r in rows}
        starred = {r[0] for r in rows if S.is_every(r[3][2])}
        assert starred == S.starred_by_rule(seconds, S._text_or_none)
        low = S.split_min(seconds)
        for r in rows:
            if S.runs_whole(S._cscript_text(r[0])) and r[1] < low:
                assert all(isinstance(v, int) for v in r[3].values()), r


class TestTheBlockSeconds:

    def test_from_log(self):
        log = ("S01 start 20 Oct 2026 10:00:01\n"
               ". display as text \"S01 end \" c(current_date)\n"
               "S01 end 20 Oct 2026 10:00:05\n"
               "[ TIME] test_wp47_truth.cscript timer=9.0s wall=9.0s\n")
        assert S.block_seconds_from_log(log) == {
            "test_wp47_truth.cscript": {"S01": 4}}

    def test_repeats_logs_wraps_and_the_floor(self):
        log = ("S02 start 20 Oct 2026 23:59:58\n"
               "S02 end 21 Oct 2026 00:00:03\n"
               "S03 start 23:59:59\nS03 end 00:00:01\n"
               "S04 start 20 Oct 2026 10:00:00\n"
               "S04 end 20 Oct 2026 10:00:00\n"
               "S02 start 20 Oct 2026 10:00:00\n"
               "S02 end 20 Oct 2026 10:00:02\n"
               "[ TIME] test_wp47_truth.cscript timer=9.0s wall=9.0s\n"
               # Another session's log, put after the first.
               "S05 start 20 Oct 2026 10:00:00\n"
               "S05 end 20 Oct 2026 10:00:07\n"
               "[ TIME] test_other.cscript timer=1.0s wall=1.0s\n"
               "S03 start 20 Oct 2026 10:00:00\n"
               "S03 end 20 Oct 2026 10:00:03\n"
               "[ TIME] test_wp47_truth.cscript timer=9.0s wall=9.0s\n")
        assert S.block_seconds_from_log(log) == {
            "test_wp47_truth.cscript": {"S02": 7, "S03": 5, "S04": 1},
            "test_other.cscript": {"S05": 7}}

    def test_render_and_read_back(self):
        text = S.render_block_seconds(
            {"test_wp47_truth.cscript": {"S01": 4, "S00": 1}}, "a run")
        lines = text.splitlines()
        assert lines[0] == S.SECS_BEGIN and lines[-1] == S.SECS_END
        assert "// secs test_wp47_truth.cscript S00 1 S01 4" in lines
        assert S.read_block_seconds(text) == {
            "test_wp47_truth.cscript": {"S00": 1.0, "S01": 4.0}}
        assert S.read_block_seconds("nothing") == {}
        # Put directly after the shard table, then replaced in place.
        runner = "a\n" + S.END + "\nb\n"
        once = S.put_block_seconds(runner, text)
        assert once == "a\n" + S.END + "\n" + text + "b\n"
        new = S.render_block_seconds({}, "another run")
        assert S.put_block_seconds(once, new) == \
            "a\n" + S.END + "\n" + new + "b\n"

    def test_a_split_template_script_takes_the_runners_seconds(self):
        text = (_WHOLE_TEXT + "* ==== S00 a ====\n* ==== S01 b ====\n"
                "* ==== S02 c ====\n")
        texts = {"test_wp47_truth.cscript": text}
        parts = S.parts_of({"test_wp47_truth.cscript": 30.0},
                           set(texts), 2, texts.get,
                           {"test_wp47_truth.cscript": {"S01": 4, "S02": 1}})
        # S01 4 to part 1, S00 1 and S02 1 to part 2; scaled to 30 s.
        assert parts == {"test_wp47_truth.cscript": [20.0, 10.0]}
        # No line: S00 1 and every other block 1 s.
        parts = S.parts_of({"test_wp47_truth.cscript": 30.0},
                           set(texts), 3, texts.get, {})
        assert parts == {"test_wp47_truth.cscript": [10.0, 10.0, 10.0]}

    def test_the_real_runner_lists_every_template_made_script(self):
        secs = S.read_block_seconds(_runner())
        made = sorted(s for s in V.registered_scripts(_runner())
                      if S.runs_whole(S._cscript_text(s)))
        assert len(made) >= 15  # wp33..38, wp40..47, wp49, wp51
        assert sorted(secs) == made
        for s in made:
            ids = set(S.block_ids(S._cscript_text(s)))
            assert set(secs[s]) <= ids, s
            assert all(v >= 1 for v in secs[s].values()), s


class TestAdd:

    _tree = TestTheCommandLine._tree
    _run = TestTheCommandLine._run

    def test_add_places_a_new_script(self, tmp_path):
        tree, log = self._tree(tmp_path)
        # 109 s over 8 sessions: SPLIT_MIN 6.8 s, so the 1 s row is whole.
        log.write_text(log.read_text().replace("timer=   10.000s",
                                               "timer=  100.000s"))
        assert self._run(tree, "write", str(log)).returncode == 0
        path = tree / "test" / "run_all_cscripts.do"
        (tree / "test" / "test_wp99_truth.cscript").write_text(
            _WHOLE_TEXT.replace("47", "99") + "* ==== S00 a ====\n")
        path.write_text(path.read_text() + 'capture noisily {\n'
                        '    do "test_wp99_truth.cscript"\n}\n')
        r = self._run(tree, "check")
        assert r.returncode == 1 and "no row for: test_wp99" in r.stdout
        r = self._run(tree, "add", "test_wp99_truth.cscript")
        assert r.returncode == 0, r.stdout + r.stderr
        assert "added test_wp99_truth.cscript at 1.0 s" in r.stdout
        r = self._run(tree, "check")
        assert r.returncode == 0, r.stdout
        rows = {x[0]: x for x in S.read_table(path.read_text())}
        assert rows["test_wp99_truth.cscript"][1] == 1.0
        assert all(isinstance(v, int)
                   for v in rows["test_wp99_truth.cscript"][3].values())
        # Twice, or a script the runner does not run: refused.
        r = self._run(tree, "add", "test_wp99_truth.cscript")
        assert r.returncode == 1 and "already has a row" in r.stdout
        r = self._run(tree, "add", "test_zz.cscript")
        assert r.returncode == 1 and "not a script the runner runs" in r.stdout

    def test_write_puts_the_block_seconds_after_the_table(self, tmp_path):
        tree, log = self._tree(tmp_path)
        (tree / "test" / "test_b.cscript").write_text(
            _WHOLE_TEXT + "* ==== S00 a ====\n* ==== S01 b ====\n")
        log.write_text("[ TIME] test_a.cscript timer=   10.000s wall=  10s\n"
                       "S01 start 20 Oct 2026 10:00:00\n"
                       "S01 end 20 Oct 2026 10:00:03\n"
                       "[ TIME] test_b.cscript timer=    4.000s wall=   4s\n"
                       "[ TIME] test_p.cscript timer=    4.000s wall=   4s\n")
        r = self._run(tree, "write", str(log), "the test's run")
        assert r.returncode == 0, r.stdout + r.stderr
        path = tree / "test" / "run_all_cscripts.do"
        text = path.read_text()
        assert S.read_block_seconds(text) == {
            "test_b.cscript": {"S01": 3.0}}
        at = text.index(S.END) + len(S.END) + 1
        assert text[at:].startswith(S.SECS_BEGIN)
        # 18 s over 8: test_b (4 s) is at SPLIT_MIN 1.1 s or more: starred.
        rows = {x[0]: x[3] for x in S.read_table(text)}
        assert all(S.is_every(v) for v in rows["test_b.cscript"].values())
        assert self._run(tree, "check").returncode == 1  # 2 blocks < 8 parts
        assert "test_b.cscript: a part of 3 has no block" in \
            self._run(tree, "check").stdout
        # rebalance keeps the block seconds and the table as written.
        assert self._run(tree, "rebalance").returncode == 0
        assert path.read_text() == text


class TestTheSuspendedScripts:
    """The served application is suspended (25nov2026): the scripts wholly
    about it are named in the runner's ``local _cert_suspended`` line, run
    in no tier unless DASH_SERVED_TESTS is 1, and are said to be suspended
    in the run's output -- never passed."""

    FIVE = ["test_e2e_serve.cscript", "test_serve_browser.cscript",
            "test_serve_launch.cscript", "test_serve_options.cscript",
            "test_server_build.cscript"]

    def test_the_real_table_names_the_five(self):
        assert S.read_suspended(_runner()) == self.FIVE
        names = {r[0] for r in S.read_table(_runner())}
        assert set(self.FIVE) <= names
        # The one active test of the served application runs.
        assert "test_served_suspended.cscript" in names
        assert "test_served_suspended.cscript" not in self.FIVE

    def test_check_refuses_a_bad_suspended_list(self):
        src = _runner()
        line = "local _cert_suspended " + " ".join(self.FIVE)
        assert src.count(line) == 1
        probs = S.check(src.replace(line, line + " test_nosuch.cscript"))
        assert any("suspended scripts name a script the runner does not run"
                   in p for p in probs), probs
        probs = S.check(src.replace(line, line + " " + self.FIVE[0]))
        assert any("name a script twice" in p for p in probs), probs
        probs = S.check(src.replace(line, line + " test_wp30_truth.cscript"))
        assert any("a suspended script runs in every shard" in p
                   for p in probs), probs

    def test_the_runner_leaves_them_out_unless_switched_on(self):
        src = _runner()
        sel = src[src.index("// ---- served: begin"):
                  src.index("// ---- served: end ----")]
        # Inside the selection, after the tier and DASH_CERT_ONLY picked.
        assert src.index("// ---- selection: begin") < src.index(
            "// ---- served: begin") < src.index("// ---- selection: end")
        assert src.index("_cert_run & _cert_release") < src.index(
            "// ---- served: begin")
        assert "local _cert_served : environment DASH_SERVED_TESTS" in sel
        # On is "1" and nothing else, compared as a value, never expanded
        # into a command.
        assert "if `\"`macval(_cert_served)'\"' == \"1\" {" in sel
        assert "global DASH_SERVED_TESTS 1" in sel
        assert "local _cert_run : list _cert_run - _cert_suspended" in sel
        assert "local _cert_susp : list _cert_run & _cert_suspended" in sel
        assert sel.index("_cert_run & _cert_suspended") < sel.index(
            "_cert_run - _cert_suspended")
        # The counts are taken after they are left out.
        assert src.index("// ---- served: end ----") < src.index(
            "local _cert_nrun : word count")

    def test_the_run_says_each_one_is_suspended_and_not_passed(self):
        src = _runner()
        assert 'display as text "[SERVED] `_cert_served\'"' in src
        say = ('foreach _cert_s of local _cert_susp {\n'
               '    display as text "[ SUSP] `_cert_s\'  (the served '
               'application is suspended; not run, not passed)"\n}')
        assert src.count(say) == 1
        assert src.index(say) < src.index('display as text "[ RUN ]')
        # No block counts a suspended script as passed or skipped: the
        # words are said once, before any script, and the summary counts
        # them apart.
        assert src.count("[ SUSP]") == 3  # the comment, its twin, the line
        assert "Suspended, not run: `_cert_nsusp' script(s)" in src

    def test_the_helpers_set_the_switch_after_cscript(self):
        # cscript drops every global, so each script's switch is set where
        # dash_nobrowser is: in cert_helpers.do, from the environment.
        helpers = open(os.path.join(_HERE, "cert_helpers.do")).read()
        assert ("local _cert_served_env : environment DASH_SERVED_TESTS"
                in helpers)
        assert ("if `\"`macval(_cert_served_env)'\"' == \"1\" global "
                "DASH_SERVED_TESTS 1") in helpers

    def test_write_keeps_a_suspended_scripts_seconds(self, tmp_path,
                                                     monkeypatch):
        # A run with the served application's tests off times none of them.
        seconds = {"test_a.cscript": 3.0, "test_s.cscript": 9.0}
        runner = tmp_path / "run_all_cscripts.do"
        runner.write_text(
            "".join('    do "%s"\n' % s for s in seconds)
            + S.render_table(seconds, set(), "a run",
                             suspended={"test_s.cscript"}) + S.END + "\n")
        log = tmp_path / "run.log"
        log.write_text("[ TIME] test_a.cscript timer=    4.000s wall=     4s\n")
        monkeypatch.setattr(S, "RUNNER", str(runner))
        monkeypatch.setattr(S, "_cscript_text", lambda name: "")
        assert S.main(["cert_shards.py", "write", str(log)]) == 0
        text = runner.read_text()
        assert {r[0]: r[1] for r in S.read_table(text)} == {
            "test_a.cscript": 4.0, "test_s.cscript": 9.0}
        assert S.read_suspended(text) == ["test_s.cscript"]

    def test_a_script_that_asks_the_switch_sets_it_first(self):
        # cscript drops every global: a script that asks $DASH_SERVED_TESTS
        # loads cert_helpers.do or reads the environment itself, after its
        # cscript line and before the first place it asks -- or its served
        # cases could never be switched back on.
        import glob
        for path in sorted(glob.glob(os.path.join(_HERE, "*.cscript"))):
            text = open(path, encoding="utf-8").read()
            if '"$DASH_SERVED_TESTS"' not in text:
                continue
            name = os.path.basename(path)
            first = text.index('"$DASH_SERVED_TESTS"')
            start = text.index("\ncscript ")
            sets = [text.find(s, start) for s in (
                'do "cert_helpers.do"',
                "local _served_env : environment DASH_SERVED_TESTS")]
            sets = [i for i in sets if i >= 0]
            assert sets and min(sets) < first, name
