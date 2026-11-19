*! extract_wp51_truth.do -- WP-51 section 51-03 (NB-1, NB-2): the command
*! words Stata accepts, for test/fixtures/wp51_command_words_truth.json.
*!
*! WHY THIS EXISTS
*!
*! dash_magic.py rewrites the twoway commands of a notebook cell to dash
*! and runs graph export, combine, save and display as _dash_skip.  Its
*! word sets are written by hand from this fixture (index PD-51.3; shipped
*! code never reads a fixture), and test/test_dash_magic_rewrite.py holds
*! them to it.  For each candidate spelling this script records what
*! console Stata does with it on sysuse auto (and on a tsset copy for
*! tsline and tsrline): the return code, every line printed, and whether
*! the effect the spelling's group names was seen (index P4-3: rc 0 alone
*! never counts; `l' runs list):
*!   graph     a graph is in memory after the command (none was before)
*!   newgraph  a graph named Graph is in memory (g1 and g2 were before)
*!   file      the file the command names was written
*!   printed   a line printed is exactly the zz51 marker the command shows
*!             (program groups: zz51pg is defined after the command, and
*!             calling it prints zz51pg)
*!   hidden    no line printed is the marker
*!   silent    no line was printed, and g1 is still in memory
*!   did       the do-file zz51.do ran (it sets ZZ51_DID to 1)
*!   none      recorded only (effect null)
*!
*! The groups and their probes are those of section 51-03's "Stata truth"
*! table: every prefix of twoway and of graph, and of graph's export,
*! combine, save and display; scatter, line, tsline, tsrline and their
*! prefixes; capture, quietly and noisily (bare and with a colon); frame
*! and version prefixes; which on/off/status; program and program define;
*! capitalised forms; bare commands; by/bysort; do, run and include.
*!
*! How a probe runs.  A one-line command runs as `capture noisily <cmd>'.
*! A command of more than one line is written to <work>/p<k>.do and runs
*! as `capture include', as pystata runs a notebook cell (trial run M7);
*! not `capture noisily include', which prints the r() line of a failing
*! include, and make truth reads an r() line at a line start as a failed
*! script.  Its lines are then what its own noisily printed.  Every probe
*! runs at the do-file's top level, in one loop: a program defined by an
*! include inside a running program is not seen by program list or
*! program drop (measured 19nov2026).  For the program groups, zz51pg is
*! called once more, under the log, after the include.  graph export runs
*! without name(): under set graphics off, export's name(g1) gives
*! r(693) "could not find Graph window", so it exports the current graph.
*!
*! Output: test/fixtures/wp51_command_words_truth.json.  Each probe's cmd
*! holds the work folder as the literal <work>; in its lines the work
*! folder is written <work>, Stata's temporary folder <tmp>, a temporary
*! file's name <tempfile> and a date and time <when> (graph describe
*! prints them), so the file is the same on every machine and run.
*!
*! Run through the slot wrapper only:
*!
*!   DASH_REPO=<repo> sh <repo>/scripts/stata_slot.sh <scratch> <repo>/scripts/extract_wp51_truth.do
*!
*! The git commit is read from a file `shell' wrote, never with shell=True.

clear all
set more off
set linesize 200
set graphics off
global dash_nobrowser 1

* Root: DASH_REPO, else the current directory when it is a dash tree;
* never another checkout.
local repo : environment DASH_REPO
if `"`macval(repo)'"' == "" local repo `"`c(pwd)'"'
mata: st_local("_zz_bad", strofreal(any(strpos(st_local("repo"), (char(34), char(36), char(39), char(96), char(10), char(13))))))
if `_zz_bad' {
    display as error "extract_wp51_truth.do: DASH_REPO may not hold a double quote, dollar sign, single quote, backtick or line break"
    exit 198
}
while strlen(`"`repo'"') > 1 & inlist(substr(`"`repo'"', -1, 1), "/", char(92)) {
    local repo = substr(`"`repo'"', 1, strlen(`"`repo'"') - 1)
}
capture confirm file `"`repo'/dash.ado"'
local _zz_rc = _rc
capture confirm file `"`repo'/test/run_all_cscripts.do"'
if `_zz_rc' | _rc {
    local _zz_show = substr(`"`repo'"', 1, 200)
    display as error `"extract_wp51_truth.do: `_zz_show' is not a dash tree; set DASH_REPO to the repository root"'
    exit 601
}
global ZZ51_REPO "`repo'"
global ZZ51_OUT "${ZZ51_REPO}/test/fixtures/wp51_command_words_truth.json"

local work "`c(tmpdir)'dash_wp51_probe"
capture mkdir "`work'"
global ZZ51_WORK "`work'"
global ZZ51_TMP "`c(tmpdir)'"

set scheme stcolor

