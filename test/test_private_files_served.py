"""The served application's tests of test_private_files.py.

Split from test_private_files.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_private_files.py.
"""
import pytest  # noqa: F401

import test_private_files as _src
from split_helpers import helpers_of
from test_private_files import (  # noqa: F401
    _DF, _PID, _ROOT, _RecStdin, _SPEC, _UID, _alarm, _boot, _built_app,
    _fake_proc_class, _free_port, _inputs, _kill_listeners, _main,
    _mode, _parse_frame, _swap_run, _umask, _unalarm, _unsafe,
    _wait_health, _written_run_app, dr, errno, hashlib, io, json,
    make_data_json, os, shutil, signal, stat, subprocess, sys,
    threading, time, types, warnings)


class TestTheServedAppIsPrivate(helpers_of(_src.TestTheServedAppIsPrivate)):
    def test_the_launch_route_writes_the_app_0600(self, tmp_path):
        sp, dp = _inputs(tmp_path)
        for mask, name in ((0o022, "S_1.000003"), (0o002, "S_1.000004")):
            out = str(tmp_path / name)
            with _umask(mask):
                _main(sp, dp, out, mode="server", launch=True)
            assert oct(_mode(out)) == oct(0o600), (mask, name)

    def test_the_launch_route_deletes_spec_and_data_inside_a_run_dir_and_never_elsewhere(  # noqa: E501
            self, tmp_path):
        run = getattr(dr, "_dash_run_open")(str(tmp_path))
        with open(run["spec"], "w") as fh:
            json.dump(_SPEC, fh)
        with open(run["data"], "w") as fh:
            json.dump(make_data_json(_DF), fh)
        _main(run["spec"], run["data"], run["app"], mode="server",
              launch=True)
        assert os.path.exists(run["app"])
        assert not os.path.exists(run["spec"])
        assert not os.path.exists(run["data"])
        # Elsewhere: the user's files are never erased.
        sp, dp = _inputs(tmp_path, sub="mine")
        out = str(tmp_path / "mine" / "S_2.000001")
        _main(sp, dp, out, mode="server", launch=True)
        assert os.path.exists(sp) and os.path.exists(dp)

    def test_main_unlinks_only_when_all_three_paths_share_a_run_dir_under_dash_uid(  # noqa: E501
            self, tmp_path):
        run_of = getattr(dr, "_dash_private_run_of")

        def _case(root_name, root_mode, spec_elsewhere=False, sub="c"):
            base = tmp_path / sub
            base.mkdir()
            root = base / root_name
            root.mkdir()
            os.chmod(str(root), root_mode)
            rundir = root / ("run-%d-abc" % _PID)
            rundir.mkdir(mode=0o700)
            spec_dir = (base / "other") if spec_elsewhere else rundir
            spec_dir.mkdir(exist_ok=True)
            sp = spec_dir / "spec.json"
            dp = rundir / "data.json"
            sp.write_text(json.dumps(_SPEC))
            dp.write_text(json.dumps(make_data_json(_DF)))
            app = str(rundir / "app.py")
            _main(str(sp), str(dp), app, mode="server", launch=True)
            return sp, dp, app

        # A run-* folder under a parent not named dash-<uid>.
        sp, dp, app = _case("notdash", 0o700, sub="a")
        assert run_of(app) is None
        assert sp.exists() and dp.exists()
        # A dash-<uid> parent of mode 0755.
        sp, dp, app = _case("dash-%d" % _UID, 0o755, sub="b")
        assert run_of(app) is None
        assert sp.exists() and dp.exists()
        # The spec in another folder.
        sp, dp, app = _case("dash-%d" % _UID, 0o700, spec_elsewhere=True,
                            sub="d")
        assert run_of(app) == os.path.dirname(app)
        assert sp.exists() and dp.exists()

    def test_a_dash_build_server_app_is_0600(self, tmp_path):
        sp, dp = _inputs(tmp_path)
        for mask, name in ((0o022, "app.py"), (0o002, "app2.py")):
            out = str(tmp_path / name)
            with _umask(mask):
                _main(sp, dp, out, mode="server")
            assert oct(_mode(out)) == oct(0o600), (mask, name)

    def test_replacing_a_server_app_writes_a_new_0600_file(self, tmp_path):
        sp, dp = _inputs(tmp_path)
        out = tmp_path / "app.py"
        out.write_text("OLD")
        os.chmod(str(out), 0o644)
        with open(str(out)) as held:
            _main(sp, dp, str(out), mode="server")
            assert oct(_mode(str(out))) == oct(0o600)
            assert "_DATA_B64" in out.read_text()
            assert held.read() == "OLD"

    def test_a_link_at_a_server_app_path_is_refused_and_its_target_kept(
            self, tmp_path):
        sp, dp = _inputs(tmp_path)
        victim = tmp_path / "victim.txt"
        victim.write_text("V")
        os.chmod(str(victim), 0o644)
        link = tmp_path / "app.py"
        os.symlink(str(victim), str(link))
        with pytest.raises(Exception) as ei:
            _main(sp, dp, str(link), mode="server")
        assert isinstance(ei.value, _unsafe()), repr(ei.value)
        assert "refused to write" in str(ei.value)
        assert "it is a link" in str(ei.value)
        assert victim.read_text() == "V"
        assert oct(_mode(str(victim))) == oct(0o644)
        assert os.path.islink(str(link))

    def test_a_user_named_folder_that_others_can_read_is_neither_refused_nor_remoded(  # noqa: E501
            self, tmp_path, capsys):
        sp, dp = _inputs(tmp_path)
        for mode in (0o755, 0o777):
            pub = tmp_path / ("pub%o" % mode)
            pub.mkdir()
            os.chmod(str(pub), mode)
            out = str(pub / "app.py")
            _main(sp, dp, out, mode="server")
            assert oct(_mode(out)) == oct(0o600)
            assert oct(_mode(str(pub))) == oct(mode)
        assert "dash: note:" not in capsys.readouterr().out

    def test_another_accounts_file_at_a_server_app_path_is_refused(
            self, tmp_path, monkeypatch):
        sp, dp = _inputs(tmp_path)
        out = tmp_path / "app.py"
        out.write_text("THEIRS")
        monkeypatch.setattr(os, "getuid", lambda: _UID + 1)
        with pytest.raises(Exception) as ei:
            _main(sp, dp, str(out), mode="server")
        assert isinstance(ei.value, _unsafe()), repr(ei.value)
        assert "it belongs to another account" in str(ei.value)
        assert out.read_text() == "THEIRS"

    def test_a_refused_port_leaves_an_existing_server_app_untouched(
            self, tmp_path):
        """Guard: the name is cleared only once the source is complete."""
        import argparse
        sp, dp = _inputs(tmp_path)
        out = tmp_path / "app.py"
        out.write_text("OLD")
        with pytest.raises(argparse.ArgumentTypeError):
            _main(sp, dp, str(out), mode="server", port=99999)
        assert out.read_text() == "OLD"
        spec = json.loads(json.dumps(_SPEC))
        spec["build_options"]["port"] = "99999"
        sp2, dp2 = _inputs(tmp_path, spec=spec, sub="in2")
        with pytest.raises(argparse.ArgumentTypeError):
            _main(sp2, dp2, str(out), mode="server")
        assert out.read_text() == "OLD"


