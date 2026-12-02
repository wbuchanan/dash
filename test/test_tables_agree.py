"""ARCH-3 Phase A (.archplan/PLAN.md TR-3.2): the tables say what the code
says.

``tables/options.tsv`` and ``tables/plot_types.tsv`` describe every option
and plot type.  Each test here reads one list the source writes out by
hand (``table_reads.py``) and holds it equal -- the same words in the same
order -- to what the table gives for it (``scripts/tables.py``).  Until a
list is generated from the table (Phase B), this is what keeps the two
from drifting apart: a change to either side alone fails here.
"""
import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.dirname(_HERE)
sys.path.insert(0, _REPO)
sys.path.insert(0, _HERE)

import ado_reads  # noqa: E402
import table_reads as src  # noqa: E402
from scripts import tables  # noqa: E402


def _read(name):
    with open(os.path.join(_REPO, name), encoding="utf-8") as fh:
        return fh.read()


@pytest.fixture(scope="module")
def ado():
    return _read("dash.ado")


@pytest.fixture(scope="module")
def mata():
    return _read("dash_parse.mata")


@pytest.fixture(scope="module")
def options():
    return tables.load("options")


@pytest.fixture(scope="module")
def plot_types():
    return tables.load("plot_types")


@pytest.fixture(scope="module")
def suboptions():
    return tables.load("suboptions")


@pytest.fixture(scope="module")
def renderer():
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        import dash_render
    return dash_render


# ------------------------------------------------------------ the tables

def test_the_option_table_is_well_formed(options):
    assert tuple(options[0]) == tables.OPTION_COLUMNS
    names = [r["name"] for r in options]
    assert len(names) == len(set(names)), "an option has two rows"
    for r in options:
        # A declaration is the name with its minimum abbreviation in
        # capitals (noDROPBase: -syntax-'s no-prefix form).
        assert r["declare"].lower() in ("", r["name"]), r["name"]
        assert r["arg"] in ("", "string", "string asis"), r["name"]
        assert bool(r["declare"]) == bool(r["plot_syntax"] or r["graph_syntax"]), r["name"]


def test_the_plot_type_table_is_well_formed(plot_types):
    assert tuple(plot_types[0]) == tables.TYPE_COLUMNS
    names = [r["name"] for r in plot_types]
    assert len(names) == len(set(names)), "a plot type has two rows"
    for r in plot_types:
        assert r["name"].startswith(r["abbrev"]), r["name"]


# ------------------------------------------- options: each hand list

@pytest.mark.parametrize("parser", ["plot", "graph"])
def test_the_syntax_declarations_are_the_tables(ado, options, parser):
    assert src.syntax_decls(ado, "_dash_parse_%s_opts" % parser) == \
        tables.syntax(options, parser)


@pytest.mark.parametrize("parser", ["plot", "graph"])
def test_the_sreturn_lists_are_the_tables(ado, options, parser):
    hand = src.return_lists(ado, "_dash_parse_%s_opts" % parser)
    assert hand and hand == tables.returns(options, parser)


def test_the_graph_key_list_is_the_tables(ado, options):
    assert ado_reads.gk_list(ado) == tables.graph_keys(options)


def test_the_json_key_list_is_the_tables(ado, options):
    assert src.local_words(ado, "_dash_plot_opts_to_json", "_oj_all") == \
        tables.json_keys(options)


def test_the_keys_p_drops_are_the_tables(ado, options):
    assert src.local_words(ado, "_dash_plot_opts_to_json", "_dash_p_drops") == \
        tables.p_drops(options)


def test_the_stylelist_keys_are_the_tables(mata, options):
    assert src.stylelist_keys(mata) == tables.stylelist_keys(options)


@pytest.mark.parametrize("section", ["plot", "graph", "flags", "values",
                                     "onevalue", "applies"])
def test_the_option_rules_are_the_tables(ado, options, section):
    hand = src.rules(ado, section)
    assert hand and hand == tables.rules(options, section)


