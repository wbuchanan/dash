"""dash_render_main.py -- a part of dash's renderer: the entry points: the tables dash.ado's calls are checked against, and the command line.

Not a module: dash_render.py runs this file in its own namespace, after the
parts its ``_DASH_RENDER_PARTS`` lists before it (ARCH-7).  A name not
defined here is defined in another part or in dash_render.py.
"""
from __future__ import annotations


def _dash_hand_run_note(stream=None):
    """Print ``_dash_dep_versions()``'s note to stderr (or *stream*) when
    dash_render.py or a served app is run by hand; return it, or "".

    Under Stata (``sfi`` loaded) nothing is printed: _dash_xm_load prints
    the note once per fresh load, and the renderer run through
    _dash_run_renderer would print it again (WP-31 I4).
    """
    import sys
    if sys.modules.get("sfi") is not None:
        return ""
    note = _dash_dep_versions()[1]
    if note:
        print(note, file=stream or sys.stderr, flush=True)
    return note


#: The functions dash.ado calls by name on this module, loaded as
#: ``_dash_render_export`` (its programs _dash_write_data and _dash_xm_load,
#: the _dash_tmp_* programs of WP-29 P0.12b, and _dash_do_render and
#: _dash_serve, which run the renderer through _dash_run_renderer), rather
#: than through ``main()``.  Named here so the call graph of the dead-code
#: audit (scripts/fncov/fncov_reach.py), whose roots are this module's own
#: code, counts them as run; test_string_value_export.py holds this tuple
#: and dash.ado's calls to the same names.
_DASH_ADO_ENTRY_POINTS = (_dash_write_stata_data, _dash_run_open,
                          _dash_run_close, _dash_preview_path,
                          _dash_tmp_write_text, _dash_tmp_clear,
                          _dash_fpts_dir,
                          _dash_run_renderer, _dash_dep_versions,
                          # WP-51 NB-3: the one-line form asks whether a
                          # kernel runs Stata, and pystata's -nogr.
                          _dash_nb_kernel, _dash_nb_grshow)

#: WP-51 NB-3: the notebook functions called by name through
#: ``sys.modules["_dash_render_export"]`` -- the page queued by dash.ado's
#: two call sites (after the render dropped ``_dash_xm``), and the
#: end-of-cell flush the post_execute callback (_dash_nb_hook) and the
#: notebook magics (dash_magic.py) call.  Named here so the dead-code
#: audit's call graph counts them as run.
_DASH_NB_ENTRY_POINTS = (_dash_nb_queue, _dash_nb_flush, _dash_nb_library)


#: dash image's two checks, which dash.ado calls by name at registration
#: and at build (WP-33 33-06).
_DASH_ADO_ENTRY_POINTS = _DASH_ADO_ENTRY_POINTS + (_dash_image_check,
                                                   _dash_image_link_ok)


def _dash_env_bundle_note():
    """The note both renderers print when Bokeh's environment variables
    choose a bundle other than the shipped one, or None (WP-31 H4, D-55b).

    ``BOKEH_MINIFIED`` and ``BOKEH_DEV`` change which BokehJS a page loads
    (the saved page inlines it, the served page names it): measured, the
    unminified bundle is 2.9 MB where the shipped one is 1.3 MB.  They are
    not refused -- they are a debugging aid -- but said, so a larger page
    is not a mystery.  Bokeh's own settings decide the effect: set to the
    shipped value (``BOKEH_MINIFIED=yes``), nothing is said.  A value Bokeh
    cannot read is left for Bokeh to refuse.
    """
    named = [n for n in ("BOKEH_DEV", "BOKEH_MINIFIED")
             if os.environ.get(n, "").strip()]
    if not named:
        return None
    try:
        from bokeh.settings import settings
        minified, dev = settings.minified(), bool(settings.dev)
    except Exception:
        return None
    if minified:
        return None
    if dev and "BOKEH_DEV" in named:
        name, what = "BOKEH_DEV", "development"
    else:
        name, what = "BOKEH_MINIFIED", "unminified"
    return ("dash: %s is set, so Bokeh's %s bundle is used; the page is "
            "larger than the shipped one but behaves the same" % (name, what))


