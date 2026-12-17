"""dash_setup_lib -- the mechanics of dash_setup's pip and venv steps (WP-29 P0.19),
and dash clear's pruning without the packages (WP-30 P1.32).
dash_setup.ado decides and counts; this module runs children and formats commands.
Stdlib only; parses as Python 3.8; nothing runs at import.

Every child process dash_setup starts goes through run_child: the interpreter
Stata is linked to (c(python_exec), resolved; never sys.executable), argv
lists only, from a fresh private directory, without an inherited PYTHONPATH,
with PEP 668's protection forced on, output decoded as UTF-8, and a time
limit.  The linked Python is inspected in a child (DETECT_CODE), because the
in-process view under Stata cannot see what a venv's own interpreter has.
Environment-derived text is printed with print(), which Stata shows as plain
text, never through SMCL.
"""
import ast
import importlib
import json
import ntpath
import os
import re
import shlex
import shutil
import site
import stat
import subprocess
import sys
import tempfile

TIMEOUT = 1800

#: A requirement dash_setup will hand pip: a name and an optional minimum
#: and ceiling (P1.30's `bokeh>=3.8,<4' is admitted now).
_SPEC_RE = re.compile(r"^[A-Za-z0-9._-]+(>=[0-9][0-9.]*)?(,<[0-9][0-9.]*)?$")

#: Variables a child must not inherit: an inherited PYTHONPATH (the user's,
#: or the one Stata exports under a venv link) must not decide what pip or
#: venv imports.
_ENV_DROP = ("PYTHONPATH", "PYTHONHOME", "PYTHONSTARTUP", "PYTHONINSPECT",
             "PYTHONEXECUTABLE", "__PYVENV_LAUNCHER__")

#: Set in every child: UTF-8 output, no bytecode written, PEP 668's check on
#: whatever a pip config file says, and no --user from a config file.
_ENV_SET = {"PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1",
            "PIP_BREAK_SYSTEM_PACKAGES": "0", "PIP_USER": "0"}

#: The venv() path stata_venv_check validated, held for the stata_venv call
#: that follows it, so the path never passes through Stata's parser again.
_PENDING = {}

#: stdlib_entry's compiled slices, keyed by the file's realpath, size, time
#: and the entry's name, so a file is compiled once per version.
_SLICES = {}

_PIP_FIXED = ["--disable-pip-version-check", "--no-input", "--only-binary=:all:"]

#: Run as [exe, "-c", DETECT_CODE], without -P (3.9 refuses it).  Python 3.4
#: syntax.  Prints one JSON line.
DETECT_CODE = (
    "import json, os, site, sys, sysconfig\n"
    "def _has(name):\n"
    "    try:\n"
    "        import importlib.util\n"
    "        return importlib.util.find_spec(name) is not None\n"
    "    except Exception:\n"
    "        return False\n"
    "_p = sys.prefix\n"
    "_s = sysconfig.get_path('stdlib') or ''\n"
    "try:\n"
    "    _us = site.getusersitepackages()\n"
    "except Exception:\n"
    "    _us = ''\n"
    "print(json.dumps({'tag': 'DASH_DETECT_V1', 'prefix': _p,\n"
    "    'base_prefix': getattr(sys, 'base_prefix', _p), 'stdlib': _s,\n"
    "    'marker': os.path.isfile(os.path.join(_s, 'EXTERNALLY-MANAGED')),\n"
    "    'pyvenv_cfg': os.path.isfile(os.path.join(_p, 'pyvenv.cfg')),\n"
    "    'pip': _has('pip'), 'ensurepip': _has('ensurepip'), 'venv': _has('venv'),\n"
    "    'user_site_enabled': bool(site.ENABLE_USER_SITE), 'user_site': _us or '',\n"
    "    'version': list(sys.version_info[:3]), 'executable': sys.executable or ''}))\n"
)

#: Run as [exe, *safe_flags, "-c", VERIFY_CODE, <minimums JSON>, <dash_render.py>].
#: Prints one JSON line.
VERIFY_CODE = (
    "import json, sys, warnings\n"
    "_mins = json.loads(sys.argv[1])\n"
    "_render = sys.argv[2]\n"
    "def _t(s):\n"
    "    return tuple(int(x) for x in str(s).split('.') if x.isdigit())\n"
    "_out = {'tag': 'DASH_VERIFY_V1', 'ok': False, 'version': list(sys.version_info[:3]),\n"
    "        'packages': {}, 'schemes': False, 'why': ''}\n"
    "if tuple(sys.version_info[:3]) < _t(_mins.get('python', '0')):\n"
    "    _out['why'] = 'python'\n"
    "else:\n"
    "    import importlib\n"
    "    try:\n"
    "        import importlib.metadata as _md\n"
    "        from packaging.version import Version as _V\n"
    "    except Exception:\n"
    "        _V = None\n"
    "    _bad = []\n"
    "    for _n, _m in (('packaging', 'packaging'), ('bokeh', 'bokeh'),\n"
    "                   ('numpy', 'numpy'), ('pandas', 'pandas'),\n"
    "                   ('mini-racer', 'py_mini_racer')):\n"
    "        _v = ''\n"
    "        try:\n"
    "            importlib.import_module(_m)\n"
    "            _v = _md.version(_n)\n"
    "        except Exception:\n"
    "            _v = ''\n"
    "        _out['packages'][_n] = _v\n"
    "        _need = _mins.get(_n, '')\n"
    "        if not _v or _V is None:\n"
    "            _bad.append(_n)\n"
    "        elif _need:\n"
    "            try:\n"
    "                if _V(_v) < _V(_need):\n"
    "                    _bad.append(_n)\n"
    "            except Exception:\n"
    "                _bad.append(_n)\n"
    "    try:\n"
    "        import importlib.util\n"
    "        _sp = importlib.util.spec_from_file_location('_dash_verify_render', _render)\n"
    "        _mod = importlib.util.module_from_spec(_sp)\n"
    "        with warnings.catch_warnings():\n"
    "            warnings.simplefilter('ignore')\n"
    "            _sp.loader.exec_module(_mod)\n"
    "            _out['schemes'] = not _mod.SchemeParser.resolve_or_fallback(\n"
    "                's2color', 'dash_setup').is_fallback\n"
    "    except Exception:\n"
    "        _out['schemes'] = False\n"
    "    _out['above'] = []\n"
    "    _c = _mins.get('bokeh_ceil', '')\n"
    "    if _c and _out['packages'].get('bokeh') and \\\n"
    "            _t(_out['packages']['bokeh'])[:2] >= _t(_c)[:2]:\n"
    "        _out['above'].append('bokeh')\n"
    "    if _bad:\n"
    "        _out['why'] = 'packages: ' + ', '.join(_bad)\n"
    "    elif not _out['schemes']:\n"
    "        _out['why'] = 'schemes'\n"
    "    _out['ok'] = not _bad and bool(_out['schemes'])\n"
    "print(json.dumps(_out))\n"
)


class VenvPathError(ValueError):
    """A venv() path dash_setup refuses; .path is the path as resolved."""

    def __init__(self, message, path=""):
        ValueError.__init__(self, message)
        self.path = path


# ---------------------------------------------------------------------------
# Pure helpers
# ---------------------------------------------------------------------------

def resolve_exe(exe, cwd, which=shutil.which):
    """The linked interpreter as an absolute path, or None.  A relative
    c(python_exec) is relative to Stata's working directory.  Symlinks are
    never resolved: a venv's bin/python is a symlink to its base."""
    if not exe:
        return None
    if os.path.isabs(exe):
        return exe
    if os.sep not in exe and not (os.altsep and os.altsep in exe):
        return which(exe)
    path = os.path.abspath(os.path.join(cwd, exe))
    return path if os.path.isfile(path) else None


def version_tuple(text):
    """'3.13.9' -> (3, 13, 9); the first word only; () when unreadable."""
    words = str(text or "").split()
    if not words:
        return ()
    m = re.match(r"^(\d+)(?:\.(\d+))?(?:\.(\d+))?", words[0])
    if not m:
        return ()
    return tuple(int(g) for g in m.groups() if g is not None)


def safe_flags(version):
    """["-P"] (safe path) where the interpreter knows it, 3.11 and later."""
    v = tuple(version[:2]) if version else ()
    return ["-P"] if v and v >= (3, 11) else []


def child_env(environ):
    """A copy of environ minus _ENV_DROP, with _ENV_SET.  PIP_* (an index,
    a proxy, PIP_NO_INDEX), PYTHONUSERBASE, PATH and the rest are kept."""
    env = dict(environ)
    for k in _ENV_DROP:
        env.pop(k, None)
    env.update(_ENV_SET)
    return env


def run_child(argv, timeout=TIMEOUT, runtime=None):
    """(rc, out, err) of one child; never raises.  rc -1: it could not be
    started; rc -2: it did not finish within `timeout' seconds."""
    work = tempfile.mkdtemp(prefix="dash_setup_")
    try:
        kw = dict(stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                  stderr=subprocess.PIPE, cwd=work, env=child_env(os.environ),
                  shell=False, encoding="utf-8", errors="replace",
                  timeout=timeout)
        runtime = sys.version_info if runtime is None else runtime
        if os.name == "posix" and tuple(runtime[:2]) >= (3, 9):
            kw["umask"] = 0o022
        try:
            r = subprocess.run(list(argv), **kw)
        except subprocess.TimeoutExpired:
            return (-2, "", "dash_setup: the command did not finish within %s seconds" % timeout)
        except OSError as exc:
            return (-1, "", "dash_setup: could not start %s: %s" % (argv[0], exc.strerror or exc))
        return (r.returncode, r.stdout or "", r.stderr or "")
    finally:
        shutil.rmtree(work, ignore_errors=True)


def interpret_detect(text):
    """DETECT_CODE's reply, read from its last non-empty line."""
    lines = [l for l in str(text or "").splitlines() if l.strip()]
    if not lines:
        return {"ok": False, "why": "no reply"}
    try:
        d = json.loads(lines[-1])
    except ValueError:
        return {"ok": False, "why": "a reply that is not JSON"}
    if not isinstance(d, dict) or d.get("tag") != "DASH_DETECT_V1":
        return {"ok": False, "why": "a reply without its tag"}
    for k in ("prefix", "base_prefix", "stdlib", "user_site", "executable"):
        if not isinstance(d.get(k), str):
            return {"ok": False, "why": "a reply whose %s is not text" % k}
    for k in ("marker", "pyvenv_cfg", "pip", "ensurepip", "venv", "user_site_enabled"):
        if not isinstance(d.get(k), bool):
            return {"ok": False, "why": "a reply whose %s is not true or false" % k}
    v = d.get("version")
    if not (isinstance(v, list) and len(v) == 3 and
            all(isinstance(x, int) and not isinstance(x, bool) for x in v)):
        return {"ok": False, "why": "a reply whose version is not three numbers"}
    in_venv = d["prefix"] != d["base_prefix"] or d["pyvenv_cfg"]
    return {"ok": True, "in_venv": in_venv,
            "externally_managed": (not in_venv) and d["marker"],
            "pip": d["pip"], "ensurepip": d["ensurepip"], "venv": d["venv"],
            "user_site_enabled": d["user_site_enabled"] and not in_venv,
            "user_site": d["user_site"], "version": tuple(v),
            "executable": d["executable"]}


def detect_environment(exe):
    """Inspect an interpreter in a child process."""
    rc, out, err = run_child([exe, "-c", DETECT_CODE])
    if rc != 0:
        return {"ok": False, "why": classify_failure(rc, err)}
    return interpret_detect(out)


def pip_install_argv(exe, specs, version, user=False):
    """The one pip vector dash_setup runs."""
    for spec in specs:
        if not isinstance(spec, str) or not _SPEC_RE.fullmatch(spec):
            raise ValueError("dash_setup: refusing the requirement %r" % (spec,))
    return ([exe] + safe_flags(version) + ["-m", "pip", "install"] + _PIP_FIXED +
            (["--user"] if user else []) + list(specs))


_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


def pip_uninstall_argv(exe, names):
    """The pip line that removes what a failed dash_setup run installed
    (WP-31 I3): package names only, no flags."""
    for name in names:
        if not isinstance(name, str) or not _NAME_RE.fullmatch(name):
            raise ValueError("dash_setup: refusing the package name %r" % (name,))
    return [exe, "-m", "pip", "uninstall"] + list(names)


#: The hash-pinned locks dash_setup installs from (WP-32, I3) are held in
#: this file, at its foot (LOCK_TEXT, OPTIONAL_LOCK_TEXT): written there by
#: scripts/make_requirements_lock.py, never by hand.  No file is looked up:
#: Stata installs a .txt file apart from dash's Python files, so a lock
#: shipped beside this one was not found (17dec2026).

#: One lock entry, its continuation lines joined: a pinned name, an optional
#: environment marker, and one or more sha256 hashes.
_LOCK_ENTRY_RE = re.compile(
    r"^(?P<name>[A-Za-z0-9][A-Za-z0-9._-]*)==(?P<version>[0-9][0-9A-Za-z.!+_-]*)"
    r"(?: ?; ?(?P<marker>[^\\]+?))?(?P<hashes>(?: --hash=sha256:[0-9a-f]{64})+)$")

#: A marker is these variables compared with quoted words, nothing else.
_LOCK_MARKER_RE = re.compile(
    r"^(?:[() ]|and|or|python_version|sys_platform|platform_machine|"
    r"==|!=|\"[A-Za-z0-9_.]+\")+$")

#: Run as [exe, "-c", INSTALLED_CODE]: every installed distribution, its
#: name normalised as pip compares it, and its version, as one JSON line.
INSTALLED_CODE = (
    "import json, re\n"
    "try:\n"
    "    import importlib.metadata as m\n"
    "    ds = list(m.distributions())\n"
    "except Exception:\n"
    "    ds = []\n"
    "out = {}\n"
    "for d in ds:\n"
    "    n = d.metadata['Name'] or ''\n"
    "    if n:\n"
    "        out[re.sub(r'[-_.]+', '-', n).lower()] = str(d.version)\n"
    "print(json.dumps({'tag': 'DASH_INSTALLED_V1', 'dists': out}))\n")


def normalize_name(name):
    """A distribution name as pip compares it (PEP 503)."""
    return re.sub(r"[-_.]+", "-", str(name)).lower()


def read_lock(text):
    """The entries of a lock file's text (WP-32, I3): a list of dicts with
    name (normalised), version, marker ("" when none), hashes and line (the
    entry as one requirement line pip reads).  Comments and blank lines are
    skipped; a line ending in a backslash continues on the next.

    Raises:
        ValueError: if an entry is not ``name==version [; marker]`` followed
            by sha256 hashes, a marker uses anything but python_version,
            sys_platform and platform_machine, or the file has no entry.
    """
    entries, cur = [], ""
    for raw in str(text).splitlines() + [""]:
        ln = raw.strip()
        if not cur and (not ln or ln.startswith("#")):
            continue
        cur = (cur + " " + ln).strip() if cur else ln
        if cur.endswith("\\"):
            cur = cur[:-1].rstrip()
            continue
        if not cur:
            continue
        m = _LOCK_ENTRY_RE.fullmatch(re.sub(r"\s+", " ", cur))
        if not m:
            raise ValueError("dash_setup: the lock entry %r is not a pinned, "
                             "hashed requirement" % cur[:80])
        marker = (m.group("marker") or "").strip()
        if marker and not _LOCK_MARKER_RE.fullmatch(marker):
            raise ValueError("dash_setup: the lock marker %r is not one "
                             "dash_setup reads" % marker[:80])
        hashes = m.group("hashes").split()
        entries.append({
            "name": normalize_name(m.group("name")),
            "version": m.group("version"), "marker": marker,
            "hashes": [h[len("--hash=sha256:"):] for h in hashes],
            "line": "%s==%s%s %s" % (m.group("name"), m.group("version"),
                                     " ; " + marker if marker else "",
                                     " ".join(hashes))})
        cur = ""
    if not entries:
        raise ValueError("dash_setup: the lock holds no requirement")
    return entries


def _spec_window(spec):
    """(name, minimum tuple, ceiling tuple or None) of a _SPEC_RE spec."""
    if not isinstance(spec, str) or not _SPEC_RE.fullmatch(spec):
        raise ValueError("dash_setup: refusing the requirement %r" % (spec,))
    m = re.match(r"^([A-Za-z0-9._-]+)(?:>=([0-9.]+))?(?:,<([0-9.]+))?$", spec)
    lo = version_tuple(m.group(2)) if m.group(2) else ()
    hi = version_tuple(m.group(3)) if m.group(3) else None
    return normalize_name(m.group(1)), lo, hi


def _in_window(version, lo, hi):
    v = version_tuple(version)
    return bool(v) and v >= lo and (hi is None or v < hi)


