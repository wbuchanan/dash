"""Read the logs of scripts/extract_tsst_truth.do and write the fixtures.

    <python> scripts/tsst_truth.py <working directory> [--no-write]
    <python> scripts/tsst_truth.py <working directory> --prefix mvqc

With --prefix <name> the logs read are <name>_<parts>.log and the cases
are written to test/fixtures/<name>_cases_truth.json (the measuring
script of another work package: mvqc is scripts/extract_mvqc_truth.do).

The working directory holds tsst_<parts>.log (one a run), svg/ and num/.
A case met in several logs is taken from the log written last.  Written:

    test/fixtures/tsst_cases_truth.json    every case of parts S, B, E, W, I
    test/fixtures/tsst_numbers_truth.json  part N's tables (%21x text) and
                                           part Z's lines

and a summary on standard output.
"""
import csv
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import svg_truth  # noqa: E402

FIX = os.path.join(os.path.dirname(HERE), "test", "fixtures")
#: The data each measuring script runs on.
DATA = {"tsst": "sysuse gnp96, uslifeexp, xtline1, cancer, auto; twelve typed rows (pkexamine); nothing fetched",
        "mvqc": "sysuse auto; typed and seeded rows (control charts, meta-analysis); nothing fetched"}


def sections(path):
    """{id: [lines]} between ##P and ##END, with a wrapped ## line joined."""
    out, cur, zone = {}, None, None
    for l in open(path, errors="replace"):
        l = l.rstrip("\n")
        if l.startswith("##P "):
            cur = out.setdefault(l[4:].strip(), [])
            del cur[:]
            zone = None
            continue
        if cur is None:
            continue
        if l.startswith("##END"):
            cur = None
            continue
        if l.startswith("##"):
            cur.append(l)
            zone = "free" if l.startswith(("##RUN", "##GPD")) else "mark"
            continue
        if zone == "mark" and l.startswith("> "):
            cur[-1] += l[2:]
            continue
        if l.startswith((". ", "> ")) or l == ".":
            if zone == "mark":
                zone = None
            continue
        if zone == "mark" and l:
            cur[-1] += l
        elif zone == "free":
            cur.append(l)
    return out


def state(ls, tag):
    d = {}
    for l in ls:
        if l.startswith("##ST %s " % tag):
            for part in l[len("##ST %s " % tag):].split(" | "):
                k, _, v = part.partition("=")
                d[k.strip()] = v.strip()
        elif l.startswith("##SV %s" % tag):
            d["vars"] = l[len("##SV %s" % tag):].split()
    d.setdefault("vars", [])
    return d


def parse(cid, ls, work):
    out = {"typed": "", "data": "", "rc": None, "seconds": None, "printed": [], "r": {"scalars": [], "macros": {}, "matrices": {}},
           "graphs": {}, "sersets": {}}
    run, g, plot = False, None, None
    for l in ls:
        if l.startswith("##L "):
            out["typed"] = l[4:]
        elif l.startswith("##D "):
            out["data"] = l[4:]
        elif l.startswith("##SETUPRC "):
            out["setup_rc"] = int(l.split()[1])
        elif l.startswith("##RUN"):
            run = True
        elif l.startswith("##RC "):
            out["rc"], run = int(l[5:]), False
        elif run and not l.startswith("##"):
            if l.strip():
                out["printed"].append(l.rstrip())
        elif l.startswith("##TIME "):
            out["seconds"] = float(l.split()[1])
        elif l.startswith("##RS "):
            out["r"]["scalars"].append(l.split()[1])
        elif l.startswith("##RM "):
            p = l[5:].split(" ", 1)
            out["r"]["macros"][p[0]] = p[1] if len(p) > 1 else ""
        elif l.startswith("##RX "):
            p = l.split()
            out["r"]["matrices"][p[1]] = [int(p[2]), int(p[3])]
        elif l.startswith("##G "):
            p = [x.strip() for x in l[4:].split("|")]
            out["graphs"][p[0]] = {"family": p[1], "n": int(p[2]) if p[2].isdigit() else 0, "command": "", "titles": {},
                                   "axis_titles": {}, "plots": []}
        elif l.startswith("##GC "):
            p = l[5:].split(" ", 1)
            if p[0] in out["graphs"]:
                out["graphs"][p[0]]["command"] = p[1] if len(p) > 1 else ""
        elif l.startswith(("##GT ", "##GA ")):
            p = l[5:].split(" ", 3)
            if p[0] in out["graphs"]:
                key = "titles" if l.startswith("##GT") else "axis_titles"
                out["graphs"][p[0]][key].setdefault(p[1], []).append(p[3] if len(p) > 3 else "")
        elif l.startswith("##GP "):
            p = l[5:].split()
            if p[0] in out["graphs"]:
                d = dict(x.split("=", 1) for x in p[2:] if "=" in x)
                out["graphs"][p[0]]["plots"].append({"type": d.get("type", ""), "serset": d.get("serset", "")})
        elif l.startswith("##GK "):
            p = l[5:].split()
            if p[0] in out["graphs"]:
                d = dict(x.split("=", 1) for x in p[2:] if "=" in x)
                k = int(p[1]) - 1
                if k < len(out["graphs"][p[0]]["plots"]):
                    out["graphs"][p[0]]["plots"][k].update(d)
        elif l.startswith("##GX "):
            p = l[5:].split(" ", 1)
            if p[0] in out["graphs"]:
                out["graphs"][p[0]]["scales"] = p[1] if len(p) > 1 else ""
        elif l.startswith("##SS "):
            p = l[5:].split(" ", 4)
            out["sersets"].setdefault(p[0], {"vars": [], "n": None})["vars"].append(
                {"name": p[1], "type": p[2], "label": p[4] if len(p) > 4 else ""})
        elif l.startswith("##SN "):
            p = l.split()
            out["sersets"].setdefault(p[1], {"vars": [], "n": None})["n"] = int(p[2])
    b, a = state(ls, "before"), state(ls, "after")
    out["changed"] = {
        "vars_added": [v for v in a["vars"] if v not in b["vars"]],
        "vars_dropped": [v for v in b["vars"] if v not in a["vars"]],
        "N": [b.get("N"), a.get("N")] if b.get("N") != a.get("N") else None,
        "sort": [b.get("sort"), a.get("sort")] if b.get("sort") != a.get("sort") else None,
        "data": b.get("sig") != a.get("sig"),
    }
    out["texts"] = {}
    for fn in sorted(glob.glob(os.path.join(work, "svg", cid + "__*.svg"))):
        try:
            out["texts"][os.path.basename(fn)[len(cid) + 2:-4]] = svg_truth.svg_texts(fn)
        except Exception as e:  # an SVG Stata did not finish
            out["texts"][os.path.basename(fn)] = ["unreadable: %s" % e]
    return out


