*! extract_cmd_only_truth.do
*! Measure, BY PROBING STATA ITSELF, which options of the commands histogram,
*! kdensity, lowess and lpoly the twoway plot type of the same name refuses
*! (WP-54, trial T-54.1).  An option the command takes and twoway's type
*! refuses is "command-only": typed after -dash histogram- it asks for the
*! command's picture, not twoway's.
*!
*!   -> test/fixtures/cmd_only_options_truth.json
*!
*! Candidates, per command: every option name of the command's own -syntax-
*! lines and of the names it hands to _get_gropts (read from the ado-file
*! found with -findfile-), every {opt}/{opth}/{cmdab:} name of its help
*! file, and twoway's option names from
*! test/fixtures/unknown_option_truth.json.
*!
*! Each candidate is run on the command and on -twoway <type>- with the same
*! value.  A probe records the return code, the first line Stata printed
*! and, when a graph was drawn, whether its SVG differs from the plain
*! command's.  For the command's own options every shorter spelling is run
*! as well: the minimum spelling is the shortest one from which every
*! longer spelling is taken with the effect of the full name.
*!
*! Run from a scratch directory:
*!
*!   printf 'global dash_nobrowser 1\nadopath ++ "<repo>"\ndo "<repo>/scripts/extract_cmd_only_truth.do"\n' > <dir>/run.do
*!   sh <repo>/scripts/stata_slot.sh <dir> <dir>/run.do
*!
*! No persistent setting is changed.
*! ---------------------------------------------------------------------------

version 19
clear all
set more off
set linesize 255
set graphics off

local repo : environment DASH_REPO
if `"`macval(repo)'"' == "" {
    capture findfile dash.ado
    if _rc {
        display as error "extract_cmd_only_truth.do: set DASH_REPO, or put the repository on the ado-path"
        exit 601
    }
    mata: st_local("repo", pathgetparent(st_global("r(fn)")))
}
while strlen(`"`repo'"') > 1 & inlist(substr(`"`repo'"', -1, 1), "/", char(92)) {
    local repo = substr(`"`repo'"', 1, strlen(`"`repo'"') - 1)
}
capture confirm file `"`repo'/test/run_all_cscripts.do"'
if _rc {
    display as error "extract_cmd_only_truth.do: `repo' is not a dash tree"
    exit 601
}
global CX_REPO `"`repo'"'
global CX_WORK `"`c(pwd)'"'
global CX_WHEN = c(current_date) + " " + c(current_time)
global CX_BORN = c(born_date)
global CX_VER  = c(stata_version)
quietly shell git -C "${CX_REPO}" rev-parse HEAD > "${CX_WORK}/git_head.txt"
capture mkdir "${CX_WORK}/svgo"

foreach c in histogram kdensity lowess lpoly {
    capture findfile `c'.ado
    global CX_ADO_`c' `"`r(fn)'"'
    capture findfile `c'.sthlp
    if _rc global CX_HLP_`c' ""
    else global CX_HLP_`c' `"`r(fn)'"'
}

python:
import json, os, re
from sfi import Macro

WORK = Macro.getGlobal("CX_WORK")
REPO = Macro.getGlobal("CX_REPO")
CMDS = {"histogram": "mpg", "kdensity": "mpg", "lowess": "mpg weight", "lpoly": "mpg weight"}