def lock_lines(entries, specs, installed):
    """The lock lines one install needs (WP-32, I3).

    For each requirement in *specs* (``bokeh>=3.8,<3.10``): its lock
    entries, unless the version in *installed* (``{normalised name:
    version}``) is already inside the requirement's window, and each locked
    version must be inside it.  Then every other entry whose package is not
    installed -- the dependencies -- so an installed package is never
    replaced: pip, with --require-hashes, refuses a dependency that is
    missing from the lines and not installed, and leaves one that is.

    Raises:
        ValueError: if a requirement has no entry, or a locked version is
            outside its window (the lock is older than dash_setup).
    """
    out, wanted = [], set()
    for spec in specs:
        name, lo, hi = _spec_window(spec)
        wanted.add(name)
        mine = [e for e in entries if e["name"] == name]
        if not mine:
            raise ValueError("dash_setup: its package list has no %s; regenerate "
                             "it with scripts/make_requirements_lock.py" % name)
        for e in mine:
            if not _in_window(e["version"], lo, hi):
                raise ValueError("dash_setup: its package list pins %s %s, "
                                 "outside %s; regenerate it with "
                                 "scripts/make_requirements_lock.py"
                                 % (name, e["version"], spec))
        have = installed.get(name)
        if not (have and _in_window(have, lo, hi)):
            out += [e["line"] for e in mine]
    out += [e["line"] for e in entries
            if e["name"] not in wanted and e["name"] not in installed]
    return out


def lock_text(optional=False):
    """The text of the lock dash_setup installs from: the required
    packages', or with *optional* the optional packages' (WP-60 60-02,
    D142), which is apart from it and has the same hash check."""
    return OPTIONAL_LOCK_TEXT if optional else LOCK_TEXT


def installed_dists(exe, version=()):
    """{normalised name: version} of what interpreter *exe* has installed,
    read in a child (INSTALLED_CODE), or None when it cannot be read."""
    rc, out, _err = run_child([exe] + safe_flags(version) + ["-c", INSTALLED_CODE])
    lines = [l for l in str(out or "").splitlines() if l.strip()]
    try:
        d = json.loads(lines[-1]) if (rc == 0 and lines) else None
    except ValueError:
        d = None
    if not isinstance(d, dict) or d.get("tag") != "DASH_INSTALLED_V1" or \
            not isinstance(d.get("dists"), dict):
        return None
    return {normalize_name(k): str(v) for k, v in d["dists"].items()}


def pip_lock_argv(exe, req_path, version, user=False):
    """The hash-checked pip vector (WP-32, I3): pip_install_argv's, with
    --require-hashes and ``-r`` the lines lock_lines chose."""
    return ([exe] + safe_flags(version) + ["-m", "pip", "install"] + _PIP_FIXED +
            ["--require-hashes"] + (["--user"] if user else []) +
            ["-r", str(req_path)])


def lock_install(exe, specs, version, user=False, lock=None, run=None):
    """Install *specs* into *exe* from the hash-pinned lock (WP-32, I3).

    Reads the lock (the text *lock*, else :func:`lock_text`), what *exe* has
    installed (:func:`installed_dists`), and runs :func:`pip_lock_argv`
    over the lines :func:`lock_lines` chose, written 0600 to a private
    folder removed afterwards.  Nothing is installed by version range.

    Returns:
        (rc, out, err) as run_child gives them; (0, ..., "") without running
        pip when everything is installed; (1, "", reason) when the lock is
        empty or malformed or the installed packages cannot be read.
    """
    run = run_child if run is None else run
    try:
        entries = read_lock(lock_text() if lock is None else lock)
    except ValueError as exc:
        return (1, "", str(exc))
    installed = installed_dists(exe, version)
    if installed is None:
        return (1, "", "dash_setup: could not list the packages %s has installed"
                % exe)
    try:
        lines = lock_lines(entries, specs, installed)
    except ValueError as exc:
        return (1, "", str(exc))
    if not lines:
        return (0, "  already installed: " + " ".join(specs), "")
    work = tempfile.mkdtemp(prefix="dash_setup_req_")
    try:
        req = os.path.join(work, "requirements.txt")
        fd = os.open(req, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")
        return run(pip_lock_argv(exe, req, version, user=user))
    finally:
        shutil.rmtree(work, ignore_errors=True)


def bokeh_requirement(installed, floor, ceil):
    """The bokeh requirement dash_setup installs (WP-30 P1.30, M9, A107).

    ``bokeh>=<floor>,<<ceil>`` -- the verified window -- unless the bokeh
    already installed is at or above the ceiling, when it is
    ``bokeh>=<floor>``: a bokeh someone installed is never downgraded
    (critic C5: a reused venv with bokeh 3.10).  ``floor`` and ``ceil``
    are dash's own literals and must be dotted numbers.

    Raises:
        ValueError: if floor or ceil is not a dotted number.
    """
    for v in (floor, ceil):
        if not isinstance(v, str) or not re.fullmatch(r"[0-9]+(\.[0-9]+)*", v):
            raise ValueError("dash_setup: refusing the bokeh bound %r" % (v,))
    m = re.match(r"(\d+)\.(\d+)", str(installed or "")[:40])
    if m and (int(m.group(1)), int(m.group(2))) >= version_tuple(ceil)[:2]:
        return "bokeh>=" + floor
    return "bokeh>=%s,<%s" % (floor, ceil)


def window_requirement(name, installed, floor, ceil):
    """The requirement dash_setup installs *name* by (WP-32, I3): numpy's
    and pandas' window, as bokeh_requirement is bokeh's.

    ``<name>>=<floor>,<<ceil>`` unless the installed version is at or
    above the ceiling, when it is ``<name>>=<floor>``: what someone
    installed is never downgraded.  An empty *ceil* is no ceiling.

    Raises:
        ValueError: if name is not a package name, or floor or a ceil
            given is not a dotted number.
    """
    if not isinstance(name, str) or not _NAME_RE.fullmatch(name):
        raise ValueError("dash_setup: refusing the package name %r" % (name,))
    for v in (floor, ceil or "0"):
        if not isinstance(v, str) or not re.fullmatch(r"[0-9]+(\.[0-9]+)*", v):
            raise ValueError("dash_setup: refusing the bound %r" % (v,))
    m = re.match(r"(\d+)\.(\d+)", str(installed or "")[:40])
    if not ceil or (m and (int(m.group(1)), int(m.group(2))) >= version_tuple(ceil)[:2]):
        return "%s>=%s" % (name, floor)
    return "%s>=%s,<%s" % (name, floor, ceil)


def classify_failure(rc, err):
    """What a child's exit status and stderr mean (the measured texts)."""
    err = err or ""
    if rc == 0:
        return "ok"
    if rc == -2:
        return "timeout"
    if rc == -1:
        return "missing-interpreter"
    if "externally-managed-environment" in err:
        return "externally-managed"
    if "No module named pip" in err:
        return "no-pip"
    if "Can not perform a '--user' install" in err:
        return "user-unavailable"
    if "ensurepip" in err and ("not available" in err or "No module named ensurepip" in err):
        return "no-ensurepip"
    return "other"


def shell_line(argv, windows):
    """A command line that runs as printed: POSIX shells, or cmd.exe."""
    if not windows:
        return shlex.join([str(a) for a in argv])
    out = []
    for i, a in enumerate(argv):
        a = str(a)
        if '"' in a or "%" in a:
            raise ValueError("dash_setup: %r cannot be quoted for cmd.exe" % a)
        if i == 0 or a == "" or any(c in a for c in " \t&|<>^()!,;="):
            out.append('"%s"' % a)
        else:
            out.append(a)
    return " ".join(out)


def add_user_site():
    """Put a user site made after start-up on sys.path (a --user install
    is then importable in the same run).  True when it was added."""
    if not site.ENABLE_USER_SITE:
        return False
    us = site.getusersitepackages()
    if not us or not os.path.isdir(us) or us in sys.path:
        return False
    site.addsitedir(us)
    importlib.invalidate_caches()
    return True


def default_venv_path(windows, environ):
    """The venv() path dash_setup suggests."""
    if not windows:
        return "~/.dash/venv"
    base = environ.get("LOCALAPPDATA") or ntpath.join(os.path.expanduser("~"), "AppData", "Local")
    return ntpath.join(base, "dash", "venv")


def validate_venv_path(raw, cwd, windows=None, getuid=None, home=None):
    """(abs_path, state, create) for a venv() path, or VenvPathError.
    state: "new", "empty" or "venv"; create: the missing ancestors inside
    the home directory, outermost first."""
    windows = (os.name == "nt") if windows is None else windows
    raw = "" if raw is None else str(raw)
    if not raw.strip():
        raise VenvPathError("venv() names no directory", raw)
    if any(ord(c) < 0x20 or c in '\x7f"`$' for c in raw):
        raise VenvPathError("holds a character dash_setup will not put in a command", raw)
    home = os.path.expanduser("~") if home is None else home
    path = raw
    if path == "~" or path.startswith("~" + os.sep) or (os.altsep and path.startswith("~" + os.altsep)):
        path = home + path[1:]
    elif path.startswith("~"):
        path = os.path.expanduser(path)
    if not os.path.isabs(path):
        path = os.path.join(cwd, path)
    head, name = os.path.split(path.rstrip(os.sep) or os.sep)
    if name in ("", ".", ".."):
        raise VenvPathError("names no directory of its own", path)
    parent = os.path.realpath(head)
    final = os.path.join(parent, name)
    uid = (getuid or getattr(os, "getuid", lambda: -1))()
    try:
        st = os.lstat(final)
    except FileNotFoundError:
        st = None
    state = "new"
    if st is not None:
        if stat.S_ISLNK(st.st_mode):
            raise VenvPathError("is a symbolic link", final)
        if not stat.S_ISDIR(st.st_mode):
            raise VenvPathError("exists and is not a directory", final)
        if os.path.isfile(os.path.join(final, "pyvenv.cfg")):
            state = "venv"
        elif not os.listdir(final):
            state = "empty"
        else:
            raise VenvPathError("is not empty and is not a virtual environment", final)
    create = []
    if st is not None:
        if not windows:
            checks = [st]
            if state == "venv" and os.path.isdir(os.path.join(final, "bin")):
                checks.append(os.stat(os.path.join(final, "bin")))
            for s in checks:
                if s.st_uid != uid:
                    raise VenvPathError("is not owned by you", final)
                if s.st_mode & 0o022:
                    raise VenvPathError("can be written by other users", final)
        return final, state, create
    anc = parent
    while not os.path.exists(anc):
        create.insert(0, anc)
        up = os.path.dirname(anc)
        if up == anc:
            break
        anc = up
    if create:
        rhome = os.path.realpath(home)
        for m in create:
            if not m.startswith(rhome.rstrip(os.sep) + os.sep):
                raise VenvPathError("its parent directory does not exist", final)
    if not windows:
        ps = os.stat(anc)
        if ps.st_uid not in (uid, 0):
            raise VenvPathError("its parent directory is not owned by you", final)
        if ps.st_mode & 0o022 and not ps.st_mode & stat.S_ISVTX:
            raise VenvPathError("its parent directory can be written by other users and is not sticky", final)
    return final, state, create


def venv_python(path, windows):
    """A venv's interpreter."""
    if windows:
        return ntpath.join(path, "Scripts", "python.exe")
    return os.path.join(path, "bin", "python")


def create_venv(base_exe, path, state, create, version):
    """Create the venv validate_venv_path checked: (ok, why)."""
    try:
        for a in create:
            os.mkdir(a, 0o700)
        if state == "new":
            os.mkdir(path, 0o755)
            os.chmod(path, 0o755)
    except FileExistsError:
        return False, "%s appeared after it was checked; run dash_setup again" % path
    if state == "venv":
        return True, ""
    rc, out, err = run_child([base_exe] + safe_flags(version) + ["-m", "venv", path])
    if rc != 0:
        kind = classify_failure(rc, err)
        if kind == "no-ensurepip":
            return False, ("the venv module cannot make an environment with pip here: "
                           "install python3-venv with your system's package manager")
        tail = (err.strip().splitlines() or [""])[-1]
        return False, "the venv module failed (%s): %s" % (kind, tail)
    if not (os.path.isfile(os.path.join(path, "pyvenv.cfg")) and
            os.path.exists(venv_python(path, os.name == "nt"))):
        return False, "the venv module ran but left no environment at %s" % path
    return True, ""


def verify_in(exe, render_py, minimums, version):
    """Run VERIFY_CODE in an interpreter: its JSON reply, or
    {"ok": False, "why": "malformed"}."""
    rc, out, err = run_child([exe] + safe_flags(version) +
                             ["-c", VERIFY_CODE, json.dumps(minimums), render_py])
    lines = [l for l in str(out or "").splitlines() if l.strip()]
    try:
        d = json.loads(lines[-1]) if lines else None
    except ValueError:
        d = None
    if not isinstance(d, dict) or d.get("tag") != "DASH_VERIFY_V1":
        return {"ok": False, "why": "malformed"}
    return d



def render_files(path):
    """*path* -- dash_render.py -- and its parts, in load order (ARCH-7):
    the files ``dash_render_<name>.py`` beside it that its tuple literal
    ``_DASH_RENDER_PARTS`` names; *path* alone when it names none.  Read
    from the text: nothing of the renderer is run.

    Raises:
        OSError: *path* cannot be read.
        SyntaxError, ValueError: It is not Python, or the tuple is no
            literal.
    """
    with open(path, "rb") as fh:
        tree = ast.parse(fh.read().decode("utf-8"), filename=path)
    parts = ()
    for node in tree.body:
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id == "_DASH_RENDER_PARTS"):
            parts = tuple(ast.literal_eval(node.value))
    folder = os.path.dirname(os.path.abspath(path))
    return [path] + [os.path.join(folder, "dash_render_%s.py" % part)
                     for part in parts]


def stdlib_entry(path, entry):
    """dash_render.py's top-level function ``entry`` compiled with the
    standard library alone, or None (WP-30 P1.32, register P1.32.3).

    dash clear prunes dash's temporary files through the renderer's own
    _dash_tmp_clear; this compiles that function and every top-level
    definition it reaches, with the file's top-level imports outside a
    `try', so the same code and checks run with numpy, pandas or bokeh
    missing.  A name bound by an import inside a top-level `try' (the
    guarded package imports) is foreign: a closure reaching one is refused
    (None), never imported.  The renderer is *path* and its parts
    (render_files), read as one namespace, as the renderer loads them;
    each file's definitions are compiled under its own name, so line
    numbers stay each file's.  Only dash's own shipped files are compiled;
    ``entry`` is a constant in dash.ado.  Never raises.
    """
    try:
        files = render_files(path)
        key = []
        for one in files:
            st = os.stat(one)
            key.append((os.path.realpath(one), st.st_size, st.st_mtime_ns))
        key = (tuple(key), entry)
        if key in _SLICES:
            return _SLICES[key]
        trees = []
        imports = {}
        defs = {}
        foreign = set()
        for one in files:
            with open(one, "rb") as fh:
                text = fh.read().decode("utf-8")
            tree = ast.parse(text, filename=one)
            trees.append((one, tree))
            imports[one] = []
            for node in tree.body:
                if isinstance(node, (ast.Import, ast.ImportFrom)):
                    imports[one].append(node)
                elif isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                    defs.setdefault(node.name, []).append(node)
                elif isinstance(node, (ast.Assign, ast.AnnAssign)):
                    targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                    for tgt in targets:
                        for sub in ast.walk(tgt):
                            if isinstance(sub, ast.Name):
                                defs.setdefault(sub.id, []).append(node)
                elif isinstance(node, ast.Try):
                    for sub in ast.walk(node):
                        if isinstance(sub, (ast.Import, ast.ImportFrom)):
                            for alias in sub.names:
                                foreign.add((alias.asname or alias.name).split(".")[0])
        if not any(isinstance(n, ast.FunctionDef) for n in defs.get(entry, [])):
            return None
        keep = {}
        todo = [entry]
        seen = set()
        while todo:
            name = todo.pop()
            if name in seen:
                continue
            seen.add(name)
            for node in defs[name]:
                keep[id(node)] = node
                for sub in ast.walk(node):
                    if isinstance(sub, ast.Name):
                        if sub.id in foreign:
                            return None
                        if sub.id in defs and sub.id not in seen:
                            todo.append(sub.id)
        ns = {"__name__": "_dash_stdlib_slice", "__file__": path}
        for one, tree in trees:
            body = imports[one] + [n for n in tree.body if id(n) in keep]
            if not body:
                continue
            module = ast.Module(body=body, type_ignores=[])
            exec(compile(module, one, "exec", dont_inherit=True), ns)
        _SLICES[key] = ns[entry]
        return ns[entry]
    except Exception:
        return None

def managed_message(exe, windows, environ, kernel=False):
    """(text, cmd) for an externally managed Python.  It never names the
    flag that overrides the protection.  In a notebook *kernel* (WP-51
    NB-9), whose Python the notebook fixes and where venv() is refused,
    it names another kernel and no command."""
    if kernel:
        return ("  This notebook's Python is externally managed (PEP 668):\n"
                "    %s\n"
                "  It refuses pip installs, so dash_setup ran none, and dash_setup does not\n"
                "  override that protection.\n"
                "  A notebook's Python is chosen by its kernel, and dash_setup installs\n"
                "  into that Python, so start this notebook on a kernel whose Python is\n"
                "  a virtual environment, and run dash_setup again in it.\n") % exe, ""
    default = default_venv_path(windows, environ)
    if any(c in default for c in '`$"'):
        cmd = "dash_setup, venv(<a directory of your choice>)"
    else:
        cmd = 'dash_setup, venv("%s")' % default
    text = ("  This Python is externally managed (PEP 668):\n"
            "    %s\n"
            "  It refuses pip installs, so dash_setup ran none, and dash_setup does not\n"
            "  override that protection. Install dash's packages into a private\n"
            "  environment instead:\n"
            "    %s\n"
            "  then restart Stata and, before anything else uses Python, type the\n"
            "  python set exec line that command prints.\n") % (exe, cmd)
    return text, cmd


