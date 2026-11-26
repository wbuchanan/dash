"""ARCH-2 (25nov2026): a stage of a long program takes and gives its
locals through declared lists (_dash_stg_put / _dash_stg_get in the Mata
library).  A list that misses a local the stage reads, or one a later line
of the caller reads, changes what dash does without a refusal; these tests
read dash.ado and hold the lists complete."""
import os
import re

import pytest

import ado_reads

_ADO_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                         "dash.ado")
with open(_ADO_PATH, encoding="utf-8") as _fh:
    _ADO = _fh.read()
_STAGES = ado_reads.stages(_ADO)
_PROGRAMS = ado_reads.programs(_ADO)
_C_LOCALS = ado_reads.c_locals(_ADO)
with open(os.path.join(os.path.dirname(_ADO_PATH), "dash_parse.mata"),
          encoding="utf-8") as _fh:
    _MATA_SETS = ado_reads.mata_sets(_fh.read())

#: Locals a stage reads before setting them that are not its inputs, each
#: with the reason: ``{stage: {name: why}}``.
READS_ALLOWED = {
    "_dash_seg_options": {
        "_c5_types_": "a family the stage sets itself (_c5_types_gap ...) "
                      "and reads by a built name, _c5_types_`_c5o'"},
    "_dash_vv_scheme_format": {
        "L": "a temporary name the scheme branch makes on its first line "
             "(tempname L B) and reads only inside that branch"},
    "_dash_vv_lists": {name: "set in the stage by Mata (_dash_axlabel_runs, _dash_axis_fmts), under names built at run time"
                       for name in ("_af_nw*", "_af_ok*", "_af_raw*",
                                    "_af_w*", "_alv*", "_alv_ok*")},
    "_dash_spec_filter_vars": {
        "_fu": "set in the stage by unab under a frame prefix "
               "(frame `_F': unab _fu : ...), which the reader does not see"},
}
#: Locals a stage sets that a later line of its caller reads only after
#: setting them itself: ``{stage: {name: why}}``.
GIVES_ALLOWED = {
    "_dash_vv_vars": {
        "B": "a temporary name; the scheme branch that reads B afterwards "
             "makes its own (tempname L B) and runs only for another kind"},
}


def test_there_are_stages():
    assert "_dash_plot_axis_checks" in _STAGES


@pytest.mark.parametrize("stage", sorted(_STAGES))
def test_each_call_hands_over_the_stages_own_lists(stage):
    takes, gives = _STAGES[stage]
    calls = ado_reads.stage_calls(_ADO, stage)
    assert calls, "%s is never called" % stage
    for caller, _i, put, got in calls:
        assert put == takes, (caller, put, takes)
        assert got == gives, (caller, got, gives)


@pytest.mark.parametrize("stage", sorted(_STAGES))
def test_a_stage_reads_only_what_it_takes_or_sets(stage):
    takes, _gives = _STAGES[stage]
    for caller, i, _put, _got in ado_reads.stage_calls(_ADO, stage):
        before = _PROGRAMS[caller][:i - 1]
        bad = [n for n in ado_reads.undeclared_reads(
                   _PROGRAMS[stage], takes, _C_LOCALS, _MATA_SETS, before)
               if n not in READS_ALLOWED.get(stage, {})]
        assert not bad, "%s reads %s and does not take them" % (stage, bad)


@pytest.mark.parametrize("stage", sorted(_STAGES))
def test_a_stage_gives_what_its_caller_reads_afterwards(stage):
    _takes, gives = _STAGES[stage]
    for caller, i, _put, _got in ado_reads.stage_calls(_ADO, stage):
        later = _PROGRAMS[caller][i + 2:]
        bad = [n for n in ado_reads.undeclared_gives(
                   _PROGRAMS[stage], gives, later, _C_LOCALS, _MATA_SETS)
               if n not in GIVES_ALLOWED.get(stage, {})]
        assert not bad, "%s sets %s, which %s reads afterwards" % (
            stage, bad, caller)


def test_what_a_stage_makes_and_loses_stays_inside_it():
    """A tempvar, tempname or tempfile made in a stage is dropped when the
    stage ends, and so is a preserve.  So a stage never gives one back
    (its caller declares the name and hands it in), drops each temporary
    variable itself (the data are then as its caller left them, as they
    were when the lines stood in the caller), and never preserves."""
    for stage, (_takes, gives) in _STAGES.items():
        text = "\n".join(_PROGRAMS[stage])
        for line in _PROGRAMS[stage]:
            if line.strip().startswith("//"):
                continue
            code = line.split(" //", 1)[0]
            assert not re.search(r"(?<![\w:])preserve\b", code), (
                stage, line.strip())
            for more in ado_reads._TEMPS.findall(code):
                kind = re.search(r"(tempname|tempvar|tempfile)", code).group(1)
                for word in more.split():
                    name = word.split("`")[0] + ("*" if "`" in word else "")
                    assert not ado_reads.covered(name, gives), (stage, name)
                    if kind == "tempvar":
                        assert re.search(
                            r"^\s*(?:capture )?(?:frame `\w+': )?(?:quietly )?drop `%s'\s*$"
                            % re.escape(word),
                            text, re.M), "%s never drops `%s'" % (stage, word)


def test_the_allowances_name_real_stages_and_give_reasons():
    for table in (READS_ALLOWED, GIVES_ALLOWED):
        for stage, names in table.items():
            assert stage in _STAGES, stage
            for name, why in names.items():
                assert len(why) > 20, (stage, name)


@pytest.mark.parametrize("stage", sorted(_STAGES))
def test_a_stage_sets_no_local_of_its_callers_caller(stage):
    """c_local in a stage would set a local of the long program, not of
    the program that called it: the long program keeps those lines."""
    bad = [ln.strip() for ln in _PROGRAMS[stage]
           if re.match(r"\s*c_local\b", ln)]
    assert not bad, "%s: %s" % (stage, bad)


@pytest.mark.parametrize("stage", sorted(_STAGES))
def test_a_stage_takes_what_it_gives_back_only_sometimes(stage):
    """A local the caller has set, given back by a stage that sets it only
    inside a block, comes back empty when the block does not run -- unless
    the stage takes it (26nov2026: _at_panels and the by() stage)."""
    takes, gives = _STAGES[stage]
    for caller, i, _put, _got in ado_reads.stage_calls(_ADO, stage):
        bad = ado_reads.lost_values(_PROGRAMS[stage], takes, gives,
                                    _PROGRAMS[caller][:i - 1], _C_LOCALS,
                                    _MATA_SETS)
        assert not bad, "%s gives %s back empty when it does not set them" % (
            stage, bad)

