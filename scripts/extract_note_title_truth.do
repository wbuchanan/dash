*! extract_note_title_truth.do -- D80 batch 14: twoway's notes for three
*! BUGS.md entries, their words, their count and the rc:
*!   bytitle "by(, title(T, position(13))) prints no note; twoway prints
*!           its clockdir note twice": position() and orientation() of
*!           by()'s own title(), subtitle(), note() and caption(), on two
*!           and five panels and a Total panel, beside the graph's own
*!           title() and a plot's note;
*!   orient  "title(, orientation(bogus)) prints only its tb_orientstyle
*!           note; twoway also notes the value in class anglestyle":
*!           orientation() on title(), subtitle(), note(), caption(), an
*!           edge title, xtitle(), ytitle() and text(), with a word neither
*!           class reads, a word or number anglestyle alone reads, and a
*!           number neither reads; on one graph and under by();
*!   order   "legend(order(1 x)) under by() prints dash's order() note;
*!           twoway prints none": order() with a word and with a number
*!           past the keys, in the graph's legend() and in by()'s own
*!           legend(), on one and two plots, under by() and without;
*!           and, run quietly (quietly|*), which stream its line takes.
*!
*! For each probe: the command, twoway's rc, its first error line when it
*! refuses, every "(note:" line it prints, in order, as printed (a
*! continuation line joined to the one before it), and every line it
*! prints ("lines": the order() note is not a "(note:" line).
*!
*! Output: test/fixtures/note_title_truth.json
*!
*!   DASH_REPO=<repo> <repo>/scripts/stata_slot.sh <scratch> <repo>/scripts/extract_note_title_truth.do
*!
*! The git commit is read from a file `shell' wrote, never with shell=True.
*! The trailing python: block never calls back into Stata.

clear all
set more off
set linesize 255
set graphics off
version 19
set scheme stcolor

local repo : environment DASH_REPO
if `"`macval(repo)'"' == "" local repo `"`c(pwd)'"'
mata: st_local("_zt_bad", strofreal(any(strpos(st_local("repo"), (char(34), char(36), char(39), char(96), char(10), char(13))))))
if `_zt_bad' {
    display as error "extract_note_title_truth.do: DASH_REPO may not hold a double quote, dollar sign, single quote, backtick or line break"
    exit 198
}
while strlen(`"`repo'"') > 1 & inlist(substr(`"`repo'"', -1, 1), "/", char(92)) {
    local repo = substr(`"`repo'"', 1, strlen(`"`repo'"') - 1)
}
capture confirm file `"`repo'/dash.ado"'
local _zt_rc = _rc
capture confirm file `"`repo'/test/run_all_cscripts.do"'
if `_zt_rc' | _rc {
    local _zt_show = substr(`"`repo'"', 1, 200)
    display as error `"extract_note_title_truth.do: `_zt_show' is not a dash tree; set DASH_REPO to the repository root"'
    exit 601
}
global ZT_REPO "`repo'"
global ZT_OUT "${ZT_REPO}/test/fixtures/note_title_truth.json"

local work "`c(tmpdir)'dash_note_title_probe"
capture mkdir "`work'"
global ZT_WORK "`work'"

quietly shell git -C "${ZT_REPO}" rev-parse HEAD > "${ZT_WORK}/git_head.txt"
global ZT_VERSION "`c(stata_version)'"
global ZT_BORN "`c(born_date)'"
global ZT_WHEN "`c(current_date)' `c(current_time)'"

* _zt_probe <section> <id> <command>: one twoway command and its log.
capture program drop _zt_probe
program define _zt_probe
    gettoken sec 0 : 0
    gettoken id 0 : 0
    local cmd `"`0'"'
    local n = ${ZT_N} + 1
    global ZT_N `n'
    global ZT_S_`n' "`sec'"
    global ZT_K_`n' "`id'"
    global ZT_C_`n' `"`cmd'"'
    capture graph drop _all
    quietly log using "${ZT_WORK}/p`n'.log", replace text name(zt)
    capture noisily twoway `cmd' name(zo, replace)
    global ZT_RC_`n' = _rc
    quietly log close zt
    capture graph drop _all