# A value for each option that needs one.  A name not listed is tried bare
# and then with each of GUESS.
VALUE = {
    "bin": "(5)", "bins": "(5)", "start": "(10)", "width": "(2)", "barwidth": "(1)",
    "bwidth": "(2)", "pwidth": "(2)", "n": "(20)", "at": "(weight)", "kernel": "(gaussian)",
    "student": "(5)", "degree": "(1)", "level": "(90)", "var": "(1)", "se": "(cx_se)",
    "normopts": "(lcolor(red))", "kdenopts": "(lcolor(red))", "stopts": "(lcolor(red))",
    "addlabopts": "(mlabcolor(red))", "lineopts": "(lcolor(red))", "ciopts": "(color(red))",
    "rlopts": "(lcolor(red))", "plotopts": "(mcolor(red))",
    "plot": "(scatter mpg weight)", "addplot": "(scatter mpg weight)",
    "by": "(foreign)", "scheme": "(s2color)", "range": "(10 40)", "area": "(2)",
}
GENERATE = {"histogram": "(cx_a cx_b)", "kdensity": "(cx_a cx_b)", "lowess": "(cx_a)", "lpoly": "(cx_a cx_b)"}
GUESS = ["", "(1)", "(mpg)", '("t")', "(red)"]
# Marker, line and text options every twoway plot may meet: the commands
# lowess and lpoly draw a scatter under the smooth, twoway's types do not.
LOOK = ["msymbol(oh)", "mcolor(red)", "msize(large)", "mfcolor(red)", "mlcolor(red)", "mlwidth(thick)",
        "mlabel(make)", "lcolor(red)", "lwidth(thick)", "lpattern(dash)", "lstyle(grid)", "connect(l)",
        "cmissing(n)", "recast(line)", "pstyle(p2)", "color(red)", "sort", 'title("t")', 'subtitle("t")',
        'note("t")', 'caption("t")', "legend(off)", 'xtitle("t")', 'ytitle("t")', "xlabel(#3)", "ylabel(#3)",
        "xscale(log)", "yscale(log)", 'name(cxn, replace)', "nodraw", "scheme(s2color)", "xsize(4)", "ysize(3)",
        "scale(1.2)", "aspectratio(1)", "yline(20)", "xline(20)", 'text(20 20 "t")', "jitter(2)",
        "yaxis(2)", "xaxis(2)", 'yvarlabel("t")', 'legend(label(1 "t"))', "plotregion(margin(zero))",
        "graphregion(color(red))", "horizontal", "vertical", "barwidth(1)", "bcolor(red)", "fcolor(red)",
        "fintensity(50)", "lalign(inside)", "gap(10)", "base(1)", "range(15 30)", "area(2)", "n(20)",
        "level(90)", "at(weight)", "clcolor(red)", "clwidth(thick)", "ciplot(rline)", "fitplot(connected)"]


def own_names(cmd):
    """(name, declared minimum) of the options in the ado-file's syntax and
    _get_gropts lines."""
    text = open(Macro.getGlobal("CX_ADO_" + cmd), errors="replace").read()
    text = re.sub(r"/\*.*?\*/", " ", text, flags=re.S)
    text = re.sub(r"///[^\n]*\n", " ", text)
    out = {}
    first = True
    for m in re.finditer(r"^[ \t]*syntax[^\n]*", text, re.M):
        line = m.group(0)
        if "varname" not in line and "varlist" not in line:
            continue
        if "," not in line:
            continue
        body = line.split(",", 1)[1]
        for tok in re.findall(r"[A-Za-z_][A-Za-z_0-9]*(?=\(|[ \t\]]|$)", re.sub(r"\([^()]*\)", "()", body)):
            if tok in ("passthru", "string", "real", "integer", "int", "varname", "cilevel", "asis", "numlist"):
                continue
            if tok.startswith("no") and len(tok) > 2 and tok[2].isupper():
                name = tok.lower()
                mn = "no" + "".join(ch for ch in tok[2:] if ch.isupper()).lower()
            else:
                name = tok.lower()
                up = re.match(r"[A-Z_0-9]*", tok).group(0)
                mn = up.lower() if up else name
            out.setdefault(name, mn)
    for m in re.finditer(r"getallowed\(([^)]*)\)", text):
        for tok in m.group(1).split():
            up = re.match(r"[A-Z_0-9]*", tok).group(0)
            out.setdefault(tok.lower(), up.lower() if up else tok.lower())
    return out


def help_names(cmd):
    fn = Macro.getGlobal("CX_HLP_" + cmd)
    if not fn:
        return []
    text = open(fn, errors="replace").read()
    names = set()
    for m in re.finditer(r"\{opth? ([a-z_0-9:]+)", text):
        names.add(m.group(1).replace(":", ""))
    for m in re.finditer(r"\{cmdab:([a-z_0-9:]+)\}", text):
        names.add(m.group(1).replace(":", ""))
    return sorted(names)


tw = json.load(open(os.path.join(REPO, "test", "fixtures", "unknown_option_truth.json")))["probes"]
probes = []      # {id, cmd, side, name, spelled, form, line}
cands = {}