def nopip_message(exe, ensurepip, managed, windows, kernel=False):
    """(text, cmd) for a Python without pip.  In a notebook *kernel* (WP-51
    NB-9) the fallback names another kernel, never venv()."""
    text = ("  This Python has no pip: %s\n"
            "  dash_setup did not try to install anything with it.\n") % exe
    if ensurepip and not managed:
        cmd = shell_line([exe, "-m", "ensurepip", "--upgrade"], windows)
        text += "  Install pip into it first:\n    %s\n" % cmd
    else:
        cmd = ""
        text += ("  Install pip with your system's package manager (on Debian and Ubuntu: "
                 "python3-pip and python3-venv), or %s.\n"
                 % ("start this notebook on a kernel whose Python is a virtual environment"
                    if kernel else "use dash_setup, venv(path)"))
    return text, cmd


def below_floor_message(exe, pymin, kind, kernel=False):
    """(text, "") for a managed (kind "managed") or pip-less Python below
    dash's floor *pymin*.  WP-30 P1.33: both other messages suggested
    dash_setup, venv(), which refuses a Python below the floor too -- an
    advice loop.  This one names the floor and suggests no command.  In a
    notebook *kernel* (WP-51 NB-9) it names another kernel, not linking
    Stata, which a kernel's Python does not allow."""
    what = ("is externally managed (PEP 668)" if kind == "managed"
            else "has no pip")
    text = ("  This Python %s and is below dash's minimum, Python %s:\n"
            "    %s\n"
            "  A private environment made from it would be below the minimum too,\n"
            "  so dash_setup suggests none. Install Python %s or later, link Stata\n"
            "  to it (help python), restart Stata and run dash_setup again.\n"
            ) % (what, pymin, exe, pymin)
    if kernel:
        text = ("  This notebook's Python %s and is below dash's minimum, Python %s:\n"
                "    %s\n"
                "  A notebook's Python is chosen by its kernel, so start this notebook\n"
                "  on a kernel with Python %s or later and run dash_setup again in it.\n"
                ) % (what, pymin, exe, pymin)
    return text, ""


# ---------------------------------------------------------------------------
# The notebook preference (WP-51 NB-8): one IPython startup file dash owns,
# which loads dash's notebook magics in every new IPython.  Every IPython
# sharing the folder runs it (terminal IPython and other environments'
# kernels too), so its guards are its only protection: Python 3.11 or
# later, a shell from get_ipython(), IPython 8 or later, the file it names
# still there, and one except around the rest, printing one dash: line.
# It leaves no name in the namespace IPython runs it in.
# ---------------------------------------------------------------------------

STARTUP_NAME = "60-dash-notebook.py"
STARTUP_MARKER = "# written by dash_setup; dash_setup, nonotebook removes it"

#: The startup file (section 51-06 D-51-06.d); {path}, {me} and {on} are
#: the repr() of dash_magic.py's absolute path, of the file's own and of
#: the switch, never text pasted into code.
_STARTUP_TEXT = (
    STARTUP_MARKER + "\n"
    "def _dash_notebook_startup():\n"
    "    import importlib.util, os, sys\n"
    "    path = {path}\n"
    "    me = {me}\n"
    "    on = {on}\n"
    "    if sys.version_info < (3, 11):\n"
    "        return\n"
    "    try:\n"
    "        import IPython\n"
    "        ip = IPython.get_ipython()\n"
    "    except Exception:\n"
    "        return\n"
    "    if ip is None:\n"
    "        return\n"
    "    try:\n"
    "        if tuple(IPython.version_info)[:1] < (8,):\n"
    "            print(\"dash: dash notebook needs IPython 8 or later; this kernel has \""
    " + str(IPython.__version__) + \".\")\n"
    "            return\n"
    "        if not os.path.isfile(path):\n"
    "            print(\"dash: 60-dash-notebook.py names \" + path + \", which is gone; "
    "reinstall dash and run dash_setup, notebook again, or delete \" + me + \".\")\n"
    "            return\n"
    "        folder = os.path.dirname(path)\n"
    "        if folder not in sys.path:\n"
    "            sys.path.append(folder)\n"
    "        mod = sys.modules.get(\"dash_magic\")\n"
    "        if mod is None or os.path.realpath(getattr(mod, \"__file__\", \"\") or \"\")"
    " != os.path.realpath(path):\n"
    "            spec = importlib.util.spec_from_file_location(\"dash_magic\", path)\n"
    "            mod = importlib.util.module_from_spec(spec)\n"
    "            sys.modules[\"dash_magic\"] = mod\n"
    "            try:\n"
    "                spec.loader.exec_module(mod)\n"
    "            except BaseException:\n"
    "                sys.modules.pop(\"dash_magic\", None)\n"
    "                raise\n"
    "        mod.load_ipython_extension(ip)\n"
    "        if on:\n"
    "            mod.set_switch(True, announce=False)\n"
    "    except Exception as e:\n"
    "        print(\"dash: \" + me + \" could not load dash's notebook magics (\""
    " + type(e).__name__ + \"); delete that file, or run dash_setup, nonotebook, "
    "to stop it.\")\n"
    "try:\n"
    "    _dash_notebook_startup()\n"
    "finally:\n"
    "    del _dash_notebook_startup\n"
)


def startup_dir(environ):
    """The folder IPython runs startup files from: profile_default/startup
    under $IPYTHONDIR, else ~/.ipython, absolute."""
    base = environ.get("IPYTHONDIR") or "~/.ipython"
    return os.path.join(os.path.abspath(os.path.expanduser(base)),
                        "profile_default", "startup")


def startup_text(magic_path, on, startup_path):
    """The startup file loading *magic_path*, with the switch on when *on*;
    *startup_path* is the file's own path, named in its messages."""
    return _STARTUP_TEXT.format(path=repr(magic_path), me=repr(startup_path),
                                on=repr(bool(on)))


def owned(path):
    """"none" (nothing there, not even a link), "dash" (a regular file,
    not a link, whose first line is STARTUP_MARKER) or "foreign"."""
    try:
        st = os.lstat(path)
    except FileNotFoundError:
        return "none"
    if not stat.S_ISREG(st.st_mode):
        return "foreign"
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            first = fh.readline()
    except OSError:
        return "foreign"
    return "dash" if first.rstrip("\r\n") == STARTUP_MARKER else "foreign"


def write_startup(folder, magic_path, on):
    """Write the startup file in *folder*: "written", or "foreign" when a
    file dash did not write (or a link) is there, left as it is.  Written
    to a temporary name in the folder and moved over the old one, so a
    reader never sees half a file.  An OSError is raised."""
    path = os.path.join(folder, STARTUP_NAME)
    if owned(path) == "foreign":
        return "foreign"
    os.makedirs(folder, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix="." + STARTUP_NAME + ".", suffix=".tmp", dir=folder)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(startup_text(magic_path, on, path))
        if owned(path) == "foreign":
            os.remove(tmp)
            return "foreign"
        os.replace(tmp, path)
    except BaseException:
        if os.path.lexists(tmp):
            os.remove(tmp)
        raise
    return "written"


def remove_startup(folder):
    """Remove the startup file in *folder*: "removed", "absent", or
    "foreign" when the file there is not dash's (left as it is)."""
    path = os.path.join(folder, STARTUP_NAME)
    state = owned(path)
    if state == "none":
        return "absent"
    if state == "foreign":
        return "foreign"
    os.remove(path)
    return "removed"


# ---------------------------------------------------------------------------
# Stata entry points: inputs from the calling program's locals, results back
# as its locals, environment text printed as plain text.  None raises.
# ---------------------------------------------------------------------------

def in_kernel(modules=None):
    """True when an IPython kernel runs this Python, so Stata runs inside a
    notebook (WP-51 NB-9): dash_render.py's _dash_nb_kernel rule, written
    again because this module must run with bokeh missing.  *modules* is
    sys.modules unless given.  It never imports IPython; any exception from
    get_ipython counts as no kernel."""
    m = (sys.modules if modules is None else modules).get("IPython")
    if m is None:
        return False
    try:
        ip = m.get_ipython()
    except Exception:
        return False
    return ip is not None and getattr(ip, "kernel", None) is not None


def _linked():
    """(resolved interpreter or None, c(python_exec) as Stata holds it).
    With no Python set, the one Stata found and is running: sys.executable
    (WP-36 plat:PT-1).  In a notebook kernel, the kernel's own Python,
    sys.executable, whatever c(python_exec) says (WP-51 NB-9): Stata's
    python: is the kernel's interpreter there."""
    import sfi
    import sys
    raw = sfi.SFIToolkit.macroExpand("\x60c(python_exec)'")
    if in_kernel():
        return (sys.executable or None), raw
    pwd = sfi.SFIToolkit.macroExpand("\x60c(pwd)'")
    if not raw:
        return (sys.executable or None), raw
    return resolve_exe(raw, pwd), raw


def stata_kernel():
    """Sets the local ds_kernel ("1" in a notebook kernel, else "0"); in a
    kernel prints the one line naming the Python dash_setup installs into
    (WP-51 NB-9, PD-51.14).  Nothing persistent is changed."""
    import sfi
    k = "0"
    try:
        if in_kernel():
            k = "1"
            print("dash_setup: installing into this notebook's Python, %s." % sys.executable)
    except Exception as exc:
        _internal(exc)
    sfi.Macro.setLocal("ds_kernel", k)


def _internal(exc):
    print("  dash_setup: internal error: %s: %s" % (type(exc).__name__, exc))


def stata_detect():
    """Inspect the linked Python; sets det_ok, det_managed, det_in_venv,
    det_pip, det_ensurepip, det_user, det_version and det_python."""
    import sfi
    out = {"det_ok": "0", "det_managed": "0", "det_in_venv": "0", "det_pip": "1",
           "det_ensurepip": "1", "det_user": "1", "det_version": "", "det_python": ""}
    try:
        exe, raw = _linked()
        out["det_python"] = exe or raw
        if exe is None:
            d = {"ok": False, "why": "the linked Python %s was not found" % raw}
        else:
            d = detect_environment(exe)
        if not d.get("ok"):
            print("  (could not inspect %s: %s; continuing as for an ordinary Python)"
                  % (exe or raw, d.get("why")))
        else:
            b = lambda x: "1" if x else "0"  # noqa: E731
            out.update(det_ok="1", det_managed=b(d["externally_managed"]),
                       det_in_venv=b(d["in_venv"]), det_pip=b(d["pip"]),
                       det_ensurepip=b(d["ensurepip"]),
                       det_user=b(d["user_site_enabled"] and not d["externally_managed"]),
                       det_version=".".join(str(x) for x in d["version"]))
    except Exception as exc:
        _internal(exc)
        out["det_ok"] = "0"
    for k, v in out.items():
        sfi.Macro.setLocal(k, v)


def stata_pip():
    """pip install the local `spec' with the linked Python from the
    hash-pinned lock (WP-32, I3; lock_install); one --user retry when `user'
    is "1" and the failure was an ordinary one.  Sets pip_outcome and
    pip_user.  With the local `lock' "optional" the lock is the optional
    packages' (lock_text; WP-60 60-02)."""
    import sfi
    outcome, user_ran = "other", "0"
    try:
        spec = sfi.Macro.getLocal("spec")
        lock = (lock_text(optional=True)
                if sfi.Macro.getLocal("lock") == "optional" else None)
        allow_user = sfi.Macro.getLocal("user") == "1"
        ver = version_tuple(sfi.Macro.getLocal("ver"))
        exe, raw = _linked()
        if exe is None:
            print("  dash_setup: the linked Python %s was not found" % raw)
            outcome = "missing-interpreter"
        else:
            try:
                _spec_window(spec)
                ok = True
            except ValueError as exc:
                print("  " + str(exc))
                ok = False
            if ok:
                rc, out, err = lock_install(exe, [spec], ver, lock=lock)
                outcome = classify_failure(rc, err)
                if outcome == "externally-managed":
                    print((err.splitlines() or [""])[0])
                else:
                    print(out[-500:])
                    print(err[-200:])
                if outcome == "other" and allow_user:
                    print("      retrying with --user...")
                    user_ran = "1"
                    rc, out, err = lock_install(exe, [spec], ver, user=True,
                                                lock=lock)
                    outcome = classify_failure(rc, err)
                    print(out[-500:])
                    print(err[-200:])
                    if rc == 0:
                        add_user_site()
                if outcome == "ok":
                    importlib.invalidate_caches()
    except Exception as exc:
        _internal(exc)
        outcome = "other"
    sfi.Macro.setLocal("pip_outcome", outcome)
    sfi.Macro.setLocal("pip_user", user_ran)


def stata_shell_line():
    """The pip line for the local `spec', naming the linked Python, quoted
    for the shell.  Sets pip_cmd and pip_note; prints it for `how'
    "upgrade" or "manual"."""
    import sfi
    cmd, note = "", ""
    try:
        spec = sfi.Macro.getLocal("spec")
        how = sfi.Macro.getLocal("how")
        exe, raw = _linked()
        exe = exe or raw
        windows = os.name == "nt"
        try:
            # The vector pip_install_argv builds, without -P and the fixed
            # flags: a line to type, which may build from source on purpose.
            argv = [a for a in pip_install_argv(exe, [spec], ())
                    if a not in _PIP_FIXED]
            if how == "upgrade":
                # The package is installed and too old: -U (--upgrade)
                # says the installed copy is to be replaced.
                argv.insert(argv.index("install") + 1, "-U")
            cmd = shell_line(argv, windows)
        except ValueError:
            cmd = 'pip install "%s" with the Python at %s' % (spec, exe)
        note = "In PowerShell, put & and a space before it." if windows else ""
        if how == "upgrade":
            print("      To upgrade: " + cmd)
        elif how == "manual":
            print("    " + cmd)
        if how and note:
            print("      " + note)
    except Exception as exc:
        _internal(exc)
        cmd, note = "", ""
    sfi.Macro.setLocal("pip_cmd", cmd)
    sfi.Macro.setLocal("pip_note", note)


def stata_undo_line():
    """The pip uninstall line for the local `pkgs' (what this run
    installed), naming the linked Python, quoted for the shell; sets
    pip_cmd and prints it after "To undo: " (WP-31 I3).  A name that is
    not a package name prints nothing."""
    import sfi
    cmd = ""
    try:
        names = sfi.Macro.getLocal("pkgs").split()
        exe, raw = _linked()
        try:
            cmd = shell_line(pip_uninstall_argv(exe or raw, names),
                             os.name == "nt")
        except ValueError:
            cmd = ""
        if cmd:
            print("  To undo: " + cmd)
    except Exception as exc:
        _internal(exc)
        cmd = ""
    sfi.Macro.setLocal("pip_cmd", cmd)


def stata_guide():
    """Print the guidance for a managed (kind "managed") or pip-less
    ("nopip") Python; sets guide_cmd.  Below the floor (local pyok "0",
    pymin a version) it is below_floor_message's, with no command."""
    import sfi
    cmd = ""
    try:
        kind = sfi.Macro.getLocal("kind")
        exe, raw = _linked()
        exe = exe or raw
        windows = os.name == "nt"
        pymin = sfi.Macro.getLocal("pymin")
        kernel = in_kernel()
        if sfi.Macro.getLocal("pyok") == "0" and version_tuple(pymin):
            text, cmd = below_floor_message(exe, pymin, kind, kernel)
        elif kind == "managed":
            text, cmd = managed_message(exe, windows, os.environ, kernel)
        else:
            text, cmd = nopip_message(exe, sfi.Macro.getLocal("ensurepip") == "1",
                                      sfi.Macro.getLocal("managed") == "1", windows,
                                      kernel)
        print(text.rstrip("\n"))
    except Exception as exc:
        _internal(exc)
        cmd = ""
    sfi.Macro.setLocal("guide_cmd", cmd)


def stata_venv_check():
    """Validate the local `venv'; holds it for stata_venv.  Sets venv_ok."""
    import sfi
    ok = "0"
    _PENDING.pop("venv", None)
    try:
        raw = sfi.Macro.getLocal("venv")
        pwd = sfi.SFIToolkit.macroExpand("\x60c(pwd)'")
        try:
            absp, state, create = validate_venv_path(raw, pwd)
        except VenvPathError as exc:
            print("  venv() ............ refused: %s: %s" % (exc.path or raw, exc.args[0]))
        else:
            _PENDING["venv"] = (absp, state, create)
            print("  venv() ............ " + absp)
            ok = "1"
    except Exception as exc:
        _internal(exc)
        ok = "0"
    sfi.Macro.setLocal("venv_ok", ok)