class TestThePrivateClearName(helpers_of(_src.TestThePrivateClearName)):
    def test_a_missing_name_is_left_missing(self, tmp_path):
        clear = getattr(dr, "_dash_private_clear_name")
        p = str(tmp_path / "app.py")
        assert clear(p) is None
        assert not os.path.lexists(p)

    def test_an_own_regular_file_is_removed(self, tmp_path):
        clear = getattr(dr, "_dash_private_clear_name")
        p = tmp_path / "app.py"
        p.write_text("x")
        clear(str(p))
        assert not os.path.lexists(str(p))

    def test_a_link_is_refused_and_kept(self, tmp_path):
        clear = getattr(dr, "_dash_private_clear_name")
        victim = tmp_path / "victim.txt"
        victim.write_text("V")
        link = tmp_path / "app.py"
        os.symlink(str(victim), str(link))
        with pytest.raises(Exception) as ei:
            clear(str(link))
        assert isinstance(ei.value, _unsafe()), repr(ei.value)
        assert "refused to write" in str(ei.value)
        assert "it is a link" in str(ei.value)
        assert os.path.islink(str(link))
        assert victim.read_text() == "V"

    def test_a_folder_or_fifo_is_refused(self, tmp_path):
        clear = getattr(dr, "_dash_private_clear_name")
        d = tmp_path / "app.py"
        d.mkdir()
        with pytest.raises(Exception) as ei:
            clear(str(d))
        assert isinstance(ei.value, _unsafe())
        assert "it is not a regular file" in str(ei.value)
        assert d.is_dir()
        f = tmp_path / "fifo.py"
        os.mkfifo(str(f))
        with pytest.raises(Exception) as ei:
            clear(str(f))
        assert isinstance(ei.value, _unsafe())
        assert "it is not a regular file" in str(ei.value)
        assert stat.S_ISFIFO(os.lstat(str(f)).st_mode)

    def test_another_accounts_file_is_refused(self, tmp_path, monkeypatch):
        clear = getattr(dr, "_dash_private_clear_name")
        p = tmp_path / "app.py"
        p.write_text("THEIRS")
        monkeypatch.setattr(os, "getuid", lambda: _UID + 1)
        with pytest.raises(Exception) as ei:
            clear(str(p))
        assert isinstance(ei.value, _unsafe())
        assert "it belongs to another account" in str(ei.value)
        assert p.read_text() == "THEIRS"


