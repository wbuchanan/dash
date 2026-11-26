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


# ---- stages (ARCH-2) ----

_STAGED = '''program define _stage_one
    version 19
    mata: _dash_stg_get("n g_*")
    // a comment
    if `n' == 0 {
        local seen "`g_title'"
    }
    foreach k in a b {
        local made_`k' "`g_`k''"
    }
    local out = `n' + `late'
    _dash_helper x
    mata: st_local("m", "v"); st_local("m2", st_local("m"))
    mata: st_local("fam_`k'", st_local("src_`k'"))
    _dash_namer `"some "text" here"' named_one
    display "`named_one' `fam_7'"
    mata: _dash_stg_put("out g_*")
end

program define _dash_helper
    c_local helped 1
end

program define _dash_namer
    args text into
    c_local `into' "x"
end

program define _parent
    local n 1
    mata: _dash_stg_put("n g_*")
    _stage_one
    mata: _dash_stg_get("out g_*")
    display "`out' `helped' `seen'"
end
'''


def test_programs_cuts_the_text_into_programs():
    p = ado_reads.programs(_STAGED)
    assert sorted(p) == ["_dash_helper", "_dash_namer", "_parent",
                         "_stage_one"]
    assert p["_dash_helper"] == ["    c_local helped 1"]


def test_stage_lists_reads_the_opening_and_closing_lines():
    p = ado_reads.programs(_STAGED)
    assert ado_reads.stage_lists(p["_stage_one"]) == (
        ["n", "g_*"], ["out", "g_*"])
    assert ado_reads.stage_lists(p["_parent"]) is None
    assert ado_reads.stage_lists(p["_dash_helper"]) is None


def test_stages_names_only_stages():
    assert ado_reads.stages(_STAGED) == {
        "_stage_one": (["n", "g_*"], ["out", "g_*"])}


def test_stage_calls_reads_the_lines_beside_the_call():
    assert ado_reads.stage_calls(_STAGED, "_stage_one") == [
        ("_parent", 2, ["n", "g_*"], ["out", "g_*"])]
    assert ado_reads.stage_calls(_STAGED, "_dash_helper") == []


def test_covered_knows_names_and_families():
    assert ado_reads.covered("n", ["n", "g_*"])
    assert ado_reads.covered("g_title", ["n", "g_*"])
    assert ado_reads.covered("g_*", ["g_*"])
    assert not ado_reads.covered("made_*", ["g_*"])
    assert not ado_reads.covered("late", ["n", "g_*"])


def test_c_locals_maps_a_program_to_what_it_sets_in_its_caller():
    assert ado_reads.c_locals(_STAGED)["_dash_helper"] == {"helped"}
    assert ado_reads.c_locals(_STAGED)["_parent"] == set()
    assert ado_reads.c_locals(_STAGED)["_dash_namer"] == {
        ado_reads.NAMED_BY_CALLER}


def test_bare_words_are_the_names_a_call_may_hand_over():
    assert ado_reads._bare_words(
        """    _dash_namer `"some "text" here"' named_one""") == {"named_one"}
    assert ado_reads._bare_words('    _dash_x "a b" `c\' 12 d_e') == {"d_e"}


def test_local_events_lists_reads_and_sets_in_order():
    p = ado_reads.programs(_STAGED)
    ev = ado_reads.local_events(p["_stage_one"], ado_reads.c_locals(_STAGED))
    flat = {i: (r, s) for i, r, s in ev}
    lines = p["_stage_one"]

    def at(start):
        return next(i for i, ln in enumerate(lines)
                    if ln.strip().startswith(start))

    assert flat[at("if `n'")][0] == {"n"}
    r, s = flat[at("local seen")]
    assert r == {"g_title"} and s == {"seen"}
    r, s = flat[at("local made_")]
    assert "g_*" in r and "k" in r and "made_*" in s
    r, s = flat[at("_dash_helper x")]
    assert s == {"helped"}
    # One Mata line that sets m and then reads it reads nothing of before.
    r, s = flat[at("mata: st_local")]
    assert "m" not in r and s == {"m", "m2"}
    # A program that sets the name it is given sets the bare word passed.
    r, s = flat[at("_dash_namer")]
    assert s == {"named_one"}
    # A run-time name inside st_local("...") is a family.
    r, s = flat[at('mata: st_local("fam_')]
    assert "src_*" in r and "fam_*" in s


def test_undeclared_reads_finds_the_one_not_taken():
    p = ado_reads.programs(_STAGED)
    assert ado_reads.undeclared_reads(
        p["_stage_one"], ["n", "g_*"],
        ado_reads.c_locals(_STAGED)) == ["late", "src_*"]
    assert ado_reads.undeclared_reads(
        p["_stage_one"], ["n", "g_*", "late", "src_*"],
        ado_reads.c_locals(_STAGED)) == []


