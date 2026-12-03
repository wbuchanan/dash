"""The architecture metrics (.archplan/PLAN.md section 3.2).

    <python> scripts/arch/metrics.py [--root DIR] [--guards] [--out FILE]

Writes one JSON object of counts taken from the source text of the tree at
--root (default: this one).  Every count is static: nothing is run, except
with --guards, which times one saved page and one served app (the guard
metrics, which may not worsen by more than 5%).

Test cases, test-seconds and run times are not counted here: they come from
a run of the suite, which is made only when the maintainer asks, and are
entered in the package's report by hand from that run's own output.
"""
import ast
import glob
import io
import json
import os
import re
import sys
import time
import tokenize

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

#: The first words of the graph-option name list dash.ado writes out in full.
GRAPH_OPTION_LIST = "title subtitle note caption name saving xtitle ytitle xlabel"
#: Keys only the full list holds: the graph parser's first sreturn list
#: starts with the same words and stops before them.
GRAPH_OPTION_LIST_HOLDS = {"xsize", "ztitle", "hover"}
#: A line each copy of the data-export run writes exactly once (the full
#: run and the per-frame part of a build from several frames).
#: `_dash_frame_put', counted until ARCH-2, is the frame copy a caller
#: makes before the run, which the fold of the run left with each caller.
EXPORT_RUN_MARK = '_dash_M.setLocal("_dst_reqs"'


def graph_option_list_copies(ado):
    """How many statements of *ado* write the graph-option list in full:
    they start with ``GRAPH_OPTION_LIST`` and, over their continued lines,
    hold every key of ``GRAPH_OPTION_LIST_HOLDS``."""
    n = 0
    for m in re.finditer(re.escape(GRAPH_OPTION_LIST), ado):
        words = []
        for ln in ado[m.start():].split("\n"):
            words += ln.replace("///", " ").split()
            if not ln.rstrip().endswith("///"):
                break
        n += GRAPH_OPTION_LIST_HOLDS <= set(words)
    return n

_JS_HINT = re.compile(r"\bfunction\b|=>|\bconst \b|\bcb_obj\b|\bvar \b|\blet \b")
_JS_FUNC = re.compile(r"\bfunction\s+(dash_[A-Za-z0-9_]+)\s*\(")
_PROGRAM = re.compile(r"^\s*program\s+(?:define\s+)?([A-Za-z_][A-Za-z0-9_]*)")
_END = re.compile(r"^\s*end\s*$")


def _read(path):
    with open(path, encoding="utf-8", errors="replace") as fh:
        return fh.read()


def stata_code_lines(text):
    """The lines of ado or Mata text that are not blank and not comment
    (`*' and `//' lines, and /* ... */ blocks)."""
    n, block = 0, False
    for raw in text.splitlines():
        ln = raw.strip()
        if block:
            if "*/" in ln:
                block = False
            continue
        if not ln or ln.startswith("//") or ln.startswith("*"):
            continue
        if ln.startswith("/*"):
            block = "*/" not in ln
            continue
        n += 1
    return n


def python_code_lines(text):
    """The lines of Python text holding code: not blank, not comment, not a
    docstring."""
    tree = ast.parse(text)
    doc = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef,
                             ast.AsyncFunctionDef)):
            body = getattr(node, "body", None)
            if body and isinstance(body[0], ast.Expr) and \
                    isinstance(body[0].value, ast.Constant) and \
                    isinstance(body[0].value.value, str):
                doc.update(range(body[0].lineno, body[0].end_lineno + 1))
    code = set()
    for tok in tokenize.generate_tokens(io.StringIO(text).readline):
        if tok.type in (tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE,
                        tokenize.INDENT, tokenize.DEDENT, tokenize.ENDMARKER):
            continue
        code.update(range(tok.start[0], tok.end[0] + 1))
    return len(code - doc)


def program_lengths(text):
    """{program name: lines} of an ado file."""
    out, name, start = {}, None, 0
    for n, ln in enumerate(text.splitlines(), 1):
        m = _PROGRAM.match(ln)
        if m and name is None and m.group(1) not in ("drop", "dir", "list"):
            name, start = m.group(1), n
        elif name is not None and _END.match(ln):
            out[name] = n - start + 1
            name = None
    return out


def _functions(tree):
    return [n for n in ast.walk(tree)
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]


def _find_def(tree, name):
    for n in _functions(tree):
        if n.name == name:
            return n
    return None


def _strings(node):
    return [n for n in ast.walk(node)
            if isinstance(n, ast.Constant) and isinstance(n.value, str)]


def quoted_lines(tree, func):
    """The source lines of string literals inside the function named *func*
    (its docstring left out): the app text it holds."""
    f = _find_def(tree, func)
    if f is None:
        return 0
    doc = f.body[0].value if (f.body and isinstance(f.body[0], ast.Expr) and
                              isinstance(f.body[0].value, ast.Constant)) else None
    lines = set()
    for s in _strings(f):
        if s is not doc:
            lines.update(range(s.lineno, s.end_lineno + 1))
    return len(lines)