def test_the_shortest_spellings_are_the_declarations_capitals(mata, options):
    """Three hand tables repeat an option's shortest spelling; each is the
    capitals of its declaration (``tables.minimum``)."""
    least = tables.minimums(options)
    # _dash_p_key: the stylelist options, in _dash_stylelist_keys()'s order.
    p_key = src.mata_matrix(mata, "string scalar _dash_p_key(", 2)
    assert p_key == [(k, least[k]) for k in tables.stylelist_keys(options)]
    # _dash_dashonly_list(): the words dash takes and twoway does not.
    only = src.mata_matrix(mata, "string matrix _dash_dashonly_list()", 5)
    assert [(r[0], r[1]) for r in only] == [(k, least[k]) for k in tables.dash_only(options)]
    # scripts/gen_twoway_takes_table.py: the declared options it leaves out.
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "_gen_takes", os.path.join(_REPO, "scripts", "gen_twoway_takes_table.py"))
    gen = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gen)
    assert gen.DECLARED and gen.DECLARED == {k: least[k] for k in gen.DECLARED}


def test_the_repeat_categories_are_the_tables(mata, options):
    hand = src.repeat_categories(mata)
    assert len(hand) == 63 and hand == tables.repeat_categories(options)


def test_the_suboption_families_are_the_tables(mata, options):
    """_dash_so_family: legend() and the two regions by name, the rest by
    how twoway treats a repeat of the option."""
    by_name, by_cat = src.suboption_families(mata)
    assert by_name and by_cat
    want = {r["name"]: by_name.get(r["name"], by_cat.get(r["repeat"], ""))
            for r in options}
    assert {k: v for k, v in want.items() if v} == tables.suboption_families(options)


# ---------------------------------------------------- the help file

def test_the_helps_plot_types_are_the_tables(plot_types):
    hand = src.help_plot_types(_read("dash.sthlp"))
    assert len(hand) == len(set(hand)) == 44
    assert sorted(hand) == sorted(tables.types(plot_types))


def test_the_helps_abbreviations_are_the_tables(options):
    """dash.sthlp underlines the shortest spelling of fifteen options.
    Each that the option table declares is underlined at the table's
    minimum; the rest belong to dash kpi and dash build.  name() is not
    underlined anywhere: a graph's takes no abbreviation, as in twoway."""
    least = tables.minimums(options)
    marked = src.help_abbreviations(_read("dash.sthlp"))
    ours = {(n, a) for n, a in marked if n in least}
    assert ours == {(n, least[n]) for n, _ in ours}
    assert least["name"] == "name"
    assert {n for n, _ in ours} == {
        "saving", "title", "subtitle", "scheme", "colordiscrete",
        "colorvarminmax", "colorkeysrange", "colorkeysreverse", "coloruseplegend"}
    assert {n for n, _ in marked} - set(least) == {
        "fmt", "update", "layout", "brush", "filterposition", "nobrowser"}


# ------------------------------------------- sub-options: each twin

def test_the_suboption_table_is_well_formed(suboptions, options):
    assert tuple(suboptions[0]) == tables.SUBOPTION_COLUMNS
    for r in suboptions:
        assert r["name"].startswith(r["abbrev"]), r
        assert r["kind"] in ("w", "a", "r") and r["star"] in ("0", "1"), r
        assert r["check"] in ("", "N1", "NL", "R", "I") and r["stage"].isdigit(), r
    # Every family an option reads has rows.
    families = {r["family"] for r in suboptions}
    assert set(tables.suboption_families(options).values()) <= families


def test_matas_suboption_rows_are_the_tables(mata, suboptions):
    hand = src.suboption_rows(mata)
    assert len(hand) == 312 and hand == tables.suboption_rows(suboptions)


@pytest.mark.parametrize("family", ["legend", "axlabel", "refline", "axscale",
                                    "title", "axtitle", "region"])
def test_the_renderers_suboption_rows_are_the_tables(renderer, suboptions, family):
    """dash_render.py's twin of each family: the same rows in the same
    order (its stage is a number and its pass-on flag a bool)."""
    twin = renderer._dash_region_table() if family == "region" else \
        getattr(renderer, "_DASH_%s_SUBOPT_TABLE" % family.upper())
    rows = [(r[0], r[1], str(r[2]), r[3], "1" if r[4] else "0", r[5]) for r in twin]
    assert rows and rows == tables.suboption_rows(suboptions, family)


def test_the_renderers_textbox_spellings_are_the_tables(renderer, suboptions):
    """The textbox family's twin in the renderer is a name and its
    shortest spelling, in the table's order."""
    rows = tables.suboption_rows(suboptions, "textbox")
    assert len(rows) == 39
    assert list(renderer._TEXTBOX_SUBOPTS) == [(r[0], r[1]) for r in rows]


