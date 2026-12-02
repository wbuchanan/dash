"""The hand lists of options and plot types, read from the source text.

ARCH-3 Phase A (.archplan/PLAN.md TR-3.2): each function here reads one
list the code writes out by hand -- a ``syntax`` statement, an ``sreturn``
name list, a list of ``_dash_option_rules`` -- so that
``test_tables_agree.py`` can hold it equal to what ``tables/`` gives
(``scripts/tables.py``).
"""
import ast
import re

import ado_reads

_DECL = re.compile(r"([A-Za-z_][A-Za-z0-9_]*)(?:\(([^)]*)\))?")


def _joined(lines):
    """*lines* with ``///`` continuations folded into one line each and
    comment lines dropped (a continued line may start with ``*``, the
    catch-all of ``syntax``)."""
    out, cur = [], ""
    for ln in lines:
        s = ln.strip()
        if s.startswith("//") or (s.startswith("*") and not cur):
            continue
        if s.endswith("///"):
            cur += s[:-3] + " "
        else:
            out.append((cur + s).strip())
            cur = ""
    return out


def _program(ado, name):
    return _joined(ado_reads.programs(ado)[name])


def syntax_decls(ado, program):
    """The declarations of *program*'s one ``syntax [, ... * ]`` statement,
    in order: ``[(declaration as written, argument or "")]``."""
    found = [ln for ln in _program(ado, program) if ln.startswith("syntax [,")]
    assert len(found) == 1, (program, len(found))
    body = " ".join(found[0][len("syntax [,"):].split())
    assert body.endswith(" * ]"), body[-20:]
    return [(m.group(1), m.group(2) or "") for m in _DECL.finditer(body[:-4])]


def local_words(ado, program, name):
    """The words of ``local <name> ...`` in *program*, every such line's in
    turn, with a reference to the local itself (an appending line) left
    out and the quotes of a quoted value removed."""
    out = []
    for ln in _program(ado, program):
        m = re.match(r"local %s\s+(.*)$" % re.escape(name), ln)
        if m:
            text = m.group(1).strip()
            if text.startswith('"') and text.endswith('"'):
                text = text[1:-1]
            out.extend(w for w in text.split() if w != "`%s'" % name)
    return out


def return_lists(ado, program):
    """The ``sreturn`` name lists of *program*: ``{n: [names]}`` for each
    ``local _sr_<n> ...`` whose words are names (a list built from another
    local is left out)."""
    out = {}
    for ln in _program(ado, program):
        m = re.match(r"local _sr_(\d+)\s+(.*)$", ln)
        if m and "`" not in m.group(2):
            out[int(m.group(1))] = m.group(2).split()
    return out


def rules(ado, section):
    """The words of ``local <section> ...`` in ``_dash_option_rules``."""
    return local_words(ado, "_dash_option_rules", section)


def families(ado):
    """``_dash_plottype_families``'s lists: ``{family: [types]}``."""
    out = {}
    for ln in _program(ado, "_dash_plottype_families"):
        m = re.match(r'c_local _pt_(\w+)\s+"([^"]*)"$', ln)
        if m:
            out[m.group(1)] = m.group(2).split()
    return out


def _mata_function(mata, head):
    i = mata.index(head)
    return mata[i:mata.index("\n}\n", i)]


def abbreviations(mata):
    """``_dash_expand_plottype_str``'s table: ``[(name, minimum)]``."""
    body = _mata_function(mata, "string scalar _dash_expand_plottype_str(")
    return re.findall(r'\("(\w+)","(\w+)"\)', body)


def aliases(mata):
    """The other spellings ``_dash_expand_plottype_str`` takes:
    ``[(alias, name)]``, sorted."""
    body = _mata_function(mata, "string scalar _dash_expand_plottype_str(")
    return sorted(re.findall(r'if \(name == "(\w+)"\) return\("(\w+)"\)', body))


def stylelist_keys(mata):
    """``_dash_stylelist_keys()``'s words."""
    body = _mata_function(mata, "string scalar _dash_stylelist_keys()")
    return " ".join(re.findall(r'"([^"]*)"', body)).split()


def mapper_types(py):
    """The ``map_<name>`` methods of ``GlyphMapper``, sorted: those it
    defines and those a family's row makes (``map_<name> = <factory>(...)``
    in the class body, ARCH-5)."""
    for node in ast.parse(py).body:
        if isinstance(node, ast.ClassDef) and node.name == "GlyphMapper":
            made = [t.id for n in node.body if isinstance(n, ast.Assign)
                    and isinstance(n.value, ast.Call)
                    for t in n.targets if isinstance(t, ast.Name)]
            return sorted(n[4:] for n in made + [
                n.name for n in node.body if isinstance(n, ast.FunctionDef)]
                if n.startswith("map_"))
    raise ValueError("no GlyphMapper class")


