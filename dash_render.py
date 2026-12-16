"""
dash_render.py
==============
Python rendering engine for the Stata ``dash`` command.

Consumes:
  - A master specification JSON file (produced by dash.ado / dash_parse.mata)
    describing every graph and KPI registered in the current dashboard session.
  - A data JSON file (produced by jsonio) containing the full dataset with all
    Stata metadata preserved (variable labels, value labels, type information).

Produces:
  A standalone HTML file containing an interactive Bokeh dashboard that works
  in any modern browser without a server, internet connection, or installed
  software beyond the browser itself.

Architecture
------------
DashRenderer   – Top-level orchestrator.  Loads data, builds all figures and
                 KPI cards, attaches interactivity, assembles the final layout,
                 and returns the complete HTML string.

GlyphMapper    – Translates each Stata twoway plot type into the appropriate
                 Bokeh glyph call(s).  One method per supported plot type.

OptionTranslator – Converts Stata option values (color names, marker symbols,
                   line widths, etc.) into the equivalent Bokeh property values.

FilterBuilder  – Constructs Bokeh filter widgets (Select, Slider, RangeSlider)
                 together with the CustomJS callbacks that apply BooleanFilters
                 to graph CDSViews and update KPI Div text on interaction.

Security notes
--------------
* All user-supplied strings are HTML-escaped via html.escape() before being
  embedded in Div widgets, titles, or CustomJS templates.
* CustomJS templates use parameterised construction — user values are never
  directly interpolated into JavaScript code paths.
* Both dashboard pages carry a Content-Security-Policy <meta>, ahead of every
  script and style in the page.  A saved dashboard runs only the scripts
  dash wrote into it, each named in its policy by its SHA-256 hash, and
  loads nothing from anywhere (_dash_saved_head; dash refuses to write a
  page holding any other inline script, _dash_seal_saved_page); a served
  one runs only the scripts carrying that page's nonce and may also load
  from, and connect to, its own server (_dash_served_template).
  'unsafe-eval' and inline styles stay, because BokehJS needs them (WP-30
  P1.29).  The generated app's `python app.py` launcher also sends a
  policy as a header on every response, with frame-ancestors 'none',
  nosniff, DENY and no-referrer (_DASH_SECURITY_HEADERS).

Dependencies
------------
  Python 3.11 or later; bokeh >= 3.8, numpy >= 2.3, pandas >= 2.3
  (dash_setup's minimums), each import checked by _dash_dep_fail.

  No statistical layer needs scipy or statsmodels: every estimator is
  computed with numpy alone (WP-18), so neither is imported.

Author:  (see dash.sthlp)
Version: 0.10.0  15dec2026
"""

from __future__ import annotations  # dash needs Python 3.11 or later: link a newer Python, then run dash_setup

import argparse
import base64
import collections
import contextlib
import contextvars
import errno
import hashlib
import html
import json
import math
import os
import re
import secrets
import shutil
import stat
import tempfile
import threading
import time
import warnings
from decimal import Decimal
from typing import Any

#: The oldest Python dash runs under (WP-30 P1.32).  dash_setup.ado's
#: _dash_pymin and dash.ado's _dash_pyfloor hold the same number, pinned by
#: test_version_floor.py::TestThePythonFloorIsOneNumber (A123).
_DASH_MIN_PYTHON = (3, 11)


def _dash_dep_fail(what, err=None):
    """Stop in one line naming dash_setup: an old Python or a package
    (``what``) that is missing or will not import (``err``).

    Four contexts.  Under Stata (``sfi`` loaded) the line goes to the
    calling program's local ``_dd_err`` and an ImportError is raised: a
    SystemExit would end a ``python:`` line with rc 0.  Imported as a
    module (``bokeh serve``, a test) it is an ImportError.  Run as a
    program (``python dash_render.py``, ``python app.py``, dash serve's
    child) it is a SystemExit, so the line alone reaches stderr with exit
    status 1.  Written for Python 3.7; nothing here may need a newer one.
    """
    import sys
    exe = str(sys.executable or "python")[:300]
    if what == "python":
        msg = ("dash: Python %s at %s is older than dash needs (Python %d.%d "
               "or later); link a newer Python to Stata, then run dash_setup"
               % ((".".join(str(p) for p in tuple(sys.version_info)[:3]), exe)
                  + tuple(_DASH_MIN_PYTHON)))
    else:
        why = (("%s: %s" % (type(err).__name__, err))[:300]
               if err is not None else "not found")
        msg = ("dash: could not import %s for the Python at %s (%s); "
               "run dash_setup" % (what, exe, why))
    msg = " ".join(msg.split())
    sfi = sys.modules.get("sfi")
    if sfi is not None:
        try:
            sfi.Macro.setLocal("_dd_err", msg)
        except Exception:
            pass
    exc = (SystemExit(msg) if (__name__ == "__main__" and sfi is None)
           else ImportError(msg))
    exc.__suppress_context__ = True
    raise exc


