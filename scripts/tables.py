"""The option table and the plot-type table (ARCH-3, .archplan/PLAN.md).

``tables/options.tsv`` and ``tables/plot_types.tsv`` describe, one row
each, every option and every plot type dash knows; ``tables/suboptions.tsv``
holds the sub-options, one row for each in each family, and an option's
row names the family it reads (``subopt_family``).  This module loads them
and gives back each list the code writes out by hand today, in the order
the code writes it: the ``syntax`` declarations, the ``sreturn`` name
lists, the graph-wide key list, the JSON key list, the rows of
``_dash_option_rules``, the plot-type families, the abbreviation table and
the renderer's constants that list plot types.

Phase A (TR-3.2): ``test/test_tables_agree.py`` proves each of those equals
the list in the source.  Phase B (TR-3.3): ``scripts/gen_tables.py`` writes
most of them into the source between marker comments, and
``test/test_tables_generated.py`` holds that text to the tables.  The
tables are read when the code is written, never when dash runs.

The files are tab-separated, with one header line.  A cell holding several
entries separates them by one space.  Where a list's order is not the
table's row order, the entry carries its place: ``<place>:<value>`` or, for
a bare membership, just ``<place>``.  A place may have two parts,
``<list>.<place>``, when a consumer keeps several lists (the ``sreturn``
runs, the flag groups of ``_dash_option_rules``).
A place written ``+`` (``+``, ``4.+``, ``<list>:+``) is the end of the list:
a new row is added to a list without renumbering it.
"""
import csv
import os
import re

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TABLES = os.path.join(REPO, "tables")

OPTION_COLUMNS = (
    "name", "declare", "arg", "plot_syntax", "graph_syntax", "graph_key",
    "plot_return", "graph_return", "json", "p_drop", "stylelist",
    "rule_plot", "rule_graph", "rule_applies", "rule_flag", "rule_value",
    "rule_onevalue", "dash_only", "repeat", "subopt_family", "py_sets")
SUBOPTION_COLUMNS = ("family", "name", "abbrev", "stage", "kind", "star", "check",
                     "py_sets")
TYPE_COLUMNS = ("name", "abbrev", "aliases", "mapper", "families", "py_sets", "lists")
FIRST_WORD_COLUMNS = ("word", "word2", "min", "min2", "key", "program", "chooser",
                      "active", "bokeh_min")
#: dash's own subcommand words (program dash in dash.ado): no first word
#: of first_words.tsv may be spelled as one.
FAMILY_OPTION_COLUMNS = ("family", "name", "min", "takes_value", "drawn", "route")
#: cmd_options.tsv (WP-54): an option only the Stata command takes, of a
#: command that is also a twoway plot type.
CMD_OPTION_COLUMNS = ("command", "name", "min", "takes_value", "switch", "active")
SUBCOMMANDS = ("kpi", "image", "build", "clear", "serve", "notebook")


def load(name, root=TABLES):
    """The rows of ``tables/<name>.tsv``: a list of ``{column: cell}``."""
    with open(os.path.join(root, name + ".tsv"), encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t", quoting=csv.QUOTE_NONE))


def save(name, columns, rows, root=TABLES):
    """Write *rows* as ``tables/<name>.tsv`` (used to write the tables the
    first time; afterwards they are edited by hand)."""
    os.makedirs(root, exist_ok=True)
    with open(os.path.join(root, name + ".tsv"), "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, columns, delimiter="\t", quoting=csv.QUOTE_NONE,
                           lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, "") for c in columns})


_LAST = float("inf")


def _place(text):
    """``"3"`` -> ``(3,)``; ``"4.12"`` -> ``(4, 12)``.  A part written
    ``+`` is the end of its list: ``"+"`` and ``"4.+"`` come after every
    numbered place, in the table's row order."""
    return tuple(_LAST if p == "+" else int(p) for p in text.split("."))


def _entries(cell):
    """The entries of a cell as ``[(place, value)]``; a bare place has the
    value ``""``."""
    out = []
    for e in cell.split():
        place, _, value = e.partition(":")
        out.append((_place(place), value))
    return out


def _ordered(rows, column):
    """``[(place, value, row)]`` over every entry of *column*, by place."""
    out = [(place, value, r) for r in rows for place, value in _entries(r[column])]
    places = [p for p, _, _ in out if _LAST not in p]
    if len(set(places)) != len(places):
        dup = sorted({p for p in places if places.count(p) > 1})
        raise ValueError("%s: place used twice: %r" % (column, dup))
    return sorted(out, key=lambda t: t[0])


# ---------------------------------------------------------------- options

def minimum(declare):
    """The shortest spelling ``syntax`` takes for a declaration: its
    leading capitals, in lower case (``MLabel`` -> ``ml``); the whole name
    when it has none (``xmlabel2``); with the ``no`` of a ``noNAME``
    declaration kept in front (``noFIT`` -> ``nofit``)."""
    pre = "no" if declare[:2] == "no" and declare[2:3].isupper() else ""
    body = declare[len(pre):]
    n = 0
    while n < len(body) and (body[n].isupper() or (n and body[n].isdigit()
                                                   and body[:n].isupper())):
        n += 1
    return pre + (body[:n] if n else body).lower()


