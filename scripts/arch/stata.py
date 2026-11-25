"""The Stata-surface layer of the output record (L1, .archplan/PLAN.md 3.1).

A *unit* is a short script: setup lines, then steps, each one command.  Every
step is run under `capture noisily' in console Stata and the record keeps,
per step: the return code, every line Stata displayed, `return list', the
dash_* globals (the registry's graph JSON among them) and the digests of the
page or app the command wrote.

Units are frozen once into scripts/arch/baseline/stata_units.json from
four sources:

    corpus    the corpus examples of an existing corpus run (examples.jsonl),
              each saved to a page
    help      the example groups of dash.sthlp and dash_setup.sthlp
    cert      every self-contained `dash ...' line of the certification
              scripts (no macro, no path), run on the auto data
    examples  examples/*.do, each as one step

No unit ever starts a server: a command matching NEVER (`dash serve', `dash
notebook', `dash_setup') is left out when the units are frozen, a do-file
holding one is left out whole, and do_text refuses to write one.

Stata is run only through scripts/stata_slot.sh (the console binary, at most
three sessions at once).
"""
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
import time

from . import inputs, normalise

REPO = inputs.REPO
UNITS = os.path.join(inputs.FIX, "stata_units.json")
SLOT_CMD = ["sh", os.path.join(REPO, "scripts", "stata_slot.sh")]

#: Units to a Stata session.
CHUNK = 40

_MARK_RE = re.compile(r"^##(VERSION|UNIT|SETUP|STEP|RC|DONE)\s+(\S+)(?:\s+(-?\d+))?(?:\s+(-?\d+))?\s*$")
_TEMPFILE_RE = re.compile(r"St\d{4,6}\.\d{6}")
_DASH_TMP_RE = re.compile(r"dash_[A-Za-z0-9_]{6,}(?=\.(?:html|py|json))")
#: A preview page's name carries the time, the process and a random word;
#: its folder carries the user's number.
_PREVIEW_RE = re.compile(r"dash-preview-\d{8}-\d{6}-\d+-[0-9a-f]+")
_UID_DIR_RE = re.compile(r"/dash-\d+/previews/")
#: dash's own temporary folders: dash-<user number>/<word>-<process>[-<random>].
#: A run time an example prints: the seconds differ from run to run.
_RUN_TIME_RE = re.compile(r"(?m)^Render time:\s+[\d.]+ seconds$")
_DASH_RUN_RE = re.compile(r"/dash-\d+/([a-z]+)-\d+(?:-[a-z0-9]+)?")
#: A certification-script line that runs dash: optional capture/quietly/noisily.
_CERT_RE = re.compile(
    r"^\s*(?:(?:capture|cap|quietly|qui|noisily|noi|n)\s+)*(dash\s.*\S)\s*$")
_CERT_SKIP = re.compile(r"[`$]|\bdash\s+(?:serve|notebook)\b|dash_setup|\"/|\"~|\bserver\b|\{")

#: A command that is never run here, whatever its source: one that starts a
#: server (`dash serve' waits while it serves), sets up or changes the
#: Python environment, or turns the notebook switch.
NEVER = re.compile(r"\bdash\s+(?:serve|notebook)\b|\bdash_setup\b")


def never_run(cmd):
    """True for a command the record must not run (NEVER)."""
    return bool(NEVER.search(re.sub(r"\s+", " ", cmd)))

AFTER_ADO = r'''*! Written by scripts/arch/stata.py for one record run.
program define _arch_after
    version 19
    args dir id k
    local f `"`r(filename)'"'
    if `"`f'"' != "" {
        capture confirm file `"`f'"'
        if _rc == 0 {
            // A preview page may be removed by a later preview: keep a copy.
            capture copy `"`f'"' `"`dir'/`id'.`k'.page"', replace
        }
    }
    mata: _arch_after_m("`dir'", "`id'", "`k'", st_local("f"))
end
version 19
mata:
void _arch_after_m(string scalar dir, string scalar id, string scalar k,
                   string scalar f)
{
    string scalar stem
    string colvector g
    real scalar i, fh

    stem = dir + "/" + id + "." + k
    if (f != "" & fileexists(stem + ".page")) {
        fh = fopen(stem + ".file", "w")
        fput(fh, f)
        fclose(fh)
    }
    g = sort(st_dir("global", "macro", "dash_*"), 1)
    fh = fopen(stem + ".globals", "w")
    for (i = 1; i <= rows(g); i++) {
        fput(fh, g[i] + char(9) + st_global(g[i]))
    }
    fclose(fh)
}
end
'''