end
global ZT_N 0

* _zt_qprobe <section> <id> <command>: the same, run quietly, so only the
* lines Stata's error stream carries are logged.
capture program drop _zt_qprobe
program define _zt_qprobe
    gettoken sec 0 : 0
    gettoken id 0 : 0
    local cmd `"`0'"'
    local n = ${ZT_N} + 1
    global ZT_N `n'
    global ZT_S_`n' "`sec'"
    global ZT_K_`n' "`id'"
    global ZT_C_`n' `"quietly twoway `cmd'"'
    capture graph drop _all
    quietly log using "${ZT_WORK}/p`n'.log", replace text name(zt)
    capture noisily quietly twoway `cmd' name(zo, replace)
    global ZT_RC_`n' = _rc
    quietly log close zt
    capture graph drop _all
end

sysuse auto, clear

* ---- bytitle: by()'s own titles' position() and orientation().
foreach t in title subtitle note caption {
    local s = upper(substr("`t'", 1, 1))
    _zt_probe bytitle by2|`t'_pos scatter mpg weight, by(foreign, `t'(`s', position(13)))
    _zt_probe bytitle by2|`t'_orient scatter mpg weight, by(foreign, `t'(`s', orientation(bogus)))
}
_zt_probe bytitle by5|title_pos scatter mpg weight, by(rep78, title(T, position(13)))
_zt_probe bytitle by2_total|title_pos scatter mpg weight, by(foreign, total title(T, position(13)))
_zt_probe bytitle by1|title_pos scatter mpg weight if foreign, by(foreign, title(T, position(13)))
_zt_probe bytitle by2|title_pos_word scatter mpg weight, by(foreign, title(T, position(bogus)))
_zt_probe bytitle by2|title_pos_top scatter mpg weight, by(foreign, title(T, position(top)))
_zt_probe bytitle by2|title_pos_orient scatter mpg weight, by(foreign, title(T, position(13) orientation(bogus)))
_zt_probe bytitle by2|title_orient_h scatter mpg weight, by(foreign, title(T, orientation(h)))
_zt_probe bytitle by2|title_note_pos scatter mpg weight, by(foreign, title(T, position(13)) note(N, position(14)))
_zt_probe bytitle by2|note_bare_pos scatter mpg weight, by(foreign, note(, position(13)))
_zt_probe bytitle by2|title_pos_graph_title scatter mpg weight, by(foreign, title(T, position(13))) title(U, position(14))
_zt_probe bytitle by2|title_pos_lalign scatter mpg weight, by(foreign, title(T, position(13))) lalign(bogus)
_zt_probe bytitle by2|title_pos_legend_pos scatter mpg weight, by(foreign, title(T, position(13)) legend(position(14)))
_zt_probe bytitle by2|all_pos scatter mpg weight, by(foreign, title(T, position(13)) subtitle(S, position(14)) note(N, position(15)) caption(C, position(16)))
_zt_probe bytitle by2|all_orient scatter mpg weight, by(foreign, title(T, orientation(o1)) subtitle(S, orientation(o2)) note(N, orientation(o3)) caption(C, orientation(o4)))
_zt_probe bytitle by2|all_pos_orient scatter mpg weight, by(foreign, title(T, position(13) orientation(o1)) subtitle(S, position(14) orientation(o2)))
_zt_probe bytitle by2|orient_pos scatter mpg weight, by(foreign, title(T, orientation(bogus) position(13)))
_zt_probe bytitle by2|l1title_pos scatter mpg weight, by(foreign, l1title(L, position(13)))
_zt_probe bytitle by2|l1title_orient scatter mpg weight, by(foreign, l1title(L, orientation(bogus)))