def add(cmd, side, name, spelled, form, kind):
    base = cmd if side == "command" else "twoway " + cmd
    line = "%s %s, %s%s" % (base, CMDS[cmd], spelled, form)
    pid = "p%05d" % len(probes)
    probes.append({"id": pid, "cmd": cmd, "side": side, "name": name, "spelled": spelled,
                   "form": form, "kind": kind, "line": line})


for cmd in CMDS:
    own = own_names(cmd)
    hlp = [n for n in help_names(cmd) if n not in own]
    cands[cmd] = {"own": own, "help": hlp}
    for side in ("command", "twoway"):
        base = cmd if side == "command" else "twoway " + cmd
        probes.append({"id": "p%05d" % len(probes), "cmd": cmd, "side": side, "name": "", "spelled": "",
                       "form": "", "kind": "plain", "line": "%s %s" % (base, CMDS[cmd])})
    for name in list(own) + hlp:
        if name == "generate":
            forms = [GENERATE[cmd]]
        elif name in VALUE:
            forms = [VALUE[name], ""]
        else:
            forms = GUESS
        for side in ("command", "twoway"):
            for form in forms:
                add(cmd, side, name, name, form, "full")
            if name in own:
                lo = 3 if name.startswith("no") and own[name].startswith("no") else 1
                for k in range(lo, len(name)):
                    for form in forms[:2] if name not in VALUE and name != "generate" else forms[:1]:
                        add(cmd, side, name, name[:k], form, "prefix")
    seen = set(own) | set(hlp)
    for name in sorted(tw):
        if name in seen:
            continue
        seen.add(name)
        opt = tw[name]["option"]
        form = opt[len(name):] if opt.startswith(name) else ""
        for side in ("command", "twoway"):
            add(cmd, side, name, name, form, "twoway_name")
    for opt in LOOK:
        name = opt.split("(", 1)[0]
        if name in seen:
            continue
        seen.add(name)
        for side in ("command", "twoway"):
            add(cmd, side, name, name, opt[len(name):], "twoway_name")

with open(os.path.join(WORK, "cmdonly_probes.json"), "w") as f:
    json.dump({"probes": probes, "cands": cands}, f)
with open(os.path.join(WORK, "cmdonly_probes.do"), "w") as f:
    for i, p in enumerate(probes):
        if i % 200 == 0:
            f.write('display "##PROGRESS %d of %d"\n' % (i, len(probes)))
        f.write("capture drop cx_*\ncapture graph drop _all\n")
        f.write('display "##P %s"\n' % p["id"])
        f.write("capture noisily %s\n" % p["line"])
        f.write('display "##RC " _rc\n')
        f.write('capture graph export "svgo/%s.svg", replace\n' % p["id"])
print("CX probes written:", len(probes))
end

sysuse auto, clear
capture log close cxo
log using "${CX_WORK}/cmdonly_probes.log", text replace name(cxo)
do "${CX_WORK}/cmdonly_probes.do"
log close cxo

python:
import json, os, re
from sfi import Macro

WORK = Macro.getGlobal("CX_WORK")
REPO = Macro.getGlobal("CX_REPO")
spec = json.load(open(os.path.join(WORK, "cmdonly_probes.json")))
probes = {p["id"]: p for p in spec["probes"]}

res = {}
cur = None
for line in open(os.path.join(WORK, "cmdonly_probes.log"), errors="replace"):
    line = line.rstrip("\n")
    if line.startswith("##P "):
        cur = line[4:].strip()
        res[cur] = {"rc": None, "out": []}
    elif line.startswith("##RC "):
        if cur:
            res[cur]["rc"] = int(line[5:].strip())
        cur = None
    elif cur and line.strip() and not line.startswith((". ", "> ", "##")):
        res[cur]["out"].append(line.strip())


def svg(pid):
    fn = os.path.join(WORK, "svgo", pid + ".svg")
    if not os.path.exists(fn):
        return None
    t = open(fn, errors="replace").read()
    t = re.sub(r'id="[^"]*"', "", t)
    t = re.sub(r"url\(#[^)]*\)", "", t)
    t = re.sub(r"<!--.*?-->", "", t, flags=re.S)
    return t


plain = {}
for p in spec["probes"]:
    if p["kind"] == "plain":
        plain[(p["cmd"], p["side"])] = svg(p["id"])