# Only the standard library is imported outside a `try' (WP-30 P1.32):
# dash_setup_lib.stdlib_entry compiles dash clear's pruning from this file
# with those imports alone, and every package import below stops, when it
# fails, in one line naming dash_setup (_dash_dep_fail).
if tuple(__import__("sys").version_info[:2]) < _DASH_MIN_PYTHON:
    _dash_dep_fail("python")

try:
    import numpy as np
except Exception as _dash_e:
    _dash_dep_fail("numpy", _dash_e)
try:
    import pandas as pd
except Exception as _dash_e:
    _dash_dep_fail("pandas", _dash_e)

# ---------------------------------------------------------------------------
# Bokeh imports — grouped by sub-module for clarity
# ---------------------------------------------------------------------------
try:
    from bokeh.embed import components, file_html
    from bokeh.layouts import column, gridplot, row
    from bokeh.models import (
        Arrow,
        BooleanFilter,
        BoxSelectTool,  # noqa: F401  # kept: a lint pass removes no import (S60 baseline)
        CDSView,
        ColumnDataSource,
        CustomJS,
        DataRange1d,  # noqa: F401  # kept: a lint pass removes no import (S60 baseline)
        Div,
        HoverTool,
        IndexFilter,
        InlineStyleSheet,
        Legend as _BkLegend,
        LassoSelectTool,  # noqa: F401  # kept: a lint pass removes no import (S60 baseline)
        NormalHead,  # noqa: F401  # kept: a lint pass removes no import (S60 baseline)
        OpenHead,  # noqa: F401  # kept: a lint pass removes no import (S60 baseline)
        PanTool,  # noqa: F401  # kept: a lint pass removes no import (S60 baseline)
        RangeSlider,
        ResetTool,  # noqa: F401  # kept: a lint pass removes no import (S60 baseline)
        Select,
        Slider,
        Span,  # noqa: F401  # kept: a lint pass removes no import (S60 baseline)
        TabPanel,  # noqa: F401  # kept: a lint pass removes no import (S60 baseline)
        Tabs,  # noqa: F401  # kept: a lint pass removes no import (S60 baseline)
        Title as _BkTitle,  # noqa: F401  # kept: a lint pass removes no import (S60 baseline)
        WheelZoomTool,  # noqa: F401  # kept: a lint pass removes no import (S60 baseline)
    )
    from bokeh.plotting import figure as bokeh_figure
    from bokeh.resources import CDN, INLINE  # noqa: F401 — CDN kept for server mode
except Exception as _dash_e:
    _dash_dep_fail("bokeh", _dash_e)


# ---------------------------------------------------------------------------
# The renderer's parts (ARCH-7; .archplan/PLAN.md)
# ---------------------------------------------------------------------------
# Everything below the guard above lives in the files named here, one per
# subsystem, beside this file.  They are not modules: this file runs each
# one, in this order, in its own namespace, so the renderer is one
# namespace however it is loaded -- imported, run as a program, run by
# dash.ado in a new ``__main__`` for each build (_dash_run_renderer), or
# copied for a column prefix (_dash_module_for) -- and a name is found, and
# replaced, where it always was.  A part's functions keep the part's own
# file name and line numbers (tracebacks, inspect.getsource).  Written for
# Python 3.7, as the guard is: an old Python stops there, before a part is
# compiled.

#: The parts, in load order: ``dash_render_<name>.py``.  A part may read,
#: while it loads, only what an earlier part defines.  A literal, so that
#: dash_setup_lib.py and the tests read it without running this file.
_DASH_RENDER_PARTS = (
    "engine",
    "core",
    "formats",
    "statistics",
    "options",
    "scheme",
    "glyphs",
    "graph",
    "cmd",
    "extra",
    "axes",
    "text",
    "legend",
    "by",
    "layout",
    "key",
    "filters",
    "expression",
    "renderer",
    "notebook",
    "serve",
    "main",
)


def _dash_render_files():
    """The absolute paths of this file and of its parts, in load order.

    A part is ``dash_render_<name>.py``.  Where that file is absent and its
    compiled form ``dash_render_<name>.pyc`` stands in its place -- a
    renderer kept without its source (WP-32) -- the path is the compiled
    file's.
    """
    here = os.path.abspath(__file__)
    folder = os.path.dirname(here)
    out = [here]
    for part in _DASH_RENDER_PARTS:
        path = os.path.join(folder, "dash_render_%s.py" % part)
        if not os.path.exists(path) and os.path.exists(path + "c"):
            path += "c"
        out.append(path)
    return tuple(out)


def _dash_render_stamp():
    """``((real path, size, modification time), ...)`` of this file and its
    parts: what a copy of the renderer kept in memory is keyed by, so that
    a change to any one file is a change to the renderer.

    Raises:
        OSError: A file is missing.
    """
    out = []
    for path in _dash_render_files():
        st = os.stat(path)
        out.append((os.path.realpath(path), st.st_size, st.st_mtime_ns))
    return tuple(out)