def copy_list_names(tree, funcs=("_glyph_layer_lines", "_shared_stat_lines")):
    """The distinct module-level functions and classes named, as strings,
    inside *funcs*: the hand-kept list of what a served app copies."""
    top = {n.name for n in tree.body
           if isinstance(n, (ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef))}
    names = set()
    for fn in funcs:
        f = _find_def(tree, fn)
        if f is not None:
            names.update(s.value for s in _strings(f) if s.value in top)
    return len(names)


def javascript(tree):
    """(lines, functions, twins) of the JavaScript held in string literals:
    the lines of every string of six lines or more that reads as
    JavaScript, the distinct `function dash_<name>(' definitions in them,
    and those with a Python function of the same name (`_dash_<name>',
    `dash_<name>' or `_<name>', a method counted too)."""
    py = {n.name for n in _functions(tree)}
    lines, funcs = 0, set()
    for s in _strings(tree):
        if s.end_lineno - s.lineno >= 5 and _JS_HINT.search(s.value):
            lines += s.end_lineno - s.lineno + 1
            funcs.update(_JS_FUNC.findall(s.value))
    twins = {f for f in funcs
             if "_" + f in py or f in py or "_" + f[len("dash_"):] in py}
    return lines, len(funcs), len(twins)


def plot_type_lists(text, types, comment):
    """The lines of *text*, comments left out, naming three or more plot
    types as whole words."""
    pat = re.compile(r"(?<![A-Za-z0-9_])(%s)(?![A-Za-z0-9_])"
                     % "|".join(sorted(map(re.escape, types), key=len, reverse=True)))
    n = 0
    for raw in text.splitlines():
        ln = raw.strip()
        if not ln or ln.startswith(comment):
            continue
        if len(set(pat.findall(ln))) >= 3:
            n += 1
    return n


_GEN_BEGIN = re.compile(r"^\s*(//|#) BEGIN ")
_GEN_END = re.compile(r"^\s*(//|#) END ")
_TYPES_TAG = re.compile(r"\s(//|#) types: \S+\s*$")


def hand_type_lists(text, types, comment, python=False):
    """The lines of *text* that name three or more plot types and that no
    table or measured fixture writes: ``{"lists": n, "other": n}``.

    Left out: comment lines, every line between a ``BEGIN`` and an ``END``
    marker line (text a generator writes), a line tagged ``types: <list>``
    (scripts/gen_tables.py writes its names) and, in Python, a line inside
    a string that spans lines (a docstring, the page's script).  Of the
    rest, ``lists`` counts the lines holding a run of three or more names
    joined by a blank, ``|`` or ``", "``; ``other`` counts the lines that
    name three or more types another way (a map from type to a value, a
    sentence in a string).
    """
    names = "|".join(sorted(map(re.escape, types), key=len, reverse=True))
    word = re.compile(r"(?<![A-Za-z0-9_])(%s)(?![A-Za-z0-9_])" % names)
    runs = [re.compile(p % (names, names)) for p in (
        r"(?<![\w|])(?:%s)(?: (?:%s)){2,}(?![\w|])",
        r"(?<![\w|])(?:%s)(?:\|(?:%s)){2,}(?![\w|])",
        r"(?<=\")(?:%s)(?:\", \"(?:%s)){2,}(?=\")")]
    lines = text.splitlines()
    skip = set()
    if python:
        try:
            for t in tokenize.generate_tokens(io.StringIO(text).readline):
                if t.type == tokenize.STRING and t.end[0] > t.start[0]:
                    skip.update(range(t.start[0] - 1, t.end[0]))
        except (tokenize.TokenError, IndentationError):
            pass
    out = {"lists": 0, "other": 0}
    inside = False
    for i, raw in enumerate(lines):
        ln = raw.strip()
        if _GEN_BEGIN.match(raw):
            inside = True
        gen = inside
        if _GEN_END.match(raw):
            inside = False
        if gen or i in skip or not ln or ln.startswith(comment) or _TYPES_TAG.search(raw):
            continue
        if len(set(word.findall(ln))) < 3:
            continue
        out["lists" if any(r.search(ln) for r in runs) else "other"] += 1
    return out


def plot_types(tree):
    """The plot-type names: the `map_<name>' methods of GlyphMapper, those
    it defines and those a family's row makes (`map_<name> = <factory>(...)'
    in the class body, ARCH-5)."""
    for n in tree.body:
        if isinstance(n, ast.ClassDef) and n.name == "GlyphMapper":
            made = [t.id for m in n.body if isinstance(m, ast.Assign)
                    and isinstance(m.value, ast.Call)
                    for t in m.targets if isinstance(t, ast.Name)]
            return sorted(x[4:] for x in made + [
                m.name for m in n.body if isinstance(m, ast.FunctionDef)]
                if x.startswith("map_"))
    return []


