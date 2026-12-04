"""The text the tables write is what the tables give (ARCH-3 Phase B,
.archplan/PLAN.md TR-3.4).

``scripts/gen_tables.py`` writes blocks of ``dash.ado``, ``dash_parse.mata``
and ``dash_render.py`` between ``BEGIN table`` and ``END table`` comment
lines, and the run of plot types on every line tagged ``types: <list>``.
The first test here fails when one of them is edited by hand, when a
table row changes and the script is not run, or when a block's markers
are removed.
"""
import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.dirname(_HERE)
sys.path.insert(0, os.path.join(_REPO, "scripts"))

import gen_tables as gen  # noqa: E402
import tables  # noqa: E402


from common_helpers import _repo_read as _read  # noqa: E402,F401


# --------------------------------------------------- the drift guard

@pytest.mark.parametrize("name", gen.FILES)
def test_the_generated_text_is_what_the_tables_give(name):
    text = _read(name)
    assert gen.render(text, name) == text, \
        "%s differs from tables/: run scripts/gen_tables.py" % name


def test_every_block_is_marked_once():
    for name, given in gen.blocks().items():
        text = _read(name)
        for bid in given:
            assert text.count(" BEGIN table %s (" % bid) == 1, (name, bid)
            assert text.count(" END table %s\n" % bid) == 1, (name, bid)


def test_the_blocks_cover_the_consumers():
    b = gen.blocks()
    assert len(b["dash.ado"]) == 25
    assert len(b["dash_parse.mata"]) == 15
    assert len(b["dash_render.py"]) == 53
    assert list(b["dash_magic.py"]) == ["first_words"]
    # The renderer's constants written by hand are named, with the reason.
    held = set()
    for t in ("plot_types", "options", "suboptions"):
        held |= set(tables.python_sets(tables.load(t)))
    assert held - set(b["dash_render.py"]) == set(gen.PY_BY_HAND) | set(gen.PY_DICTS)


def test_every_list_of_the_table_is_written_somewhere():
    """A tagged line or a ``types.<list>`` block names a list of the
    table, and no list of the table is left unread."""
    lists = gen.type_lists()
    used = set()
    for name in gen.FILES:
        for ln in _read(name).split("\n"):
            m = gen._TAG.search(ln)
            b = gen._BEGIN.match(ln)
            if m:
                used.add(m.group(2))
            elif b and b.group(3).startswith("types."):
                used.add(b.group(3)[6:])
    assert used == set(lists), sorted(set(lists) ^ used)
    assert len(lists) == 68


def test_main_checks_without_writing():
    before = {n: _read(n) for n in gen.FILES}
    assert gen.main(["--check"]) == 0
    assert {n: _read(n) for n in gen.FILES} == before


# ------------------------------------------------- the layout functions

def test_fill_breaks_before_the_width():
    assert gen.fill(["aa", "bb", "cc"], 5) == ["aa bb", "cc"]
    assert gen.fill(["aa", "bb"], 5, sep="|") == ["aa|bb"]
    assert gen.fill(["abcdefgh", "x"], 5) == ["abcdefgh", "x"]
    assert gen.fill([]) == []


def test_ado_list_continues_every_line_but_the_last():
    assert gen.ado_list("local a", ["x", "y", "z"], width=3) == \
        ["local a ///", "    x y ///", "    z"]


def test_ado_lines_writes_one_word_a_line():
    assert gen.ado_lines("local plot", ["a=num", "b=int@bar"]) == \
        ["local plot ///", "    a=num ///", "    b=int@bar"]


def test_ado_syntax_writes_three_declarations_a_line():
    out = gen.ado_syntax([("TItle", "string asis"), ("NODRAW", ""),
                          ("COLORALLOWMULTIPLEVALUESHERE", ""), ("Xb", "string")])
    assert out == [
        "syntax [, ///",
        "    TItle(string asis)        NODRAW                    "
        "COLORALLOWMULTIPLEVALUESHERE ///",
        "    Xb(string) ///",
        "    * ///",
        "]"]


def test_quoted_ends_every_name_with_a_comma():
    assert gen.quoted(["a", "b", "c"], width=10) == ['"a", "b",', '"c",']


def test_mata_rows_writes_one_row_a_line():
    assert gen.mata_rows([("a", "b"), ("c", "d")], "t = ") == \
        ['t = ("a", "b" \\', '     "c", "d")']
    assert gen.mata_rows([("a", "b")], "t = t \\ ") == ['t = t \\ ("a", "b")']