* ---- orient: orientation() on the titles, the axis titles and text().
foreach w in bogus h 45 30 {
    _zt_probe orient one|title_`w' scatter mpg weight, title(T, orientation(`w'))
}
foreach t in subtitle note caption l1title t1title {
    _zt_probe orient one|`t'_bogus scatter mpg weight, `t'(S, orientation(bogus))
}
foreach t in xtitle ytitle {
    foreach w in bogus h 45 {
        _zt_probe orient one|`t'_`w' scatter mpg weight, `t'(A, orientation(`w'))
    }
}
foreach w in bogus h 45 {
    _zt_probe orient one|text_`w' scatter mpg weight, text(30 3000 "Q", orientation(`w'))
}
foreach w in 400 -30 {
    _zt_probe orient one|title_`w' scatter mpg weight, title(T, orientation(`w'))
}
_zt_probe orient one|all_pos scatter mpg weight, title(T, position(13)) subtitle(S, position(14)) note(N, position(15)) caption(C, position(16))
_zt_probe orient one|all_orient scatter mpg weight, title(T, orientation(o1)) subtitle(S, orientation(o2)) note(N, orientation(o3)) caption(C, orientation(o4))
_zt_probe orient by2|text_bogus scatter mpg weight, by(foreign) text(30 3000 "Q", orientation(bogus))
_zt_probe orient by2|l1title_bogus scatter mpg weight, by(foreign) l1title(L, orientation(bogus))
_zt_probe orient one|title_subtitle scatter mpg weight, title(T, orientation(bogus)) subtitle(S, orientation(other))
_zt_probe orient one|ytitle_two_y scatter mpg trunk weight, ytitle(A, orientation(bogus))
_zt_probe orient one|title_pos_orient scatter mpg weight, title(T, position(13) orientation(bogus))
_zt_probe orient by2|title_bogus scatter mpg weight, by(foreign) title(T, orientation(bogus))
_zt_probe orient by2|subtitle_bogus scatter mpg weight, by(foreign) subtitle(S, orientation(bogus))
_zt_probe orient by2|xtitle_bogus scatter mpg weight, by(foreign) xtitle(A, orientation(bogus))
_zt_probe orient by2|ytitle_bogus scatter mpg weight, by(foreign) ytitle(A, orientation(bogus))
_zt_probe orient by5|title_bogus scatter mpg weight, by(rep78) title(T, orientation(bogus))
_zt_probe orient by2|title_h scatter mpg weight, by(foreign) title(T, orientation(h))

* ---- order: a word and a number past the keys in order().
_zt_probe order one|word scatter mpg weight, legend(order(1 x))
_zt_probe order one|range scatter mpg weight, legend(order(1 5))
_zt_probe order two|word (scatter mpg weight) (scatter trunk weight), legend(order(1 x))
_zt_probe order two|range (scatter mpg weight) (scatter trunk weight), legend(order(1 5))
_zt_probe order two|word_first (scatter mpg weight) (scatter trunk weight), legend(order(x 1))
_zt_probe order two|off_word (scatter mpg weight) (scatter trunk weight), legend(off order(1 x))
_zt_probe order by2|word scatter mpg weight, by(foreign) legend(order(1 x))
_zt_probe order by2|range scatter mpg weight, by(foreign) legend(order(1 5))
_zt_probe order by2_two|word (scatter mpg weight) (scatter trunk weight), by(foreign) legend(order(1 x))
_zt_probe order by2_two|range (scatter mpg weight) (scatter trunk weight), by(foreign) legend(order(1 5))
_zt_probe order by2|by_word scatter mpg weight, by(foreign, legend(order(1 x)))
_zt_probe order by2|by_range scatter mpg weight, by(foreign, legend(order(1 5)))
_zt_probe order by2_two|by_word (scatter mpg weight) (scatter trunk weight), by(foreign, legend(order(1 x)))
_zt_probe order by2_two|by_range (scatter mpg weight) (scatter trunk weight), by(foreign, legend(order(1 5)))
_zt_probe order by2_two|by_word_on (scatter mpg weight) (scatter trunk weight), by(foreign, legend(on order(1 x)))
_zt_probe order by2_two|by_word_graph_on (scatter mpg weight) (scatter trunk weight), by(foreign) legend(on order(1 x))
_zt_probe order by5_two|word (scatter mpg weight) (scatter trunk weight), by(rep78) legend(order(1 x))
_zt_probe order by2_total|word scatter mpg weight, by(foreign, total) legend(order(1 x))
_zt_probe order by1|word scatter mpg weight if foreign, by(foreign) legend(order(1 x))
_zt_qprobe order quietly|word scatter mpg weight, legend(order(1 x))
_zt_qprobe order quietly|named scatter mpg weight, title(T, orientation(bogus))
_zt_probe order by2|probe scatter mpg weight, by(foreign) legend(position(13)) title(T, orientation(bogus)) legend(order(1 x))

capture graph drop _all

python:
import json
import os
from sfi import Macro


def G(k):
    return Macro.getGlobal(k)


def lines_of(path):
    """The log's lines, a continuation line ("> ...") joined to the one
    before it."""
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
    except OSError:
        return []
    return [ln.strip() for ln in text.replace("\n> ", "").splitlines()]


def first_error(lines):
    for s in lines:
        if not s or s.startswith(". ") or s.startswith("(note:"):
            continue
        if s.startswith("r(") or s.startswith("name:") or s.startswith("log"):
            continue
        return s
    return ""


def printed(lines):
    out = []
    for s in lines:
        if not s or s.startswith("name:") or s.startswith("log:") \
                or s.startswith("log type:") or s.startswith("opened on:") \
                or s.startswith("closed on:"):
            continue
        out.append(s)
    return out


work = G("ZT_WORK")
out = {"bytitle": {}, "orient": {}, "order": {}}
for q in range(1, int(G("ZT_N")) + 1):
    path = os.path.join(work, "p%d.log" % q)
    lines = lines_of(path)
    rc = int(G("ZT_RC_%d" % q))
    row = {"cmd": G("ZT_C_%d" % q).strip(), "rc": rc,
           "message": first_error(lines) if rc else "",
           "notes": [s for s in lines if s.startswith("(note:")],
           "lines": printed(lines)}
    out[G("ZT_S_%d" % q)][G("ZT_K_%d" % q)] = row
    try:
        os.remove(path)
    except OSError:
        pass
try:
    with open(os.path.join(work, "git_head.txt")) as fh:
        commit = fh.read().strip()
    os.remove(os.path.join(work, "git_head.txt"))
except OSError:
    commit = ""
out["_meta"] = {"stata_version": G("ZT_VERSION"), "born_date": G("ZT_BORN"),
                "dash_commit": commit, "extracted": G("ZT_WHEN"),
                "source": "scripts/extract_note_title_truth.do",
                "scheme": "stcolor",
                "keys": "<section>: <place>|<case>; place one (one plot), "
                        "two (two plots), by1 = by(foreign) if foreign, "
                        "by2 = by(foreign), by5 = by(rep78), by2_total = "
                        "by(foreign, total), by2_two and by5_two = two "
                        "plots under by(); bytitle: by()'s own titles; "
                        "orient: orientation() of the titles, axis "
                        "titles and text(); order: legend(order()) with "
                        "a word or a number past the keys (by_* in "
                        "by()'s own legend())",
                "notes": "notes: every (note: line twoway prints, in "
                         "order, as printed; lines: every line it "
                         "prints; message: the first error line when "
                         "rc is not 0"}
with open(G("ZT_OUT"), "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=1, sort_keys=True)
    fh.write("\n")
print("wrote", G("ZT_OUT"), sum(len(v) for k, v in out.items()
                                  if k != "_meta"), "probes")
end