def stata_venv():
    """Create or reuse the venv stata_venv_check held, install dash's
    packages into it and verify them.  Sets venv_step ("" on success),
    venv_linked, venv_python, venv_cmd and venv_base."""
    import sfi
    res = {"venv_step": "internal", "venv_linked": "0", "venv_python": "",
           "venv_cmd": "", "venv_base": ""}
    absp, made = None, False
    try:
        pymin_text = sfi.Macro.getLocal("pymin")
        pymin = version_tuple(pymin_text)
        mins = {"python": pymin_text, "packaging": "",
                "bokeh": sfi.Macro.getLocal("minb"), "numpy": sfi.Macro.getLocal("minn"),
                "pandas": sfi.Macro.getLocal("minp"),
                "bokeh_ceil": sfi.Macro.getLocal("maxb"),
                "numpy_ceil": sfi.Macro.getLocal("maxn"),
                "pandas_ceil": sfi.Macro.getLocal("maxp"),
                "mini-racer": sfi.Macro.getLocal("minm"),
                "mini-racer_ceil": sfi.Macro.getLocal("maxm")}
        pend = _PENDING.pop("venv", None)
        exe, raw = _linked()
        res["venv_base"] = exe or raw
        windows = os.name == "nt"
        if pend is None:
            print("  dash_setup: internal error: no checked venv() path")
        elif exe is None:
            print("  dash_setup: the linked Python %s was not found" % raw)
        else:
            absp, state, create = pend
            if state == "venv":
                print("  using the environment already there...")
            else:
                print("  creating the environment...")
            ok, why = create_venv(exe, absp, state, create, sys.version_info)
            if not ok:
                print("  " + why)
                res["venv_step"] = "create"
            else:
                made = state != "venv"
                vpy = venv_python(absp, windows)
                d = detect_environment(vpy)
                if not d.get("ok") or not d.get("in_venv"):
                    print("  could not inspect the environment's Python %s: %s"
                          % (vpy, d.get("why", "it is not a virtual environment")))
                    res["venv_step"] = "inspect"
                elif tuple(d["version"][:len(pymin)]) < pymin:
                    print("  The environment's Python %s is below %s."
                          % (".".join(str(x) for x in d["version"]), pymin_text))
                    res["venv_step"] = "python"
                elif not d["pip"]:
                    print("  The environment's Python has no pip. Install it first:\n    "
                          + shell_line([vpy, "-m", "ensurepip", "--upgrade"], windows))
                    res["venv_step"] = "pip"
                else:
                    render_py = os.path.normpath(os.path.join(
                        os.path.dirname(os.path.abspath(__file__)), "dash_render.py"))
                    # WP-30 P1.30 (A107): a reused environment is probed
                    # first, so a bokeh at or above the ceiling in it is
                    # never downgraded.
                    have, pre = "", {}
                    if state == "venv":
                        pre = verify_in(vpy, render_py, mins, d["version"])
                        have = (pre.get("packages") or {}).get("bokeh", "")
                    had = pre.get("packages") or {}
                    print("  installing packaging, bokeh, numpy, pandas and "
                          "mini-racer into it...")
                    # From the hash-pinned lock (WP-32, I3).
                    rc, out, err = lock_install(
                        vpy, ["packaging",
                              bokeh_requirement(have, mins["bokeh"], mins["bokeh_ceil"]),
                              window_requirement("numpy", had.get("numpy", ""),
                                                 mins["numpy"], mins["numpy_ceil"]),
                              window_requirement("pandas", had.get("pandas", ""),
                                                 mins["pandas"], mins["pandas_ceil"]),
                              window_requirement("mini-racer",
                                                 had.get("mini-racer", ""),
                                                 mins["mini-racer"],
                                                 mins["mini-racer_ceil"])],
                        d["version"])
                    print(out[-500:])
                    print(err[-200:])
                    # 17dec2026: the optional packages asked for with
                    # venv() go into the environment too, from their lock.
                    opt = sfi.Macro.getLocal("vopt").split()
                    if rc == 0 and opt:
                        print("  installing %s into it..." % ", ".join(
                            re.split(r"[<>=]", o)[0] for o in opt))
                        rc, out, err = lock_install(
                            vpy, opt, d["version"], lock=lock_text(optional=True))
                        print(out[-500:])
                        print(err[-200:])
                    if rc != 0:
                        res["venv_step"] = "pip"
                    else:
                        v = verify_in(vpy, render_py, mins, d["version"])
                        if not v.get("ok"):
                            print("  The environment did not verify: %s" % v.get("why"))
                            for n, pv in sorted((v.get("packages") or {}).items()):
                                print("    %s %s" % (n, pv or "(not importable)"))
                            if "schemes" in v and not v["schemes"]:
                                print("    dash's schemes could not be read in it")
                            res["venv_step"] = "verify"
                        else:
                            if "bokeh" in (v.get("above") or []):
                                print("  bokeh %s in it is outside the verified range (%s or "
                                      "later, before %s); it was left as it is, and dash "
                                      "notes it when it draws."
                                      % ((v.get("packages") or {}).get("bokeh", ""),
                                         mins["bokeh"], mins["bokeh_ceil"]))
                            linked = (os.path.realpath(os.path.dirname(os.path.dirname(exe)))
                                      == os.path.realpath(absp))
                            cmd = 'python set exec "%s", permanently' % vpy
                            res.update(venv_step="", venv_linked="1" if linked else "0",
                                       venv_python=vpy, venv_cmd=cmd)
                            if linked:
                                print("  Stata is already linked to this environment; checking it.")
                            else:
                                print("  The environment is ready: %s" % absp)
                                print("  Restart Stata and, before anything else uses Python, type:")
                                print("    " + cmd)
                                print("  then run dash_setup again.")
        if res["venv_step"] and made:
            print("  The environment was left at %s; you may delete it." % absp)
    except Exception as exc:
        _internal(exc)
        res["venv_step"] = "internal"
    for k, v in res.items():
        sfi.Macro.setLocal(k, v)


def stata_notebook():
    """dash_setup, notebook | notebook(on) | nonotebook (WP-51 NB-8): write
    or remove the startup file, and nothing else: no dependency check and
    no install.  Reads the locals nb_magic (findfile's dash_magic.py, made
    absolute against nb_pwd, c(pwd)) and nb_mode (load, on or remove);
    prints one line and sets nb_rc: "0", "602" (a file dash did not write
    is there) or "603" (it could not be written)."""
    import sfi
    rc = "603"
    try:
        mode = sfi.Macro.getLocal("nb_mode")
        folder = startup_dir(os.environ)
        path = os.path.join(folder, STARTUP_NAME)
        try:
            if mode == "remove":
                got = remove_startup(folder)
            else:
                magic = os.path.abspath(os.path.join(
                    sfi.Macro.getLocal("nb_pwd"),
                    os.path.expanduser(sfi.Macro.getLocal("nb_magic"))))
                got = write_startup(folder, magic, mode == "on")
        except OSError as exc:
            print("dash_setup: could not write %s: %s." % (path, exc.strerror or exc))
        else:
            rc = "0"
            if got == "foreign":
                print("dash_setup: %s was not written by dash_setup; it is left as it is."
                      % path)
                rc = "602"
            elif got == "removed":
                print("dash_setup: removed %s; new notebook kernels no longer load dash."
                      % path)
            elif got == "absent":
                print("dash_setup: no dash notebook preference to remove.")
            elif mode == "on":
                print("dash_setup: every new notebook kernel loads %%dash and %%%%dash "
                      "with the switch on (%s)." % path)
            else:
                print("dash_setup: every new notebook kernel loads %%dash and %%%%dash (%s)."
                      % path)
    except Exception as exc:
        _internal(exc)
        rc = "603"
    sfi.Macro.setLocal("nb_rc", rc)