quietly shell git -C "${ZZ51_REPO}" rev-parse HEAD > "${ZZ51_WORK}/git_head.txt"
global ZZ51_VERSION "`c(stata_version)'"
global ZZ51_BORN "`c(born_date)'"
global ZZ51_WHEN "`c(current_date)' `c(current_time)'"

* The data the probes read: auto, and auto tsset on t = _n.
quietly sysuse auto, clear
tempfile zzauto zzts
quietly save "`zzauto'"
quietly gen t = _n
quietly tsset t
quietly save "`zzts'"
global ZZ51_D_auto "`zzauto'"
global ZZ51_D_ts "`zzts'"

* The do-file the do, run and include probes name.
tempname zzfh
file open `zzfh' using "${ZZ51_WORK}/zz51.do", write text replace
file write `zzfh' "global ZZ51_DID 1" _n
file close `zzfh'

* The probes, in the table's order.  Per probe k: ZZ51_KEY_k, ZZ51_GROUP_k,
* ZZ51_WORD_k, ZZ51_CMD_k (with <work>), ZZ51_DATA_k (auto|ts),
* ZZ51_EFF_k, ZZ51_PRE_k (g1g2|sort|empty), ZZ51_FILE_k (the file a
* file probe names, else empty), ZZ51_ML_k (1: the command has more than
* one line and runs from <work>/p<k>.do, written here; 2: the same, for
* a program group) and, for a one-line command, ZZ51_RUN_k (the command
* with the work folder).
python:
from sfi import Macro

work = Macro.getGlobal("ZZ51_WORK")
probes = []


def add(group, word, cmd, data="auto", effect="none", pre="", file=""):
    probes.append((group, word, cmd, data, effect, pre, file))


TW = ("t", "tw", "two", "twow", "twowa", "twoway")
GR = ("g", "gr", "gra", "grap", "graph")


def prefixes(word, shortest=1):
    return tuple(word[:n] for n in range(shortest, len(word) + 1))


for w in TW:
    add("twoway", w, "%s scatter mpg weight" % w, effect="graph")
for g in GR:
    for t in TW:
        add("graph_twoway", "%s %s" % (g, t),
            "%s %s scatter mpg weight" % (g, t), effect="graph")
for w in prefixes("scatter") + prefixes("line"):
    add("shortcut", w, "%s mpg weight" % w, effect="graph")
for w in prefixes("tsline"):
    add("shortcut_ts", w, "%s mpg" % w, data="ts", effect="graph")
for w in prefixes("tsrline"):
    add("shortcut_tsr", w, "%s mpg price" % w, data="ts", effect="graph")
for g in GR:
    for s in prefixes("export"):
        f = "<work>/p%d.png" % (len(probes) + 1)
        add("export", "%s %s" % (g, s),
            '%s %s "%s", replace' % (g, s, f), effect="file",
            pre="g1g2", file=f)
for g in GR:
    for s in prefixes("combine"):
        add("combine", "%s %s" % (g, s), "%s %s g1 g2" % (g, s),
            effect="newgraph", pre="g1g2")
for g in GR:
    for s in prefixes("save"):
        f = "<work>/p%d.gph" % (len(probes) + 1)
        add("save", "%s %s" % (g, s),
            '%s %s g1 "%s", replace' % (g, s, f), effect="file",
            pre="g1g2", file=f)
for g in GR:
    for s in prefixes("display"):
        add("display", "%s %s" % (g, s), "%s %s g1" % (g, s),
            effect="silent", pre="g1g2")
for w in prefixes("capture"):
    add("capture", w, '%s noisily display "zz51c"\n%s error 7' % (w, w),
        effect="printed")
    add("capture", w + ":", '%s: noisily display "zz51c"\n%s: error 7'
        % (w, w), effect="printed")
for w in prefixes("quietly"):
    add("quietly", w, '%s display "zz51q"' % w, effect="hidden")
    add("quietly", w + ":", '%s: display "zz51q"' % w, effect="hidden")
for w in prefixes("noisily"):
    add("noisily", w, 'quietly %s display "zz51n"' % w, effect="printed")
    add("noisily", w + ":", 'quietly %s: display "zz51n"' % w,
        effect="printed")
for w in prefixes("frame", 2) + ("frames",):
    add("frame", w, '%s default: display "zz51f"' % w, effect="printed")
add("frame", "frame_space", 'frame default : display "zz51f"',
    effect="printed")
for w in prefixes("version"):
    add("version", w, '%s 19: display "zz51v"' % w, effect="printed")
add("version", "version_19_5", 'version 19.5: display "zz51v"',
    effect="printed")
for w in ("on", "off", "status"):
    add("which", w, "which %s" % w)
for w in prefixes("program"):
    add("program", w, '%s zz51pg\n    display "zz51pg"\nend\nzz51pg' % w,
        effect="printed")
for w in prefixes("define"):
    add("program_define", w,
        'program %s zz51pg\n    display "zz51pg"\nend\nzz51pg' % w,
        effect="printed")
for w, cmd, data, effect, pre, f in (
        ("Twoway", "Twoway scatter mpg weight", "auto", "graph", "", ""),
        ("TWOWAY", "TWOWAY scatter mpg weight", "auto", "graph", "", ""),
        ("Tw", "Tw scatter mpg weight", "auto", "graph", "", ""),
        ("Scatter", "Scatter mpg weight", "auto", "graph", "", ""),
        ("SC", "SC mpg weight", "auto", "graph", "", ""),
        ("Line", "Line mpg weight", "auto", "graph", "", ""),
        ("Tsline", "Tsline mpg", "ts", "graph", "", ""),
        ("Graph_twoway", "Graph twoway scatter mpg weight", "auto", "graph",
         "", ""),
        ("graph_Twoway", "graph Twoway scatter mpg weight", "auto", "graph",
         "", ""),
        ("Graph_export", 'Graph export "<work>/c.png", replace', "auto",
         "file", "g1g2", "<work>/c.png"),
        ("Capture", 'Capture noisily display "zz51c"\nCapture error 7', "auto",
         "printed", "", ""),
        ("Quietly", 'Quietly display "zz51q"', "auto", "hidden", "", "")):
    add("case", w, cmd, data=data, effect=effect, pre=pre, file=f)
for w in ("twoway", "scatter", "sc", "line", "tsline"):
    add("bare", w, w, data="ts" if w == "tsline" else "auto")
add("by", "by", "by foreign: twoway scatter mpg weight", pre="sort")
add("by", "bysort", "bysort foreign: scatter mpg weight")
for w in ("do", "r", "ru", "run") + prefixes("include"):
    add("do", w, '%s "<work>/zz51.do"' % w, effect="did")

Macro.setGlobal("ZZ51_N", str(len(probes)))
for k, (group, word, cmd, data, effect, pre, f) in enumerate(probes, 1):
    key = "%s.%s" % (group, word.replace(" ", "_").replace(":", "_colon"))
    Macro.setGlobal("ZZ51_KEY_%d" % k, key)
    Macro.setGlobal("ZZ51_GROUP_%d" % k, group)
    Macro.setGlobal("ZZ51_WORD_%d" % k, word)
    Macro.setGlobal("ZZ51_CMD_%d" % k, cmd)
    Macro.setGlobal("ZZ51_DATA_%d" % k, data)
    Macro.setGlobal("ZZ51_EFF_%d" % k, effect)
    Macro.setGlobal("ZZ51_PRE_%d" % k, pre)
    Macro.setGlobal("ZZ51_FILE_%d" % k, f.replace("<work>", work))
    run = cmd.replace("<work>", work)
    if "\n" in cmd:
        Macro.setGlobal("ZZ51_ML_%d" % k,
                        "2" if group.startswith("program") else "1")
        with open("%s/p%d.do" % (work, k), "w", encoding="utf-8") as fh:
            fh.write(run + "\n")
    else:
        Macro.setGlobal("ZZ51_ML_%d" % k, "0")
        Macro.setGlobal("ZZ51_RUN_%d" % k, run)
print("extract_wp51_truth.do:", len(probes), "probes")
end

* _zz51_pre k: load probe k's data, with no graph in memory (P4-3), the
* do-file flag cleared, its file erased, and g1 and g2 drawn or the data
* sorted when it asks.
capture program drop _zz51_pre
program define _zz51_pre
    args k
    local d "${ZZ51_DATA_`k'}"
    quietly use "${ZZ51_D_`d'}", clear
    capture graph drop _all
    global ZZ51_DID
    local f "${ZZ51_FILE_`k'}"
    if `"`f'"' != "" capture erase `"`f'"'
    if "${ZZ51_PRE_`k'}" == "g1g2" {
        quietly twoway scatter mpg weight, name(g1)
        quietly twoway scatter price weight, name(g2)
    }
    if "${ZZ51_PRE_`k'}" == "sort" quietly sort foreign
