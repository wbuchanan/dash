"""The output record: what dash produces for a fixed set of inputs
(.archplan/PLAN.md section 3.1).

    <python> scripts/arch/record.py freeze
    <python> scripts/arch/record.py model   [--root DIR] [--set fast|all] [--only ID]...
                                            [--jobs N] [--out FILE] [--dump DIR]
    <python> scripts/arch/record.py freeze-stata --corpus-run DIR
    <python> scripts/arch/record.py stata   [--root DIR] [--group G]... [--only ID]...
                                            [--jobs N] [--out FILE] [--run-dir DIR]
    <python> scripts/arch/record.py check-stata  (the same options)
    <python> scripts/arch/record.py pixels  --run-dir DIR [--only ID]... [--out FILE]
    <python> scripts/arch/record.py check-pixels --run-dir DIR
    <python> scripts/arch/record.py stable FIRST SECOND --out FILE
    <python> scripts/arch/record.py compare BASE NEW [--allow code,app]
    <python> scripts/arch/record.py check   [--set fast|all] [--jobs N] [--allow code]
    <python> scripts/arch/record.py diff    --id ID --base-root DIR [--root DIR]

freeze   writes the frozen inputs from test/test_mode_parity.py's corpora.
model    renders every frozen entry from the tree at --root (default: this
         one) and writes the drawn-model and after-move record.
compare  names every entry whose record differs; exit 1 when any does.
check    model + compare against the committed baseline of the running
         Bokeh version (scripts/arch/baseline/model-bokeh<ver>.json).
stata    runs the frozen Stata units (console Stata, through
         scripts/stata_slot.sh) and writes the Stata-surface record.
pixels   exports, through headless Chrome, every corpus page a `stata' run
         wrote, and writes the pixel record.
stable   merges two records of the same tree into a baseline: a value the
         two runs disagree on is marked as varying and is never compared.
diff     renders one entry from two trees and prints where the canonical
         documents differ.

<python> is /opt/homebrew/bin/python3.14 (Bokeh 3.9) or
/opt/anaconda3/bin/python3 (Bokeh 3.8); a baseline is compared only with a
record of the same Bokeh version.
"""
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if REPO not in sys.path:
    sys.path.insert(0, REPO)

import argparse
import json
import subprocess
import time

from scripts.arch import inputs, normalise

#: The parts of an entry's record, in the order they are reported.
PARTS = ("saved", "served", "served_after", "saved_after")


def bokeh_version():
    import bokeh
    return bokeh.__version__


def baseline_path(layer, version=None, fix=inputs.FIX):
    v = version or bokeh_version()
    return os.path.join(fix, "%s-bokeh%s.json" % (layer, ".".join(v.split(".")[:2])))


def rev_of(root):
    """The commit of the tree at *root* and whether its product files differ
    from it."""
    def git(*a):
        return subprocess.run(("git", "-C", root) + a, capture_output=True,
                              text=True).stdout.strip()
    head = git("rev-parse", "--short=8", "HEAD")
    dirty = bool(git("status", "--porcelain", "--", "dash_render.py",
                     "dash_render_*.py", "dash.ado", "dash_parse.mata",
                     "_dash_graph.ado", "dash_graph.mata"))
    return head + ("+" if dirty else "")


def write_record(path, layer, records, root):
    doc = {"meta": {"layer": layer, "bokeh": bokeh_version(),
                    "python": "%d.%d" % sys.version_info[:2],
                    "rev": rev_of(root), "entries": len(records)},
           "records": {k: records[k] for k in sorted(records)}}
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, sort_keys=True, indent=0)
        fh.write("\n")