def test_undeclared_gives_finds_what_the_caller_reads_afterwards():
    p = ado_reads.programs(_STAGED)
    later = p["_parent"][4:]
    cl = ado_reads.c_locals(_STAGED)
    assert ado_reads.undeclared_gives(
        p["_stage_one"], ["out", "g_*"], later, cl) == ["helped", "seen"]
    assert ado_reads.undeclared_gives(
        p["_stage_one"], ["out", "g_*", "helped", "seen"], later, cl) == []


# ---- Mata functions that set locals in the program that calls them ----

_MATA = '''
real scalar _dash_fixed(string scalar text)
{
    st_local("_row", "1")
    st_local("_text", text)
    return(-1)
}

void _dash_into(string scalar text, string scalar name)
{
    st_local(name, text)
}

string scalar _dash_pure(string scalar a)
{
    return(st_local("a") + a)
}

real scalar _dash_asks(string scalar name)
{
    return(strlen(st_local(name)))
}

void _dash_outer(string scalar text)
{
    (void) _dash_fixed(text)
}
'''


def test_mata_sets_reads_the_library():
    m = ado_reads.mata_sets(_MATA)
    assert m["_dash_fixed"] == {"_row", "_text"}
    assert m["_dash_into"] == {ado_reads.NAMED_BY_CALLER}
    assert m["_dash_pure"] == set()
    assert m["_dash_asks"] == {ado_reads.READS_BY_NAME}
    # What a called function sets is the caller's too.
    assert m["_dash_outer"] == {"_row", "_text"}


def test_mata_named_reads_the_names_handed_as_text():
    assert ado_reads._mata_named(
        'mata: _dash_into(st_local("g_x"), "_ntc")') == {"_ntc"}
    assert ado_reads._mata_named(
        """mata: _dash_merge(st_local("gk"), "g_`gk'", "_gafter_`gk'")"""
    ) == {"g_*", "_gafter_*"}
    assert ado_reads._mata_named(
        'mata: _dash_comma_pos(st_local("rest"), "cpos")') == {"cpos"}
    assert ado_reads._mata_named('mata: _dash_x("two words", "1")') == set()


def test_local_events_follows_a_mata_function():
    m = ado_reads.mata_sets(_MATA)
    lines = ['    mata: st_local("rc", strofreal(_dash_fixed(st_local("t"))))',
             '    mata: _dash_into(st_local("t"), "_got")',
             """    mata: _dash_into(st_local("t"), "g_`k'")"""]
    ev = ado_reads.local_events(lines, None, m)
    assert ev[0][2] == {"rc", "_row", "_text"}
    assert ev[1][2] == {"_got"}
    assert "g_*" in ev[2][2] and "g_*" in ev[2][1]


def test_local_events_sees_a_set_after_an_if_and_every_tempname():
    lines = ["    if `: length local a' local b : copy local a",
             "    tempname one two",
             "    tempvar fam_`k'",
             "    if `x' local dyn_`k' 1",
             "    local c : word count `: list uniq d'",
             "    foreach w of local e {"]
    ev = {i: (r, s) for i, r, s in ado_reads.local_events(lines)}
    assert ev[0][1] == {"b"} and "a" in ev[0][0]
    assert ev[1][1] == {"one", "two"}
    assert ev[2][1] == {"fam_*"}
    assert ev[3][1] == {"dyn_*"}
    assert ev[4][1] == {"c"}
    assert ev[5][1] == {"w"} and "e" in ev[5][0]


def test_a_mata_line_that_rewrites_a_local_reads_it_first():
    lines = ['    mata: st_local("acc", st_local("acc") + " more")',
             '    mata: st_local("m", "v"); st_local("n", st_local("m"))']
    ev = {i: (r, s) for i, r, s in ado_reads.local_events(lines)}
    assert "acc" in ev[0][0] and ev[0][1] == {"acc"}
    assert "m" not in ev[1][0] and ev[1][1] == {"m", "n"}


def test_undeclared_reads_counts_a_local_the_caller_set_and_the_stage_resets():
    """`if `c' local x 2' then a read of x: the stage sets x only under a
    condition, so the caller's x is an input."""
    body = ["    if `c' local x 2", "    display `x'"]
    before = ["    local x 1", "    local c 0"]
    assert ado_reads.undeclared_reads(body, []) == ["c"]
    assert ado_reads.undeclared_reads(body, [], before=before) == ["c", "x"]
    assert ado_reads.undeclared_reads(body, ["c", "x"], before=before) == []


def test_undeclared_reads_trusts_a_loop_variable_and_a_plain_top_level_set():
    before = ["    local k 9", "    local y 1", "    local z 1"]
    body = ["    forvalues k = 1/3 {", "        display `k'", "    }",
            "    local y 2", "    display `y'",
            "    if 1 {", "        local z 2", "    }", "    display `z'"]
    assert ado_reads.undeclared_reads(body, [], before=before) == ["z"]