end

* _zz51_post k rc: record what probe k left: its rc, the graphs in memory
* (ZZ51_GL_k), whether its file exists (ZZ51_FX_k) and whether zz51.do
* ran (ZZ51_DX_k); then drop every graph.
capture program drop _zz51_post
program define _zz51_post
    args k rc
    global ZZ51_RC_`k' `rc'
    capture quietly graph dir, memory
    global ZZ51_GL_`k' "`r(list)'"
    local f "${ZZ51_FILE_`k'}"
    local fx 0
    if `"`f'"' != "" {
        capture confirm file `"`f'"'
        local fx = (_rc == 0)
        capture erase `"`f'"'
    }
    global ZZ51_FX_`k' `fx'
    global ZZ51_DX_`k' = ("${ZZ51_DID}" == "1")
    capture graph drop _all
    display as text "ZZ51 ${ZZ51_KEY_`k'}: rc `rc'"
end

* The probes, at the top level (see "How a probe runs").  ZZ51_PX_k: 1
* when zz51pg is defined after the probe.
forvalues k = 1/$ZZ51_N {
    capture program drop zz51pg
    _zz51_pre `k'
    if ${ZZ51_ML_`k'} == 2 {
        capture include "${ZZ51_WORK}/p`k'.do"
        local rc = _rc
        quietly log using "${ZZ51_WORK}/p`k'.log", text replace name(zz51p) nomsg
        capture noisily zz51pg
        capture quietly log close zz51p
    }
    else {
        quietly log using "${ZZ51_WORK}/p`k'.log", text replace name(zz51p) nomsg
        if ${ZZ51_ML_`k'} == 1 {
            capture include "${ZZ51_WORK}/p`k'.do"
        }
        else {
            capture noisily ${ZZ51_RUN_`k'}
        }
        local rc = _rc
        capture quietly log close zz51p
    }
    capture program list zz51pg
    global ZZ51_PX_`k' = (_rc == 0)
    capture program drop zz51pg
    _zz51_post `k' `rc'
}
global ZZ51_DID

python:
import json, os, re
from sfi import Macro


def G(k):
    return Macro.getGlobal(k)


work = G("ZZ51_WORK")
tmp = G("ZZ51_TMP")
_WHEN = re.compile(r"\b\d{1,2} [A-Z][a-z]{2} \d{4} \d\d:\d\d(?::\d\d)?")
_TEMPFILE = re.compile(r"\bSt\d+_\w+\.\d+")


def lines(k):
    """Every line the command printed, in order (an echoed ". cmd" line
    is left out), with the work folder written <work>, Stata's temporary
    folder <tmp>, a temporary file <tempfile> and a time <when>."""
    try:
        with open(os.path.join(work, "p%d.log" % k), encoding="utf-8",
                  errors="replace") as fh:
            text = fh.read()
    except OSError:
        return []
    text = text.replace("\n> ", "").replace(work, "<work>")
    text = text.replace(tmp, "<tmp>/")
    text = _TEMPFILE.sub("<tempfile>", _WHEN.sub("<when>", text))
    return [ln.rstrip() for ln in text.splitlines()
            if ln.strip() and not ln.startswith(". ")]


def effect(k, kind, cmd, out):
    gl = G("ZZ51_GL_%d" % k).split()
    if kind == "none":
        return None
    if kind == "graph":
        return bool(gl)
    if kind == "newgraph":
        return "Graph" in gl
    if kind == "file":
        return G("ZZ51_FX_%d" % k) == "1"
    if kind == "did":
        return G("ZZ51_DX_%d" % k) == "1"
    if kind == "silent":
        return not out and "g1" in gl
    marker = re.search(r'"(zz51[a-z]+)"', cmd).group(1)
    seen = any(ln.strip() == marker for ln in out)
    if kind == "hidden":
        return not seen
    if marker == "zz51pg":
        return seen and G("ZZ51_PX_%d" % k) == "1"
    return seen


out = {}
for k in range(1, int(G("ZZ51_N")) + 1):
    cmd = G("ZZ51_CMD_%d" % k)
    got = lines(k)
    out[G("ZZ51_KEY_%d" % k)] = {
        "group": G("ZZ51_GROUP_%d" % k), "word": G("ZZ51_WORD_%d" % k),
        "cmd": cmd, "rc": int(G("ZZ51_RC_%d" % k)), "lines": got,
        "effect": effect(k, G("ZZ51_EFF_%d" % k), cmd, got)}
    for ext in (".log", ".do"):
        try:
            os.remove(os.path.join(work, "p%d%s" % (k, ext)))
        except OSError:
            pass
try:
    with open(os.path.join(work, "git_head.txt")) as fh:
        commit = fh.read().strip()
except OSError:
    commit = ""
out["_meta"] = {"stata_version": G("ZZ51_VERSION"), "born_date": G("ZZ51_BORN"),
                "dash_commit": commit, "extracted": G("ZZ51_WHEN"),
                "source": "scripts/extract_wp51_truth.do"}
with open(G("ZZ51_OUT"), "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=1, sort_keys=True)
    fh.write("\n")
for name in ("git_head.txt", "zz51.do"):
    try:
        os.remove(os.path.join(work, name))
    except OSError:
        pass
print("wrote", G("ZZ51_OUT"), len(out) - 1, "probes")
end
