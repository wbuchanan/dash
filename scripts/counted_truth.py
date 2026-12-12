"""Assemble test/fixtures/cmd_counted_truth.json from the work folder
scripts/extract_counted_truth.do wrote (WP-56 56-07, D124).

    python3 scripts/counted_truth.py <work folder>

The fixture: ``{"data": {name: {column: [values]}}, "cases": {id:
{"data": name, "typed": the command, "plots": the graph's plots,
"graph_options": its options}}}``.  A graph's plots hold Stata's points
beside the keys of the page function that counts them again.
"""
import csv
import glob
import json
import os
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _number(text):
    try:
        return float(text)
    except ValueError:
        return None if text in ("", ".") else text


def main(work):
    out = {"_meta": {"source": "scripts/extract_counted_truth.do, read "
                               "by scripts/counted_truth.py",
                     "data": "sysuse cancer, gnp96, uslifeexp; nothing "
                             "fetched"},
           "data": {}, "cases": {}}
    for path in sorted(glob.glob(os.path.join(work, "case_*.txt"))):
        with open(path, encoding="utf-8") as fh:
            which, typed, text = fh.read().split("\n", 2)
        graph = json.loads(text)
        cid = os.path.basename(path)[5:-4]
        out["cases"][cid] = {
            "data": which.strip(), "typed": typed.strip(),
            "plots": graph["plots"],
            "graph_options": graph.get("graph_options") or {}}
    for which in sorted({c["data"] for c in out["cases"].values()}):
        with open(os.path.join(work, "data_%s.csv" % which),
                  encoding="utf-8") as fh:
            rows = list(csv.reader(fh))
        out["data"][which] = {
            name: [_number(r[i]) for r in rows[1:]]
            for i, name in enumerate(rows[0])}
    dest = os.path.join(_ROOT, "test", "fixtures", "cmd_counted_truth.json")
    with open(dest, "w", encoding="utf-8") as fh:
        json.dump(out, fh, sort_keys=True, separators=(",", ":"))
        fh.write("\n")
    print("%d cases, %d data sets -> %s" % (
        len(out["cases"]), len(out["data"]), dest))


if __name__ == "__main__":
    main(sys.argv[1])