@contextlib.contextmanager
def _dash_note_scope(sfi=None):
    """Hold the session's warnings filters off dash's notes; yield the set
    of note texts printed.

    dash.ado runs the renderer in the user's own Python, so a session filter
    of "ignore" silenced every note and one of "error" (or
    ``PYTHONWARNINGS=error``) made a note r(7102) with a traceback
    (measured at c96facd, WP-30 P1.26a).  Inside the scope a ``UserWarning``
    whose text starts ``dash: `` (or ``dash_render``, ``dash scheme``,
    ``dash kpi``, ``dash build``, ``dash serve``) is printed once through
    :func:`_dash_emit_note`, whatever the filters say; every other warning
    goes to the session's own ``showwarning`` under the session's filters.
    ``catch_warnings`` restores ``warnings.filters`` and
    ``warnings.showwarning`` on any exit, KeyboardInterrupt included.

    The ``"always"`` filter bypasses Python's once-per-location registry,
    so the text set de-duplicates instead.  Nothing newer than Python 3.10.
    """
    import re
    pattern = r"dash(?:_render| scheme| kpi| build| serve| twoway#[0-9]+)?: "
    said = set()
    with warnings.catch_warnings():
        orig = warnings.showwarning

        def _show(message, category, filename, lineno, file=None, line=None):
            text = str(message)
            if issubclass(category, UserWarning) and re.match(pattern, text):
                if text not in said:
                    said.add(text)
                    _dash_emit_note(text, sfi=sfi)
                return
            orig(message, category, filename, lineno, file, line)

        warnings.showwarning = _show
        warnings.filterwarnings("always", message=pattern,
                                category=UserWarning)
        yield said


#: WP-31 D15: dash.ado's export calls these two by name on this module
#: (_dash_render_export), as _DASH_ADO_ENTRY_POINTS' functions; and E10's
#: spec writer the style rows it embeds.
_DASH_ADO_ENTRY_POINTS = _DASH_ADO_ENTRY_POINTS + (_dash_stata_tick_plan,
                                                   _dash_stata_ticks_take,
                                                   _dash_embed_style_rows)


# ===========================================================================
# Updated CLI entry point — uses argparse for --spec/--data/--output/--mode
# ===========================================================================

def _validate_output_path(output_path: str, mode: str,
                          launch: bool = False) -> str:
    """Refuse an output path this renderer should not write to.

    ``dash.ado`` validates ``saving()`` before it ever gets here, but this
    module is also a command-line program -- the ``--output`` argument below
    reaches ``main()`` with nothing checked at all. The checks mirror
    ``_dash_validate_path`` so the two routes agree about what is
    acceptable; a path that Stata refuses must not be writable by invoking
    the renderer directly.  A written page or app may sit anywhere the
    user's ``saving()`` names, as twoway's may (WP-30 P1.27, M11); only
    ``dash serve``'s private app path (``--launch``) refuses a ``..``
    segment.  The leading ``-`` and control-character checks hold on every
    route and match ``_dash_path_badchar``.

    *launch* is the ``--launch`` route, ``dash serve``'s, which writes the
    app, runs it (from the bytes it verified, ``_dash_launch_app``) and
    waits.  Since WP-29 P0.12b ``dash serve`` hands it
    ``<c(tmpdir)>dash-<uid>/run-<pid>-<random>/app.py``, in a private run
    folder dash removes when the command ends.  It used to hand a Stata
    tempfile -- ``S_86564.000002``, no ``.py`` -- so a command-line user
    may still name one: on that route a name with no ``.py`` is taken when
    no file of that name exists yet, so the route can never overwrite a
    file that is not a ``.py`` (measured at 4ede074, requiring ``.py`` on
    every server path stopped every ``dash serve`` with this function's
    ValueError, r(7102)).  ``dash build, server`` -- a file the user keeps
    -- still needs the ``.py``.

    Returns the path unchanged, so it can be used inline.
    """
    if not isinstance(output_path, str) or not output_path.strip():
        raise ValueError("dash_render: --output must be a non-empty path.")

    path = output_path

    # A written page or app may sit anywhere the user's saving() names, as
    # twoway's may, `..` segment and all (WP-30 P1.27, M11).  Only `dash
    # serve`'s private app path (`--launch`) refuses a `..` SEGMENT; the two
    # characters elsewhere (`my..report.py`) are an ordinary name.
    parts = re.split(r"[/\\]", path)
    if launch and any(p == ".." for p in parts):
        raise ValueError(
            "dash_render: --output for --launch may not contain a '..' "
            "path segment: %r" % (output_path,)
        )

    base = parts[-1] if parts else path
    if base.startswith("-"):
        raise ValueError(
            "dash_render: --output file name may not start with '-'; a shell "
            "would read it as an option: %r" % (output_path,)
        )

    # Control characters have no place in a path and are the usual way a
    # crafted value smuggles a newline into a log or a shell.
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in path):
        raise ValueError(
            "dash_render: --output contains control characters: %r"
            % (output_path,)
        )

    expected = ".py" if mode == "server" else ".html"
    if not base.lower().endswith(expected):
        if mode == "server" and launch:
            if os.path.lexists(path):
                raise ValueError(
                    "dash_render: --output for --launch names a file that "
                    "already exists and is not a .py; it is not overwritten "
                    "(got %r)" % (output_path,)
                )
            return output_path
        raise ValueError(
            "dash_render: --output must end in %s for mode %r (got %r)"
            % (expected, mode, output_path)
        )

    return output_path