class TestTheServedAppWritesNoFile:

    def test_the_generated_app_has_no_file_writing_call(self, tmp_path):
        """Guard (R-3, flipped in place by WP-29 P0.12a, index override
        "Served app writes"): the served app writes only through
        ``_dash_private_page`` -- one ``tempfile.mkdtemp`` folder, one
        ``os.open`` with ``O_CREAT``, ``O_EXCL`` and ``O_NOFOLLOW`` at
        ``0o600`` and its ``os.fdopen`` write -- and removes only the
        folders that makes: ``_dash_private_page``'s own failure path,
        ``_dash_bokeh_serve_key``'s ``atexit`` removal of ``d``, and
        ``__main__``'s removal of ``_dash_open_dir`` and ``_DASH_LINK_DIR``.
        Any other write, in any scope, fails it."""
        import ast
        out = _built_app(tmp_path)
        with open(out, encoding="utf-8") as fh:
            tree = ast.parse(fh.read())
        parents = {}
        for node in ast.walk(tree):
            for child in ast.iter_child_nodes(node):
                parents[child] = node

        def scope(node):
            n = node
            while n in parents:
                n = parents[n]
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    return n.name
                if isinstance(n, ast.If) and "__main__" in ast.dump(n.test) \
                        and isinstance(n.test, ast.Compare) and \
                        isinstance(n.test.ops[0], ast.Eq):
                    return "__main__"
            return "<module>"

        def first_arg(call):
            if call.args and isinstance(call.args[0], ast.Name):
                return call.args[0].id
            return None

        def flag_names(expr):
            return {n.attr for n in ast.walk(expr)
                    if isinstance(n, ast.Attribute)}

        aliases = {"tempfile", "shutil", "_tempfile", "_shutil"}
        hits = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                f = node.func
                if isinstance(f, ast.Name) and f.id == "open":
                    mode = None
                    if len(node.args) > 1 and isinstance(
                            node.args[1], ast.Constant):
                        mode = node.args[1].value
                    for k in node.keywords:
                        if k.arg == "mode" and isinstance(k.value,
                                                          ast.Constant):
                            mode = k.value.value
                    if mode and any(c in str(mode) for c in "wax+"):
                        hits.append((scope(node), "open(%r)" % mode, node))
                if isinstance(f, ast.Attribute):
                    if f.attr in ("write_text", "write_bytes"):
                        hits.append((scope(node), f.attr, node))
                    if isinstance(f.value, ast.Name) and \
                            f.value.id == "os" and f.attr == "open":
                        hits.append((scope(node), "os.open", node))
                    if isinstance(f.value, ast.Name) and \
                            f.value.id == "os" and f.attr == "fdopen":
                        mode = node.args[1].value if len(node.args) > 1 \
                            and isinstance(node.args[1], ast.Constant) \
                            else None
                        if mode and any(c in str(mode) for c in "wax+"):
                            hits.append((scope(node), "os.fdopen", node))
            if isinstance(node, ast.Attribute) and \
                    isinstance(node.value, ast.Name) and \
                    node.value.id in aliases:
                hits.append((scope(node), "%s.%s" % (node.value.id,
                                                     node.attr), node))

        def read_opener(node):
            """WP-30 P1.25b: ``os.open`` as the ``opener=`` lambda of an
            ``open(path, "rb")`` that adds only ``O_NONBLOCK`` to the
            read's own flags (_read_scheme_lines): a read, not a write."""
            lam = parents.get(node)
            kw = parents.get(lam)
            call = parents.get(kw)
            if not (isinstance(lam, ast.Lambda) and lam.body is node
                    and isinstance(kw, ast.keyword) and kw.arg == "opener"
                    and isinstance(call, ast.Call)
                    and isinstance(call.func, ast.Name)
                    and call.func.id == "open" and len(call.args) > 1
                    and isinstance(call.args[1], ast.Constant)
                    and call.args[1].value == "rb"):
                return False
            # os.open(p, fl | getattr(os, "O_NONBLOCK", 0)), *fl* the
            # lambda's own parameter: the flags open() chose for "rb".
            fl = node.args[1] if len(node.args) == 2 else None
            params = [a.arg for a in lam.args.args]
            return (isinstance(fl, ast.BinOp) and isinstance(fl.op, ast.BitOr)
                    and len(params) == 2
                    and isinstance(fl.left, ast.Name)
                    and fl.left.id == params[1]
                    and ast.unparse(fl.right)
                    == "getattr(os, 'O_NONBLOCK', 0)")

        allowed, bad, page = [], [], set()
        for where, what, node in hits:
            up = parents.get(node)
            ok = False
            if what == "os.open" and read_opener(node):
                ok = True
            elif where == "_dash_private_page":
                if what == "tempfile.mkdtemp" and isinstance(up, ast.Call) \
                        and [k.arg for k in up.keywords] == ["prefix"]:
                    ok = True
                    page.add("mkdtemp")
                elif what == "os.open":
                    flags = flag_names(node.args[1]) if len(node.args) > 1 \
                        else set()
                    mode = node.args[2].value if len(node.args) > 2 and \
                        isinstance(node.args[2], ast.Constant) else None
                    if {"O_CREAT", "O_EXCL"} <= flags and \
                            "O_NOFOLLOW" in ast.dump(node.args[1]) and \
                            mode == 0o600:
                        ok = True
                        page.add("os.open")
                elif what == "os.fdopen" and first_arg(node) == "fd":
                    ok = True
                    page.add("fdopen")
                elif what == "shutil.rmtree" and isinstance(up, ast.Call) \
                        and up.func is node and first_arg(up) == "d":
                    ok = True
                    page.add("rmtree")
            elif where == "_dash_bokeh_serve_key" and \
                    what == "shutil.rmtree" and isinstance(up, ast.Call) and \
                    isinstance(up.func, ast.Attribute) and \
                    up.func.attr == "register" and \
                    len(up.args) >= 2 and up.args[0] is node and \
                    isinstance(up.args[1], ast.Name) and \
                    up.args[1].id == "d":
                ok = True
            elif where == "__main__" and what == "_shutil.rmtree" and \
                    isinstance(up, ast.Call):
                if up.func is node and first_arg(up) in (
                        "_dash_open_dir", "_DASH_LINK_DIR"):
                    ok = True
                elif isinstance(up.func, ast.Attribute) and \
                        up.func.attr == "call_later" and \
                        len(up.args) >= 3 and up.args[1] is node and \
                        isinstance(up.args[2], ast.Name) and \
                        up.args[2].id == "_dash_open_dir":
                    ok = True
            (allowed if ok else bad).append((where, what))
        assert not bad, bad
        assert page == {"mkdtemp", "os.open", "fdopen", "rmtree"}, (
            "the scan missed _dash_private_page's writes: %s" % sorted(page))