# >>> the locks (scripts/make_requirements_lock.py --embed; do not edit)
LOCK_TEXT = r"""# dash_requirements.txt -- the Python packages dash_setup installs, pinned by
# version and sha256 hash (pip install --require-hashes; WP-32, I3).
# Written by scripts/make_requirements_lock.py on 19oct2026 (mini-racer, 01dec2026); do not edit by hand.
# Regenerate: python3 scripts/make_requirements_lock.py (network access to PyPI).
# requirements: packaging bokeh>=3.8,<3.10 numpy>=2.3,<2.5 pandas>=2.3,<3.1 mini-racer>=0.14,<0.15
# pythons: 3.11 3.12 3.13 3.14
# platforms: macos-arm64 macos-x86_64 linux-x86_64 linux-aarch64 windows-amd64
# tested: bokeh==3.9.0 mini-racer==0.14.1 numpy==2.4.3 packaging==26.3 pandas==3.0.1
bokeh==3.9.0 \
    --hash=sha256:b252bfb16a505f0e0c57d532d0df308ae1667235bafc622aa9441fe9e7c5ce4a
contourpy==1.3.3 ; python_version == "3.11" \
    --hash=sha256:023b44101dfe49d7d53932be418477dba359649246075c996866106da069af69 \
    --hash=sha256:07ce5ed73ecdc4a03ffe3e1b3e3c1166db35ae7584be76f65dbbe28a7791b0cc \
    --hash=sha256:0bf67e0e3f482cb69779dd3061b534eb35ac9b17f163d851e2a547d56dba0a3a \
    --hash=sha256:0c1fc238306b35f246d61a1d416a627348b5cf0648648a031e14bb8705fcdfe8 \
    --hash=sha256:13b68d6a62db8eafaebb8039218921399baf6e47bf85006fd8529f2a08ef33fc \
    --hash=sha256:15ff10bfada4bf92ec8b31c62bf7c1834c244019b4a33095a68000d7075df470 \
    --hash=sha256:177fb367556747a686509d6fef71d221a4b198a3905fe824430e5ea0fda54eb5 \
    --hash=sha256:1cadd8b8969f060ba45ed7c1b714fe69185812ab43bd6b86a9123fe8f99c3263 \
    --hash=sha256:1fd43c3be4c8e5fd6e4f2baeae35ae18176cf2e5cced681cca908addf1cdd53b \
    --hash=sha256:22e9b1bd7a9b1d652cd77388465dc358dafcd2e217d35552424aa4f996f524f5 \
    --hash=sha256:23416f38bfd74d5d28ab8429cc4d63fa67d5068bd711a85edb1c3fb0c3e2f381 \
    --hash=sha256:283edd842a01e3dcd435b1c5116798d661378d83d36d337b8dde1d16a5fc9ba3 \
    --hash=sha256:2a2a8b627d5cc6b7c41a4beff6c5ad5eb848c88255fda4a8745f7e901b32d8e4 \
    --hash=sha256:2b7e9480ffe2b0cd2e787e4df64270e3a0440d9db8dc823312e2c940c167df7e \
    --hash=sha256:322ab1c99b008dad206d406bb61d014cf0174df491ae9d9d0fac6a6fda4f977f \
    --hash=sha256:33c82d0138c0a062380332c861387650c82e4cf1747aaa6938b9b6516762e772 \
    --hash=sha256:348ac1f5d4f1d66d3322420f01d42e43122f43616e0f194fc1c9f5d830c5b286 \
    --hash=sha256:3519428f6be58431c56581f1694ba8e50626f2dd550af225f82fb5f5814d2a42 \
    --hash=sha256:3c30273eb2a55024ff31ba7d052dde990d7d8e5450f4bbb6e913558b3d6c2301 \
    --hash=sha256:3d1a3799d62d45c18bafd41c5fa05120b96a28079f2393af559b843d1a966a77 \
    --hash=sha256:451e71b5a7d597379ef572de31eeb909a87246974d960049a9848c3bc6c41bf7 \
    --hash=sha256:459c1f020cd59fcfe6650180678a9993932d80d44ccde1fa1868977438f0b411 \
    --hash=sha256:4d00e655fcef08aba35ec9610536bfe90267d7ab5ba944f7032549c55a146da1 \
    --hash=sha256:4debd64f124ca62069f313a9cb86656ff087786016d76927ae2cf37846b006c9 \
    --hash=sha256:4feffb6537d64b84877da813a5c30f1422ea5739566abf0bd18065ac040e120a \
    --hash=sha256:50ed930df7289ff2a8d7afeb9603f8289e5704755c7e5c3bbd929c90c817164b \
    --hash=sha256:51e79c1f7470158e838808d4a996fa9bac72c498e93d8ebe5119bc1e6becb0db \
    --hash=sha256:556dba8fb6f5d8742f2923fe9457dbdd51e1049c4a43fd3986a0b14a1d815fc6 \
    --hash=sha256:598c3aaece21c503615fd59c92a3598b428b2f01bfb4b8ca9c4edeecc2438620 \
    --hash=sha256:5ed3657edf08512fc3fe81b510e35c2012fbd3081d2e26160f27ca28affec989 \
    --hash=sha256:626d60935cf668e70a5ce6ff184fd713e9683fb458898e4249b63be9e28286ea \
    --hash=sha256:644a6853d15b2512d67881586bd03f462c7ab755db95f16f14d7e238f2852c67 \
    --hash=sha256:655456777ff65c2c548b7c454af9c6f33f16c8884f11083244b5819cc214f1b5 \
    --hash=sha256:66c8a43a4f7b8df8b71ee1840e4211a3c8d93b214b213f590e18a1beca458f7d \
    --hash=sha256:6afc576f7b33cf00996e5c1102dc2a8f7cc89e39c0b55df93a0b78c1bd992b36 \
    --hash=sha256:6c3d53c796f8647d6deb1abe867daeb66dcc8a97e8455efa729516b997b8ed99 \
    --hash=sha256:709a48ef9a690e1343202916450bc48b9e51c049b089c7f79a267b46cffcdaa1 \
    --hash=sha256:70f9aad7de812d6541d29d2bbf8feb22ff7e1c299523db288004e3157ff4674e \
    --hash=sha256:8153b8bfc11e1e4d75bcb0bff1db232f9e10b274e0929de9d608027e0d34ff8b \
    --hash=sha256:87acf5963fc2b34825e5b6b048f40e3635dd547f590b04d2ab317c2619ef7ae8 \
    --hash=sha256:88df9880d507169449d434c293467418b9f6cbe82edd19284aa0409e7fdb933d \
    --hash=sha256:929ddf8c4c7f348e4c0a5a3a714b5c8542ffaa8c22954862a46ca1813b667ee7 \
    --hash=sha256:92d9abc807cf7d0e047b95ca5d957cf4792fcd04e920ca70d48add15c1a90ea7 \
    --hash=sha256:95b181891b4c71de4bb404c6621e7e2390745f887f2a026b2d99e92c17892339 \
    --hash=sha256:9e999574eddae35f1312c2b4b717b7885d4edd6cb46700e04f7f02db454e67c1 \
    --hash=sha256:a15459b0f4615b00bbd1e91f1b9e19b7e63aea7483d03d804186f278c0af2659 \
    --hash=sha256:a22738912262aa3e254e4f3cb079a95a67132fc5a063890e224393596902f5a4 \
    --hash=sha256:ab2fd90904c503739a75b7c8c5c01160130ba67944a7b77bbf36ef8054576e7f \
    --hash=sha256:ab3074b48c4e2cf1a960e6bbeb7f04566bf36b1861d5c9d4d8ac04b82e38ba20 \
    --hash=sha256:afe5a512f31ee6bd7d0dda52ec9864c984ca3d66664444f2d72e0dc4eb832e36 \
    --hash=sha256:b08a32ea2f8e42cf1d4be3169a98dd4be32bafe4f22b6c4cb4ba810fa9e5d2cb \
    --hash=sha256:b20c7c9a3bf701366556e1b1984ed2d0cedf999903c51311417cf5f591d8c78d \
    --hash=sha256:b2e8faa0ed68cb29af51edd8e24798bb661eac3bd9f65420c1887b6ca89987c8 \
    --hash=sha256:b7301b89040075c30e5768810bc96a8e8d78085b47d8be6e4c3f5a0b4ed478a0 \
    --hash=sha256:b7448cb5a725bb1e35ce88771b86fba35ef418952474492cf7c764059933ff8b \
    --hash=sha256:ca0fdcd73925568ca027e0b17ab07aad764be4706d0a925b89227e447d9737b7 \
    --hash=sha256:ca658cd1a680a5c9ea96dc61cdbae1e85c8f25849843aa799dfd3cb370ad4fbe \
    --hash=sha256:cbedb772ed74ff5be440fa8eee9bd49f64f6e3fc09436d9c7d8f1c287b121d77 \
    --hash=sha256:cd5dfcaeb10f7b7f9dc8941717c6c2ade08f587be2226222c12b25f0483ed497 \
    --hash=sha256:cf9022ef053f2694e31d630feaacb21ea24224be1c3ad0520b13d844274614fd \
    --hash=sha256:d002b6f00d73d69333dac9d0b8d5e84d9724ff9ef044fd63c5986e62b7c9e1b1 \
    --hash=sha256:d06bb1f751ba5d417047db62bca3c8fde202b8c11fb50742ab3ab962c81e8216 \
    --hash=sha256:d304906ecc71672e9c89e87c4675dc5c2645e1f4269a5063b99b0bb29f232d13 \
    --hash=sha256:e4e6b05a45525357e382909a4c1600444e2a45b4795163d3b22669285591c1ae \
    --hash=sha256:e74a9a0f5e3fff48fb5a7f2fd2b9b70a3fe014a67522f79b7cca4c0c7e43c9ae \
    --hash=sha256:ea37e7b45949df430fe649e5de8351c423430046a2af20b1c1961cae3afcda77 \
    --hash=sha256:f64836de09927cba6f79dcd00fdd7d5329f3fccc633468507079c829ca4db4e3 \
    --hash=sha256:fd6ec6be509c787f1caf6b247f0b1ca598bef13f4ddeaa126b7658215529ba0f \
    --hash=sha256:fd907ae12cd483cd83e414b12941c632a969171bf90fc937d0c9f268a31cafff \
    --hash=sha256:fd914713266421b7536de2bfa8181aa8c699432b6763a0ea64195ebe28bff6a9 \
    --hash=sha256:fde6c716d51c04b1c25d0b90364d0be954624a0ee9d60e23e850e8d48353d07a
contourpy==1.4.0 ; python_version == "3.12" or python_version == "3.13" or python_version == "3.14" \
    --hash=sha256:018227e134b73090b06f911e773a526c77c9af426be29065500ce096a5accd4c \
    --hash=sha256:072a702e2e178f4fcf96f04775d0c059e4c917925abf0d3208ebb6865df3c23d \
    --hash=sha256:0c7a4c2716a4e98342221954416a836cca77c996c14ddbf22b5f01d5d93ca09c \
    --hash=sha256:107ec46f7aa1664266d69b1181aadc953d58d39f7d8d648fa5b795d4a060b0de \
    --hash=sha256:181bea01bc742734ae672fa00c717d855dd35e1f029536406538c52e7b0cd73d \
    --hash=sha256:186ba929df36d61b6127da2e89cd1357e4cb79aca647381ab1a6feb0b152877b \
    --hash=sha256:196759a3e4db60e1546167e361090ebb6d199aa3aafc9e34ea17a5ac3b23e814 \
    --hash=sha256:20da2f86bfaed60dbba729fe738c8241b1dd22b6cf7e8cbbf30df290bd04ba28 \
    --hash=sha256:2deb580178ca19437a84bd77e4bc2cd91a8ccad212413a83c273900868b5978c \
    --hash=sha256:2e741a39dfc96babe1722561e81351aeec104526c57dbe91c167c1db606c2d55 \
    --hash=sha256:3863ef2e2b13fe93f8c0ebb08ee400cb07153b8b0e91c5acb26e4537f283634f \
    --hash=sha256:3e0a2392533e5e2abdf277c951047516acc8d2f3c42b2dd9dc34c907c9ebabf2 \
    --hash=sha256:404dbcd9233513dfd1323b66ea593fef90e899f658f6b8a9ed8e93bd0ca669db \
    --hash=sha256:417be048f7e122cefbe2a34c51a1f2b0410f8eb35796f794d45475ddb7872d9d \
    --hash=sha256:423bd5f4b3f11d54a8c597234e513382e3454bb106b8ec7ae32ba4ed63f8d99b \
    --hash=sha256:432e89f835cf01f8d2123a130a3126b17ee6e0348e4d62c0973872b30aa873bf \
    --hash=sha256:43c3ccbb32c6294b183dcc8e8c46dacf5ecef809497e3d48a5be298eef185ad0 \
    --hash=sha256:43d80072a32299bf945de0a6dd4e034ea0162e832261de2e07a274a5adbba9c9 \
    --hash=sha256:4bffcb2e8cc5c0e837631acab59dd04265fdac376550e7c3e310523877c68cb7 \
    --hash=sha256:510f7d93d94cf6ebf4e2cd0640bea16ab8affac7547230175b6745b596ce0599 \
    --hash=sha256:5450f091ac1be0be3ad3a2a3b3f23b5e443e78c670ced4fd347d626f92a28fd2 \
    --hash=sha256:5545ff38229c15d11d822fc6f7415b932da9f4975f53e305b7b96ebfb01f889c \
    --hash=sha256:5a4c89c7f38a0d7a94356d74e3391073c4325c4d47ad2fd065c3fe7dbae16c0c \
    --hash=sha256:61624f6722480aa7e168fd746164e7bfdf48f8ccb6542f1613741200dc37e2b1 \
    --hash=sha256:618137ec5778fb76d494c9ec854b104a377fddba0d128bef7136cce2c3bf0df8 \
    --hash=sha256:630d32f06cedf37b7f1dd2b6a12e4492826bd477a4c9c7b2e2fee6ce3a2cea76 \
    --hash=sha256:64039341e2d8804f1a13bda8c69083eab935167bbd7e856cf096241f17d5bd45 \
    --hash=sha256:6507a016976a75a15aee47809a34605de6244ccc056e6164bf9fb14b27eecad4 \
    --hash=sha256:6ced1670fafee703b8277ab1645072a226e74f167166eae146fb743916119b67 \
    --hash=sha256:6e697d94e69f499ff6bebb899cae97a58d5d14f0e1fe9568b43a0248d2f9af8c \
    --hash=sha256:6f963ea9f0d68d2b6a02d861e3c0aae09ae25ba21f243fcf281e9fed468b078d \
    --hash=sha256:738c44fa71735a617f36da58e32810512407d283d5d1bb5b1cecb00d7eeba7cf \
    --hash=sha256:758e7496cec3195fc28a28945eab3ceef348c47fb95c7afc2eca2f3901209c8c \
    --hash=sha256:78ed5c5f962b3e156109f0531b174a65ba80d13cc681a70227b12524c162e184 \
    --hash=sha256:79b06c60d5e569ce12c5da8f0c51217cdc484386e2349fa717c30fafb56d2871 \
    --hash=sha256:7f861af508fca2384eef392bc1d8377cfa349b2b854cb11b45d89c75780e2561 \
    --hash=sha256:80c7fc8e7ac217777ce7ba2db3cf8478652b5a4b335283111012ff9eaac9d842 \
    --hash=sha256:86d05cec773c9507a3950122e0e40ce77c23c75ceeb2fc189514e71893cbb34b \
    --hash=sha256:875f42444c9cf48d56f724f2637e60d0f73b3b12c9041e1484580a233edf9591 \
    --hash=sha256:90feb8da006803a95ba573fddc9536357d0c3faddc3a4c9e22816ca49af52878 \
    --hash=sha256:912c6afaa106e2f74ba22b30416b77ef7eb94e3bdc5a4df51ab147845dba9b6d \
    --hash=sha256:96019f059bcb3774acc0104be3360a57b36d33eaaa2e1d7f77c800ca8e07618b \
    --hash=sha256:9c0e07c691f3b3321913ed9b8161c50ea5f77fadd006f52f5e755359b0dcbfc5 \
    --hash=sha256:a03b32c2e7eda8b17757c022162c13c86f5c3d6f937dddf9ba3c3ff7b513953b \
    --hash=sha256:a1c8a74744fa746eeaa12f0f9ed7f8b4add9d8f1b14d95e3b5e133675eac888f \
    --hash=sha256:a3e67bc1a6a4618a1dac7c3053a9ffece5ddfa2046b2670b342cf430bb0b87d1 \
    --hash=sha256:a58b5f130afec61a093d743cdda435cc4047748b6791627e34a68f41ec3a9b07 \
    --hash=sha256:a5e2bb871b90cd7a52bdee63bf80ef7acb46398d27efc66d7679240016efc5aa \
    --hash=sha256:abd0f7e51ecc52bf8c95713bd80b1c17c516a71fa391c54475308a4377903c2b \
    --hash=sha256:b7794ea07cab575633daad8d6e963b662053391022294d3aacc1d9ba9ef54114 \
    --hash=sha256:b9dc493e7924e5aa32d89d0b8e50986280f3d4b284968a792787bd7bcffd3cad \
    --hash=sha256:be85d160e7c795113c2a93254dde2fc7e86b375322570eee78b420969426973c \
    --hash=sha256:bee6ff96653e0807cd0f8eaef00174a031e3a2effa5c20f49a5a8d574b05af23 \
    --hash=sha256:c76f3a5318164db7d9401132fc1b5364b784c613c93fa506e3b5e6d1bf353ec8 \
    --hash=sha256:c8be3392b84cf43373a488874dc1ebf46f60784a70977f92586e18019d71c7ed \
    --hash=sha256:c927ec747633e68c9920bcaad48b0bcefe648812b822f18c34e2d0e2270a3d2a \
    --hash=sha256:cc87f2ffa84a49a77d76cb792f28a48ff3b05a222aa0b2bddbd839ba78e1d5ca \
    --hash=sha256:dd59df9e2fb0aff8bd7fd1adb9f349b7c835245a9d0f18c2f2deeb537190f2b1 \
    --hash=sha256:ddf5a2596d716fd3793434844caf31abc7a40b1e8718431420c89858268fb909 \
    --hash=sha256:de503609fdb71f597634ca64fb4bd2f13d27c97f140e912b1e8ed93544840df0 \
    --hash=sha256:e21d1d4a9db5b3a793649c7ab0ddb4697f2818929eec871a7b9c45fce7b2a1ea \
    --hash=sha256:e439ab450c93455feb0218532ded3e946ec7a9b5f459069f122cfa44b89229f6 \
    --hash=sha256:ea09dc704029930cbd097f75cb0cc1db9852adbcf1a151fac7e9559f7bcbfd19 \
    --hash=sha256:ef47fef9a912c77e3d84b014f701e5a9340f25703e9ed3bcebe37f91fb69dc49 \
    --hash=sha256:ef9440f6f8506246269a82734f5ff9e2e4c5e775b3996fc883cc491c5257eca6 \
    --hash=sha256:f1219a8898523cba821085f2da8a1b962cc696325763f09d7f93538ba43b2d70 \
    --hash=sha256:f863c6100bf926cf47d13f3cd75f9bb8ebd98aaab230eeb4468b91f98f39a6b3 \
    --hash=sha256:fa1b787362a3856e63dd2b89449f6c384d55ee1beb8f94f4bcc871b40f02462c \
    --hash=sha256:fc9feef8f1f001c5b87decadc67c4a5d1eebb62ca39c4763d1237ff62cf2b707
Jinja2==3.1.6 \
    --hash=sha256:85ece4451f492d0c13c5dd7c13a64681a86afae63a5f347908daf103ce6d2f67
MarkupSafe==3.0.4 \
    --hash=sha256:007e1ffd9bf65bb6ee96df7b258fc632a4868dd5566037986c64781f35a36e98 \
    --hash=sha256:02fa4acbc6a3fc5c693c34d4dd8c1130b7fe99cc915181b0ddd6f72aeb296002 \
    --hash=sha256:03470d1a8268e692ecf79ecd565593e59d44219377a7ead61f1f1b94c1f7ff6b \
    --hash=sha256:04e7902ba80ee4bac1d50a549606527a1dcf0476cd81403db41099d3b60ec653 \
    --hash=sha256:051417f74bcaaefa316276e0ff723f541616ca51043d070da00249d9bddd3e3c \
    --hash=sha256:05295589e619b9bed252a86b532b8e27350abc372d18ba89b59375325e91ec1e \
    --hash=sha256:06de8ef6331f6e822c28d577dc8bf43fe398800477c49498f38fc38b67ff33fc \
    --hash=sha256:0764a13d34cae40db7bbf3a09b7e9b491bf4603e20b263a7a9d6b8e324975d0a \
    --hash=sha256:077293e425f28ec737dbcad442a71752e28f8ae27cde3d68acd1fb212091cd92 \
    --hash=sha256:0930db9bdc62d22944e10b066448bb65dc9abe9112880c7cab8da54db4284d5f \
    --hash=sha256:0cee7cb0f9a1b6892ea482237d9403b3d1b4603aee057d0ff01f0fac2d019a97 \
    --hash=sha256:0d9c47709875fdb321452056622e930c52afbc07a7d780762fbb8b4d91ce6fa4 \
    --hash=sha256:11935df9bf455ed0c04eb87bcd720f02b1fe5e02128a9430f23aed6f93336fc7 \
    --hash=sha256:12a606a492de952afcb43b59a14aaaaad120e708d3663dd0fdf2d738d427a691 \
    --hash=sha256:14bd2d845d62ab678eaf81da89d7b621b51756c72346745c1a594c09d49207a2 \
    --hash=sha256:15ba9e28640feef770374b116a6f019c21f52404aeabe516aa7f800587b98cfc \
    --hash=sha256:18a801868a884f216e784d7d14db2a4077143ce7610440aee2ce8f734e7cfcde \
    --hash=sha256:1c0df495a977d10460a94941799c72d5b5ab03d3858d949b55b5a66c8f371c99 \
    --hash=sha256:1caa2fa5a6184fb233153b35f654e6687bd555476f6170f29d8ee9be1a8b0af9 \
    --hash=sha256:1e1451fab512d1bcc3dc26988ec1edb0b82c2db909132872cd9356070a6b63df \
    --hash=sha256:1f1f9477e174582b0a1b583d60b66e1f2cf5d3fe12cee985e4aedf44766600e5 \
    --hash=sha256:2628d3a8cb648ecebb3c5d6b0a1052d400e4d8b7ac0fb786be8d285b50040d17 \
    --hash=sha256:26e9867520db70d37f7fb421a7f0d8adb40171011fb84ce869afa1a83370dfa8 \
    --hash=sha256:2a6ef68ae94aed8721934072b27a3b654ea2100b97e4ab864cf1489c90926fbc \
    --hash=sha256:2b2b1e18af909b448bb3cf9e3433366f7a8726271fc214e8b10e0f62a78c724b \
    --hash=sha256:2cb3dd71fc6be918ad4264346a8ed69485f9b7ed7bf35495d8e22807cd6b8bea \
    --hash=sha256:2d1b7d9308288661f56672b1b157d75fc536714d3638487bbea17b6318a78248 \
    --hash=sha256:2dad610540cb2e6272855c178f08ae9a1c7ac258a7fb71660553a5f104b42741 \
    --hash=sha256:2e5a7cd7fdd14fcb1ae5d7d8bf23d24fbd1daefd1fbca2580132e1ea75f098b5 \
    --hash=sha256:340cbb1957ba99929cbf19a75626d36ba1ae21d1730b287d1cf7f824a20c4fc7 \
    --hash=sha256:34bdde374c5932765d7dc685c4a1d191a3207852d67e8e0a9eb6ea85156181f1 \
    --hash=sha256:353bd63081912ab8cfa6a0c7d185934cdf8426f04c618bba6bc4b394f2069b67 \
    --hash=sha256:387d8cd30e69b3f0a72877b9ae717033396404e19095b17fe89753a981fda44f \
    --hash=sha256:3882fb412298575bae3b9c46868251f15cc69307359f87bb1b382e53d6e5a2c9 \
    --hash=sha256:38fc55594dab834470b6733dead2ee9e3f657fb0608c769dcafa0ba5ab52f45c \
    --hash=sha256:396ec4e65cc889f69786b3b89478b471cee5a3bcf468b9d9bb03e1a30fb291fc \
    --hash=sha256:39dbacefc411633db5b4378b066a9aca70a3d7e2922c9e578d825f844026eeba \
    --hash=sha256:3a93d9616ddecfb393727a0041a562cf0b15a244e20f2bd25efc7949be4c4f17 \
    --hash=sha256:3d23795802fc8bd72534836d64489bbf0f67c088959091bdb22e10735a5107bf \
    --hash=sha256:434139499bb20b502ed3baa1f169e618f924a97e7a777fea1a49446d80106cf6 \
    --hash=sha256:436e3ffc6310d3c41878c601db29098102fe5d8a467c49da4a4125254e0980f2 \
    --hash=sha256:489505b03f692c3f376394e49194fa7a7f9e8558d6e293a7056a0032b0c38163 \
    --hash=sha256:4a540e2d3192792fc84eced57bef37851ccb2b41f73291bb17408eea77bcd278 \
    --hash=sha256:4a7cdc2a420ca01058182da4253329764d4bfa055564d1eced90e6ba1e8b1d3d \
    --hash=sha256:4bced6e2a6dba6a28f7dd3c6ce14df1b2dd495923f16ea484cad03decd463b2b \
    --hash=sha256:4cf3468d5ec187ffffcaca8e61929a37448f215dafc1386a12c750a72fe53634 \
    --hash=sha256:4e2c4809c14559aa7ef426f27fb35afbb38104c349a903bf8f3600456764bb38 \
    --hash=sha256:4ed644d75aa94a2baf7ec3a96eaa160ea58c742eb9d27c6506053c5c40fc84ed \
    --hash=sha256:4f6e0852a0283b1b1fd776eeb7b766a5f440b3e2bd31ab51af3b400585f3965c \
    --hash=sha256:5066b244f576f91afc8ee3ba029a89f99d39c79b1853fe9d39bea9f0afbec148 \
    --hash=sha256:5086f9975abb1ab531ee6afca1761e4b59a19b446f3f6522ed776963228cfe5a \
    --hash=sha256:50b5bedc9ed8a94fc8857a42ef4f84a81ea88f8d4f05dc8705fb23ee6d8dcca7 \
    --hash=sha256:52704c5d36eb6dda8866493decd61111fff86244c9b1ad225ca01b9e91e5970f \
    --hash=sha256:55ffd6ce583d97dc71dc92e930324c8c0d25aea7e3ade6ae54ef77cedb096811 \
    --hash=sha256:569d65055d367e3dcdf30c3f41119467b73d9ee9faf332bdf40402644f5ac08e \
    --hash=sha256:57f9947a7e57a081c1e3e0a2dd0d2dcf290a4531450e6f611e30084c222a7295 \
    --hash=sha256:5989cb26b2e1efc6a42216a9f6b5ee495ce5ace2e5b352a9af489976b32d1ee2 \
    --hash=sha256:5c22873ad1f0532ba40fa1727f3c0fc1bbbaab6d373d4cbe3f0dc74b2e2521c7 \
    --hash=sha256:5e8b3d0b18fd623afa12ecb2ce8d8becef69f9b5440c6330c7972200e0bb84b0 \
    --hash=sha256:61631e08084be9e21a8967ec3139c7616ed7c5e9368e05c86d1b39562c8a57b6 \
    --hash=sha256:64511c54db4e4987aef4c41923235927428729e8174c5dba488429be70a998ed \
    --hash=sha256:6669c1bf34080161ce49c589cc512ef24d4c704ac9d2b2d3667f519c60418378 \
    --hash=sha256:672d207103e6b16ca098611b0f9efad6bc00afd47c03d6ef62186495ca677dc0 \
    --hash=sha256:6768d67d1bce64270e0fdc2e69309d68b9b18ae56ddf6c711d168e9d051c2cac \
    --hash=sha256:6a45c3d514f2436064db00d7fc8778d888f0236ebfed649b53d13a59e69ad51b \
    --hash=sha256:6bd9e1788e15bfcf6a9082de42e30387e7b85d211ab21e57a939bb8cfaaf8d96 \
    --hash=sha256:6d2a9efe686f9de00d0d1ea32a4a5a86d558a2277501bd78d964214eab625e59 \
    --hash=sha256:6da83a088f8ef93b2d483a8232a4dbf4d69d3d8496b568a03c56becac43e1808 \
    --hash=sha256:7018d4af1cd272e847aa5917983ab5e83e4f6579f9dbfecd4a79c0ca80b144c2 \
    --hash=sha256:71f88e749ea29f67f21f3b36433c1dc54c7729ed2a6d9e2da2e0d9e0d7b224eb \
    --hash=sha256:737c9c3981998eba27f11786f84fddcbabc74068b72a4a1f454ea02094b57b65 \
    --hash=sha256:73e77980c7207854f00fc4e71fb1626868d5740ab4012623d55c7a99ad122a72 \
    --hash=sha256:799c39bdf5e2f1292fedd3009f7b3c9e760f10b2420cb9638d56920840ff6db8 \
    --hash=sha256:7a83aa6e4805df46fed18e989d3d16f86ef60cb50bbc8d9ce3a6be89165fbf6e \
    --hash=sha256:7d3391b2188d18737cb2fa147028b1096236eaa7e156446c650a489fa2cadc91 \
    --hash=sha256:7e1636da3d8dfc220b6dd10264db5f2b165e4888c4518594898fbe381049af8a \
    --hash=sha256:805c8b84534fa10891890f0e4be39f3a99e94615d93e8836bf9fa1fdca2feeb2 \
    --hash=sha256:811d02d5122171c1941357efd8f9bf4ffe907b7f0a1a4e729a880e4be3f46e3e \
    --hash=sha256:8138eb83940ec7299024d92d4dee45f601b9e6c5ffde9d25f4e35e326203c707 \
    --hash=sha256:83b3944fea42a8400edf92fd1770fb8d0d4f7de651353bd2d8525a92dba69a21 \
    --hash=sha256:849dd2bb0e5e4ab2b71c7191726a4a8d5aa8a610daa584728cbee0b710ddc4ef \
    --hash=sha256:8698d70a8081ee8c090dbb394768b5789a1da8b131b5499f89d071dd3cfaf6be \
    --hash=sha256:8781a792a070cf2bd1b86d3aa943894115faaba6e88122a7bf32d62072742453 \
    --hash=sha256:88d59b473bfb03259722600839af9bbd7fa13a2eb514beefeedb95997882f69a \
    --hash=sha256:8909c2f1c6dd65e054ac4b573a91c8384d1492281e55d82d159d653f7a13adf6 \
    --hash=sha256:8965520ac587c94a4ac48b729be3d8b8de00af39699b17585dfb599babe77977 \
    --hash=sha256:8b5d563170ff8ba3181caa967c99a3c804d1dedb702c7cb93a6a7c32247da978 \
    --hash=sha256:8e124f974786f831d6043728e38296969d3579db8896fe004682f5758e613581 \
    --hash=sha256:8f0fac8b13d14bb06c68195f849371924ae53dd7b1c00fed24650f704383b692 \
    --hash=sha256:9240187afb63d2f9ddc3e032c670356fe941f6e20662ea168a5dc3f1f317e1b3 \
    --hash=sha256:925f929d6b59a8b3f8b8c6ac363cd0af7eecc81efb3071770b3c6717c450a369 \
    --hash=sha256:9348cbb300d224fe3b89793262cb093504d4ae927004468463f745188a193e4a \
    --hash=sha256:9388003072b95f2f1e3fd908604194d653ba21330d811961a78b7da1a77e9e36 \
    --hash=sha256:9438a2648b2195980cb2dd8e53ed7b8df91319e2d0b70ae61a9e1d1bc8d3bec9 \
    --hash=sha256:94e4c421742086aeee4c32a506eec8859d7634aad943f7e6aacf70f813478768 \
    --hash=sha256:94f5407f7bc64fa6463906b896f9904beeeb7dd8dc116ee8e9056c8714ff9916 \
    --hash=sha256:971a3bbb75d97ae4e2e8f7d4834236f86f85f0c85e04ab2e191db1123b04f80b \
    --hash=sha256:9e227f3dbe6bde7491cf0a9965d00b88c6b1a4a95d11480ddf88bb96d397c19f \
    --hash=sha256:9e25feb9e330b63edb0278a0acdf85e50d0cb0fbf49c3084abbe4e24ae195346 \
    --hash=sha256:9f098115c247e11d138ab83a28fa0323c77015007ea2df73ba5fd714dfefd67c \
    --hash=sha256:a18f38cafc329bac5e3c2b96c765b4c96d3d103421ed22ab7988c1e3fce27464 \
    --hash=sha256:a4bbd2d87dd233b9fc5812160c3d0ffbe42edc22a26ce0469f58479ede633fe9 \
    --hash=sha256:a5fcffb37e602b0b3c1638a97746b9b96125caa9bcf6fa41d337a9261de231ee \
    --hash=sha256:a8e9f292fcda89b324f2f5c91d13f1424a153e40fc2756f38ee23b15835ff300 \
    --hash=sha256:a9f54054101545a9a9cccefddf54316aa6e4491611fcbef9e91b3b6bebec04f6 \
    --hash=sha256:aa2c838cc024642cc04c6854232f32b43e5e22833dd11119c1766c7873b8370d \
    --hash=sha256:ac0c7c9f1609b0c4c114feb1d7a3409564c7fb77e360bed9e97e5d25dfeaf868 \
    --hash=sha256:add96447a86d205ab616665d53b2950ee81083757f56e6ea833c8b2917646b46 \
    --hash=sha256:ae9dcb8fbe244cb82f8a6458b455b927a03685e383d9bacf1ea5ce180b96dc97 \
    --hash=sha256:b4a635a0487774f841cb1fb62e907e7195cc95bc761e053184b8acc3ceb20733 \
    --hash=sha256:b4d12837e0203bbace818ff4a7461afdcd78bcd782351cea148139180d7bcffe \
    --hash=sha256:b61687d0828e72bf5cda24a2690188f37170bd31c9359ac97e4e66569f120a16 \
    --hash=sha256:b807e598953730f82e4eae3bd30f6a122cf6b31c398c6b504c0e04c13c170429 \
    --hash=sha256:b8cd1f918b26fd7b1832ece557cc18f2d8747309ff8b3f0ef9d4250c5ad67a39 \
    --hash=sha256:b91cc9d336957239ff200f30097e6fea2dc6d6fb3c81e853eaa09eac904fd894 \
    --hash=sha256:bd3ce56ae2cbae3ba82b683bc425cd7e48d2ed8b10f3e818186b6f5646d9271c \
    --hash=sha256:be6cb0c799abb0e2ba3e618e6d28ddddf7e485f6c2ce938dfa237daf3905072c \
    --hash=sha256:befb4158af32106b9a93db8d6d1d1cbbd418c0d5aca0cabb7b1780abf0c89169 \
    --hash=sha256:bf053da3c97a4bc5ecfbb218cdd2983febd91c617be8367d139882aa11e490aa \
    --hash=sha256:c02e8f18bdedba082cef725942ac823b9b60656db07f7e265cb31618dfd00d77 \
    --hash=sha256:c1bc67752d5f21013cfe430df4062441714eab79f65a6a05e01505957e9c35fe \
    --hash=sha256:c61750fadcd119d0825bcb7d7d675dd264dcc89cc05292aab5be68ebdbb374ad \
    --hash=sha256:c90d5b3d4e944e065a301d741b3c1d784f6bd1f503aa68b4967e32b2ba313d85 \
    --hash=sha256:c9a7f43c0b202b334cc9184af09bb8f21d3a209e038efaf106936fb69e6b026e \
    --hash=sha256:cb96e6e088d6cf71c1ea977510948320234824cf226e32f6f6e044f7a9c82b34 \
    --hash=sha256:cf63c214fe879a65e69a386f915e36104fc84254ab141240f8854602d8e0be2a \
    --hash=sha256:d1aca03ede943eb80ab3d63bb082c84b7aab85ea83bd0fd0c200260945fb49d9 \
    --hash=sha256:d2e56fd3b00222722abfb3f5f0759ddbae4b90811b5ad4343c64030ad1bde70c \
    --hash=sha256:d5f93ebbeb8032d47e349328ec8662d973d9b05a70b3c35df1f91fe419b84749 \
    --hash=sha256:d882a373d8093c2941e01291b7ced96e9cbe4781da9a7751ca7e6c70385e5214 \
    --hash=sha256:d920abdfa61279ba1a2ef9484aab07bf03331f8c08a10120fa332353d06e6932 \
    --hash=sha256:da2af0d7aebfc2074080d72efa6ab8317c62481ef1f896f65d9999c1c01f4494 \
    --hash=sha256:dd8ea6ebee7aedbf7c749fa80521d9ccf1ba473e0d1e14805caafbaad281c889 \
    --hash=sha256:de8b364c423ef0a4bad9069657d617f9a5d2b2062457a89b1fa16ee199c399c1 \
    --hash=sha256:df1ae86ff54725a01fa1a0510b914ca53a161b7050be74f6204e24aded5971d0 \
    --hash=sha256:dff05cb7016dff1e9fd68f4122c127b65dfc59de5306cfb7ad92f956f230bee2 \
    --hash=sha256:e1a622f13970d81f95d0c72f9dc090dce9085fccfa4c9f2174377ee32bd15786 \
    --hash=sha256:e49fb0d1ce92cfa0cb198cc5b1b11cdf9d0638658e2a2db2687e39db7c87fc78 \
    --hash=sha256:e5c802729725bd07e2bc3ab7b76dc7e0bbfc53129d8f1eb1c002c24cf774717e \
    --hash=sha256:e841068dc0be4cb6dfb5c890eb88cbdcff2f4a332393c7ec94e8e618bd32c1a8 \
    --hash=sha256:e916035e3e9930cbdfdd10abf48861340221857f45509565898e012263f7b289 \
    --hash=sha256:eba154571c16e032112afac0dc2dfe9e63c2ceb7aedd07bb7eecf2ce26d4dd4c \
    --hash=sha256:f03460ff076f70ab595bb45a0205ccea1971443575b6920c52e755dec2b3fbfe \
    --hash=sha256:f0ec3b750b59375eab5b0fb2b9254810c00a3375be6d789899f1055a1d556237 \
    --hash=sha256:f291bcf42ae98eb5107edb162c3c998b4a89648fd8e99ed4cbd12705292788cd \
    --hash=sha256:f61efe1d2fe0de16158a5fe1d1cf3c14bdb6aecd54d8938fd26512c525c1f624 \
    --hash=sha256:f68edfc67aabac33708941f26f22a7b8e9f81429bc0cf249fcf7d66b23af8d19 \
    --hash=sha256:fa95848c929b6a75f6848d3c9793e59db365ee436776e57db835cdbfa79ba977 \
    --hash=sha256:fd9f8797427910198f95bced71ddfed61130d7e349213bfb8466c9c99e2c46a8 \
    --hash=sha256:fdb4ca07ab75ffadab4a8b135ad59cdbb3156b99310f3d565370da74a15d6bd3
mini-racer==0.14.1 \
    --hash=sha256:440bef1269655b1da94b550612b50669de9881c3d88b805c139f7f1b5ec8ae7b \
    --hash=sha256:4abd58c62c9955988dbc0cbf5a798914334fe570d2b192f8890bec20135ab6d1 \
    --hash=sha256:56cc6965a1665a50d8d613bc43aa83b4cec6b1f09acc69dc4c2845dacb201463 \
    --hash=sha256:6788f31608c6c5d0faac4e6b4f36fc5498885f951e510717e8825eaebae6a4c5 \
    --hash=sha256:7f93d91973ddb2da4e899e06ecb426bfe7ea103cd1c92687ec9c38f206f375eb \
    --hash=sha256:a401ecdf5f73d4714b76dc3a4c9b5780059cf4c59a5b64cff7497dc6c219d5a0 \
    --hash=sha256:ad4b5c15993caab571fac3d67e0d55157b358bd439e629e0fef26c45a12c8bab \
    --hash=sha256:cdf3a088e1363f16a695288f882abf76b3705b8e1df21418208b87ed010037a4
narwhals==2.27.1 \
    --hash=sha256:d057df13f5852b8e157596e82eb5e955fad267425df5e420e0ee9863da483b31
numpy==2.4.3 \
    --hash=sha256:0200b25c687033316fb39f0ff4e3e690e8957a2c3c8d22499891ec58c37a3eb5 \
    --hash=sha256:0448e7f9caefb34b4b7dd2b77f21e8906e5d6f0365ad525f9f4f530b13df2afc \
    --hash=sha256:0a195f4216be9305a73c0e91c9b026a35f2161237cf1c6de9b681637772ea657 \
    --hash=sha256:0a60e17a14d640f49146cb38e3f105f571318db7826d9b6fef7e4dce758faecd \
    --hash=sha256:120df8c0a81ebbf5b9020c91439fccd85f5e018a927a39f624845be194a2be02 \
    --hash=sha256:148d59127ac95979d6f07e4d460f934ebdd6eed641db9c0db6c73026f2b2101a \
    --hash=sha256:1ec84fd7c8e652b0f4aaaf2e6e9cc8eaa9b1b80a537e06b2e3a2fb176eedcb26 \
    --hash=sha256:22654fe6be0e5206f553a9250762c653d3698e46686eee53b399ab90da59bd92 \
    --hash=sha256:22c31dc07025123aedf7f2db9e91783df13f1776dc52c6b22c620870dc0fab22 \
    --hash=sha256:23b46bb6d8ecb68b58c09944483c135ae5f0e9b8d8858ece5e4ead783771d2a9 \
    --hash=sha256:2629289168f4897a3c4e23dc98d6f1731f0fc0fe52fb9db19f974041e4cc12b9 \
    --hash=sha256:26952e18d82a1dbbc2f008d402021baa8d6fc8e84347a2072a25e08b46d698b9 \
    --hash=sha256:29363fbfa6f8ee855d7569c96ce524845e3d726d6c19b29eceec7dd555dab152 \
    --hash=sha256:297837823f5bc572c5f9379b0c9f3a3365f08492cbdc33bcc3af174372ebb168 \
    --hash=sha256:2abad5c7fef172b3377502bde47892439bae394a71bc329f31df0fd829b41a9e \
    --hash=sha256:2b3f8d2c4589b1a2028d2a770b0fc4d1f332fb5e01521f4de3199a896d158ddd \
    --hash=sha256:2ddb7919366ee468342b91dea2352824c25b55814a987847b6c52003a7c97f15 \
    --hash=sha256:2e03c05abaee1f672e9d67bc858f300b5ccba1c21397211e8d77d98350972093 \
    --hash=sha256:32e3bef222ad6b052280311d1d60db8e259e4947052c3ae7dd6817451fc8a4c5 \
    --hash=sha256:33b3bf58ee84b172c067f56aeadc7ee9ab6de69c5e800ab5b10295d54c581adb \
    --hash=sha256:45f003dbdffb997a03da2d1d0cb41fbd24a87507fb41605c0420a3db5bd4667b \
    --hash=sha256:48da3a4ee1336454b07497ff7ec83903efa5505792c4e6d9bf83d99dc07a1e18 \
    --hash=sha256:4b42639cdde6d24e732ff823a3fa5b701d8acad89c4142bc1d0bd6dc85200ba5 \
    --hash=sha256:4bd4741a6a676770e0e97fe9ab2e51de01183df3dcbcec591d26d331a40de950 \
    --hash=sha256:4d382735cecd7bcf090172489a525cd7d4087bc331f7df9f60ddc9a296cf208e \
    --hash=sha256:52077feedeff7c76ed7c9f1a0428558e50825347b7545bbb8523da2cd55c547a \
    --hash=sha256:54f29b877279d51e210e0c80709ee14ccbbad647810e8f3d375561c45ef613dd \
    --hash=sha256:5884ce5c7acfae1e4e1b6fde43797d10aa506074d25b531b4f54bde33c0c31d4 \
    --hash=sha256:5e10da9e93247e554bb1d22f8edc51847ddd7dde52d85ce31024c1b4312bfba0 \
    --hash=sha256:61b0cbabbb6126c8df63b9a3a0c4b1f44ebca5e12ff6997b80fcf267fb3150ef \
    --hash=sha256:65f3c2455188f09678355f5cae1f959a06b778bc66d535da07bf2ef20cd319d5 \
    --hash=sha256:679f2a834bae9020f81534671c56fd0cc76dd7e5182f57131478e23d0dc59e24 \
    --hash=sha256:6bd06731541f89cdc01b261ba2c9e037f1543df7472517836b78dfb15bd6e476 \
    --hash=sha256:715de7f82e192e8cae5a507a347d97ad17598f8e026152ca97233e3666daaa71 \
    --hash=sha256:737f630a337364665aba3b5a77e56a68cc42d350edd010c345d65a3efa3addcc \
    --hash=sha256:7395e69ff32526710748f92cd8c9849b361830968ea3e24a676f272653e8983e \
    --hash=sha256:76dbb9d4e43c16cf9aa711fcd8de1e2eeb27539dcefb60a1d5e9f12fae1d1ed8 \
    --hash=sha256:76f0f283506c28b12bba319c0fab98217e9f9b54e6160e9c79e9f7348ba32e9c \
    --hash=sha256:77e76d932c49a75617c6d13464e41203cd410956614d0a0e999b25e9e8d27eec \
    --hash=sha256:7aa4e54f6469300ebca1d9eb80acd5253cdfa36f2c03d79a35883687da430875 \
    --hash=sha256:7d1ce23cce91fcea443320a9d0ece9b9305d4368875bab09538f7a5b4131938a \
    --hash=sha256:7e58765ad74dcebd3ef0208a5078fba32dc8ec3578fe84a604432950cd043d79 \
    --hash=sha256:7f3408ff897f8ab07a07fbe2823d7aee6ff644c097cc1f90382511fe982f647f \
    --hash=sha256:8ba7b51e71c05aa1f9bc3641463cd82308eab40ce0d5c7e1fd4038cbf9938147 \
    --hash=sha256:8e236dbda4e1d319d681afcbb136c0c4a8e0f1a5c58ceec2adebb547357fe857 \
    --hash=sha256:94f3c4a151a2e529adf49c1d54f0f57ff8f9b233ee4d44af623a81553ab86368 \
    --hash=sha256:9684823a78a6cd6ad7511fc5e25b07947d1d5b5e2812c93fe99d7d4195130720 \
    --hash=sha256:a016db5c5dba78fa8fe9f5d80d6708f9c42ab087a739803c0ac83a43d686a470 \
    --hash=sha256:a111698b4a3f8dcbe54c64a7708f049355abd603e619013c346553c1fd4ca90b \
    --hash=sha256:a1988292870c7cb9d0ebb4cc96b4d447513a9644801de54606dc7aabf2b7d920 \
    --hash=sha256:a315e5234d88067f2d97e1f2ef670a7569df445d55400f1e33d117418d008d52 \
    --hash=sha256:a749547700de0a20a6718293396ec237bb38218049cfce788e08fcb716e8cf73 \
    --hash=sha256:a97cbf7e905c435865c2d939af3d93f99d18eaaa3cabe4256f4304fb51604349 \
    --hash=sha256:abdce0f71dcb4a00e4e77f3faf05e4616ceccfe72ccaa07f47ee79cda3b7b0f4 \
    --hash=sha256:b346845443716c8e542d54112966383b448f4a3ba5c66409771b8c0889485dd3 \
    --hash=sha256:b44fd60341c4d9783039598efadd03617fa28d041fc37d22b62d08f2027fa0e7 \
    --hash=sha256:bb2e3cf95854233799013779216c57e153c1ee67a0bf92138acca0e429aefaee \
    --hash=sha256:bc71942c789ef415a37f0d4eab90341425a00d538cd0642445d30b41023d3395 \
    --hash=sha256:be3b8487d725a77acccc9924f65fd8bce9af7fac8c9820df1049424a2115af6c \
    --hash=sha256:c59020932feb24ed49ffd03704fbab89f22aa9c0d4b180ff45542fe8918f5611 \
    --hash=sha256:c6b124bfcafb9e8d3ed09130dbee44848c20b3e758b6bbf006e641778927c028 \
    --hash=sha256:c9619741e9da2059cd9c3f206110b97583c7152c1dc9f8aafd4beb450ac1c89d \
    --hash=sha256:cd32fbacb9fd1bf041bf8e89e4576b6f00b895f06d00914820ae06a616bdfef7 \
    --hash=sha256:d1b90d840b25874cf5cd20c219af10bac3667db3876d9a495609273ebe679070 \
    --hash=sha256:d213c7e6e8d211888cc359bab7199670a00f5b82c0978b9d1c75baf1eddbeac0 \
    --hash=sha256:d5f51900414fc9204a0e0da158ba2ac52b75656e7dce7e77fb9f84bfa343b4cc \
    --hash=sha256:d71e379452a2f670ccb689ec801b1218cd3983e253105d6e83780967e899d687 \
    --hash=sha256:d84f0f881cb2225c2dfd7f78a10a5645d487a496c6668d6cc39f0f114164f3d0 \
    --hash=sha256:decb0eb8a53c3b009b0962378065589685d66b23467ef5dac16cbe818afde27f \
    --hash=sha256:e7dd01a46700b1967487141a66ac1a3cf0dd8ebf1f08db37d46389401512ca97 \
    --hash=sha256:eb610595dd91560905c132c709412b512135a60f1851ccbd2c959e136431ff67
packaging==26.3 \
    --hash=sha256:d7193f7c8e4e93f444fde0262bf90af30e16fa0ad0ad44cb553c87339b23cd1c
pandas==3.0.1 \
    --hash=sha256:06aff2ad6f0b94a17822cf8b83bbb563b090ed82ff4fe7712db2ce57cd50d9b8 \
    --hash=sha256:0ab749dfba921edf641d4036c4c21c0b3ea70fea478165cb98a998fb2a261955 \
    --hash=sha256:0f463ebfd8de7f326d38037c7363c6dacb857c5881ab8961fb387804d6daf2f7 \
    --hash=sha256:108dd1790337a494aa80e38def654ca3f0968cf4f362c85f44c15e471667102d \
    --hash=sha256:15860b1fdb1973fffade772fdb931ccf9b2f400a3f5665aef94a00445d7d8dd5 \
    --hash=sha256:1849f0bba9c8a2fb0f691d492b834cc8dadf617e29015c66e989448d58d011ee \
    --hash=sha256:1ff8cf1d2896e34343197685f432450ec99a85ba8d90cce2030c5eee2ef98791 \
    --hash=sha256:24ba315ba3d6e5806063ac6eb717504e499ce30bd8c236d8693a5fd3f084c796 \
    --hash=sha256:331ca75a2f8672c365ae25c0b29e46f5ac0c6551fdace8eec4cd65e4fac271ff \
    --hash=sha256:356e5c055ed9b0da1580d465657bc7d00635af4fd47f30afb23025352ba764d1 \
    --hash=sha256:3b66857e983208654294bb6477b8a63dee26b37bdd0eb34d010556e91261784f \
    --hash=sha256:406ce835c55bac912f2a0dcfaf27c06d73c6b04a5dde45f1fd3169ce31337389 \
    --hash=sha256:44f1364411d5670efa692b146c748f4ed013df91ee91e9bec5677fb1fd58b937 \
    --hash=sha256:476f84f8c20c9f5bc47252b66b4bb25e1a9fc2fa98cead96744d8116cb85771d \
    --hash=sha256:4a68773d5a778afb31d12e34f7dd4612ab90de8c6fb1d8ffe5d4a03b955082a1 \
    --hash=sha256:4e1b677accee34a09e0dc2ce5624e4a58a1870ffe56fc021e9caf7f23cd7668f \
    --hash=sha256:5272627187b5d9c20e55d27caf5f2cd23e286aba25cadf73c8590e432e2b7262 \
    --hash=sha256:532527a701281b9dd371e2f582ed9094f4c12dd9ffb82c0c54ee28d8ac9520c4 \
    --hash=sha256:536232a5fe26dd989bd633e7a0c450705fdc86a207fec7254a55e9a22950fe43 \
    --hash=sha256:56cf59638bf24dc9bdf2154c81e248b3289f9a09a6d04e63608c159022352749 \
    --hash=sha256:58eeb1b2e0fb322befcf2bbc9ba0af41e616abadb3d3414a6bc7167f6cbfce32 \
    --hash=sha256:5ae2ab1f166668b41e770650101e7090824fd34d17915dd9cd479f5c5e0065e9 \
    --hash=sha256:661e0f665932af88c7877f31da0dc743fe9c8f2524bdffe23d24fdcb67ef9d56 \
    --hash=sha256:6bf0603c2e30e2cafac32807b06435f28741135cb8697eae8b28c7d492fc7d76 \
    --hash=sha256:6c426422973973cae1f4a23e51d4ae85974f44871b24844e4f7de752dd877098 \
    --hash=sha256:75e6e292ff898679e47a2199172593d9f6107fd2dd3617c22c2946e97d5df46e \
    --hash=sha256:830994d7e1f31dd7e790045235605ab61cff6c94defc774547e8b7fdfbff3dc7 \
    --hash=sha256:84f0904a69e7365f79a0c77d3cdfccbfb05bf87847e3a51a41e1426b0edb9c79 \
    --hash=sha256:85fe4c4df62e1e20f9db6ebfb88c844b092c22cd5324bdcf94bfa2fc1b391221 \
    --hash=sha256:93325b0fe372d192965f4cca88d97667f49557398bbf94abdda3bf1b591dbe66 \
    --hash=sha256:94f87a04984d6b63788327cd9f79dda62b7f9043909d2440ceccf709249ca988 \
    --hash=sha256:97ca08674e3287c7148f4858b01136f8bdfe7202ad25ad04fec602dd1d29d132 \
    --hash=sha256:9832c2c69da24b602c32e0c7b1b508a03949c18ba08d4d9f1c1033426685b447 \
    --hash=sha256:99d0f92ed92d3083d140bf6b97774f9f13863924cf3f52a70711f4e7588f9d0a \
    --hash=sha256:9d810036895f9ad6345b8f2a338dd6998a74e8483847403582cab67745bff821 \
    --hash=sha256:9fea306c783e28884c29057a1d9baa11a349bbf99538ec1da44c8476563d1b25 \
    --hash=sha256:a64ce8b0f2de1d2efd2ae40b0abe7f8ae6b29fbfb3812098ed5a6f8e235ad9bf \
    --hash=sha256:a8d37a43c52917427e897cb2e429f67a449327394396a81034a4449b99afda59 \
    --hash=sha256:a9cabbdcd03f1b6cd254d6dda8ae09b0252524be1592594c00b7895916cb1324 \
    --hash=sha256:b03f91ae8c10a85c1613102c7bef5229b5379f343030a3ccefeca8a33414cf35 \
    --hash=sha256:b8e36891080b87823aff3640c78649b91b8ff6eea3c0d70aeabd72ea43ab069b \
    --hash=sha256:c1a9f55e0f46951874b863d1f3906dcb57df2d9be5c5847ba4dfb55b2c815249 \
    --hash=sha256:c3d288439e11b5325b02ae6e9cc83e6805a62c40c5a6220bea9beb899c073b1c \
    --hash=sha256:cd9af1276b5ca9e298bd79a26bda32fa9cc87ed095b2a9a60978d2ca058eaf87 \
    --hash=sha256:d54855f04f8246ed7b6fc96b05d4871591143c46c0b6f4af874764ed0d2d6f06 \
    --hash=sha256:de09668c1bf3b925c07e5762291602f0d789eca1b3a781f99c1c78f6cac0e7ea \
    --hash=sha256:eca8b4510f6763f3d37359c2105df03a7a221a508f30e396a51d0713d462e68a
pillow==13.0.0 \
    --hash=sha256:02464da86f561f410e13b061ec37c3068a9cb557a095494157742d07b3c24a27 \
    --hash=sha256:04a63720f79e22fd54d897c233a68314c50ca0603360f54ce2bd5db8f0f43782 \
    --hash=sha256:05cd2cd39055d0b9650060e4513ef4a9a0aea870083950bd046a0d6490f93a22 \
    --hash=sha256:06903aac074d00c988e77a1fc435286dc498506d4ca8d6f69df9babddf4ecc15 \
    --hash=sha256:08b826a9bf1265c76de04a42061d61ea6b109418b7826f28ff1ecdfaa26c5502 \
    --hash=sha256:0d1a9cf7bc6917538b20f8d06b9ab2147e542f68849e96fc58eb66bdf6acc692 \
    --hash=sha256:10b5019883c98f1dd819ca48ffc6f33a91cee04948fe637c605f4345c7cafd6f \
    --hash=sha256:12b0fa15879fe5a9d9eebe66e4e2d74128a773b1a4448010c9c714f45e04b9d8 \
    --hash=sha256:12fbb851cf323cc19aac3eea1df5ad17b57e91e9fe3cfd06100dba7bb8208c13 \
    --hash=sha256:149a1c323ba366f90b48e6f1a6db6582eb50512df374588de56fc909abc0f0f3 \
    --hash=sha256:19b66ca0a4d25cc0200b381ce824c7ea090db61427315e73cfb05dbf1b35c369 \
    --hash=sha256:1c774b9c0ba0d0b356f71530677b39028878a2cae5a93e0a13779cfd17120f88 \
    --hash=sha256:20722cd5375533ad754053363a80b8fb30c79d37930a6f7228030e237ce3bd5d \
    --hash=sha256:20822140c9a2ba9c5e42df342b0a892ab2e102fc0e3db967a133bb9ce3f898bb \
    --hash=sha256:21c32061a5512dc13f87cc7303e120e4d77c2f70df89a35af0e3ce246e5ac57f \
    --hash=sha256:2310e2adfc13c6d457d7d0f2ffdd5c56a74a317650cf765887df8d515a647ac0 \
    --hash=sha256:23edf4ec4b6f4f240e8df6e4985e9ee2ced86474632433e55fb1e2548744bf40 \
    --hash=sha256:2d50500a4a3bc6469adcdb319cf05d688b08ca3bf0f22a05339f3b25b433a599 \
    --hash=sha256:2e31c4e68cffd7b1f116127626813b82fcba19edf6b940a7b0c266d6484d0055 \
    --hash=sha256:34fb3db1149c879343861831728c243c432d4a5afc8f1878ca7612ef8de2a033 \
    --hash=sha256:37290fbef0c73e2d51d594eb78fded7dc7170d1c3ad0a890269e6fd8c8c4e061 \
    --hash=sha256:405be6058e206a86fedce2f715ecc2343f94072d7925251632dffa2c05f70dca \
    --hash=sha256:40a266371ece581e5de13b6635ef78d7487824af80561b6ca27694a88c19bc0f \
    --hash=sha256:42d63be3af4f9b951b199b0a9d23365d37ab14687e6d77b74940432c8515c4ca \
    --hash=sha256:44629d4498c9cb6b2051806155f22141df0d8a929c56134b166655232dfb2f8c \
    --hash=sha256:49c12af515073e9bf511e4ef736743bf70d531a643668722279314b937742ba4 \
    --hash=sha256:4a25756244bdcce3b50580baadf320fa48297f0eeb8e114ba64139a40d4d0fc8 \
    --hash=sha256:4bd024d567eca931b668978d672dba914d4b8e2628e2c3073a2ad178de8a2620 \
    --hash=sha256:4f8db54177035a2b5f717f94475b74907e12a96dc74f6d487f3966b0a4694071 \
    --hash=sha256:51ebb529fc5e8abdd55302f6c3f8943037348ec2384329a3e55677f69ae2fdfc \
    --hash=sha256:567f20f1c75897d7663830da6ea8af719e03d712b1d9ee7f813319f9ece42e5a \
    --hash=sha256:5933fcea5a5ba64c686f55c886a115cbfd92f2900460784a1e79909fdbafd7b6 \
    --hash=sha256:5bdb38ba220b61b4ec31dd1046dea6b016d3c6850a23f43ed8b58332b2fc668e \
    --hash=sha256:5f56499c1a74d2b862beb0c33b8016f99d095858455df9d21583bbbc1c15b582 \
    --hash=sha256:67871a13cf47275201553b536c025da777f997fa562a19eb798af4ad4b97c18f \
    --hash=sha256:67c8d44ad89fa7eb88de5d6ef6199b1e03dd24974f85a67639fc8badb801fe79 \
    --hash=sha256:6a0920cb55df5a4d3f6862964908078c0bd59332bdd1bcd20d14e8c70ef27cc5 \
    --hash=sha256:6bce6a29c3898191f4c9998e4d4e8f69790caeabde46e54da4bc235ce5bde683 \
    --hash=sha256:6f38f3f885a09cafc93fd667b1173a92f379e43785d635e7983c893f0da319fb \
    --hash=sha256:73ee25cf8cf8b75d5a5aeed7cb6588f5e5dbfbb0fde51707b630bbb23897645c \
    --hash=sha256:7b999816b5850a35ada08443e6e03945f1f6488144a83afe2d37b240a552aafa \
    --hash=sha256:7c88c10dd432f3b39ccdafc9ed81d0c21b8fd634502574da76d1bfa4fe2c76d0 \
    --hash=sha256:7d5e097eabd5d4915c27ac9f6e9325bb1e01a7c94d7348b5c4451d3fc30e8521 \
    --hash=sha256:7e91e97a929232cdb828889ee6ad0e48d7f40f4ec38818f4e4a8968b2b1af22e \
    --hash=sha256:7f6299e494e46253d40c34653cac369412f44ca53b5f85d848d3f95b1ed0546c \
    --hash=sha256:816752a5ef76a80484c8c441c85593b7ea9304f6231fc5776ad1fbff7e773058 \
    --hash=sha256:83b37abd87b590acd8f47ca8a61f70893322b11834d36e07c2298dacad4d14d2 \
    --hash=sha256:8619685cad8efc4c38c66d3b36aad854523297c43d748b3b6f0cc03c90ba3463 \
    --hash=sha256:8bf295fe459343bc6093c8e5e0df60bfa189e0fcb775a22e2c2488fdeccc6c0d \
    --hash=sha256:8e459b613cf31f8980f584387b4fe47bf08e076e288d61aa8eba1f7fd4ddbb81 \
    --hash=sha256:8f36aa77f74b14a2103622b196402c71330e4e7cf4122ee45c854e9a01e0eecf \
    --hash=sha256:93ff9c9c3663ce23aaa5d0b6b6abac55359e2a0c06c7e30f3771829af816be63 \
    --hash=sha256:9a635068d9793c7f0d929f39f18b58f1bd86c236e8e7b64167b86af9232ebca0 \
    --hash=sha256:9dda0788a9932776a75d8bcc020076edc308ce2508b51f6739a45e3158b3fc42 \
    --hash=sha256:a192360d512305fe92d3053e4f7627bbad1f7708f1f4ad38cccd9336acabe9ad \
    --hash=sha256:a2a14cd73d5e6c927f644b0110ee81f59c4ef506259ec9183904747f2caacc81 \
    --hash=sha256:a625df9a2a5597fa5e5266e01aefc82604bb85d291e3547981e863560d75da6c \
    --hash=sha256:a6aaa7871aebca081eb5c45f83e845bbd9712ae99fa9286dbfdcee835e63f4b4 \
    --hash=sha256:aa694c49787040943570d61c9b8fc01271bd2a2cfdd55f0d896f8aecdce1a981 \
    --hash=sha256:adb3c2124c68e480f4632d06cb7caa3b48a51678475f483b4edb1c6dee29ea43 \
    --hash=sha256:b84be41387fc00db28c13c02e30d42b02d8d8f6a4a741a1aee6012ca7f1f6039 \
    --hash=sha256:bf97ba1b5542050e9b0c74e632323b6d8136cc99d64e193abebee22fe6013c76 \
    --hash=sha256:c3bc8ee0271387e0b1e3ad0ff893645990a656e79bf9c42f4f734a3642b11d51 \
    --hash=sha256:c50c80e3591e5cf9a8dfa6007d4f10732f02e32263850999286e56ccd650cfb2 \
    --hash=sha256:c6fd031333dedcad7ce3e03d244093f43504f209e86925ebdb2b868fa4037630 \
    --hash=sha256:c87a04e7f152ee4db5dbe15f0bfa3fe628a1aeedbe66b81c43b87f52c813f9ac \
    --hash=sha256:d4737f50d23ddd11d6685faacbb9252887dde0bc7997127757247983d74399d6 \
    --hash=sha256:d7710eb676e9bb68965cb045be0d333b4c0d7f9dfbaa7fbf121385b1588683d3 \
    --hash=sha256:d9b0a2bee3f3e03e9f29057aedb807dbf1e1d96ee1b9d0f422d9db6c8583271d \
    --hash=sha256:e65dd6e75de67b2362a4fa3e16aa627595f65054dc4ec73d64680c84d592fa61 \
    --hash=sha256:e892354a424b1e82a78ba16785822bdd40de06f19446a3d4a28047df1a4f8932 \
    --hash=sha256:e8ca8f69b7c77fa96dad99f8638c1fc4f1c0bed4acaa1baf7a3c31bdb80a0ab1 \
    --hash=sha256:e91c2b1cbeae768c98752e67e717e283d68dae45717b41f2d91eaee648e37b7d \
    --hash=sha256:e98b4f91f99b24b1da72e10621ba181f7281922384a7403094debb4199de6c00 \
    --hash=sha256:ef5fe6b7db3f501c56000ba8fe7c7e1a35ca1d45824fbeb95a67daa85cff4dbe \
    --hash=sha256:f11a3c1358bb3c68012a7b1f41b223c3db9f7bfde90b481df028cfe1c3363313 \
    --hash=sha256:f391dc92a015c478745192fe4f2e120c2af2aba18d9fe0616341cbf537599806 \
    --hash=sha256:f7cbb7a64e7ec664775195e4f81923bc8a93d9451b963f844e59118f63147a7a \
    --hash=sha256:f9bd7d260d986f3553518c5d723544346fa48031f8aef3265d786aeb59845bc0 \
    --hash=sha256:fc481f742ccda20e9ed760b8f978dff50f2a4e9bc253ac167fb0a05b0783ef52 \
    --hash=sha256:ff3fe9eb621fbb9db4c4be33ab946f6bac5f98ab50ca8d3260503653656c961b \
    --hash=sha256:ffea6b2986a797c84b6d1d27d4f43e0b83c73fc16281a930891cd237cf0d08fe
python-dateutil==2.9.0.post0 \
    --hash=sha256:a8b2bc7bffae282281c8140a97d3aa9c14da0b136dfe83f850eea9a5f7470427
PyYAML==6.0.3 \
    --hash=sha256:00c4bdeba853cc34e7dd471f16b4114f4162dc03e6b7afcc2128711f0eca823c \
    --hash=sha256:0150219816b6a1fa26fb4699fb7daa9caf09eb1999f3b70fb6e786805e80375a \
    --hash=sha256:02893d100e99e03eda1c8fd5c441d8c60103fd175728e23e431db1b589cf5ab3 \
    --hash=sha256:02ea2dfa234451bbb8772601d7b8e426c2bfa197136796224e50e35a78777956 \
    --hash=sha256:0f29edc409a6392443abf94b9cf89ce99889a1dd5376d94316ae5145dfedd5d6 \
    --hash=sha256:10892704fc220243f5305762e276552a0395f7beb4dbf9b14ec8fd43b57f126c \
    --hash=sha256:16249ee61e95f858e83976573de0f5b2893b3677ba71c9dd36b9cf8be9ac6d65 \
    --hash=sha256:1d37d57ad971609cf3c53ba6a7e365e40660e3be0e5175fa9f2365a379d6095a \
    --hash=sha256:1ebe39cb5fc479422b83de611d14e2c0d3bb2a18bbcb01f229ab3cfbd8fee7a0 \
    --hash=sha256:214ed4befebe12df36bcc8bc2b64b396ca31be9304b8f59e25c11cf94a4c033b \
    --hash=sha256:2283a07e2c21a2aa78d9c4442724ec1eb15f5e42a723b99cb3d822d48f5f7ad1 \
    --hash=sha256:22ba7cfcad58ef3ecddc7ed1db3409af68d023b7f940da23c6c2a1890976eda6 \
    --hash=sha256:27c0abcb4a5dac13684a37f76e701e054692a9b2d3064b70f5e4eb54810553d7 \
    --hash=sha256:28c8d926f98f432f88adc23edf2e6d4921ac26fb084b028c733d01868d19007e \
    --hash=sha256:2e71d11abed7344e42a8849600193d15b6def118602c4c176f748e4583246007 \
    --hash=sha256:34d5fcd24b8445fadc33f9cf348c1047101756fd760b4dacb5c3e99755703310 \
    --hash=sha256:37503bfbfc9d2c40b344d06b2199cf0e96e97957ab1c1b546fd4f87e53e5d3e4 \
    --hash=sha256:3c5677e12444c15717b902a5798264fa7909e41153cdf9ef7ad571b704a63dd9 \
    --hash=sha256:3ff07ec89bae51176c0549bc4c63aa6202991da2d9a6129d7aef7f1407d3f295 \
    --hash=sha256:41715c910c881bc081f1e8872880d3c650acf13dfa8214bad49ed4cede7c34ea \
    --hash=sha256:418cf3f2111bc80e0933b2cd8cd04f286338bb88bdc7bc8e6dd775ebde60b5e0 \
    --hash=sha256:44edc647873928551a01e7a563d7452ccdebee747728c1080d881d68af7b997e \
    --hash=sha256:4a2e8cebe2ff6ab7d1050ecd59c25d4c8bd7e6f400f5f82b96557ac0abafd0ac \
    --hash=sha256:4ad1906908f2f5ae4e5a8ddfce73c320c2a1429ec52eafd27138b7f1cbe341c9 \
    --hash=sha256:501a031947e3a9025ed4405a168e6ef5ae3126c59f90ce0cd6f2bfc477be31b7 \
    --hash=sha256:5190d403f121660ce8d1d2c1bb2ef1bd05b5f68533fc5c2ea899bd15f4399b35 \
    --hash=sha256:5498cd1645aa724a7c71c8f378eb29ebe23da2fc0d7a08071d89469bf1d2defb \
    --hash=sha256:5cf4e27da7e3fbed4d6c3d8e797387aaad68102272f8f9752883bc32d61cb87b \
    --hash=sha256:5e0b74767e5f8c593e8c9b5912019159ed0533c70051e9cce3e8b6aa699fcd69 \
    --hash=sha256:5ed875a24292240029e4483f9d4a4b8a1ae08843b9c54f43fcc11e404532a8a5 \
    --hash=sha256:5fcd34e47f6e0b794d17de1b4ff496c00986e1c83f7ab2fb8fcfe9616ff7477b \
    --hash=sha256:5fdec68f91a0c6739b380c83b951e2c72ac0197ace422360e6d5a959d8d97b2c \
    --hash=sha256:6344df0d5755a2c9a276d4473ae6b90647e216ab4757f8426893b5dd2ac3f369 \
    --hash=sha256:64386e5e707d03a7e172c0701abfb7e10f0fb753ee1d773128192742712a98fd \
    --hash=sha256:652cb6edd41e718550aad172851962662ff2681490a8a711af6a4d288dd96824 \
    --hash=sha256:66291b10affd76d76f54fad28e22e51719ef9ba22b29e1d7d03d6777a9174198 \
    --hash=sha256:66e1674c3ef6f541c35191caae2d429b967b99e02040f5ba928632d9a7f0f065 \
    --hash=sha256:6adc77889b628398debc7b65c073bcb99c4a0237b248cacaf3fe8a557563ef6c \
    --hash=sha256:79005a0d97d5ddabfeeea4cf676af11e647e41d81c9a7722a193022accdb6b7c \
    --hash=sha256:7c6610def4f163542a622a73fb39f534f8c101d690126992300bf3207eab9764 \
    --hash=sha256:7f047e29dcae44602496db43be01ad42fc6f1cc0d8cd6c83d342306c32270196 \
    --hash=sha256:8098f252adfa6c80ab48096053f512f2321f0b998f98150cea9bd23d83e1467b \
    --hash=sha256:850774a7879607d3a6f50d36d04f00ee69e7fc816450e5f7e58d7f17f1ae5c00 \
    --hash=sha256:8d1fab6bb153a416f9aeb4b8763bc0f22a5586065f86f7664fc23339fc1c1fac \
    --hash=sha256:8da9669d359f02c0b91ccc01cac4a67f16afec0dac22c2ad09f46bee0697eba8 \
    --hash=sha256:8dc52c23056b9ddd46818a57b78404882310fb473d63f17b07d5c40421e47f8e \
    --hash=sha256:9149cad251584d5fb4981be1ecde53a1ca46c891a79788c0df828d2f166bda28 \
    --hash=sha256:93dda82c9c22deb0a405ea4dc5f2d0cda384168e466364dec6255b293923b2f3 \
    --hash=sha256:96b533f0e99f6579b3d4d4995707cf36df9100d67e0c8303a0c55b27b5f99bc5 \
    --hash=sha256:9c57bb8c96f6d1808c030b1687b9b5fb476abaa47f0db9c0101f5e9f394e97f4 \
    --hash=sha256:9c7708761fccb9397fe64bbc0395abcae8c4bf7b0eac081e12b809bf47700d0b \
    --hash=sha256:9f3bfb4965eb874431221a3ff3fdcddc7e74e3b07799e0e84ca4a0f867d449bf \
    --hash=sha256:a33284e20b78bd4a18c8c2282d549d10bc8408a2a7ff57653c0cf0b9be0afce5 \
    --hash=sha256:a80cb027f6b349846a3bf6d73b5e95e782175e52f22108cfa17876aaeff93702 \
    --hash=sha256:b30236e45cf30d2b8e7b3e85881719e98507abed1011bf463a8fa23e9c3e98a8 \
    --hash=sha256:b3bc83488de33889877a0f2543ade9f70c67d66d9ebb4ac959502e12de895788 \
    --hash=sha256:b865addae83924361678b652338317d1bd7e79b1f4596f96b96c77a5a34b34da \
    --hash=sha256:b8bb0864c5a28024fac8a632c443c87c5aa6f215c0b126c449ae1a150412f31d \
    --hash=sha256:ba1cc08a7ccde2d2ec775841541641e4548226580ab850948cbfda66a1befcdc \
    --hash=sha256:bdb2c67c6c1390b63c6ff89f210c8fd09d9a1217a465701eac7316313c915e4c \
    --hash=sha256:c1ff362665ae507275af2853520967820d9124984e0f7466736aea23d8611fba \
    --hash=sha256:c2514fceb77bc5e7a2f7adfaa1feb2fb311607c9cb518dbc378688ec73d8292f \
    --hash=sha256:c3355370a2c156cffb25e876646f149d5d68f5e0a3ce86a5084dd0b64a994917 \
    --hash=sha256:c458b6d084f9b935061bc36216e8a69a7e293a2f1e68bf956dcd9e6cbcd143f5 \
    --hash=sha256:d0eae10f8159e8fdad514efdc92d74fd8d682c933a6dd088030f3834bc8e6b26 \
    --hash=sha256:ebc55a14a21cb14062aa4162f906cd962b28e2e9ea38f9b4391244cd8de4ae0b \
    --hash=sha256:eda16858a3cab07b80edaf74336ece1f986ba330fdb8ee0d6c0d68fe82bc96be \
    --hash=sha256:ee2922902c45ae8ccada2c5b501ab86c36525b883eff4255313a253a3160861c \
    --hash=sha256:efd7b85f94a6f21e4932043973a7ba2613b059c4a000551892ac9f1d11f5baf3 \
    --hash=sha256:f7057c9a337546edc7973c0d3ba84ddcdf0daa14533c2065749c9075001090e6 \
    --hash=sha256:fa160448684b4e94d80416c0fa4aac48967a969efe22931448d853ada8baf926 \
    --hash=sha256:fc09d0aa354569bc501d4e787133afc08552722d3ab34836a80547331bb5d4a0
six==1.17.0 \
    --hash=sha256:4721f391ed90541fddacab5acf947aa0d3dc7d27b2e1e8eda2be8970586c3274
tornado==6.5.10 \
    --hash=sha256:302eb1e0e3e159314eb591920529fdea80acca92df5510a2cec5bbd4f099ec72 \
    --hash=sha256:37ae8f150cecfdbf747fc4e12f5e9a97ecd8cf1d4cdb3f119e2de84b11196918 \
    --hash=sha256:4bd192b959f9128fb99b8898148070ba4574c9589b78bce42d1851131fe85828 \
    --hash=sha256:66aaa3f57d30c6e6becee83ff28055d5930ac724214bde99393eefda83d5e015 \
    --hash=sha256:69acca6501eed74582b76dbbceee2a91613f54728e3e418346000d7103101676 \
    --hash=sha256:83e6cf438b106c6b3852d70960967bb1b70c87438050dca0981e4b9aa751a4c1 \
    --hash=sha256:9261783640e23258694a9ff0795df430a5a7b0a651d3dd53dd0969ad6be16da7 \
    --hash=sha256:bdf942448169e5336451d0494d7e3d81cfa726d5aa312affdc4682dd62a62f6d \
    --hash=sha256:ce045d3c298fddd30e89a2777f97039d1b641eb9518ac7b26a4721903539c694
tzdata==2026.5 ; (sys_platform == "win32" and platform_machine == "AMD64") \
    --hash=sha256:b683bd1b6659ddcd810ff02ad09ba821d4bf1065072805063eb35c49617905ac
xyzservices==2026.9.1 \
    --hash=sha256:af4fddac0f1fa5f7951834e2c58e10109e722be548cb1fe4f1a8e8b18cef4c09
"""

OPTIONAL_LOCK_TEXT = r"""# dash_optional.txt -- the optional Python packages dash_setup, optional() installs,
# pinned by version and sha256 hash (pip install --require-hashes; WP-60).
# Written by scripts/make_requirements_lock.py --optional on 15dec2026; do not edit by hand.
# Regenerate: python3 scripts/make_requirements_lock.py --optional (network access to PyPI).
# requirements: networkx>=3.4,<3.7
networkx==3.6.1 \
    --hash=sha256:d47fbf302e7d9cbbb9e2555a0d267983d2aa476bac30e90dfbe5669bd57f3762
"""
# <<< the locks