def _join_continued(lines):
    """Lines with `///' continuations joined, each with its first line's number."""
    out, cur, start = [], "", None
    for n, raw in enumerate(lines, 1):
        ln = raw.rstrip("\n")
        if start is None:
            start = n
        if ln.rstrip().endswith("///"):
            cur += ln.rstrip()[:-3] + " "
            continue
        out.append((start, cur + ln))
        cur, start = "", None
    if cur:
        out.append((start, cur))
    return out


def cert_commands(repo=REPO):
    """Every distinct self-contained dash command of test/*.cscript, sorted."""
    seen = set()
    for path in sorted(glob.glob(os.path.join(repo, "test", "*.cscript"))):
        with open(path, encoding="utf-8", errors="replace") as fh:
            for _, ln in _join_continued(fh.readlines()):
                m = _CERT_RE.match(ln)
                if not m:
                    continue
                cmd = re.sub(r"\s+", " ", m.group(1)).strip()
                if _CERT_SKIP.search(cmd) or "//" in cmd:
                    continue
                seen.add(cmd)
    return sorted(seen)


def _cid(prefix, text):
    return "%s-%s" % (prefix, hashlib.sha256(text.encode("utf-8")).hexdigest()[:10])


def freeze(corpus_run, repo=REPO, fix=inputs.FIX):
    """Write the frozen units; {group: count}."""
    sys.path.insert(0, os.path.join(repo, "test"))
    import help_examples
    units = []
    with open(os.path.join(corpus_run, "examples.jsonl"), encoding="utf-8") as fh:
        examples = [json.loads(ln) for ln in fh if ln.strip()]
    sizes = {}
    with open(os.path.join(corpus_run, "twoway.jsonl"), encoding="utf-8") as fh:
        for ln in fh:
            if ln.strip():
                r = json.loads(ln)
                sizes[r["id"]] = r
    for e in sorted(examples, key=lambda r: r["id"]):
        tw = sizes.get(e["id"]) or {}
        units.append({"id": e["id"], "group": "corpus", "setup": e.get("setup") or [],
                      "steps": [e["dash_cmd"]], "save": True,
                      "datasets": e.get("datasets") or [],
                      "twoway": {k: tw.get(k) for k in ("rc", "width_in", "height_in", "skip")}})
    for name in help_examples.HELP_FILES:
        for g in help_examples.extract(os.path.join(repo, name)):
            cmds = [c.text if hasattr(c, "text") else str(c) for c in g.commands]
            cmds = [c for c in cmds if not never_run(c)]
            if not any(re.match(r"\s*dash\b", c) for c in cmds):
                continue
            units.append({"id": "help-%s-%d" % (name.split(".")[0], g.line),
                          "group": "help", "setup": [], "steps": cmds})
    for cmd in cert_commands(repo):
        units.append({"id": _cid("cert", cmd), "group": "cert",
                      "setup": ["sysuse auto, clear"], "steps": [cmd]})
    for path in sorted(glob.glob(os.path.join(repo, "examples", "*.do"))):
        name = os.path.basename(path)
        with open(path, encoding="utf-8", errors="replace") as fh:
            body = "\n".join(ln for _, ln in _join_continued(fh.readlines())
                             if not ln.lstrip().startswith(("*", "//")))
        if never_run(body):
            continue  # a do-file that serves is left out whole
        units.append({"id": "example-%s" % name[:-3], "group": "examples", "setup": [],
                      "steps": ['do "{REPO}/examples/%s"' % name], "alone": True})
    with open(os.path.join(fix, "stata_units.json"), "w", encoding="utf-8") as fh:
        json.dump({"units": units}, fh, sort_keys=True, indent=0)
        fh.write("\n")
    out = {}
    for u in units:
        out[u["group"]] = out.get(u["group"], 0) + 1
    return out


def load(path=UNITS):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)["units"]


def chunks(units, size=CHUNK):
    out, cur = [], []
    for u in units:
        if u.get("alone"):
            out.append([u])
            continue
        cur.append(u)
        if len(cur) == size:
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