def read_record(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def compare(base, new, allow=()):
    """The lines naming every difference between two records' entries.
    *allow* names what may differ: "code" (a document whose only difference
    is its callback bodies agrees: its "nocode" digest is compared, not its
    "full" one) and "app" (the text of a generated app; the document it
    draws is still compared).  An entry the base holds and the new record
    lacks is not a difference (a subset run), nor is one only the new
    record holds."""
    out = []
    for i in sorted(base):
        if i in new:
            _compare(base[i], new[i], "", allow, i, out)
    return out


#: What a baseline holds where two runs of the same tree disagreed (a
#: jittered scatter with no seed draws different points each run): the value
#: is not compared.  Every such place is listed in the ARCH-0 report.
VARIES = "<varies>"


def stable(a, b):
    """Two records of the same tree merged: a value both hold alike is kept,
    one they disagree on becomes VARIES."""
    if isinstance(a, dict) and isinstance(b, dict):
        return {k: stable(a[k], b[k]) if k in a and k in b else VARIES
                for k in sorted(set(a) | set(b))}
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b) \
            and any(isinstance(x, (dict, list)) for x in a + b):
        return [stable(x, y) for x, y in zip(a, b)]
    return a if a == b else VARIES


def varying(rec, path=""):
    """The paths of a merged record that hold VARIES."""
    if rec == VARIES:
        return [path.strip()]
    out = []
    if isinstance(rec, dict):
        for k in sorted(rec):
            out += varying(rec[k], "%s%s " % (path, k))
    elif isinstance(rec, list):
        for k, v in enumerate(rec, 1):
            out += varying(v, "%s%d " % (path, k))
    return out


def _compare(b, n, path, allow, entry, out):
    if b == VARIES:
        return
    if isinstance(b, dict) and isinstance(n, dict):
        for k in sorted(set(b) | set(n)):
            if k == "full" and "code" in allow and "nocode" in b and "nocode" in n:
                continue
            if k == "app" and "app" in allow:
                continue
            if k not in b or k not in n:
                out.append("%s [%s%s]: %s" % (entry, path, k, "added" if k not in b else "missing"))
            else:
                _compare(b[k], n[k], "%s%s " % (path, k), allow, entry, out)
    elif isinstance(b, list) and isinstance(n, list) and len(b) == len(n) \
            and any(isinstance(x, (dict, list)) for x in b + n):
        for k, (x, y) in enumerate(zip(b, n), 1):
            _compare(x, y, "%s%d " % (path, k), allow, entry, out)
    elif b != n:
        out.append("%s [%s]: %s -> %s" % (entry, path.strip(), _short(b), _short(n)))


def _short(v):
    s = v if isinstance(v, str) else json.dumps(v, sort_keys=True)
    return s if len(s) <= 100 else s[:100] + "..."


def _select(entries, which, only):
    if only:
        want = set(only)
        got = [e for e in entries if e["id"] in want]
        missing = want - {e["id"] for e in got}
        if missing:
            raise SystemExit("no such entry: %s" % ", ".join(sorted(missing)))
        return got
    if which == "fast":
        keep = set(inputs.fast_subset(entries))
        return [e for e in entries if e["id"] in keep]
    return entries


def _progress(done, total):
    if done == total or done % 50 == 0:
        print("  %d/%d" % (done, total), flush=True)


def run_model(root, which, only, jobs, dump=None):
    from scripts.arch import model
    entries = _select(inputs.load(), which, only)
    t0 = time.monotonic()
    records = model.record(entries, os.path.abspath(root), jobs=jobs, dump=dump,
                           progress=_progress)
    print("model: %d entries in %.1f s (%d jobs, Bokeh %s)" % (
        len(records), time.monotonic() - t0, jobs, bokeh_version()), flush=True)
    return records