def static_metrics(root=REPO):
    ado = _read(os.path.join(root, "dash.ado"))
    mata = _read(os.path.join(root, "dash_parse.mata"))
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    import render_parts
    # dash_render.py is the renderer: the loader and its parts (ARCH-7)
    render_files = render_parts.files(root)
    py = "".join(_read(p) for p in render_files)
    tree = ast.parse(py)
    funcs = _functions(tree)
    progs = program_lengths(ado)
    types = plot_types(tree)
    js_lines, js_funcs, js_twins = javascript(tree)
    tests = sorted(glob.glob(os.path.join(root, "test", "test_*.py")))
    test_text = [_read(p) for p in tests]
    certs = sorted(glob.glob(os.path.join(root, "test", "*.cscript")))
    return {
        "code_lines": {
            "dash.ado": stata_code_lines(ado),
            "dash_parse.mata": stata_code_lines(mata),
            "dash_render.py": python_code_lines(py)},
        "total_lines": {
            "dash.ado": ado.count("\n"), "dash_parse.mata": mata.count("\n"),
            "dash_render.py": py.count("\n")},
        "render_file_lines": {os.path.basename(p): _read(p).count("\n")
                              for p in render_files},
        "app_text_lines": quoted_lines(tree, "_generate_app_source_body"),
        "copy_list_names": copy_list_names(tree),
        "javascript_lines": js_lines,
        "javascript_functions": js_funcs,
        "javascript_twins_by_name": js_twins,
        "graph_option_list_copies": graph_option_list_copies(ado),
        "export_run_copies": ado.count(EXPORT_RUN_MARK),
        "longest_program": max(progs.items(), key=lambda kv: kv[1]) if progs else None,
        "programs_over_200_lines": sum(v > 200 for v in progs.values()),
        "longest_python_function": max(
            ((f.name, f.end_lineno - f.lineno + 1) for f in funcs), key=lambda kv: kv[1]),
        "python_functions": len(funcs),
        "python_functions_over_100_lines": sum(
            f.end_lineno - f.lineno + 1 >= 100 for f in funcs),
        "plot_types": len(types),
        "plot_type_lists": {
            "dash.ado": plot_type_lists(ado, types, ("//", "*")),
            "dash_parse.mata": plot_type_lists(mata, types, ("//", "*")),
            "dash_render.py": plot_type_lists(py, types, ("#",))},
        "plot_type_lists_by_hand": {
            "dash.ado": hand_type_lists(ado, types, ("//", "*")),
            "dash_parse.mata": hand_type_lists(mata, types, ("//", "*")),
            "dash_render.py": hand_type_lists(py, types, ("#",), python=True)},
        "tests": {
            "files": len(tests),
            "lines": sum(t.count("\n") for t in test_text),
            "test_functions": sum(len(re.findall(r"^\s*def test_", t, re.M))
                                  for t in test_text),
            "cert_scripts": len(certs),
            "cert_lines": sum(_read(p).count("\n") for p in certs)},
    }


def guard_metrics(root=REPO, reps=5):
    """Median seconds to build one saved page and to build and draw one
    served app, and the two files' sizes, for the frozen entry
    `corpus/everything at once' (several graphs, a filter, a KPI)."""
    import statistics
    import tempfile
    import warnings
    sys.path.insert(0, REPO)
    from scripts.arch import inputs
    sys.path.insert(0, os.path.join(root, "test"))
    sys.path.insert(0, root)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        import dash_render as dr
        import conftest
        from bokeh.document import Document
    entry = [e for e in inputs.load() if e["id"] == "corpus/everything at once"][0]
    d = tempfile.mkdtemp(prefix="dash_arch_guard_")
    sp, dp = os.path.join(d, "spec.json"), os.path.join(d, "data.json")
    with open(sp, "w", encoding="utf-8") as fh:
        json.dump(inputs.from_placeholders(entry["spec"], repo=root), fh)
    with open(os.path.join(inputs.FIX, "data", entry["data"] + ".json"), "rb") as src, \
            open(dp, "wb") as dst:
        dst.write(src.read())
    page_s, app_s, page_bytes, app_bytes = [], [], 0, 0
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for k in range(reps + 1):
            t0 = time.perf_counter()
            page = dr.DashRenderer(sp, dp).render()
            t1 = time.perf_counter()
            ap = os.path.join(d, "app%d.py" % k)
            dr.ServerAppBuilder(sp, dp).build(ap)
            mod = conftest.load_app(ap, "_arch_guard_%d" % k, draw=False)
            mod.make_document(Document())
            t2 = time.perf_counter()
            if k:  # the first pass pays the imports
                page_s.append(t1 - t0)
                app_s.append(t2 - t1)
            page_bytes, app_bytes = len(page.encode("utf-8")), os.path.getsize(ap)
    return {"saved_page_seconds": round(statistics.median(page_s), 3),
            "served_app_seconds": round(statistics.median(app_s), 3),
            "saved_page_bytes": page_bytes, "served_app_bytes": app_bytes,
            "entry": entry["id"], "reps": reps}


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=REPO)
    ap.add_argument("--guards", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    out = static_metrics(os.path.abspath(a.root))
    if a.guards:
        out["guards"] = guard_metrics(os.path.abspath(a.root))
    text = json.dumps(out, indent=1, sort_keys=True) + "\n"
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            fh.write(text)
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
