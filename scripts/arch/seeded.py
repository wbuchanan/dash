"""The seeded-change trial of the output record (.archplan/PLAN.md, ARCH-0
task 3; ARCH-6 runs it again).

    <python> scripts/arch/seeded.py --tree DIR [--only N]... [--out FILE]

Ten small throwaway changes are applied, one at a time, to a scratch
checkout of the product (--tree: a git worktree of the commit the baseline
was taken at, never this working tree), and the record is checked against
the baseline after each.  A record that stays green under a seeded change
has a hole.  The checkout is put back after every seed (`git checkout --
<file>').

A seed: its name, the file, the text replaced (which must occur exactly
`count' times), the replacement, and the layer expected to catch it:
"model" (drawn models, the every-commit subset first, then all), "code"
(the same with callback bodies allowed to differ, so only the after-move
record can catch it) or "stata" (the Stata units of the cert and help
groups).
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RECORD = os.path.join(REPO, "scripts/arch", "record.py")

SEEDS = [
    {"name": "a default line width (an area's outline)", "file": "dash_render.py",
     "old": '"line_width": self.plot_line_width(index, "area"),',
     "new": '"line_width": self.plot_line_width(index, "area") * 1.5,',
     "layer": "model"},
    {"name": "a tick rule (#n asks for one tick more)", "file": "dash_render.py",
     "old": "    n = Math.max(1, Math.min(n, DASH_TS_MAXT));",
     "new": "    n = Math.max(1, Math.min(n + 1, DASH_TS_MAXT));",
     "layer": "model"},
    {"name": "one refusal's message", "file": "dash.ado",
     "old": '" is not a recognized plot type")\n        exit 198',
     "new": '" is not a recognized plot")\n        exit 198',
     "layer": "stata"},
    {"name": "the order of two refusals (the first no longer stops the command)",
     "file": "dash.ado",
     "old": '" is not a recognized plot type")\n        exit 198',
     "new": '" is not a recognized plot type")',
     "layer": "stata"},
    {"name": "a legend label (a fitted line's key)", "file": "dash_render.py",
     "old": '_DASH_FIT_KEYS = {"lfit": "Fitted values",',
     "new": '_DASH_FIT_KEYS = {"lfit": "Fitted value",',
     "layer": "model"},
    {"name": "a hover field's format", "file": "dash_render.py",
     "old": '            return (label, f"@{{{col}}}{{{_p}}}")',
     "new": '            return (label, f"@{{{col}}}{{{_p}}} ")',
     "layer": "model"},
    {"name": "a JavaScript rounding step in the filter script", "file": "dash_render.py",
     "old": "    if (wts) { let t = 0; for (const x of wts) t += x; nw = Math.round(t); }",
     "new": "    if (wts) { let t = 0; for (const x of wts) t += x; nw = Math.floor(t) + 1; }",
     "layer": "code"},
    {"name": "a filter mask (the page's range filter drops its end points)",
     "file": "dash_render.py",
     "old": "                if (active[i] && !(present(x) && x >= lo && x <= hi))",
     "new": "                if (active[i] && !(present(x) && x > lo && x < hi))",
     "layer": "code"},
    {"name": "a date format (a month's short name)", "file": "dash_render.py",
     "old": '    ("January", "Jan"), ("February", "Feb"), ("March", "Mar"),',
     "new": '    ("January", "Jan."), ("February", "Feb"), ("March", "Mar"),',
     "layer": "model"},
    {"name": "a KPI statistic (the mean)", "file": "dash_render.py",
     "old": "            result = mo.mean;",
     "new": "            result = mo.mean * 1.000001;",
     "layer": "model"},
]


def _run(args, env=None):
    p = subprocess.run([sys.executable, RECORD] + args, capture_output=True, text=True, env=env)
    last = [ln for ln in p.stdout.splitlines() if ln.startswith("output record:")]
    return p.returncode, (last[-1] if last else (p.stdout + p.stderr)[-300:])


def check(seed, tree, jobs):
    """[(what ran, exit code, last line)] for one applied seed: the checks
    run in order until one goes red."""
    out = []
    if seed["layer"] == "stata":
        run_dir = tempfile.mkdtemp(prefix="dash_arch_seed_")
        rc, line = _run(["check-stata", "--root", tree, "--group", "cert", "--group", "help",
                         "--run-dir", run_dir])
        return [("stata: cert and help units", rc, line)]
    allow = ["--allow", "code"] if seed["layer"] == "code" else []
    for which in ("fast", "all"):
        rc, line = _run(["check", "--root", tree, "--set", which, "--jobs", str(jobs)] + allow)
        out.append(("model, %s set%s" % (which, ", callback bodies allowed to differ"
                                         if allow else ""), rc, line))
        if rc:
            break
    return out


def path_of(seed, tree):
    """The file of *tree* the seeded change is made in: ``seed["file"]``,
    or, when that is dash_render.py, the one file of the renderer -- the
    loader or a part (ARCH-7) -- that holds the text to replace."""
    if seed["file"] != "dash_render.py":
        return os.path.join(tree, seed["file"])
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    import render_parts
    hit = [p for p in render_parts.files(tree) if seed["old"] in _text(p)]
    if len(hit) != 1:
        raise ValueError("%s: %d of the renderer's files hold the text to replace"
                         % (seed["name"], len(hit)))
    return hit[0]


def _text(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def apply(seed, tree):
    path = path_of(seed, tree)
    seed["_path"] = path
    text = _text(path)
    n = text.count(seed["old"])
    if n != seed.get("count", 1):
        raise ValueError("%s: the text to replace occurs %d times" % (seed["name"], n))
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text.replace(seed["old"], seed["new"]))


def restore(seed, tree):
    subprocess.run(["git", "-C", tree, "checkout", "--",
                    os.path.relpath(seed.get("_path") or os.path.join(tree, seed["file"]), tree)],
                   check=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tree", required=True)
    ap.add_argument("--only", action="append", type=int)
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    tree = os.path.abspath(a.tree)
    if os.path.samefile(tree, REPO):
        raise SystemExit("--tree must be a scratch checkout, never this working tree")
    results = []
    for k, seed in enumerate(SEEDS, 1):
        if a.only and k not in a.only:
            continue
        apply(seed, tree)
        try:
            ran = check(seed, tree, a.jobs)
        finally:
            restore(seed, tree)
        caught = any(rc == 1 for _, rc, _ in ran)
        results.append({"seed": k, "name": seed["name"], "layer": seed["layer"],
                        "caught": caught, "checks": [list(r) for r in ran]})
        print("%2d %-7s %s" % (k, "caught" if caught else "MISSED", seed["name"]), flush=True)
        for what, rc, line in ran:
            print("      %s: %s" % (what, line), flush=True)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            json.dump(results, fh, indent=1)
            fh.write("\n")
    return 0 if all(r["caught"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