class TestTheNote(helpers_of(_src.TestTheNote)):
    def test_a_server_app_on_a_disk_without_permissions_is_written_and_noted(  # noqa: E501
            self, tmp_path, monkeypatch, capsys):
        real = getattr(dr, "_dash_private_write")

        def _loose(path, text, exclusive=False):
            st = real(path, text, exclusive=exclusive)
            return os.stat_result((stat.S_IFREG | 0o644,) + tuple(st)[1:10])
        monkeypatch.setattr(dr, "_dash_private_write", _loose)
        sp, dp = _inputs(tmp_path)
        user = tmp_path / "user"
        user.mkdir()
        out = str(user / "app.py")
        # Outside Stata (no sfi) the note is one plain line on stderr, in
        # twoway's form (WP-30 P1.26a).
        monkeypatch.setitem(sys.modules, "sfi", None)
        capsys.readouterr()
        _main(sp, dp, out, mode="server")
        printed = capsys.readouterr().err
        lines = [ln for ln in printed.splitlines()
                 if ln.startswith("(note:  dash: ")
                 and out in ln and "every observation" in ln]
        assert len(lines) == 1, printed
        assert os.path.exists(out)
        run = dr._dash_run_open(str(tmp_path))
        _main(sp, dp, run["app"], mode="server", launch=True)
        got = capsys.readouterr()
        assert "(note:  dash: " not in got.out + got.err
        assert "dash: note: " not in got.out + got.err

    def test_the_note_holds_no_data(self, tmp_path, monkeypatch, capsys):
        base = tmp_path / "shared"
        base.mkdir()
        os.chmod(str(base), 0o775)
        os.symlink(str(tmp_path), os.path.join(str(base),
                                               "dash-%d" % _UID))
        note = getattr(dr, "_dash_run_open")(str(base))["note"]
        real = dr._dash_private_write

        def _loose(path, text, exclusive=False):
            st = real(path, text, exclusive=exclusive)
            return os.stat_result((stat.S_IFREG | 0o644,) + tuple(st)[1:10])
        monkeypatch.setattr(dr, "_dash_private_write", _loose)
        sp, dp = _inputs(tmp_path)
        (tmp_path / "u").mkdir()
        _main(sp, dp, str(tmp_path / "u" / "app.py"), mode="server")
        printed = note + capsys.readouterr().out
        assert note
        assert "_DATA_B64" not in printed
        for v in ("2930", "3350", "2200"):
            assert v not in printed, v