def run_stata(root, groups, only, jobs, run_dir=None):
    import tempfile
    from scripts.arch import stata
    units = stata.load()
    if groups:
        units = [u for u in units if u["group"] in groups]
    if only:
        units = [u for u in units if u["id"] in set(only)]
    # One spelling of the folder (no doubled slash, as $TMPDIR/name gives):
    # Stata echoes the path it was handed, and the record hides only one.
    run_dir = os.path.abspath(run_dir or tempfile.mkdtemp(prefix="dash_arch_stata_"))
    if os.path.isdir(run_dir) and os.listdir(run_dir):
        # What an earlier run left (logs, pages, dash's own temporary
        # folders) would be read as this run's.
        raise SystemExit("the run folder is not empty: %s" % run_dir)
    t0 = time.monotonic()
    records = stata.run(units, run_dir, repo=os.path.abspath(root), jobs=jobs)
    print("stata: %d units in %.1f s (%d sessions at most); run folder %s" % (
        len(records), time.monotonic() - t0, jobs, run_dir), flush=True)
    return records, run_dir


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("freeze")
    for name in ("model", "check"):
        p = sub.add_parser(name)
        p.add_argument("--root", default=REPO)
        p.add_argument("--set", default="all", choices=("fast", "all"))
        p.add_argument("--only", action="append",
                       help="one entry id; may be given more than once")
        p.add_argument("--jobs", type=int, default=4)
        p.add_argument("--out")
        p.add_argument("--dump")
        p.add_argument("--allow", default="")
    p = sub.add_parser("freeze-stata")
    p.add_argument("--corpus-run", required=True,
                   help="a corpus run folder holding examples.jsonl and twoway.jsonl")
    for name in ("stata", "check-stata"):
        p = sub.add_parser(name)
        p.add_argument("--root", default=REPO)
        p.add_argument("--group", action="append",
                       help="corpus, help, cert or examples; may be given more than once")
        p.add_argument("--only", action="append")
        p.add_argument("--jobs", type=int, default=3)
        p.add_argument("--out")
        p.add_argument("--run-dir")
        p.add_argument("--allow", default="")
    for name in ("pixels", "check-pixels"):
        p = sub.add_parser(name)
        p.add_argument("--run-dir", required=True,
                       help="the run folder of a `stata' run that held the corpus group")
        p.add_argument("--only", action="append")
        p.add_argument("--out")
        p.add_argument("--allow", default="")
    p = sub.add_parser("stable")
    p.add_argument("first")
    p.add_argument("second")
    p.add_argument("--out", required=True)
    p = sub.add_parser("compare")
    p.add_argument("base")
    p.add_argument("new")
    p.add_argument("--allow", default="")
    p = sub.add_parser("diff")
    p.add_argument("--id", required=True)
    p.add_argument("--base-root", required=True)
    p.add_argument("--root", default=REPO)
    a = ap.parse_args(argv)

    if a.cmd == "freeze":
        sys.path.insert(0, os.path.join(REPO, "test"))
        import test_mode_parity
        print("frozen: %d entries" % inputs.freeze(test_mode_parity))
        return 0
    if a.cmd == "model":
        records = run_model(a.root, a.set, a.only, a.jobs, a.dump)
        out = a.out or baseline_path("model")
        write_record(out, "model", records, a.root)
        print("written: %s" % out)
        return 0
    if a.cmd == "check":
        base = read_record(baseline_path("model"))
        records = run_model(a.root, a.set, a.only, a.jobs, a.dump)
        if a.out:
            write_record(a.out, "model", records, a.root)
        return _report(compare(base["records"], records, _allow(a.allow)), len(records))
    if a.cmd == "freeze-stata":
        from scripts.arch import stata
        print("frozen: %s" % stata.freeze(a.corpus_run))
        return 0
    if a.cmd in ("stata", "check-stata"):
        records, run_dir = run_stata(a.root, a.group, a.only, a.jobs, a.run_dir)
        if a.cmd == "stata":
            out = a.out or baseline_path("stata", "0.0").replace("-bokeh0.0", "")
            write_record(out, "stata", records, a.root)
            print("written: %s" % out)
            return 0
        if a.out:
            write_record(a.out, "stata", records, a.root)
        base = read_record(baseline_path("stata", "0.0").replace("-bokeh0.0", ""))
        return _report(compare(base["records"], records, _allow(a.allow)), len(records))
    if a.cmd in ("pixels", "check-pixels"):
        from scripts.arch import pixels
        t0 = time.monotonic()
        records = pixels.record(a.run_dir, only=a.only)
        print("pixels: %d pages in %.1f s" % (len(records), time.monotonic() - t0), flush=True)
        path = baseline_path("pixels", "0.0").replace("-bokeh0.0", "")
        if a.cmd == "pixels":
            write_record(a.out or path, "pixels", records, REPO)
            print("written: %s" % (a.out or path))
            return 0
        if a.out:
            write_record(a.out, "pixels", records, REPO)
        return _report(compare(read_record(path)["records"], records, _allow(a.allow)),
                       len(records))
    if a.cmd == "stable":
        x, y = read_record(a.first), read_record(a.second)
        merged = {i: stable(x["records"][i], y["records"][i])
                  for i in x["records"] if i in y["records"]}
        doc = dict(x, records=merged)
        with open(a.out, "w", encoding="utf-8") as fh:
            json.dump(doc, fh, sort_keys=True, indent=0)
            fh.write("\n")
        n = 0
        for i in sorted(merged):
            for pth in varying(merged[i]):
                print("%s [%s]" % (i, pth))
                n += 1
        print("stable: %d entries, %d values that vary from run to run" % (len(merged), n))
        return 0
    if a.cmd == "compare":
        b, n = read_record(a.base), read_record(a.new)
        if b["meta"]["layer"] == "model" and \
                b["meta"]["bokeh"].split(".")[:2] != n["meta"]["bokeh"].split(".")[:2]:
            raise SystemExit("records of different Bokeh versions: %s, %s" % (
                b["meta"]["bokeh"], n["meta"]["bokeh"]))
        return _report(compare(b["records"], n["records"], _allow(a.allow)),
                       len(n["records"]))
    if a.cmd == "diff":
        return _diff(a.id, a.base_root, a.root)
    return 2