def read_csv(fn):
    with open(fn, newline="") as f:
        rows = list(csv.reader(f))
    if not rows:
        return {}
    return {h: [r[i] if i < len(r) else "" for r in rows[1:]] for i, h in enumerate(rows[0])}


def shape(c):
    """One line that says what a case drew."""
    gs = []
    for nm, g in sorted(c["graphs"].items()):
        if g["family"] == "twoway":
            ty = [p["type"] + ("/" + p["connect"] if p.get("connect") not in (None, "", "direct", "none") else "") for p in g["plots"]]
            gs.append("%s[%s]" % (nm, " ".join(ty)))
        else:
            gs.append("%s<%s %d>" % (nm, g["family"], g["n"]))
    return "; ".join(gs)


def main(argv):
    work = argv[1]
    write = "--no-write" not in argv
    prefix = argv[argv.index("--prefix") + 1] if "--prefix" in argv else "tsst"
    logs = sorted(glob.glob(os.path.join(work, prefix + "_*.log")), key=os.path.getmtime)
    cases, meta, zlines, nlines = {}, "", [], []
    for lg in logs:
        for cid, ls in sections(lg).items():
            cases[cid] = parse(cid, ls, work)
        for l in open(lg, errors="replace"):
            if l.startswith("##META "):
                meta = l[7:].strip()
            elif l.startswith("##Z "):
                zlines.append(l[4:].strip())
            elif l.startswith(("##NR ", "##NG ")):
                nlines.append(l[2:].strip())
    head = ""
    hf = os.path.join(work, "git_head.txt")
    if os.path.exists(hf):
        head = open(hf).read().strip()
    info = {"source": "scripts/extract_%s_truth.do, read by scripts/tsst_truth.py" % prefix, "extracted_and_stata": meta, "dash_commit": head,
            "data": DATA.get(prefix, "nothing fetched")}
    if write:
        with open(os.path.join(FIX, prefix + "_cases_truth.json"), "w") as f:
            json.dump({"_meta": dict(info, note=(
                "per case: typed (the line), data (the setup of tx_data), rc, seconds, printed (what Stata printed), r (names), "
                "graphs (family, panels, the twoway line, titles, per plot its type, serset, connect, axes), sersets (variables, rows), "
                "changed (what the line left changed in the data), texts (the SVG's text runs)")), "cases": cases}, f, indent=1, sort_keys=True)
            f.write("\n")
        nums = {os.path.basename(fn)[:-4]: read_csv(fn) for fn in sorted(glob.glob(os.path.join(work, "num", "*.csv")))}
        sers = {os.path.basename(fn)[:-4]: read_csv(fn) for fn in sorted(glob.glob(os.path.join(work, "ser", "N-*.csv")))}
        if prefix == "tsst" and (nums or zlines):
            with open(os.path.join(FIX, "tsst_numbers_truth.json"), "w") as f:
                json.dump({"_meta": dict(info, note="tables: part N's variables as %21x text; plotted: the sersets of part N's graphs; "
                                         "lines: wntestb's r() and the twoway lines; speed: part Z"),
                           "tables": nums, "plotted": sers, "lines": nlines, "speed": zlines}, f, indent=1, sort_keys=True)
                f.write("\n")
    for cid in sorted(cases):
        c = cases[cid]
        msg = ""
        if c["rc"]:
            msg = " | " + " / ".join(c["printed"][-2:])[:110]
        print("%-28s rc %-4s %-5s %s%s" % (cid, c["rc"], "" if c["seconds"] is None else "%.2f" % c["seconds"], shape(c), msg))
    print("cases:", len(cases), "| logs:", len(logs))


if __name__ == "__main__":
    main(sys.argv)