def do_text(units, chunk_dir, repo, cache):
    """The do-file that runs one chunk of units between ## markers."""
    sys.path.insert(0, REPO)
    from scripts.corpus import datasets, dash_run
    out = ["version 19"]
    if os.environ.get("DASH_CORPUS_PYTHON_EXEC"):
        out.append('set python_exec "%s"' % os.environ["DASH_CORPUS_PYTHON_EXEC"])
    out += ['adopath ++ "%s/"' % repo.rstrip("/"), 'adopath ++ "%s/"' % chunk_dir.rstrip("/"),
            "global dash_nobrowser 1", "set more off", "set linesize 255",
            'display "##VERSION " c(stata_version)']
    for u in units:
        i = u["id"]
        setup = datasets.rewrite_setup(u.get("setup") or [], cache)[0]
        out += ['display "##UNIT %s"' % i, "clear", "capture quietly dash clear",
                "capture noisily {"] + list(setup) + ["}", 'display "##SETUP %s " _rc' % i,
                                                      "if _rc == 0 {"]
        for k, cmd in enumerate(u["steps"], 1):
            if never_run(cmd):
                raise ValueError("unit %s step %d must never be run: %s" % (i, k, cmd))
            cmd = cmd.replace("{REPO}", repo.rstrip("/"))
            if u.get("save"):
                cmd = dash_run.with_saving(cmd, "%s/%s.html" % (chunk_dir, i))
            out += ['display "##STEP %s %d"' % (i, k), "capture noisily %s" % cmd,
                    "local _arch_rc = _rc", 'display "##RC %s %d " `_arch_rc\'' % (i, k),
                    "return list", '_arch_after "%s" "%s" "%d"' % (chunk_dir, i, k),
                    'display "##DONE %s %d"' % (i, k)]
        out.append("}")
    return "\n".join(out) + "\n"


def parse_log(text):
    """{unit id: {"setup_rc", "steps": {k: {"rc", "out", "r"}}}} of one log."""
    out, unit, step, part = {}, None, None, None
    echo = False  # inside the echo of one of the harness's own commands
    for raw in text.splitlines():
        ln = raw.rstrip()
        if echo and ln.startswith("> "):
            continue  # a harness command echoed over several lines
        echo = False
        m = _MARK_RE.match(ln)
        if m:
            kind, i = m.group(1), m.group(2)
            if kind == "UNIT":
                unit = out.setdefault(i, {"setup_rc": None, "steps": {}})
                step, part = None, "setup"
                unit["setup_out"] = []
            elif kind == "SETUP" and i in out:
                out[i]["setup_rc"] = int(m.group(3))
                part = None
            elif kind == "STEP" and i in out:
                step = out[i]["steps"].setdefault(int(m.group(3)), {"rc": None, "out": [], "r": []})
                part = "out"
            elif kind == "RC" and step is not None:
                step["rc"] = int(m.group(4))
                part = "r"
            elif kind == "DONE":
                part = None
            continue
        if unit is None or part is None:
            continue
        if _is_harness_echo(ln):
            echo = True
            continue
        if part == "setup":
            unit["setup_out"].append(ln)
        elif step is not None:
            step[part].append(ln)
    return out


_HARNESS = ("display \"##", "local _arch_rc", "return list", "_arch_after ", "capture noisily",
            "if _rc == 0 {", "capture quietly dash clear", "clear", "}")


def _is_harness_echo(ln):
    """An echoed line of the harness's own commands (never a step's output)."""
    if not ln.startswith(". ") and not re.match(r"^\s*\d+\. ", ln) and ln != ".":
        return False
    body = re.sub(r"^(?:\. |\s*\d+\. )", "", ln)
    return ln == "." or any(body.startswith(h) for h in _HARNESS)


def norm_text(lines, hide):
    text = "\n".join(lines).strip("\n")
    text = normalise.hide_paths(text, hide)
    text = _TEMPFILE_RE.sub("<tempfile>", text)
    text = _PREVIEW_RE.sub("dash-preview-<stamp>", text)
    text = _UID_DIR_RE.sub("/dash-<uid>/previews/", text)
    text = _DASH_RUN_RE.sub(r"/dash-<uid>/\1-<run>", text)
    text = _RUN_TIME_RE.sub("Render time: <seconds> seconds", text)
    return _DASH_TMP_RE.sub("dash_<tmp>", text)