def python_name_lists(py):
    """The module-level constants of *py* that are a literal collection of
    two or more strings: ``{constant: [strings as written]}``.  A
    ``frozenset({...})``, ``frozenset((...))``, tuple, list or set literal
    counts, and a dict literal by its keys; a value built from other names
    does not."""
    out = {}
    for node in ast.parse(py).body:
        if not (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name)):
            continue
        v = node.value
        if (isinstance(v, ast.Call) and isinstance(v.func, ast.Name)
                and v.func.id in ("frozenset", "set", "tuple") and len(v.args) == 1):
            v = v.args[0]
        if isinstance(v, ast.Dict):
            elts = v.keys
        elif isinstance(v, (ast.Set, ast.Tuple, ast.List)):
            elts = v.elts
        else:
            continue
        vals = [e.value for e in elts if isinstance(e, ast.Constant)]
        if len(vals) == len(elts) >= 2 and all(isinstance(x, str) for x in vals):
            out[node.targets[0].id] = vals
    return out


def python_type_sets(py, types):
    """The constants of *py* that list two or more plot-type names and
    nothing else (a dict is not one): ``{constant: [names as written]}``."""
    known = set(types)
    dicts = {n.targets[0].id for n in ast.parse(py).body
             if isinstance(n, ast.Assign) and isinstance(n.value, ast.Dict)
             and isinstance(n.targets[0], ast.Name)}
    return {k: v for k, v in python_name_lists(py).items()
            if k not in dicts and all(x in known for x in v)}


def mata_matrix(mata, head, ncols):
    """The rows of the first string matrix literal -- ``("a", "b" \\ ...)``
    -- in the Mata function whose definition starts with *head*: its
    quoted strings, in order, *ncols* to a row."""
    body = _mata_function(mata, head)
    i = re.search(r'\(\(?"[^"]+",', body).start()
    depth, j, quoted = 0, i, False
    while True:
        c = body[j]
        if c == '"':
            quoted = not quoted
        elif not quoted and c == "(":
            depth += 1
        elif not quoted and c == ")":
            depth -= 1
            if depth == 0:
                break
        j += 1
    cells = re.findall(r'"([^"]*)"', body[i:j])
    assert cells and len(cells) % ncols == 0, (head, len(cells))
    return [tuple(cells[k:k + ncols]) for k in range(0, len(cells), ncols)]


def _mata_code(body):
    """*body* without its ``//`` comments (none of these functions holds
    ``//`` inside a string)."""
    return "\n".join(ln.split("//")[0] for ln in body.split("\n"))


def suboption_rows(mata):
    """``_dash_so_rows``'s tables: ``[(family, full, minimum, stage, kind,
    star, check)]``, the families and their rows in the order written."""
    body = _mata_code(_mata_function(mata, "string matrix _dash_so_rows("))
    marks = list(re.finditer(r'fam == "(\w+)"', body))
    out = []
    for m, nxt in zip(marks, marks[1:] + [None]):
        cells = re.findall(r'"([^"]*)"', body[m.end():nxt.start() if nxt else len(body)])
        assert cells and len(cells) % 6 == 0, (m.group(1), len(cells))
        out.extend((m.group(1),) + tuple(cells[i:i + 6]) for i in range(0, len(cells), 6))
    return out


def repeat_categories(mata):
    """``_dash_rep_cat``'s lists: ``{option: category}`` for every option
    it names (any other is "R", the last copy)."""
    body = _mata_code(_mata_function(mata, "string scalar _dash_rep_cat("))
    out = {}
    for stmt in re.findall(r'if \((.*?)\) return\("(\w+)"\)', body, re.S):
        for name in re.findall(r'"(\w+)"', stmt[0]):
            out[name] = stmt[1]
    return out


def suboption_families(mata):
    """``_dash_so_family``'s rule: ``({option: family}, {category:
    family})`` -- the options it names, and the repeat categories it
    sends to a family."""
    body = _mata_code(_mata_function(mata, "string scalar _dash_so_family("))
    by_name, by_cat = {}, {}
    for cond, fam in re.findall(r'if \((.*?)\) return\("(\w+)"\)', body, re.S):
        if "cat ==" in cond:
            for c in re.findall(r'cat == "(\w+)"', cond):
                by_cat[c] = fam
        else:
            for name in re.findall(r'"(\w+)"', cond):
                by_name[name] = fam
    return by_name, by_cat


def help_plot_types(sthlp):
    """The plot types of the help file's table under ``{marker
    plottypes}``: the ``{cmd:<name>}`` of its rows, between its two
    ``{synoptline}``, in order.  A row's text after `` -- `` is prose."""
    i = sthlp.index("{marker plottypes}")
    a = sthlp.index("{synoptline}", i)
    b = sthlp.index("{synoptline}", a + 1)
    out = []
    for row in sthlp[a:b].split("{synopt:")[1:]:
        out.extend(re.findall(r"\{cmd:(\w+)\}", row.split(" -- ")[0]))
    return out


def help_abbreviations(sthlp):
    """Every ``{cmdab:<least>:<rest>}`` of the help file: ``{(full name,
    its marked shortest spelling)}``."""
    return {(a + b, a) for a, b in re.findall(r"\{cmdab:(\w*):(\w*)\}", sthlp)}
