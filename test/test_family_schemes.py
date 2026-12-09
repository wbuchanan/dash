"""What graph box, graph pie and graph matrix take from a scheme (WP-53
SC-1): the reader's values against Stata's own pictures under each of the
26 shipped schemes (``family_scheme_chain_truth.json``,
scripts/extract_family_scheme_chain.py) and against Stata's scheme files
(``scheme_truth.json``, scripts/extract_scheme_truth.py)."""
import pytest

import dash_render as dr
import graph_shapes_helpers as gh
from legend_box_helpers import SCHEMES

DRAWN = gh.family_samples("family_scheme_chain_truth.json")


def _sides(truth):
    """The fixture's ``[left, right, top, bottom]`` in the reader's
    order, ``[left, right, bottom, top]``."""
    left, right, top, bottom = truth
    return [left, right, bottom, top]


def _near(got, want):
    """Two ``#rrggbb`` colours within one step a channel."""
    return max(abs(int(got[i:i + 2], 16) - int(want[i:i + 2], 16))
               for i in (1, 3, 5)) <= 1


@pytest.fixture(scope="module")
def parsers():
    return {name: dr.SchemeParser(name) for name in DRAWN}


class TestFamilySchemeEntries:

    def test_fills_are_the_colours_stata_draws(self, parsers):
        """A box's fill, a slice's fill and the matrix marker's colour
        are Stata's under every scheme: the p# colour at ``intensity
        box`` and ``intensity pie`` (toward black under s1rcolor), and
        ``color matrix``."""
        assert len(parsers) == 26
        for name, sp in parsers.items():
            drawn = DRAWN[name]
            for fam, got in (("box", sp.box_fill), ("pie", sp.pie_fill)):
                want = drawn[fam]["fills"]
                assert len(want) == 4 and all(
                    _near(g, w) for g, w in zip(got, want)), (name, fam)
            assert all(_near(g, o[0]) for g, o in zip(
                sp.box_line, drawn["box"]["outline"])), name
            assert _near(sp.matrix_color,
                         drawn["matrix"]["circles"][0][0]), name

    def test_values_are_the_scheme_files(self, parsers):
        """The gaps, the intensities, the median's look, the pie's
        angle, direction, explode distance and margins, and the matrix
        marker's size and the diagonal's box are what Stata's files
        say."""
        for name, sp in parsers.items():
            box, pie, mat = (SCHEMES[name][k] for k in ("box", "pie", "matrix"))
            assert box["written"] and pie["written"] and mat["written"]
            assert (sp.box_gap, sp.box_group_gap, sp.box_supgroup_gap,
                    sp.box_outer_gap) == (
                box["box_gap"], box["box_groupgap"], box["box_supgroupgap"],
                box["box_outergap"]), name
            assert sp.box_fill_intensity == box["box_intensity"], name
            assert sp.box_medtype == box["keys"]["medtypestyle boxplot"], name
            assert sp.box_margin_sides == _sides(box["boxgraph_margin_sides"]), name
            assert sp.hbox_margin_sides == _sides(box["hboxgraph_margin_sides"]), name
            assert sp.pie_angle == 90 and sp.pie_clockwise is True, name
            assert sp.pie_fill_intensity == pie["pie_intensity"], name
            assert sp.pie_explode_rs == pytest.approx(
                pie["pie_explode"]["value"], abs=1e-3), name
            assert sp.pie_label_gap_rs == pie["pielabel_gap"]["value"], name
            assert sp.pie_label_style == "none", name
            assert sp.pie_margin_sides == _sides(pie["piegraph_margin_sides"]), name
            assert sp.pie_region_margin_sides == _sides(
                pie["piegraph_region_margin_sides"]), name
            keys = mat["keys"]
            assert sp.matrix_symbol == keys["symbol matrix"], name
            assert sp.matrix_symbolsize == keys["symbolsize matrix"], name
            assert sp.matrix_label_box_color == keys[
                "color mat_label_box"], name
            assert sp.matrix_label_boxed == (
                keys["yesno mat_label_box"] == "yes"), name
            assert sp.matrix_plotregion_color == keys[
                "color matrix_plotregion"], name
            assert sp.matrix_plotreg_margin_sides == _sides(
                mat["matrix_plotreg_margin_sides"]), name
            assert sp.matrix_mlabel_gap_rs == pytest.approx(
                mat["matrix_mlblgap"]["value"], abs=1e-3), name
            assert (sp.matrix_slope1, sp.matrix_knot1, sp.matrix_slope2) == (
                0.3, 4, 1), name
        # The schemes that differ from s2color in these keys.
        assert parsers["sj"].box_medtype == "cline"
        assert parsers["sj"].box_fill_intensity == 1.0
        assert parsers["economist"].box_outer_gap == 0
        assert parsers["s1rcolor"].matrix_label_boxed is False
