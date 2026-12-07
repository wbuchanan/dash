"""The frozen inputs of the output record (.archplan/PLAN.md 3.1, ARCH-0).

The drawn-model and after-move layers render a fixed list of (spec, data)
pairs.  The list is frozen once, as data, from the corpora the mode-parity
tests hold (test/test_mode_parity.py: CORPUS, DATE_CORPUS,
ADO_SCHEME_CORPUS, MOVE_CORPUS), so that it stays what it was when those
tests change or are retired.

    scripts/arch/baseline/inputs.json   the entries
    scripts/arch/baseline/data/<sha>.json   each distinct data file
    scripts/arch/baseline/ext/<n>/      directories a spec names that
                                              the repository does not hold

An entry: {"id", "group", "spec", "data", "move", "js"}.  A path inside a
spec is written with a placeholder: {REPO}, {FIX} (the fixture directory)
or {STATA} (Stata's installed ado directory).
"""
import hashlib
import json
import os
import shutil

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FIX = os.path.join(REPO, "scripts/arch", "baseline")
INPUTS = os.path.join(FIX, "inputs.json")

#: Stata's installed files; a spec's scheme_dirs may name its ado/base.
STATA_DIR = os.environ.get("DASH_STATA_DIR", "/Applications/StataNow")

GROUPS = ("corpus", "date", "ado_scheme", "move", "family")


def _map_strings(o, fn):
    if isinstance(o, dict):
        return {k: _map_strings(v, fn) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_map_strings(v, fn) for v in o]
    if isinstance(o, str):
        return fn(o)
    return o


def to_placeholders(spec, repo, fix, stata, ext):
    """*spec* with every absolute path that exists written with a
    placeholder.  *ext* maps a directory outside the repository and Stata to
    its name under <fix>/ext; a new one is added to it."""
    def one(s):
        if not (os.path.isabs(s) and os.path.exists(s)):
            return s
        for root, word in ((repo, "{REPO}"), (stata, "{STATA}")):
            if s == root or s.startswith(root.rstrip("/") + "/"):
                return word + s[len(root.rstrip("/")):]
        if s not in ext:
            ext[s] = "e%d" % len(ext)
        return "{FIX}/ext/" + ext[s]
    return _map_strings(spec, one)


def from_placeholders(spec, repo=REPO, fix=FIX, stata=STATA_DIR):
    """The inverse of to_placeholders."""
    def one(s):
        for word, root in (("{REPO}", repo), ("{FIX}", fix), ("{STATA}", stata)):
            if s.startswith(word):
                return root.rstrip("/") + s[len(word):]
        return s
    return _map_strings(spec, one)


def entry_id(group, name):
    return "%s/%s" % (group, name)


def freeze(parity, fix=FIX, repo=REPO, stata=STATA_DIR):
    """Write the frozen inputs from *parity*, the imported
    test_mode_parity module; the number of entries written."""
    os.makedirs(os.path.join(fix, "data"), exist_ok=True)
    ext, entries, seen = {}, [], set()
    lists = (("corpus", parity.CORPUS), ("date", parity.DATE_CORPUS),
             ("ado_scheme", parity.ADO_SCHEME_CORPUS), ("move", parity.MOVE_CORPUS))
    for group, params in lists:
        for p in params:
            name, spec = p.values[0], p.values[1]
            move = list(p.values[2]) if group == "move" else None
            _, sp, dp = parity._write(spec)
            with open(sp, encoding="utf-8") as fh:
                written = json.load(fh)
            with open(dp, "rb") as fh:
                data = fh.read()
            sha = hashlib.sha256(data).hexdigest()[:16]
            blob = os.path.join(fix, "data", sha + ".json")
            if not os.path.exists(blob):
                with open(blob, "wb") as fh:
                    fh.write(data)
            # A name used twice in one list (two specs, one name) keeps its
            # place in the list's order: the second is "<name> #2".
            i, k = entry_id(group, name), 1
            while i in seen:
                k += 1
                i = entry_id(group, "%s #%d" % (name, k))
            seen.add(i)
            entries.append({
                "id": i, "group": group,
                "spec": to_placeholders(written, repo, fix, stata, ext),
                "data": sha, "move": move,
                # The saved page's own filter script is run under node for
                # every move entry (the mode-parity tests run it for 63).
                "js": group == "move"})
    for src, name in sorted(ext.items(), key=lambda kv: kv[1]):
        dst = os.path.join(fix, "ext", name)
        if os.path.isdir(dst):
            shutil.rmtree(dst)
        if os.path.isdir(src):
            shutil.copytree(src, dst)
        else:
            os.makedirs(dst, exist_ok=True)
            shutil.copy(src, dst)
    with open(os.path.join(fix, "inputs.json"), "w", encoding="utf-8") as fh:
        json.dump({"entries": entries}, fh, sort_keys=True, indent=0)
        fh.write("\n")
    return len(entries)