def test_the_renderers_clegend_spellings_are_the_tables(renderer, suboptions):
    """clegend()'s list in the renderer is a name and its shortest
    spelling; both are the table's (BUGS.md, 27nov2026: five were not)."""
    rows = tables.suboption_rows(suboptions, "clegend")
    assert renderer._DASH_CLEGEND_SUBOPTS == {r[0]: r[1] for r in rows}


#: Words a renderer constant holds beside the table's names, and why.
_NOT_OPTIONS = {
    # twoway's style options dash does not declare: its catch-all takes
    # them, and a plot naming one still keeps its legend key apart.
    "_DASH_KEY_STYLE_OPTS": {"aalign", "bcolor", "blwidth", "blpattern", "balign"},
    # The share the line between by()'s panels and its texts takes: a
    # part of the layout, not an option.
    "_DASH_BY_SHRINK_SHARES": {"line"},
}


@pytest.fixture(scope="module")
def name_lists():
    return src.python_name_lists(_read("dash_render.py"))


def test_the_renderers_option_constants_are_the_tables(name_lists, options):
    want = tables.python_sets(options)
    assert len(want) == 8
    for const, names in want.items():
        hand = name_lists[const]
        extra = _NOT_OPTIONS.get(const, set())
        assert [x for x in hand if x not in extra] == names, const
        assert set(hand) - set(names) == extra, const
    # The stylelist options are the same options on both sides (the
    # renderer writes them in another order).
    assert sorted(want["_DASH_STYLELIST_NOTE_OPTS"]) == sorted(tables.stylelist_keys(options))


def test_the_renderers_suboption_constants_are_the_tables(name_lists, suboptions):
    """Sixteen constants name the sub-options of one family the renderer
    draws, takes in silence or orders: each is a column entry on that
    family's rows."""
    want = tables.python_sets(suboptions)
    assert len(want) == 16
    for const, names in want.items():
        assert name_lists[const] == names, const
    by_family = {}
    for r in suboptions:
        for e in r["py_sets"].split():
            by_family.setdefault(e.partition(":")[0], set()).add(r["family"])
    assert all(len(f) == 1 for f in by_family.values()), by_family


# ---------------------------------------- plot types: each hand list

def test_the_abbreviation_table_is_the_tables(mata, plot_types):
    assert src.abbreviations(mata) == tables.abbreviations(plot_types)
    assert src.aliases(mata) == tables.aliases(plot_types)


def test_the_plot_type_families_are_the_tables(ado, plot_types):
    hand = src.families(ado)
    assert len(hand) == 10 and hand == tables.families(plot_types)


def test_the_mapper_methods_are_the_tables(plot_types):
    # Every plot type has its own method but pci, a literal type both
    # render loops draw through map_pci_literal (_dash_pc_dispatch's note).
    hand = set(src.mapper_types(_read("dash_render.py"))) - {"pci_literal"}
    assert sorted(hand) == tables.mapper_types(plot_types)
    assert set(tables.types(plot_types)) - hand == {"pci"}


def test_the_renderers_type_constants_are_the_tables(plot_types):
    hand = src.python_type_sets(_read("dash_render.py"), tables.types(plot_types))
    assert len(hand) == 34 and hand == tables.python_sets(plot_types)


# ------------------------------------------------ the two modules' parts

_ADO = '''program define _t_parse, sclass
    version 19
    // a comment
    syntax [, ///
        MColor(string asis)  NAME(string) ///
        noFIT                BOUNDARY ///
        * ///
    ]
    local _sr_1 mcolor name ///
        fit
    local _sr_2 `_gk_all' title2
    local _keys "a b"
    local _keys "`_keys' c"
end
program define _dash_option_rules
    local plot ///
        msize=style  n=int,1@lfit|qfit
    local flags stdp|stdf@lfitci
end
program define _dash_plottype_families
    c_local _pt_univar  "histogram kdensity"
    c_local _pt_ts      "tsline tsrline"
end
'''

_MATA = '''string scalar _dash_expand_plottype_str(string scalar name) {
    tbl = ("scatter","sc") \\
        ("mband","mband")
    if (name == "mbands") return("mband")
    return("")
}

string scalar _dash_stylelist_keys()
{
    return("mcolor msize " +
           "connect")
}
'''