def _dash_main_noting(master_spec_path, data_json_path, output_path,
                      mode="standalone", port=5006, launch=False,
                      private_output=False):
    """:func:`main`, and on any failure the one-line form's held notes it
    had not printed, before the failure is reported
    (:func:`_dash_held_on_failure`; D80 batch 18).  dash.ado's render runs
    this."""
    _DASH_NOTE_PLACE.released = set()
    try:
        return main(master_spec_path, data_json_path, output_path, mode,
                    port, launch=launch, private_output=private_output)
    except BaseException:
        _dash_held_on_failure(master_spec_path)
        raise


def main(
    master_spec_path: str,
    data_json_path: str,
    output_path: str,
    mode: str = "standalone",
    port: int = 5006,
    launch: bool = False,
    private_output: bool = False,
) -> "_DashWrittenApp | None":
    """Build the dashboard and write it to *output_path*.

    Dispatches to ``DashRenderer`` (standalone HTML) or ``ServerAppBuilder``
    (Bokeh Server app ``.py``) depending on *mode*.

    Args:
        master_spec_path: Path to the master specification JSON.
        data_json_path:   Path to the jsonio data JSON.
        output_path:      Destination path for the output file.
        mode:             ``'standalone'`` (default) or ``'server'``.
        port:             Port to embed in the generated server app.  Ignored
                          for standalone.  ``build_options["port"]`` still
                          wins, because that is what dash.ado writes.
        launch:           The ``--launch`` route (``dash serve``); see
                          :func:`_validate_output_path`.  Every other server
                          route draws the app once after writing it and
                          raises its notes (``build(trial=True)``, WP-30
                          P1.26b, A83); ``dash serve`` never does, its
                          child's own first drawing being that trial (IR-10).
        private_output:   Write the standalone page readable by this
                          account only (0600), as a new file, never through
                          a link: the one-line form's preview (WP-29 P0.14).
                          A page the user names keeps the umask, as twoway's
                          ``saving()`` does.

    Every server app is written 0600 where the disk allows, as a new file,
    and never through a link (WP-29 P0.12b, M4; an anti-hijack refusal is
    a ``_DashUnsafePath``, never caught here, r(7102) under Stata).  On the
    launch route the spec and data are erased once the app (which embeds
    them) is written -- only inside dash's own private run folder
    (``_dash_private_run_of``); a command-line user's files never are.  A
    user-named ``.py`` the disk will not keep at 0600 is written and noted
    once (R-8 (d)).

    Returns:
        In server mode the written app's ``_DashWrittenApp`` (its
        ``os.stat_result`` and SHA-256), which the launcher verifies before
        it hands the bytes to Python; None in standalone mode.

    Raises:
        ValueError: If *mode* is not a recognised value.
    """
    # The mode is checked BEFORE the path: the expected extension depends on
    # it, so an unknown mode validated against a guessed extension reports
    # the wrong thing. test_server.py::test_main_raises_on_serve_mode caught
    # exactly that -- mode "serve" with a .py output complained about the
    # extension instead of the mode.
    if mode not in ("standalone", "server"):
        raise ValueError(
            f"dash_render: unknown mode '{mode}'. Expected 'standalone' or 'server'."
        )

    _validate_output_path(output_path, mode, launch=launch)
    # WP-34 AX-3: inside Stata (an sfi whose SFIToolkit.stata is callable)
    # every count axis asks Stata's own routine as the page is built
    # (_dash_stata_oracle); off again however main() ends.
    _dash_oracle_on = False
    try:
        import sfi  # noqa: F401 -- Stata's interface, present only in Stata
        _dash_oracle_on = callable(getattr(getattr(sfi, "SFIToolkit", None),
                                           "stata", None))
    except ImportError:
        pass
    _DASH_STATA_ORACLE.update(on=_dash_oracle_on, calls=0, cache={},
                              rows=[])
    try:
        return _dash_main_body(master_spec_path, data_json_path,
                               output_path, mode, port, launch,
                               private_output)
    finally:
        _DASH_STATA_ORACLE["on"] = False