def _allow(text):
    return tuple(x for x in text.split(",") if x)


def _report(lines, n):
    if not lines:
        print("output record: %d entries, identical" % n)
        return 0
    ids = sorted({ln.rsplit(" [", 1)[0] for ln in lines})
    for ln in lines[:200]:
        print(ln)
    if len(lines) > 200:
        print("... %d more lines" % (len(lines) - 200))
    print("output record: %d of %d entries differ" % (len(ids), n))
    return 1


def _diff(entry_id, base_root, root):
    """Render one entry from two trees, each in its own process, and print
    where the canonical documents differ."""
    import tempfile
    tmp = tempfile.mkdtemp(prefix="dash_arch_diff_")
    dumps = {}
    for tag, r in (("base", base_root), ("new", root)):
        d = os.path.join(tmp, tag)
        rc = subprocess.run([sys.executable, os.path.abspath(__file__), "model",
                             "--root", r, "--only", entry_id, "--jobs", "1",
                             "--out", os.path.join(d, "record.json"), "--dump", d],
                            capture_output=True, text=True)
        if rc.returncode:
            print(rc.stdout + rc.stderr)
            return 2
        dumps[tag] = d
    any_diff = False
    for name in sorted(os.listdir(dumps["base"])):
        if not name.endswith(".json") or name == "record.json":
            continue
        other = os.path.join(dumps["new"], name)
        if not os.path.exists(other):
            print("%s: not drawn by the new tree" % name)
            any_diff = True
            continue
        with open(os.path.join(dumps["base"], name), encoding="utf-8") as fh:
            x = json.load(fh)
        with open(other, encoding="utf-8") as fh:
            y = json.load(fh)
        lines = normalise.diff(x, y)
        if lines:
            any_diff = True
            print("== %s" % name)
            for ln in lines:
                print("  " + ln)
    if not any_diff:
        print("%s: identical" % entry_id)
    return 1 if any_diff else 0


if __name__ == "__main__":
    sys.exit(main())