def test_syntax_decls_reads_names_arguments_and_order():
    assert src.syntax_decls(_ADO, "_t_parse") == [
        ("MColor", "string asis"), ("NAME", "string"), ("noFIT", ""), ("BOUNDARY", "")]


def test_return_lists_reads_the_literal_lists_only():
    assert src.return_lists(_ADO, "_t_parse") == {1: ["mcolor", "name", "fit"]}


def test_local_words_follows_an_appended_list():
    assert src.local_words(_ADO, "_t_parse", "_keys") == ["a", "b", "c"]


def test_rules_and_families_read_their_programs():
    assert src.rules(_ADO, "plot") == ["msize=style", "n=int,1@lfit|qfit"]
    assert src.rules(_ADO, "flags") == ["stdp|stdf@lfitci"]
    assert src.families(_ADO) == {"univar": ["histogram", "kdensity"],
                                  "ts": ["tsline", "tsrline"]}


def test_the_mata_readers():
    assert src.abbreviations(_MATA) == [("scatter", "sc"), ("mband", "mband")]
    assert src.aliases(_MATA) == [("mbands", "mband")]
    assert src.stylelist_keys(_MATA) == ["mcolor", "msize", "connect"]


def test_mata_matrix_reads_the_first_literal_alone():
    text = ('string scalar _f(string scalar tok)\n{\n    if (!L) return("")\n'
            '    t = ("mcolor", "mc" \\ "use x(a, b)", "m" \\\n         "c", "")\n'
            '    return("no")\n}\n')
    assert src.mata_matrix(text, "string scalar _f(", 2) == [
        ("mcolor", "mc"), ("use x(a, b)", "m"), ("c", "")]


def test_the_suboption_readers():
    text = ('string matrix _dash_so_rows(string scalar fam)\n{\n    t = J(0, 6, "")\n'
            '    if (fam == "legend") {\n        // not "a" row\n'
            '        t = t \\ ("position", "pos", "1", "a", "1", "" \\\n'
            '                  "rows", "r", "3", "a", "1", "N1")\n    }\n'
            '    else if (fam == "region") {\n'
            '        t = t \\ ("margin", "m", "1", "a", "0", "")\n    }\n    return(t)\n}\n'
            'string scalar _dash_rep_cat(string scalar key)\n{\n'
            '    if (anyof(("xtitle", "ytitle"), k)) return("TA")\n'
            '    if (k == "by") return("B")\n    return("R")\n}\n'
            'string scalar _dash_so_family(string scalar key)\n{\n'
            '    if (_dash_rep_bare(key) == "legend") return("legend")\n'
            '    if (cat == "T" | cat == "TA") return("textbox")\n    return("")\n}\n')
    assert src.suboption_rows(text) == [
        ("legend", "position", "pos", "1", "a", "1", ""),
        ("legend", "rows", "r", "3", "a", "1", "N1"),
        ("region", "margin", "m", "1", "a", "0", "")]
    assert src.repeat_categories(text) == {"xtitle": "TA", "ytitle": "TA", "by": "B"}
    assert src.suboption_families(text) == ({"legend": "legend"},
                                            {"T": "textbox", "TA": "textbox"})


def test_the_help_readers():
    text = ("{cmd:dash} {cmdab:sav:ing}{cmd:(}x{cmd:)} {cmdab:fmt:}\n{marker plottypes}\n"
            "{synoptset 22}{...}\n{synoptline}\n"
            "{synopt:points}{cmd:scatter},\n    {cmd:line}{p_end}\n"
            "{synopt:time}{cmd:tsline} -- against {cmd:tsset}'s variable{p_end}\n"
            "{synoptline}\n{cmd:lfit} is prose\n")
    assert src.help_plot_types(text) == ["scatter", "line", "tsline"]
    assert src.help_abbreviations(text) == {("saving", "sav"), ("fmt", "fmt")}


def test_mapper_types_reads_the_class_alone():
    py = ("x = 1\n\nclass GlyphMapper:\n    def map_line(self):\n        pass\n"
          "    def other(self):\n        pass\n    def map_area(self):\n        pass\n"
          "    map_lfit = _fit_mapper('lfit', _fit_lfit, 'doc')\n"
          "    map_table = {}\n    other = _fit_mapper('x', f, 'd')\n"
          "\nclass Later:\n    def map_no(self):\n        pass\n")
    # a method the class defines, or one a family's row makes (ARCH-5)
    assert src.mapper_types(py) == ["area", "lfit", "line"]
    with pytest.raises(ValueError):
        src.mapper_types("x = 1\n")