class TestTheLaunchFromTheOpenFile(helpers_of(_src.TestTheLaunchFromTheOpenFile)):
    @pytest.mark.serve
    @pytest.mark.skipif(sys.platform == "win32", reason="POSIX rename")
    def test_a_path_swapped_after_verification_does_not_change_what_runs(
            self, tmp_path, monkeypatch, capsys):
        rundir = tmp_path / "run-1-x"
        rundir.mkdir(mode=0o700)
        sp, dp = _inputs(tmp_path)
        out = str(rundir / "app.py")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(sp, dp).build(out)
        os.chmod(out, 0o600)
        marker = str(tmp_path / "marker.txt")
        port = _free_port()
        real_popen = subprocess.Popen
        procs = []
        answered = []

        def _watch():
            t0 = time.monotonic()
            while not procs and time.monotonic() - t0 < 40:
                time.sleep(0.05)
            if not procs:
                return
            p = procs[0]
            if _wait_health(port, 40, p):
                answered.append(True)
            if p.poll() is None:
                # The designed stop: the app's --parent-watch (WP-29 P0.13
                # F2) ends it, exit 0, on end of file of its stdin.  A
                # SIGINT, used before F4, now ends dash serve as a Break.
                try:
                    p.stdin.close()
                except (OSError, ValueError):
                    pass

        class _Swapping:
            def __new__(cls, cmd, **kw):
                _swap_run(str(rundir), marker)
                p = real_popen(cmd, **kw)
                procs.append(p)
                return p
        monkeypatch.setattr(subprocess, "Popen", _Swapping)
        th = threading.Thread(target=_watch, daemon=True)
        th.start()
        try:
            dr._dash_launch_app(out, port, 0, True)
        finally:
            th.join(45)
            for p in procs:
                if p.poll() is None:
                    p.kill()
                    p.wait()
            _kill_listeners(port)
        assert not os.path.exists(marker), open(marker).read()
        assert answered, "/health never answered"
        assert "Bokeh Server running at" in capsys.readouterr().out

    def test_the_child_is_handed_the_verified_bytes_not_the_path(
            self, tmp_path, monkeypatch):
        rundir = tmp_path / "run-1-x"
        rundir.mkdir(mode=0o700)
        sp, dp = _inputs(tmp_path)
        out = str(rundir / "app.py")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(sp, dp).build(out)
        with open(out, "rb") as fh:
            original = fh.read()
        marker = str(tmp_path / "marker.txt")
        Fake = _fake_proc_class(on_init=lambda: _swap_run(str(rundir),
                                                          marker))
        monkeypatch.setattr(subprocess, "Popen", Fake)
        dr._dash_launch_app(out, _free_port(), 0, True, prebind=False)
        assert Fake.cmd[:5] == [sys.executable, "-P", "-c",
                                getattr(dr, "_DASH_BOOT", None), out], \
            Fake.cmd[:3]
        assert Fake.kw.get("stdin") is subprocess.PIPE
        # Adjusted (WP-29 P0.12a): the key line follows the frame on the
        # same pipe (L-1); the frame is every write before it.
        writes = Fake.last.stdin.writes
        assert dr._dash_token_valid(writes[-1].rstrip(b"\n"))
        data = b"".join(writes[:-1])
        tag, n, sha, body = _parse_frame(data)
        assert tag == "DASHAPP1" and n == len(original)
        assert body == original
        assert sha == hashlib.sha256(original).hexdigest()
        assert b"EVIL RAN" not in data

    def test_a_substituted_app_is_not_started(self, tmp_path, monkeypatch):
        run, written = _written_run_app(tmp_path)
        os.rename(run["rundir"], run["rundir"] + ".aside")
        os.mkdir(run["rundir"], 0o700)
        with open(run["app"], "w") as fh:
            fh.write("print('other')\n")
        Fake = _fake_proc_class()
        monkeypatch.setattr(subprocess, "Popen", Fake)
        with pytest.raises(Exception) as ei:
            dr._dash_launch_app(run["app"], _free_port(), 0, True,
                                expect=written)
        assert isinstance(ei.value, _unsafe()), repr(ei.value)
        assert "refused to run" in str(ei.value)
        assert "(it was replaced after dash wrote it)" in str(ei.value)
        assert Fake.made == 0

    def test_the_written_app_is_started(self, tmp_path, monkeypatch):
        run, written = _written_run_app(tmp_path)
        Fake = _fake_proc_class()
        monkeypatch.setattr(subprocess, "Popen", Fake)
        dr._dash_launch_app(run["app"], _free_port(), 0, True,
                            expect=written)
        assert Fake.made == 1
        assert Fake.cmd[:5] == [sys.executable, "-P", "-c", dr._DASH_BOOT,
                                run["app"]]
        _, _, sha, _ = _parse_frame(b"".join(Fake.last.stdin.writes))
        assert sha == written.sha256

    def test_main_returns_the_written_apps_identity(self, tmp_path):
        run, written = _written_run_app(tmp_path)
        assert isinstance(written.st, os.stat_result)
        lst = os.lstat(run["app"])
        assert (written.st.st_dev, written.st.st_ino) == (lst.st_dev,
                                                          lst.st_ino)
        with open(run["app"], "rb") as fh:
            assert written.sha256 == hashlib.sha256(fh.read()).hexdigest()

    def test_a_swap_between_open_and_read_reads_the_original(
            self, tmp_path, monkeypatch):
        run, written = _written_run_app(tmp_path)
        read = getattr(dr, "_dash_read_verified_app")
        real_fstat = os.fstat
        swapped = []

        def _fstat(fd):
            st = real_fstat(fd)
            if not swapped and stat.S_ISREG(st.st_mode) and \
                    st.st_size == written.st.st_size:
                swapped.append(True)
                _swap_run(run["rundir"], str(tmp_path / "m.txt"))
            return st
        monkeypatch.setattr(os, "fstat", _fstat)
        data = read(run["app"], written)
        assert swapped
        assert hashlib.sha256(data).hexdigest() == written.sha256

    def test_the_same_file_rewritten_in_place_is_refused(self, tmp_path,
                                                         monkeypatch):
        run, written = _written_run_app(tmp_path)
        with open(run["app"], "r+b") as fh:
            fh.seek(10)
            c = fh.read(1)
            fh.seek(10)
            fh.write(b"X" if c != b"X" else b"Y")
        Fake = _fake_proc_class()
        monkeypatch.setattr(subprocess, "Popen", Fake)
        with pytest.raises(Exception) as ei:
            dr._dash_launch_app(run["app"], _free_port(), 0, True,
                                expect=written)
        assert isinstance(ei.value, _unsafe()), repr(ei.value)
        assert "(it changed after dash wrote it)" in str(ei.value)
        assert Fake.made == 0

    def test_a_link_or_fifo_at_the_app_path_is_refused_without_expect(
            self, tmp_path, monkeypatch):
        app = _built_app(tmp_path)
        copy = str(tmp_path / "copy.py")
        shutil.copy(app, copy)
        link = str(tmp_path / "link.py")
        os.symlink(copy, link)
        Fake = _fake_proc_class()
        monkeypatch.setattr(subprocess, "Popen", Fake)
        with pytest.raises(Exception) as ei:
            dr._dash_launch_app(link, _free_port(), 0, True)
        assert isinstance(ei.value, _unsafe()), repr(ei.value)
        assert "(it is a link)" in str(ei.value)
        fifo = str(tmp_path / "fifo.py")
        os.mkfifo(fifo)
        old = _alarm(2)
        try:
            with pytest.raises(Exception) as ei:
                dr._dash_launch_app(fifo, _free_port(), 0, True)
        finally:
            _unalarm(old)
        assert isinstance(ei.value, _unsafe()), repr(ei.value)
        assert "(it is not a regular file)" in str(ei.value)
        assert Fake.made == 0

    def test_another_accounts_app_is_refused(self, tmp_path, monkeypatch):
        app = _built_app(tmp_path)
        Fake = _fake_proc_class()
        monkeypatch.setattr(subprocess, "Popen", Fake)
        monkeypatch.setattr(os, "getuid", lambda: _UID + 1)
        with pytest.raises(Exception) as ei:
            dr._dash_launch_app(app, _free_port(), 0, True)
        assert isinstance(ei.value, _unsafe()), repr(ei.value)
        assert "(it belongs to another account)" in str(ei.value)
        assert Fake.made == 0

    def test_a_child_that_cannot_take_the_app_is_stopped_and_reported(
            self, tmp_path, monkeypatch, capsys):
        app = _built_app(tmp_path)

        class _Stuck:
            killed = False
            made = 0

            def __init__(self, cmd, **kw):
                type(self).made += 1
                self.stdin = _RecStdin(BrokenPipeError(errno.EPIPE,
                                                       "Broken pipe"))
                self.stdout = io.StringIO("")
                self.stderr = io.StringIO("")
                self.returncode = None
                self._n = 0

            def poll(self):
                self._n += 1
                if type(self).killed or self._n > 20:
                    self.returncode = 0 if not type(self).killed else -9
                return self.returncode

            def wait(self, timeout=None):
                return self.poll()

            def terminate(self):
                pass

            def kill(self):
                type(self).killed = True

        monkeypatch.setattr(subprocess, "Popen", _Stuck)
        port = _free_port()
        with pytest.raises(RuntimeError) as ei:
            dr._dash_launch_app(app, port, 0, True)
        assert ("no server started on port %d: the app could not be "
                "handed to Python" % port) in str(ei.value)
        assert _Stuck.killed
        assert "dash: the server answers" not in capsys.readouterr().out

    def test_an_app_that_cannot_be_read_is_a_launch_failure(self, tmp_path,
                                                            monkeypatch):
        run, written = _written_run_app(tmp_path)
        os.unlink(run["app"])
        Fake = _fake_proc_class()
        monkeypatch.setattr(subprocess, "Popen", Fake)
        with pytest.raises(RuntimeError) as ei:
            dr._dash_launch_app(run["app"], _free_port(), 0, True,
                                expect=written)
        assert not isinstance(ei.value, _unsafe())
        assert "the app could not be read" in str(ei.value)
        assert Fake.made == 0

    def test_no_module_beside_the_app_or_in_the_working_folder_is_imported(
            self, tmp_path, monkeypatch, capsys):
        appdir = tmp_path / "appdir"
        appdir.mkdir(mode=0o700)
        cwd = tmp_path / "cwd"
        cwd.mkdir()
        marker = str(tmp_path / "marker.txt")
        app = str(appdir / "app.py")
        with open(app, "w") as fh:
            fh.write("import hashlib, types\nprint('TINY OK', flush=True)\n")
        os.chmod(app, 0o600)
        for d in (appdir, cwd):
            for mod in ("linecache", "hashlib", "types"):
                (d / (mod + ".py")).write_text(
                    "open(%r, 'a').write(%r)\nraise SystemExit(4)\n"
                    % (marker, mod + " "))
        monkeypatch.chdir(str(cwd))
        try:
            dr._dash_launch_app(app, _free_port(), 0, True)
        finally:
            monkeypatch.chdir(_ROOT)
        assert not os.path.exists(marker), open(marker).read()
        assert "TINY OK" in capsys.readouterr().out