def minimums(rows):
    """``{option: its shortest spelling}`` for every declared option."""
    return {r["name"]: minimum(r["declare"]) for r in rows if r["declare"]}


def dash_only(rows):
    """The names of ``_dash_dashonly_list()``'s rows, in order."""
    return [r["name"] for _, _, r in _ordered(rows, "dash_only")]


def syntax(rows, parser):
    """The declarations of ``_dash_parse_<parser>_opts``'s ``syntax``, in
    order: ``[(declare, arg)]`` (*arg* is ``""`` for an option that takes
    none)."""
    return [(r["declare"], r["arg"]) for _, _, r in _ordered(rows, parser + "_syntax")]


def graph_keys(rows):
    """``_dash_gk_list``'s keys, in order."""
    return [r["name"] for _, _, r in _ordered(rows, "graph_key")]


def returns(rows, parser):
    """The ``sreturn`` name lists of a parser: ``{list number: [names]}``."""
    out = {}
    for place, _, r in _ordered(rows, parser + "_return"):
        out.setdefault(place[0], []).append(r["name"])
    return out


def json_keys(rows):
    """``_dash_plot_opts_to_json``'s key list, in order."""
    return [r["name"] for _, _, r in _ordered(rows, "json")]


def p_drops(rows):
    """The keys ``p()`` drops from a plot's record, in order."""
    return [r["name"] for _, _, r in _ordered(rows, "p_drop")]


def stylelist_keys(rows):
    """``_dash_stylelist_keys()``'s words, in order."""
    return [r["name"] for _, _, r in _ordered(rows, "stylelist")]


def rules(rows, section):
    """The words of one list of ``_dash_option_rules``, in order.

    *section* is ``plot`` or ``graph`` (``<option>=<rule>``), ``applies``
    or ``onevalue`` (``<option>@<types>``), ``values`` (``<option>``) or
    ``flags`` (``<option>|<option>...@<types>``, one word a group).
    """
    if section in ("plot", "graph"):
        return ["%s=%s" % (r["name"], v) for _, v, r in _ordered(rows, "rule_" + section)]
    if section in ("applies", "onevalue"):
        return ["%s@%s" % (r["name"], v) for _, v, r in _ordered(rows, "rule_" + section)]
    if section == "values":
        return [r["name"] for _, _, r in _ordered(rows, "rule_value")]
    if section == "flags":
        groups = {}
        for place, v, r in _ordered(rows, "rule_flag"):
            g = groups.setdefault(place[0], ([], set()))
            g[0].append(r["name"])
            g[1].add(v)
        out = []
        for n in sorted(groups):
            names, types = groups[n]
            if len(types) != 1:
                raise ValueError("flag group %d names more than one type list" % n)
            out.append("|".join(names) + "@" + types.pop())
        return out
    raise ValueError(section)


def repeat_categories(rows):
    """``{option: how twoway treats a repeat of it}`` for every option
    with a category of its own (``_dash_rep_cat``; the rest are "R")."""
    return {r["name"]: r["repeat"] for r in rows if r["repeat"]}


def suboption_families(rows):
    """``{option: the sub-option family it reads}`` (``_dash_so_family``)."""
    return {r["name"]: r["subopt_family"] for r in rows if r["subopt_family"]}


# ------------------------------------------------------------ sub-options

def suboption_rows(rows, family=None):
    """The rows of ``tables/suboptions.tsv`` as ``_dash_so_rows`` writes
    them: ``[(family, full, minimum, stage, kind, star, check)]``, or one
    family's rows without the family."""
    out = [tuple(r[c] for c in SUBOPTION_COLUMNS[:7]) for r in rows]
    return out if family is None else [t[1:] for t in out if t[0] == family]


# ------------------------------------------------------------- plot types

def types(rows):
    """The plot types, in the table's order."""
    return [r["name"] for r in rows]


def abbreviations(rows):
    """``_dash_expand_plottype_str``'s table: ``[(name, minimum)]``."""
    return [(r["name"], r["abbrev"]) for r in rows]


def aliases(rows):
    """The other spellings of a plot type: ``[(alias, name)]``, by alias."""
    return sorted((a, r["name"]) for r in rows for a in r["aliases"].split())


def mapper_types(rows):
    """The types ``GlyphMapper`` has a ``map_<name>`` method for, sorted."""
    return sorted(r["name"] for r in rows if r["mapper"] == "Y")


def _named_lists(rows, column):
    out = {}
    for r in rows:
        for e in r[column].split():
            name, _, place = e.partition(":")
            out.setdefault(name, []).append((_place(place), r["name"]))
    for name, v in out.items():
        places = [p for p, _ in v if _LAST not in p]
        if len(set(places)) != len(places):
            raise ValueError("%s %s: place used twice" % (column, name))
    return {f: [n for _, n in sorted(v, key=lambda t: t[0])] for f, v in out.items()}