def row(p):
    r = res.get(p["id"], {"rc": None, "out": []})
    s = svg(p["id"]) if r["rc"] == 0 else None
    eff = None
    if r["rc"] == 0:
        eff = "no graph" if s is None else ("differs" if s != plain[(p["cmd"], p["side"])] else "same")
    return {"rc": r["rc"], "first_line": r["out"][0] if r["out"] else "", "effect": eff, "svg": s}


out = {"_meta": {
    "source": "scripts/extract_cmd_only_truth.do",
    "extracted": Macro.getGlobal("CX_WHEN"),
    "stata_version": Macro.getGlobal("CX_VER"),
    "born_date": Macro.getGlobal("CX_BORN"),
    "dash_commit": open(os.path.join(WORK, "git_head.txt")).read().strip(),
    "data": "sysuse auto",
    "classes": "command_only: the command takes it, twoway's type refuses it; shared: both take it; "
               "twoway_only: twoway's type takes it, the command refuses it; refused_by_both",
    "effect": "same | differs | no graph: the SVG of the accepted spelling against the plain command's",
}}
for cmd, c in spec["cands"].items():
    rows = []
    names = []
    for p in spec["probes"]:
        if p["cmd"] == cmd and p["kind"] != "plain" and p["name"] not in names:
            names.append(p["name"])
    for name in names:
        mine = [p for p in spec["probes"] if p["cmd"] == cmd and p["name"] == name]
        best = {}
        for side in ("command", "twoway"):
            full = [(p, row(p)) for p in mine if p["side"] == side and p["kind"] in ("full", "twoway_name")]
            ok = [x for x in full if x[1]["rc"] == 0]
            best[side] = ok[0] if ok else full[0]
        a, b = best["command"][1], best["twoway"][1]
        cls = (("shared" if b["rc"] == 0 else "command_only") if a["rc"] == 0
               else ("twoway_only" if b["rc"] == 0 else "refused_by_both"))
        r = {"name": name,
             "source": "syntax" if name in c["own"] else ("help" if name in c["help"] else "twoway option"),
             "class": cls,
             "command": {"typed": best["command"][0]["line"], "rc": a["rc"], "first_line": a["first_line"], "effect": a["effect"]},
             "twoway": {"typed": best["twoway"][0]["line"], "rc": b["rc"], "first_line": b["first_line"], "effect": b["effect"]},
             "takes_value": best["command"][0]["form"] != "" if a["rc"] == 0 else None}
        if name in c["own"]:
            r["declared_min"] = c["own"][name]
            for side in ("command", "twoway"):
                if best[side][1]["rc"] != 0:
                    continue
                form = best[side][0]["form"]
                full_svg = best[side][1]["svg"]
                sp = {}
                for p in mine:
                    if p["side"] == side and p["kind"] == "prefix" and p["form"] == form:
                        x = row(p)
                        sp[p["spelled"]] = {"rc": x["rc"], "as_full": x["rc"] == 0 and x["svg"] == full_svg,
                                            "first_line": x["first_line"]}
                mn = name
                for k in range(len(name) - 1, 0, -1):
                    s = sp.get(name[:k])
                    if s is None or not s["as_full"]:
                        break
                    mn = name[:k]
                r[side]["min"] = mn
                r[side]["clashes"] = [k for k, v in sp.items() if v["rc"] == 0 and not v["as_full"]]
                r[side]["spellings_rc"] = {k: v["rc"] for k, v in sp.items()}
        rows.append(r)
    out[cmd] = {"plain": {"command": "%s" % [p["line"] for p in spec["probes"] if p["cmd"] == cmd and p["kind"] == "plain"][0],
                          "twoway": "%s" % [p["line"] for p in spec["probes"] if p["cmd"] == cmd and p["kind"] == "plain"][1]},
                "command_only": sorted(r["name"] for r in rows if r["class"] == "command_only"),
                "options": rows}
    print("CX", cmd, "command_only:", " ".join(out[cmd]["command_only"]))

with open(os.path.join(REPO, "test", "fixtures", "cmd_only_options_truth.json"), "w") as f:
    json.dump(out, f, indent=1, sort_keys=True)
    f.write("\n")
print("CX wrote test/fixtures/cmd_only_options_truth.json")
end
