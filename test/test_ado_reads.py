"""test/ado_reads.py: which s() results a stretch of dash.ado writes
(ARCH-2, 25nov2026)."""
import os

import ado_reads

_ADO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dash.ado")

_TEXT = '''
    local _sr_k title subtitle ///
        note
    mata: _dash_sret_copy(st_local("_sr_k"), "")
    sreturn local alcolor ""
    sreturn local mlabel : copy local mlab
    local _sr_g title note
    mata: _dash_sret_copy(st_local("_sr_g"), "g_")
    sreturn local _recast_kind literal
'''


def test_copy_pairs_reads_runs_and_lines_in_order():
    assert ado_reads.copy_pairs(_TEXT) == [
        ("title", "title"), ("subtitle", "subtitle"), ("note", "note"),
        ("mlabel", "mlab"), ("g_title", "title"), ("g_note", "note")]


def test_copy_pairs_of_nothing():
    assert ado_reads.copy_pairs("display 1\n") == []


def test_copies_asks_for_one_name():
    assert ado_reads.copies(_TEXT, "note")
    assert ado_reads.copies(_TEXT, "note", "g_note")
    assert ado_reads.copies(_TEXT, "mlab", "mlabel")
    assert not ado_reads.copies(_TEXT, "subtitle", "g_subtitle")
    assert not ado_reads.copies(_TEXT, "alcolor")


def test_sreturned_names_every_key():
    assert ado_reads.sreturned(_TEXT) == {
        "title", "subtitle", "note", "alcolor", "mlabel", "g_title",
        "g_note", "_recast_kind"}


def test_the_ado_hands_its_options_back():
    """The real file: both parsers hand title back, the plot parser under
    g_ as well; no run names a key twice."""
    with open(_ADO, encoding="utf-8") as fh:
        ado = fh.read()
    pairs = ado_reads.copy_pairs(ado)
    assert ("title", "title") in pairs and ("g_title", "title") in pairs
    plot = ado[ado.index("program define _dash_parse_plot_opts"):]
    plot = plot[:plot.index("\nend\n")]
    keys = [k for k, _n in ado_reads.copy_pairs(plot)]
    assert len(keys) == len(set(keys)), sorted(
        k for k in set(keys) if keys.count(k) > 1)