class TestTheBootstrap(helpers_of(_src.TestTheBootstrap)):
    def test_it_runs_the_text_as_main_with_the_apps_name_and_argv(
            self, tmp_path):
        src = ("import argparse, sys\n"
               "print(__name__, __file__ == sys.argv[0], sys.argv[1:],"
               " flush=True)\n"
               "p = argparse.ArgumentParser()\n"
               "p.add_argument('--port', type=int)\n"
               "p.parse_args()\n")
        r, app = _boot(tmp_path, src, ["--port", "x"])
        assert "__main__ True ['--port', 'x']" in r.stdout.decode()
        assert r.returncode == 2
        assert "usage: app.py" in r.stderr.decode()

    def test_a_traceback_names_the_apps_file_line_and_text(self, tmp_path):
        src = ("import sys\nx = 1\ndef f():\n"
               "    raise ValueError('boom in app')\nf()\n")
        r, app = _boot(tmp_path, src)
        err = r.stderr.decode()
        assert r.returncode == 1
        assert 'File "%s", line 4, in f' % app in err, err
        assert "raise ValueError('boom in app')" in err, err

    def test_exit_statuses_are_those_of_a_script_run(self, tmp_path):
        r, _ = _boot(tmp_path, "raise SystemExit(130)\n")
        assert r.returncode == 130
        if sys.platform != "win32":
            r, _ = _boot(tmp_path, "raise KeyboardInterrupt\n")
            assert r.returncode == -signal.SIGINT

    def test_bytes_after_the_frame_are_left_on_stdin(self, tmp_path):
        src = ("import os\nb = b''\n"
               "while not b.endswith(b'\\n'):\n"
               "    c = os.read(0, 1)\n"
               "    if not c:\n        break\n"
               "    b += c\n"
               "print('LINE %d' % len(b))\n"
               "r = b''\nwhile True:\n"
               "    c = os.read(0, 4096)\n"
               "    if not c:\n        break\n"
               "    r += c\n"
               "print('EOF after %d more bytes' % len(r))\n")
        extra = b"k" * 42 + b"\n" + b"0123456789"
        r, _ = _boot(tmp_path, src, extra=extra)
        out = r.stdout.decode()
        assert "LINE 43" in out and "EOF after 10 more bytes" in out, \
            (out, r.stderr)

    def test_a_damaged_or_short_frame_runs_nothing(self, tmp_path):
        src = b'print("SHOULD NOT RUN")\n'
        good = getattr(dr, "_dash_app_frame")(src)
        head, _, body = good.partition(b"\n")
        bad = head[:-4] + b"0000" + b"\n" + body
        r, _ = _boot(tmp_path, "", frame=bad)
        assert r.returncode == 1
        assert b"was damaged" in r.stderr
        assert b"SHOULD NOT RUN" not in r.stdout
        r, _ = _boot(tmp_path, "", frame=good[:-5])
        assert r.returncode == 1
        assert b"was not handed over" in r.stderr
        assert b"SHOULD NOT RUN" not in r.stdout
        r, _ = _boot(tmp_path, "", frame=b"garbage\n")
        assert r.returncode == 1 and b"was not handed over" in r.stderr

    def test_neither_the_working_folder_nor_the_apps_folder_is_on_sys_path(
            self, tmp_path):
        src = ("import sys, os\n"
               "print(sys.flags.safe_path, '' in sys.path,"
               " os.path.dirname(sys.argv[0]) in sys.path,"
               " os.getcwd() in sys.path)\n")
        r, _ = _boot(tmp_path, src)
        assert r.stdout.decode().split() == ["True", "False", "False",
                                             "False"], r.stderr

    def test_a_large_app_is_handed_over_whole(self, tmp_path):
        src = "# " + "x" * (20 * 1024 * 1024) + "\nprint('BIG OK')\n"
        t0 = time.monotonic()
        r, _ = _boot(tmp_path, src, timeout=60)
        assert r.returncode == 0 and b"BIG OK" in r.stdout
        assert time.monotonic() - t0 < 30

    def test_a_crlf_translated_frame_runs_nothing(self, tmp_path):
        src = b'print("SHOULD NOT RUN")\n# padding\n'
        good = getattr(dr, "_dash_app_frame")(src)
        head, _, body = good.partition(b"\n")
        leg1 = head + b"\n" + body.replace(b"\n", b"\r\n")
        r, _ = _boot(tmp_path, "", frame=leg1)
        assert r.returncode == 1
        assert b"was damaged" in r.stderr
        assert b"SHOULD NOT RUN" not in r.stdout
        leg2 = good.replace(b"\n", b"\r\n")
        r, _ = _boot(tmp_path, "", frame=leg2)
        assert r.returncode == 1
        assert b"SHOULD NOT RUN" not in r.stdout
        assert b"was damaged" in r.stderr or \
            b"was not handed over" in r.stderr