def test_with_stages_joins_a_program_and_the_stages_it_calls():
    text = ado_reads.with_stages(_STAGED, "_parent")
    assert "local n 1" in text and "local out = `n' + `late'" in text
    assert "c_local helped 1" not in text  # a helper, not a stage
    assert ado_reads.with_stages(_STAGED, "_dash_helper") == \
        "    c_local helped 1"
    assert ado_reads.with_stages(_STAGED, "_no_such_program") == ""


def test_local_events_reads_a_hand_over_as_sets_and_reads():
    lines = ['    mata: _dash_stg_put("a g_*")', "    _dash_stage",
             '    mata: _dash_stg_get("b g_*")']
    ev = ado_reads.local_events(lines)
    assert ev[0][1:] == ({"a", "g_*"}, set())
    assert ev[-1][1:] == (set(), {"b", "g_*"})


def test_list_reads_names_the_macros_of_a_list_function():
    f = ado_reads._list_reads
    assert f("    if `: list ptype in _pt_univar' {") == {"ptype", "_pt_univar"}
    assert f("    local u : list uniq _sel_v") == {"_sel_v"}
    assert f("    local n : list sizeof names") == {"names"}
    assert f("    local both : list a | b") == {"a", "b"}
    assert f("""    if `: list posof "x y" in keep' continue""") == {"keep"}
    assert f("    local d : list dups _gk_all") == {"_gk_all"}
    assert f("    local x 1") == set()


def test_local_events_counts_a_list_function_as_a_read():
    ev = ado_reads.local_events(["    if `: list ptype in _pt_univar' {"])
    assert ev[0][1] == {"ptype", "_pt_univar"}


def test_undeclared_reads_does_not_count_the_stages_closing_hand_over():
    body = ['    mata: _dash_stg_get("a")', "    _dash_helper",
            '    mata: _dash_stg_put("a fam_*")']
    before = ["    local a 1", "    local fam_x 2"]
    assert ado_reads.undeclared_reads(body, ["a"], before=before) == []


def test_local_events_counts_a_local_named_to_a_mata_function_as_read():
    m = ado_reads.mata_sets(_MATA)
    ev = ado_reads.local_events(
        ['    mata: st_local("n", strofreal(_dash_asks("_acc")))',
         '    mata: _dash_outer(st_local("t"))'], None, m)
    assert "_acc" in ev[0][1] and ev[0][2] == {"n"}
    assert ev[1][2] == {"_row", "_text"}


def test_inlined_puts_a_stages_lines_where_it_is_called():
    ado = "\n".join([
        "program define _stg",
        '    mata: _dash_stg_get("a")',
        "    local b 2",
        '    mata: _dash_stg_put("b")',
        "end",
        "program define _long",
        "    local a 1",
        '    mata: _dash_stg_put("a")',
        "    _stg",
        '    mata: _dash_stg_get("b")',
        "    display `b'",
        "end", ""])
    text = ado_reads.inlined(ado, "_long")
    assert "\n    _stg\n" not in text
    assert text.index("local a 1") < text.index("local b 2") < text.index(
        "display `b'")


def test_lost_values_names_a_give_set_only_inside_a_block():
    before = ["    local n 1", "    local m 1"]
    stage = ['    mata: _dash_stg_get("x")',
             "    local m 2",
             "    if `x' {",
             "        local n 2",
             "    }",
             '    mata: _dash_stg_put("n m")']
    assert ado_reads.lost_values(stage, ["x"], ["n", "m"], before) == ["n"]
    assert ado_reads.lost_values(stage, ["x", "n"], ["n", "m"], before) == []


def test_a_python_line_reads_and_sets_locals_by_name():
    events = ado_reads.local_events([
        '    python: _M.setLocal("out", f(_M.getLocal("spec")))'])
    assert events == [(0, {"spec"}, {"out"})]


def test_a_copy_run_may_name_the_graph_key_list():
    keys = ado_reads.gk_list()
    assert keys[:3] == ["title", "subtitle", "note"] and len(keys) == len(
        set(keys))
    text = ("    local _sr_1 `_gk_all' title2\n"
            '    mata: _dash_sret_copy(st_local("_sr_1"), "g_")\n')
    pairs = ado_reads.copy_pairs(text)
    assert pairs[0] == ("g_title", "title") and pairs[-1] == (
        "g_title2", "title2")
    assert len(pairs) == len(keys) + 1


def test_a_mata_function_may_set_a_family_under_a_built_name():
    mata = "\n".join([
        "void _dash_demo(string scalar t)",
        "{",
        '    st_local("_seg_" + strofreal(1), t)',
        '    t = st_local("_other_" + strofreal(1))',
        "}", ""])
    assert ado_reads.mata_sets(mata)["_dash_demo"] == {"_seg_*"}