def test_python_type_sets_reads_literal_lists_of_types_only():
    py = ('A = frozenset({"line", "area"})\nB = ("area", "line", "bar")\n'
          'C = frozenset(("bar", "line"))\nD = A | {"bar"}\nE = ("line", "red")\n'
          'F = ("line",)\nG = ["bar", "area"]\nH = {"bar": 1, "line": 2}\n')
    assert src.python_name_lists(py) == {
        "A": ["line", "area"], "B": ["area", "line", "bar"], "C": ["bar", "line"],
        "E": ["line", "red"], "G": ["bar", "area"], "H": ["bar", "line"]}
    assert src.python_type_sets(py, ["line", "area", "bar"]) == {
        "A": ["line", "area"], "B": ["area", "line", "bar"], "C": ["bar", "line"],
        "G": ["bar", "area"]}


def _row(**cells):
    return dict({c: "" for c in tables.OPTION_COLUMNS}, **cells)


_ROWS = [
    _row(name="msize", declare="MSIze", arg="string asis", plot_syntax="2",
         plot_return="1.2", json="1", rule_plot="1:style", stylelist="2"),
    _row(name="mcolor", declare="MColor", arg="string asis", plot_syntax="1",
         plot_return="1.1", json="2", p_drop="1", stylelist="1"),
    _row(name="n", declare="N", arg="string", plot_syntax="3", plot_return="2.1",
         rule_plot="3:int 2:int,1@lfit|qfit", rule_applies="1:lfit|qfit",
         rule_value="1", rule_onevalue="1:rbar"),
    _row(name="title", declare="TItle", arg="string asis", plot_syntax="4",
         graph_syntax="1", graph_key="1", graph_return="1.1",
         rule_graph="1:axislist"),
    _row(name="stdf", declare="STDF", plot_syntax="6", rule_flag="1.2:lfitci"),
    _row(name="stdp", declare="STDP", plot_syntax="5", rule_flag="1.1:lfitci"),
    _row(name="discrete", declare="DISCrete", plot_syntax="7", rule_flag="2.1:histogram"),
]


def test_tables_gives_each_option_list_in_its_own_order():
    assert tables.syntax(_ROWS, "plot")[:3] == [
        ("MColor", "string asis"), ("MSIze", "string asis"), ("N", "string")]
    assert tables.syntax(_ROWS, "graph") == [("TItle", "string asis")]
    assert tables.graph_keys(_ROWS) == ["title"]
    assert tables.returns(_ROWS, "plot") == {1: ["mcolor", "msize"], 2: ["n"]}
    assert tables.returns(_ROWS, "graph") == {1: ["title"]}
    assert tables.json_keys(_ROWS) == ["msize", "mcolor"]
    assert tables.p_drops(_ROWS) == ["mcolor"]
    assert tables.stylelist_keys(_ROWS) == ["mcolor", "msize"]


def test_minimum_is_the_leading_capitals():
    for declare, least in [("MLabel", "ml"), ("Msymbol", "m"), ("JITTER", "jitter"),
                           ("xmlabel2", "xmlabel2"), ("noFIT", "nofit"),
                           ("noDROPBase", "nodropb"), ("T1title", "t1"),
                           ("XLA2", "xla2"), ("NOTE", "note"), ("N", "n")]:
        assert tables.minimum(declare) == least, declare
    rows = [_row(name="n", declare="N"), _row(name="weight"),
            _row(name="marker", declare="MARKER", dash_only="2"),
            _row(name="malpha", declare="MALpha", dash_only="1")]
    assert tables.minimums(rows) == {"n": "n", "marker": "marker", "malpha": "mal"}
    assert tables.dash_only(rows) == ["malpha", "marker"]


def test_tables_gives_each_rule_list():
    assert tables.rules(_ROWS, "plot") == ["msize=style", "n=int,1@lfit|qfit", "n=int"]
    assert tables.rules(_ROWS, "graph") == ["title=axislist"]
    assert tables.rules(_ROWS, "applies") == ["n@lfit|qfit"]
    assert tables.rules(_ROWS, "onevalue") == ["n@rbar"]
    assert tables.rules(_ROWS, "values") == ["n"]
    assert tables.rules(_ROWS, "flags") == ["stdp|stdf@lfitci", "discrete@histogram"]
    with pytest.raises(ValueError):
        tables.rules(_ROWS, "nosuch")