class TestWindowsPortability(helpers_of(_src.TestWindowsPortability)):
    def test_the_verified_read_works_without_O_NOFOLLOW_and_getuid(
            self, tmp_path, monkeypatch):
        run, written = _written_run_app(tmp_path)
        read = getattr(dr, "_dash_read_verified_app")
        for n in ("O_NOFOLLOW", "O_NONBLOCK", "O_CLOEXEC", "getuid"):
            monkeypatch.delattr(os, n, raising=False)
        data = read(run["app"], written)
        with open(run["app"], "rb") as fh:
            assert data == fh.read()
        assert hashlib.sha256(data).hexdigest() == written.sha256

    def test_a_reparse_point_is_refused_on_windows(self, tmp_path,
                                                   monkeypatch):
        run, written = _written_run_app(tmp_path)
        read = getattr(dr, "_dash_read_verified_app")
        app = run["app"]
        copy = str(tmp_path / "copy.py")
        shutil.copy(app, copy)
        link = str(tmp_path / "link.py")
        os.symlink(copy, link)
        port = _free_port()
        real_lstat = os.lstat
        real_open = os.open
        opened = []

        def _lstat(p, *a, **kw):
            if p == app:
                return types.SimpleNamespace(
                    st_mode=stat.S_IFREG | 0o600,
                    st_file_attributes=getattr(
                        stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))
            return real_lstat(p, *a, **kw)

        def _open(p, *a, **kw):
            opened.append(p)
            return real_open(p, *a, **kw)
        Fake = _fake_proc_class()
        monkeypatch.setattr(os, "lstat", _lstat)
        monkeypatch.setattr(os, "open", _open)
        monkeypatch.setattr(subprocess, "Popen", Fake)
        monkeypatch.setattr(os, "name", "nt")
        try:
            with pytest.raises(Exception) as ei:
                read(app, None)
            e1 = ei.value
            with pytest.raises(Exception) as ei:
                dr._dash_launch_app(app, port, 0, True, expect=written,
                                    prebind=False)
            e2 = ei.value
            monkeypatch.delattr(os, "O_NOFOLLOW", raising=False)
            with pytest.raises(Exception) as ei:
                read(link, None)
            e3 = ei.value
        finally:
            monkeypatch.setattr(os, "name", "posix")
        for e in (e1, e2, e3):
            assert isinstance(e, _unsafe()), repr(e)
            assert "refused to run" in str(e) and "(it is a link)" in str(e)
        assert app not in opened
        assert Fake.made == 0