def _dash_main_body(master_spec_path, data_json_path, output_path, mode,
                    port, launch, private_output):
    """:func:`main`'s build, run with the oracle switched as main() set it
    (WP-34 AX-3)."""
    # WP-30 P1.30 (M9): the bokeh this runs under.  Under Stata the refusal
    # fires earlier (_dash_dep_versions, on every load); this covers a
    # direct call.  The note prints once per command through S06's scope,
    # and dash serve's scope records it, so the child's copy is not relayed.
    _bk_refuse, _bk_note = _dash_bokeh_check()
    if _bk_refuse:
        raise RuntimeError(_bk_refuse)
    if _bk_note:
        warnings.warn(_bk_note, UserWarning, stacklevel=2)
    # WP-31 H4: a bundle other than the shipped one, said once a command.
    _env_note = _dash_env_bundle_note()
    if _env_note:
        warnings.warn(_env_note, UserWarning, stacklevel=2)
    run = _dash_private_run_of(output_path) if launch else None

    if mode == "server":
        # --port used to stop here: this call passed three arguments and no
        # port, so every generated app embedded _port = 5006 whatever the
        # user asked for.  `dash serve' did not notice because it passes
        # --port again to the app it launches; `dash build, saving(app.py)
        # server' followed by `python app.py' -- the documented non-blocking
        # route -- served on 5006 regardless.
        builder = ServerAppBuilder(master_spec_path, data_json_path)
        if _DASH_STATA_ORACLE["on"]:
            # WP-34 AX-3: the served pre-pass.  The figures are drawn once
            # here, inside Stata, so every range the saved page would ask
            # Stata for is asked; the answers ride in the app's spec under
            # a key of their own (the export's stata_ticks unchanged), and
            # the frozen spec text the app embeds is made again.  The
            # user's spec file is never rewritten.
            DashRenderer(master_spec_path, data_json_path).render(page=False)
            builder.spec.setdefault("build_options", {})[
                "stata_ticks_build"] = [list(r) for r in
                                        _DASH_STATA_ORACLE["rows"]]
            builder._spec_str = json.dumps(builder.spec)
        written = builder.build(output_path, port=_dash_port_value(port),
                                private=True, trial=not launch)
        # The app embeds the spec and data (_SPEC_B64, _DATA_B64), so dash
        # serve's copies of them go now -- only inside dash's own run
        # folder (R-1).
        if run is not None and \
                os.path.dirname(master_spec_path) == run and \
                os.path.dirname(data_json_path) == run and \
                os.path.basename(master_spec_path) == "spec.json" and \
                os.path.basename(data_json_path) == "data.json":
            _dash_erase_quietly(master_spec_path)
            _dash_erase_quietly(data_json_path)
        if not _dash_mode_private(written.st) and \
                not _dash_chosen_path(output_path):
            _dash_emit_note(_DASH_NOTE_FILE % (
                output_path, stat.S_IMODE(written.st.st_mode)))
        return written
    renderer = DashRenderer(master_spec_path, data_json_path)
    html_content = renderer.render()
    if private_output:
        _dash_private_write(output_path, html_content, exclusive=True)
    else:
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(html_content)
    # WP-51 NB-3: in a kernel, the frame facts of this page, kept in the
    # module dash.ado loaded (this render runs in a new __main__, whose
    # globals are gone afterwards, D-51-04.a).  A failure records None: a
    # frame of unmeasured size uses the defaults and never fails the render.
    import sys
    _nb_mod = sys.modules.get("_dash_render_export")
    if _nb_mod is not None and getattr(_nb_mod, "_dash_nb_kernel", None) \
            and _nb_mod._dash_nb_kernel():
        try:
            _nb_mod._DASH_NB_STATE["last"] = _dash_nb_measure(renderer,
                                                              output_path)
        except Exception:
            _nb_mod._DASH_NB_STATE["last"] = None
    return None