def test_repeat_lines_write_one_test_a_category():
    cats = {"p": "F", "title": "T", "note": "T", "by": "B"}
    assert gen.repeat_lines(cats) == [
        'if (k == "p") return("F")',
        'if (anyof(("title", "note"), k)) return("T")',
        'if (k == "by") return("B")']
    long = {"opt%02d" % i: "L" for i in range(12)}
    out = gen.repeat_lines(long)
    assert out[0].startswith('if (anyof(("opt00", ') and len(out) == 2
    assert out[-1].endswith('"opt11"), k)) return("L")')


def test_type_run_finds_the_longest_run_and_its_separator():
    types = ["bar", "line", "rbar", "dot"]
    ln = 'local a "bar rbar dot" // types: x'
    a, b, sep = gen.type_run(ln, types)
    assert (ln[a:b], sep) == ("bar rbar dot", " ")
    ln = 'lw=style@bar|line  x=int@dot|bar|rbar'
    a, b, sep = gen.type_run(ln, types)
    assert (ln[a:b], sep) == ("dot|bar|rbar", "|")
    ln = 'if (anyof(("bar", "dot"), t)) x = "line"'
    a, b, sep = gen.type_run(ln, types)
    assert (ln[a:b], sep) == ('bar", "dot', '", "')
    assert gen.type_run("local a 1", types) is None
    # A name inside a longer word is not a type.
    assert gen.type_run("local a barx linex", types) is None


# ------------------------------------------------------------- render

_TEXT = """program define p
    // BEGIN table one (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    local a old
    // END table one
    local b "dot bar" // types: pair
    local c 3
end"""


def test_render_writes_blocks_at_the_markers_indent_and_tagged_runs():
    out = gen.render(_TEXT, "dash.ado", given={"one": ["local a ///", "    x y"]},
                     lists={"pair": ["bar", "line", "dot"]}, types=["bar", "line", "dot"])
    assert out.split("\n")[2:4] == ["    local a ///", "        x y"]
    assert '    local b "bar line dot" // types: pair' in out.split("\n")
    assert gen.render(out, "dash.ado", given={"one": ["local a ///", "    x y"]},
                      lists={"pair": ["bar", "line", "dot"]},
                      types=["bar", "line", "dot"]) == out


def test_render_writes_a_list_block_in_each_language():
    kw = dict(given={}, lists={"pair": ["bar", "dot"]}, types=["bar", "dot"])
    py = ("x = (\n    # BEGIN table types.pair (generated by scripts/gen_tables.py)\n"
          "    old\n    # END table types.pair\n    )")
    assert gen.render(py, "dash_render.py", **kw).split("\n")[2] == '    "bar", "dot",'
    mata = py.replace("#", "//")
    assert gen.render(mata, "dash_parse.mata", **kw).split("\n")[2] == '    "bar", "dot"'
    with pytest.raises(ValueError, match="no list 'pair'"):
        gen.render(py, "dash_render.py", given={}, lists={}, types=["bar", "dot"])


def test_render_refuses_what_the_tables_do_not_give():
    kw = dict(lists={"pair": ["bar", "dot"]}, types=["bar", "dot"])
    with pytest.raises(ValueError, match="no block 'one'"):
        gen.render(_TEXT, "dash.ado", given={}, **kw)
    with pytest.raises(ValueError, match="no markers for two"):
        gen.render(_TEXT, "dash.ado", given={"one": [], "two": []}, **kw)
    with pytest.raises(ValueError, match="no END line"):
        gen.render(_TEXT.replace("END table one", "END table on"), "dash.ado",
                   given={"one": []}, **kw)
    with pytest.raises(ValueError, match="no list 'pair'"):
        gen.render(_TEXT, "dash.ado", given={"one": []}, lists={}, types=["bar", "dot"])
    with pytest.raises(ValueError, match="no run of plot types"):
        gen.render(_TEXT.replace('"dot bar"', '"x"'), "dash.ado", given={"one": []}, **kw)


def test_blocks_reads_another_folder_of_tables(tmp_path):
    for n, cols in (("options", tables.OPTION_COLUMNS),
                    ("suboptions", tables.SUBOPTION_COLUMNS),
                    ("plot_types", tables.TYPE_COLUMNS),
                    ("first_words", tables.FIRST_WORD_COLUMNS)):
        rows = tables.load(n)
        if n == "plot_types":
            rows = rows + [dict(rows[0], name="zztype", abbrev="zztype", aliases="",
                                families="", py_sets="", lists="")]
        tables.save(n, cols, rows, root=str(tmp_path))
    b = gen.blocks(root=str(tmp_path))
    assert b["dash_parse.mata"]["abbreviations"][-1] == '    ("zztype","zztype")'
    assert gen.type_lists(root=str(tmp_path)) == gen.type_lists()