def _file_record(path, name=None):
    """The digests of a file a step wrote (*name* its own name when *path*
    is a copy): a page's, or an app's text digest."""
    if not path or not os.path.exists(path):
        return None
    with open(path, encoding="utf-8", errors="replace") as fh:
        text = fh.read()
    if (name or path).endswith(".py"):
        # A generated app's text differs from run to run (it prints sets)
        # and ARCH-1 rewrites it: only that an app was written is recorded.
        # What an app draws is the drawn-model layer's record.
        return {"app": "written", "defines_make_document": "def make_document(" in text}
    return normalise.page_digests(text)


def unit_record(u, parsed, chunk_dir, hide):
    p = parsed.get(u["id"])
    if p is None:
        return {"unreported": True}
    rec = {"setup_rc": p["setup_rc"], "steps": []}
    if p.get("setup_rc"):
        rec["setup_out"] = norm_text(p.get("setup_out") or [], hide)
    for k in range(1, len(u["steps"]) + 1):
        s = p["steps"].get(k)
        if s is None:
            rec["steps"].append(None)
            continue
        stem = os.path.join(chunk_dir, "%s.%d" % (u["id"], k))
        one = {"rc": s["rc"], "out": norm_text(s["out"], hide), "r": norm_text(s["r"], hide)}
        if os.path.exists(stem + ".globals"):
            with open(stem + ".globals", encoding="utf-8", errors="replace") as fh:
                one["globals"] = normalise.digest(norm_text(fh.read().splitlines(), hide))
        written = None
        if os.path.exists(stem + ".file"):
            with open(stem + ".file", encoding="utf-8", errors="replace") as fh:
                written = fh.read().strip()
        got = _file_record(stem + ".page", written) if written else None
        if got:
            one["file"] = got
        rec["steps"].append(one)
    if u.get("alone"):
        pages = {}
        for path in sorted(glob.glob(os.path.join(chunk_dir, "*.html"))):
            pages[os.path.basename(path)] = _file_record(path)
        rec["pages"] = pages
    return rec


def run(units, run_dir, repo=REPO, jobs=3, timeout=900):
    """{unit id: record} of *units*, run from the tree at *repo*."""
    sys.path.insert(0, REPO)
    from scripts.corpus import datasets
    cache = datasets.cache_dir()
    os.makedirs(run_dir, exist_ok=True)
    pending = []
    for n, ch in enumerate(chunks(units), 1):
        d = os.path.join(run_dir, "c%d" % n)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "_arch_after.ado"), "w", encoding="utf-8") as fh:
            fh.write(AFTER_ADO)
        do = os.path.join(d, "arch.do")
        with open(do, "w", encoding="utf-8") as fh:
            fh.write(do_text(ch, os.path.abspath(d), repo, cache))
        pending.append((ch, d, do))
    out, active = {}, []
    while pending or active:
        while pending and len(active) < max(1, jobs):
            ch, d, do = pending.pop(0)
            p = subprocess.Popen(SLOT_CMD + [d, do], start_new_session=True,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            active.append((ch, d, p, time.monotonic()))
        time.sleep(0.2)
        still = []
        for ch, d, p, t0 in active:
            status = p.poll()
            if status is None and time.monotonic() - t0 <= timeout:
                still.append((ch, d, p, t0))
                continue
            if status is None:
                p.kill()
            log = os.path.join(d, "arch.log")
            text = ""
            if os.path.exists(log):
                with open(log, encoding="utf-8", errors="replace") as fh:
                    text = fh.read()
            parsed = parse_log(text)
            hide = hide_pairs(d, run_dir, repo, cache)
            for u in ch:
                out[u["id"]] = unit_record(u, parsed, d, hide)
        active = still
    return out


def hide_pairs(chunk_dir, run_dir, repo, cache):
    pairs = []
    for path, word in ((chunk_dir, "<chunk>"), (run_dir, "<run>"), (repo, "<repo>"),
                       (cache, "<cache>"), (inputs.STATA_DIR, "<stata>")):
        for p in {os.path.abspath(path).rstrip("/"), os.path.realpath(path).rstrip("/")}:
            pairs.append((p, word))
    return pairs