if __name__ == "__main__":
    # WP-31 I4: numpy or pandas below dash_setup's minimum, said once, as
    # Stata says it (silent under Stata, which has said it already).
    _dash_hand_run_note()
    parser = argparse.ArgumentParser(
        description="dash_render.py — Bokeh dashboard renderer for the Stata dash command"
    )
    parser.add_argument("--spec",   required=True, help="Path to master spec JSON")
    parser.add_argument("--data",   required=True, help="Path to jsonio data JSON")
    parser.add_argument("--output", required=True, help="Path for output file (.html or .py)")
    parser.add_argument(
        "--mode",
        default="standalone",
        choices=["standalone", "server"],
        help="Output mode: 'standalone' (HTML) or 'server' (Bokeh Server app .py)",
    )
    # Server-launch options (used with --mode server)
    parser.add_argument(
        "--port",
        type=_dash_port_value,
        default=5006,
        help="TCP port for the Bokeh Server, 1024-65535 (default: 5006). "
             "Only used with --mode server.",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=0,
        help=(
            "Auto-shutdown timeout in minutes (0 = run until interrupted). "
            "Only used with --mode server."
        ),
    )
    # WP-30 P1.31a: passed to the app (dash serve maxsessions() and
    # idletimeout()); the app's defaults (20, 60) when not given.
    parser.add_argument(
        "--max-sessions", dest="max_sessions", default=None,
        type=_dash_session_cap_value, metavar="N",
        help="Sessions the app holds open at once (1 to 1,000,000). "
             "Only used with --mode server --launch.")
    parser.add_argument(
        "--idle-timeout", dest="idle_timeout", default=None,
        type=_dash_minutes_value, metavar="MINUTES",
        help="Minutes without a filter, brush or download before a "
             "session is closed (0 = never).  Only used with --mode server "
             "--launch.")
    parser.add_argument(
        "--no-browser",
        dest="no_browser",
        action="store_true",
        default=False,
        help="Do not open a browser tab after starting the Bokeh Server.",
    )
    parser.add_argument(
        "--launch",
        action="store_true",
        default=False,
        help=(
            "After writing a server app, start it and wait. Off by default: "
            "writing a file must not start a server as a side effect. "
            "`dash serve' passes this; `dash build, server' does not.  "
            "The app needs a key made for each launch; the launcher writes "
            "the link that holds it to a file only you can read and prints "
            "the file's path; if no file can be written, it prints a "
            "warning and the link itself, once."
        ),
    )
    parser.add_argument(
        "--private-output",
        dest="private_output",
        action="store_true",
        default=False,
        help="Write the output readable by this account only (0600) and "
             "never through a link.  dash.ado passes this for the one-line "
             "form's preview page.",
    )
    args = parser.parse_args()

    # Build the output file (HTML or server app .py).  --launch is passed
    # through: `dash serve' names its app with a Stata tempfile, which has
    # no .py (_validate_output_path).
    # _written: the app's identity and digest, which the launch verifies
    # before it hands the bytes to Python (WP-29 P0.12b, R-9).
    #
    # WP-29 P0.13 F4: on the launch route, a Ctrl+C (or Break) while the app
    # is built is an interruption, not a traceback: it lands in the box
    # dash.ado reads (which ends with r(1)), or the command line exits 130.
    import sys as _sys
    _report = globals().get("_dash_launch_report")
    _launching = args.mode == "server" and args.launch
    #
    # WP-30 P1.26a: the call runs inside _dash_note_scope, so each dash
    # note prints once as twoway prints its notes, whatever the session's
    # warnings filters or PYTHONWARNINGS say; _dash_said is the set of note
    # texts printed.  main() itself is not wrapped: a caller of main() or
    # render() still sees dash's notes as warnings.
    try:
        with _dash_note_scope() as _dash_said:
            _written = _dash_main_noting(
                args.spec, args.data, args.output, args.mode, args.port,
                launch=_launching, private_output=args.private_output)
    except KeyboardInterrupt:
        if not _launching:
            raise
        if _report is None:
            print("dash_render: interrupted; nothing was served.",
                  file=_sys.stderr, flush=True)
            raise SystemExit(130)
        _report["interrupted"] = True
        _launching = False

    # When mode is 'server' AND the caller asked for it, launch the app.
    #
    # This used to happen unconditionally, so `dash build, saving(app.py)
    # server' -- documented to write a file and return -- opened a browser
    # and blocked the Stata session forever on _proc.wait().  The two
    # `display' lines that follow it in dash.ado never printed, and killing
    # Stata left the server orphaned.  Writing a file must not start a
    # server as a side effect, so launching is opt-in.
    if _launching:

        # Run the generated app AS A SCRIPT, not through `bokeh serve'.
        #
        # `bokeh serve' owns its Tornado application and gives an app script
        # no supported way to register a route, so /health could never exist
        # on this path -- measured, it returned 404, while project rule 17
        # asks for a health endpoint.  The generated app builds its own
        # Server with extra_patterns, so running it directly is what makes
        # /health real.  It also means --port and the websocket origins reach
        # the server that is actually listening: the port argument used to be
        # passed to `bokeh serve' but never to the builder, so every app
        # embedded 5006 whatever was asked for.
        #
        # GAPS2 F1: _dash_launch_app reads the app's exit status and stderr
        # instead of returning rc 0 whatever happened.  _dash_launch_report
        # is a dict handed through runpy.run_path's init_globals by a
        # caller that wants the failure text back rather than a raised
        # exception under Stata's embedded Python (r(7102) plus a
        # traceback) -- dash.ado's _dash_serve does (TR-09.4); a bare
        # command line does not, so it prints and exits 1 instead.
        try:
            # The app file is erased once it serves only inside dash's own
            # private run folder (R-1); a command-line user's file never.
            _erase = _dash_private_run_of(args.output) is not None
            _dash_launch_app(args.output, args.port, args.timeout,
                             args.no_browser, expect=_written,
                             link_dir=_dash_private_run_of(args.output),
                             said=_dash_said,
                             max_sessions=args.max_sessions,
                             idle_timeout=args.idle_timeout,
                             erase_app_when_ready=_erase)
        except _DashServeInterrupted:
            # Before RuntimeError: an interruption is r(1), not the r(198)
            # of a failed launch (A2).
            if _report is None:
                raise SystemExit(130)
            _report["interrupted"] = True
        except RuntimeError as _exc:
            if _report is None:
                print("dash_render: error -- " + str(_exc),
                     file=_sys.stderr, flush=True)
                raise SystemExit(1)
            _report["error"] = str(_exc)