def families(rows):
    """The lists of ``_dash_plottype_families``: ``{family: [types]}``, each
    in the order the program writes it."""
    return _named_lists(rows, "families")


def type_lists(rows):
    """The named lists of plot types the code writes in place (the
    ``lists`` column): ``{list: [types]}``, each in the order written.
    ``scripts/gen_tables.py`` writes one on every line tagged with its
    name."""
    return _named_lists(rows, "lists")


def python_sets(rows):
    """The constants of ``dash_render.py`` that list the names of a table
    (plot types, options, or the sub-options of a family): ``{constant:
    [names]}``, each in the order the source writes it."""
    return _named_lists(rows, "py_sets")


# ------------------------------------------------------------ first words

def spellings(word, minimum):
    """Every spelling of *word* its minimum cell takes, shortest first: a
    cell of one entry is the shortest spelling and every prefix of the
    word from that length on is taken; a cell of several entries is the
    closed list of spellings (tables/README.md, ``first_words.tsv``)."""
    entries = minimum.split()
    if len(entries) == 1:
        return tuple(word[:n] for n in range(len(entries[0]), len(word) + 1))
    return tuple(sorted(entries, key=lambda e: (len(e), e)))


def first_words(rows):
    """``_dash_first_words()``'s rows: one tuple of the table's nine cells
    a row, in the table's order."""
    return [tuple(r[c] for c in FIRST_WORD_COLUMNS) for r in rows]


def family_options(rows, family):
    """``_dash_family_opts()``'s rows for *family*: ``(name, min, takes
    value, drawn, route)``, in the table's order."""
    return [tuple(r[c] for c in FAMILY_OPTION_COLUMNS[1:])
            for r in rows if r["family"] == family]


def cmd_options(rows):
    """``_dash_cmd_only()``'s rows: ``(command, name, min, takes value,
    switch, active)``, in the table's order."""
    return [tuple(r[c] for c in CMD_OPTION_COLUMNS) for r in rows]


def first_word_sets(rows):
    """``dash_magic.py``'s ``_FIRST_WORDS``: ``[(spellings of word,
    spellings of word2, key, active)]``, in the table's order."""
    return [(spellings(r["word"], r["min"]),
             spellings(r["word2"], r["min2"]) if r["word2"] else (),
             r["key"], r["active"] == "1") for r in rows]


def _taken(spelling, types):
    """What already owns *spelling* as a first word: a twoway plot type
    (a prefix of its name from its shortest spelling on, or an alias) or
    a subcommand; ``""`` when nothing does."""
    if spelling in SUBCOMMANDS:
        return "a dash subcommand"
    for r in types:
        if (len(spelling) >= len(r["abbrev"]) and r["name"].startswith(spelling)) \
                or spelling in r["aliases"].split():
            return "a twoway plot type"
    return ""


def check_first_words(rows, types):
    """Raise ``ValueError`` naming the row and the rule for a table of
    first words the code cannot be written from: a key or a pair of words
    used twice, a cell of the wrong form, a shortest spelling that is no
    prefix of its word, or a one-word row a twoway plot type or a
    subcommand already owns."""
    keys, words = set(), set()
    for n, r in enumerate(rows, 2):
        where = "first_words.tsv line %d (%s%s)" % (
            n, r["word"], " " + r["word2"] if r["word2"] else "")
        pair = (r["word"], r["word2"])
        if r["key"] in keys:
            raise ValueError("%s: the key %s is used twice" % (where, r["key"]))
        if pair in words:
            raise ValueError("%s: the words are used twice" % where)
        keys.add(r["key"])
        words.add(pair)
        if not re.match(r"^(g[a-z]+|c_[a-z][a-z0-9_]*|[a-z]+)$", r["key"]):
            raise ValueError("%s: the key %r is not a key" % (where, r["key"]))
        if not re.match(r"^_dash_[a-z_]+$", r["program"]):
            raise ValueError("%s: the program %r is not a dash program"
                             % (where, r["program"]))
        if r["active"] not in ("0", "1"):
            raise ValueError("%s: active is %r, not 0 or 1" % (where, r["active"]))
        if bool(r["word2"]) != bool(r["min2"]):
            raise ValueError("%s: word2 and min2 go together" % where)
        for word, minimum in ((r["word"], r["min"]), (r["word2"], r["min2"])):
            if not word:
                continue
            if not re.match(r"^[a-z][a-z0-9_]*$", word):
                raise ValueError("%s: %r is not a lower-case word" % (where, word))
            entries = minimum.split()
            if not entries:
                raise ValueError("%s: %s has no shortest spelling" % (where, word))
            if len(entries) == 1 and not word.startswith(entries[0]):
                raise ValueError("%s: %s is not a prefix of %s"
                                 % (where, entries[0], word))
        if not r["word2"]:
            for s in spellings(r["word"], r["min"]):
                owner = _taken(s, types)
                if owner:
                    raise ValueError("%s: the spelling %s is taken by %s"
                                     % (where, s, owner))