def append_entries(cases, fix=FIX, repo=REPO, stata=STATA_DIR):
    """Add entries to the frozen inputs: *cases* is [(group, name, spec,
    data, move)], the spec as dash.ado writes one, *data* the data
    file's bytes and *move* a widget move or None for a drawn entry (the
    saved page's filter script is run for a move entry alone).  An entry
    whose id is already frozen is left as it is.  The ids added, in
    order."""
    with open(os.path.join(fix, "inputs.json"), encoding="utf-8") as fh:
        entries = json.load(fh)["entries"]
    seen, added = {e["id"] for e in entries}, []
    for group, name, written, data, move in cases:
        i = entry_id(group, name)
        if i in seen:
            continue
        sha = hashlib.sha256(data).hexdigest()[:16]
        blob = os.path.join(fix, "data", sha + ".json")
        if not os.path.exists(blob):
            with open(blob, "wb") as fh:
                fh.write(data)
        ext = {}
        entries.append({"id": i, "group": group,
                        "spec": to_placeholders(written, repo, fix, stata, ext),
                        "data": sha,
                        "move": None if move is None else list(move),
                        "js": move is not None})
        if ext:
            raise ValueError("%s names a directory outside the repository" % i)
        seen.add(i)
        added.append(i)
    with open(os.path.join(fix, "inputs.json"), "w", encoding="utf-8") as fh:
        json.dump({"entries": entries}, fh, sort_keys=True, indent=0)
        fh.write("\n")
    return added


def append_moves(parity, cases, fix=FIX, repo=REPO, stata=STATA_DIR):
    """Add move entries to the frozen inputs: *cases* is [(name, spec,
    move)], a spec as test_mode_parity builds one.  An entry whose id is
    already frozen is left as it is.  The ids added, in order."""
    full = []
    for name, spec, move in cases:
        _, sp, dp = parity._write(spec)
        with open(sp, encoding="utf-8") as fh:
            written = json.load(fh)
        with open(dp, "rb") as fh:
            data = fh.read()
        full.append(("move", name, written, data, move))
    return append_entries(full, fix, repo, stata)


def load(path=INPUTS):
    """The frozen entries, paths as placeholders."""
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)["entries"]


def features(spec):
    """The cross-cutting features a spec uses, as short words."""
    bo = spec.get("build_options") or {}
    graphs = spec.get("graphs") or []
    out = set()
    layout = str(bo.get("layout") or "auto")
    if layout != "auto":
        out.add("layout:" + layout.split(":")[0].split("(")[0].strip()[:6])
    for key in ("link", "tabs", "theme", "scheme", "session_scheme", "title", "subtitle"):
        if bo.get(key):
            out.add(key)
    if str(bo.get("filter_position") or "top") != "top":
        out.add("filter_position")
    for word in ("dropdown", "range", "slider", "multi", "brush"):
        if word in str(bo.get("filter") or ""):
            out.add("filter:" + word)
    if spec.get("kpis"):
        out.add("kpi")
    if spec.get("images"):
        out.add("image")
    if len(graphs) > 1:
        out.add("several graphs")
    for g in graphs:
        go = g.get("graph_options") or {}
        for key in ("by", "legend", "xlabel", "yscale", "text", "xline", "aspectratio"):
            if go.get(key):
                out.add(key)
        if g.get("if_expr") or g.get("in_expr"):
            out.add("qualifier")
        for p in g.get("plots") or []:
            o = p.get("options") or {}
            for key in ("yaxis", "colorvar", "mlabel", "recast", "sort"):
                if o.get(key):
                    out.add(key)
    return out


def fast_subset(entries):
    """The every-commit subset: for each plot type the first corpus entry
    that draws it alone; the first corpus or date entry using each
    cross-cutting feature (features); the first five date entries; every
    ado-scheme entry; and, of the move entries, the first of each set of
    plot types under each kind of widget.  It depends on the frozen list
    alone."""
    keep, seen_type, seen_move, seen_feature = [], set(), set(), set()
    for e in entries:
        graphs = e["spec"].get("graphs") or []
        types = tuple(sorted({(p.get("type") or "")
                              for g in graphs for p in (g.get("plots") or [])}))
        if e["group"] == "move":
            key = (types, (e["move"] or [""])[0])
            if key not in seen_move and e["js"]:
                seen_move.add(key)
                keep.append(e["id"])
            continue
        if e["group"] == "ado_scheme":
            keep.append(e["id"])
            continue
        if e["group"] == "date" and sum(i.startswith("date/") for i in keep) < 5:
            keep.append(e["id"])  # the first five date entries
            continue
        new = features(e["spec"]) - seen_feature
        alone = len(types) == 1 and len(graphs) == 1 and types not in seen_type
        if alone:
            seen_type.add(types)
        if alone or new:
            seen_feature |= features(e["spec"])
            keep.append(e["id"])
    return keep