def test_tables_refuses_a_place_used_twice_and_a_split_flag_group():
    twice = [_row(name="a", json="1"), _row(name="b", json="1")]
    with pytest.raises(ValueError):
        tables.json_keys(twice)
    split = [_row(name="a", rule_flag="1.1:x"), _row(name="b", rule_flag="1.2:y")]
    with pytest.raises(ValueError):
        tables.rules(split, "flags")


def test_a_place_written_plus_is_the_end_of_its_list():
    rows = [dict(r) for r in _ROWS]
    new = dict(rows[0], name="zz", declare="ZZ", plot_syntax="+", json="+",
               plot_return="1.+", graph_syntax="", graph_return="", graph_key="",
               p_drop="", stylelist="", rule_plot="", rule_graph="", rule_applies="",
               rule_flag="", rule_value="", rule_onevalue="", dash_only="")
    also = dict(new, name="zy", declare="ZY")
    got = tables.syntax(rows + [new, also], "plot")
    assert [d for d, _ in got][-2:] == ["ZZ", "ZY"]
    assert len(got) == len(tables.syntax(rows, "plot")) + 2
    assert tables.json_keys(rows + [new, also])[-2:] == ["zz", "zy"]
    assert tables.returns(rows + [new], "plot")[1][-1] == "zz"
    types = [{"name": "a", "lists": "x:1"}, {"name": "b", "lists": "x:+"},
             {"name": "c", "lists": "x:+"}, {"name": "d", "lists": "x:2"}]
    assert tables.type_lists(types) == {"x": ["a", "d", "b", "c"]}


def test_tables_gives_the_suboption_lists():
    rows = [_row(name="xtitle", repeat="TA", subopt_family="textbox"),
            _row(name="legend", repeat="I", subopt_family="legend"),
            _row(name="mcolor")]
    assert tables.repeat_categories(rows) == {"xtitle": "TA", "legend": "I"}
    assert tables.suboption_families(rows) == {"xtitle": "textbox", "legend": "legend"}
    sub = [dict(zip(tables.SUBOPTION_COLUMNS, t)) for t in [
        ("legend", "position", "pos", "1", "a", "1", ""),
        ("region", "margin", "m", "1", "a", "0", "")]]
    assert tables.suboption_rows(sub)[1] == ("region", "margin", "m", "1", "a", "0", "")
    assert tables.suboption_rows(sub, "legend") == [("position", "pos", "1", "a", "1", "")]


def test_tables_gives_each_plot_type_list():
    rows = [
        {"name": "scatter", "abbrev": "sc", "aliases": "", "mapper": "Y", "families": "",
         "py_sets": ""},
        {"name": "tsrline", "abbrev": "tsrline", "aliases": "", "mapper": "Y",
         "families": "range:2 ts:1", "py_sets": "_R:1"},
        {"name": "mband", "abbrev": "mband", "aliases": "mbands", "mapper": "",
         "families": "", "py_sets": ""},
        {"name": "rarea", "abbrev": "rarea", "aliases": "", "mapper": "Y",
         "families": "range:1", "py_sets": "_R:2 _A:1"},
    ]
    assert tables.python_sets(rows) == {"_R": ["tsrline", "rarea"], "_A": ["rarea"]}
    with pytest.raises(ValueError):
        tables.families([dict(rows[1], families="ts:1"), dict(rows[3], families="ts:1")])
    assert tables.types(rows) == ["scatter", "tsrline", "mband", "rarea"]
    assert tables.abbreviations(rows)[0] == ("scatter", "sc")
    assert tables.aliases(rows) == [("mbands", "mband")]
    assert tables.mapper_types(rows) == ["rarea", "scatter", "tsrline"]
    assert tables.families(rows) == {"range": ["rarea", "tsrline"], "ts": ["tsrline"]}


def test_save_and_load_keep_a_table(tmp_path):
    tables.save("options", tables.OPTION_COLUMNS, _ROWS, root=str(tmp_path))
    assert tables.load("options", root=str(tmp_path)) == _ROWS