def _dash_render_source():
    """The text of this file and of its parts, joined in load order: what
    the one file held, for a caller that looks for a text in the
    renderer's source whichever part holds it.

    Raises:
        OSError: A file is missing, or is there in its compiled form alone
            (the message is ``inspect.getsource``'s).
    """
    out = []
    paths = _dash_render_files()
    if not all(path.endswith(".py") for path in paths):
        raise OSError("source code not available")
    for path in paths:
        with open(path, "rb") as fh:
            out.append(fh.read().decode("utf-8"))
    return "".join(out)


def _dash_render_part_cached(path, src):
    """The compiled code of the part at *path* from the bytecode file
    Python keeps for it (``__pycache__``), when that file holds the
    compiled form of exactly the bytes *src*; else None.

    The file is a checked hash-based one (PEP 552): it carries the hash of
    the source it was compiled from, and is used only when that is the
    hash of *src*, when this Python wrote it, and when it was compiled
    under this very path (so a function's file name is the part's).
    Never raises.
    """
    import importlib.util
    import marshal

    try:
        with open(importlib.util.cache_from_source(path), "rb") as fh:
            data = fh.read()
        if (data[:4] != importlib.util.MAGIC_NUMBER
                or data[4:8] != b"\x03\x00\x00\x00"
                or data[8:16] != importlib.util.source_hash(src)):
            return None
        code = marshal.loads(data[16:])
        if getattr(code, "co_filename", None) != path:
            return None
        return code
    except Exception:
        return None


def _dash_render_part_keep(path, src, code):
    """Write *code*, compiled from the bytes *src* of the part at *path*,
    as the part's bytecode file -- when Python itself would write one for
    a module: this file is imported, not run as a program, and bytecode
    writing is on.  So nothing is written under Stata (dash.ado turns
    bytecode off for the renderer: an installed copy keeps no
    ``__pycache__``) nor by a run of this file as a program.  Never
    raises.
    """
    import importlib.util
    import marshal
    import sys

    if sys.dont_write_bytecode or __name__ == "__main__":
        return
    tmp = None
    try:
        target = importlib.util.cache_from_source(path)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        tmp = "%s.%d.tmp" % (target, os.getpid())
        with open(tmp, "wb") as fh:
            fh.write(importlib.util.MAGIC_NUMBER + b"\x03\x00\x00\x00"
                     + importlib.util.source_hash(src) + marshal.dumps(code))
        os.replace(tmp, target)
    except Exception:
        try:
            if tmp is not None:
                os.unlink(tmp)
        except Exception:
            pass


def _dash_render_part_compiled(path, data):
    """The code in *data*, the bytes of the compiled part at *path* (a
    ``.pyc`` standing in for its source; _dash_render_files).

    Raises:
        ImportError: Another Python compiled it.
    """
    import importlib.util
    import marshal

    if data[:4] != importlib.util.MAGIC_NUMBER:
        raise ImportError("%s was compiled by another Python than this one"
                          % path)
    return marshal.loads(data[16:])


def _dash_render_part_code(path):
    """The compiled code of the part at *path*, compiled once per
    interpreter while the file's bytes are unchanged.

    The bytes are read on every call and their SHA-256 is part of the key
    (as _dash_run_renderer keys this file), so the code run is always the
    compiled form of the bytes just read.  The code is kept on the
    interpreter (``sys._dash_part_code``), not in this namespace: dash.ado
    runs this file anew for every build.  A part met for the first time in
    a process is read from its bytecode file when that holds these bytes'
    code (_dash_render_part_cached), else compiled and, where Python would
    write a module's, kept there (_dash_render_part_keep).

    Raises:
        OSError: The part cannot be read.
        SyntaxError: It does not compile.
        ImportError: It is a compiled file of another Python.
    """
    import io
    import sys

    with io.open_code(path) as fh:
        src = fh.read()
    held = getattr(sys, "_dash_part_code", None)
    if not isinstance(held, dict):
        held = {}
        sys._dash_part_code = held
    key = (path, os.path.realpath(path), hashlib.sha256(src).hexdigest())
    code = held.get(key)
    if code is None:
        if not path.endswith(".py"):
            code = _dash_render_part_compiled(path, src)
        else:
            code = _dash_render_part_cached(path, src)
        if code is None:
            # dont_inherit: each part states its own `from __future__
            # import annotations', as this file does.
            code = compile(src, path, "exec", dont_inherit=True)
            _dash_render_part_keep(path, src, code)
        while len(held) >= 4 * len(_DASH_RENDER_PARTS):
            del held[next(iter(held))]
        held[key] = code
    return code


def _dash_render_load(ns):
    """Run every part, in order, in the namespace *ns* (this file's)."""
    for path in _dash_render_files()[1:]:
        exec(_dash_render_part_code(path), ns)


_dash_render_load(globals())
