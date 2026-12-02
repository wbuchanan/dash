"""The served application's tests of test_marker_label_parity.py.

Split from test_marker_label_parity.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_marker_label_parity.py.
"""
import pytest  # noqa: F401

import test_marker_label_parity as _src
from split_helpers import helpers_of
from marker_label_parity_helpers import _DF, _ORIGIN, _both, _labelsets, _write
from test_marker_label_parity import (
    Document,
    _AT_POINT,
    _AT_Y3,
    _BOTH_ENDS,
    _FIRST_POINT,
    _IMMEDIATE,
    _LINE_OPTION_SERVED,
    _MARKER_TYPES,
    _NO_LABEL,
    _REFUSED,
    _drawn_labels,
    _expected,
    _hex,
    _marker_points,
    _markers,
    _served_after_filter,
    _texts_of,
    dr,
    drawn_renderers,
    html,
    json,
    math,
    np,
    plot_for,
    re,
    tp,
    warnings)

pytestmark = pytest.mark.batch


def test_the_partition_covers_every_plot_type_once():
    """A plot type added to dash must be measured and placed here."""
    groups = (_AT_POINT, _BOTH_ENDS, _FIRST_POINT, _NO_LABEL, _REFUSED,
              _IMMEDIATE, _AT_Y3)
    flat = [t for g in groups for t in g]
    assert len(flat) == len(set(flat)), "a type is in two groups"
    assert set(flat) == set(dr._dash_plot_type_names())
    # and the drawing below must now match it -- a guard that fails on the
    # code as it was, where rscatter drew no label at all
    std, srv, _, _ = _both([plot_for("rscatter", {"mlabel": "make"})])
    assert _drawn_labels(std) == _expected("rscatter", "make")


@pytest.mark.parametrize("ptype", _MARKER_TYPES)
@pytest.mark.parametrize("options", [
    {"lcolor": "red"}, {"lwidth": "vthick"}, {"lcolor": "red%50"},
    {"lalpha": "30"},
], ids=["lcolor", "lwidth", "lcolor%", "lalpha"])
def test_the_line_options_leave_every_marker_alone(ptype, options):
    """The markers are the ones drawn with no option: saved for every
    marker type, served as well for ``_LINE_OPTION_SERVED``."""
    served = ptype in _LINE_OPTION_SERVED
    b_std, b_srv, _, _ = _both([plot_for(ptype)], served=served)
    std, srv, std_w, srv_w = _both([plot_for(ptype, options)], served=served)
    pairs = [(b_std, std)]
    if served:
        assert std_w == srv_w
        pairs.append((b_srv, srv))
    for base, fig in pairs:
        assert _markers(base), ptype
        assert _markers(fig) == _markers(base), (ptype, options)


@pytest.mark.parametrize("ptype,kind", [
    ("connected", "Line"), ("rconnected", "Line"), ("dropline", "Segment"),
    ("rcapsym", "Segment"),
])
def test_the_lines_still_take_the_line_options(ptype, kind):
    """twoway: lcolor() and lwidth() style the connecting line, the drop and
    the spike -- the markers keep the scheme's outline."""
    b_std, b_srv, _, _ = _both([plot_for(ptype)])
    std, srv, _, _ = _both([plot_for(ptype, {"lcolor": "red",
                                             "lwidth": "vthick"})])
    for base, fig in ((b_std, std), (b_srv, srv)):
        lines = [r.glyph for r in drawn_renderers(fig)
                 if type(r.glyph).__name__ == kind]
        assert lines and all(g.line_color.lower() == _hex("red")
                             for g in lines), (ptype, kind)
        assert _markers(fig) == _markers(base), ptype


def test_no_label_on_any_type_twoway_leaves_unlabelled():
    """rc 0 and no note in twoway (mspline and mband it refuses, and so does
    dash.ado; a spec that carries one anyway draws nothing).  One sweep, so
    the types dash already left alone are held there too."""
    bad = []
    for ptype in _NO_LABEL + _REFUSED:
        std, srv, std_w, srv_w = _both([plot_for(ptype, {"mlabel": "make"})])
        if std_w != srv_w or [w for w in std_w if "mlabel" in w]:
            bad.append((ptype, "notes", std_w, srv_w))
        if _labelsets(std) or _labelsets(srv):
            bad.append((ptype, "labels", len(_labelsets(std)),
                        len(_labelsets(srv))))
    assert not bad, bad


def test_a_hand_written_second_name_is_as_silent_as_twoway():
    """``line y x, mlabel(zl t)``: rc 0, nothing drawn, nothing said."""
    bad = []
    for ptype in _NO_LABEL:
        std, srv, std_w, srv_w = _both([plot_for(ptype,
                                                 {"mlabel": "make foreign"})])
        if [w for w in std_w + srv_w if "mlabel" in w]:
            bad.append((ptype, std_w))
        if _labelsets(std) or _labelsets(srv):
            bad.append((ptype, "labels"))
    assert not bad, bad


def test_labels_are_drawn_where_twoway_draws_them():
    """Every labelling type, one sweep: each label at the point twoway puts
    it, once, in both modes."""
    bad = []
    for ptype in _AT_POINT + _BOTH_ENDS + _FIRST_POINT + _AT_Y3:
        std, srv, std_w, srv_w = _both([plot_for(ptype, {"mlabel": "make"})])
        want = _expected(ptype, "make")
        if std_w != srv_w:
            bad.append((ptype, "notes", std_w, srv_w))
        if _drawn_labels(std) != want:
            bad.append((ptype, "saved", len(_drawn_labels(std)), len(want)))
        if _drawn_labels(srv) != want:
            bad.append((ptype, "served", len(_drawn_labels(srv)), len(want)))
    assert not bad, bad


@pytest.mark.parametrize("ptype", _BOTH_ENDS)
def test_each_end_is_labelled_exactly_once(ptype):
    """rconnected drew each end twice -- map_line and map_scatter both
    labelled -- which reads as doubled, bolder text."""
    std, srv, _, _ = _both([plot_for(ptype, {"mlabel": "make"})])
    for fig in (std, srv):
        drawn = _drawn_labels(fig)
        assert len(drawn) == 2 * len(_DF) == len(set(drawn)), ptype


@pytest.mark.parametrize("ptype", ("pcscatter", "pcarrow", "pcbarrow"))
def test_the_second_point_carries_no_label(ptype):
    std, srv, _, _ = _both([plot_for(ptype, {"mlabel": "make"})])
    ends = {(round(float(x), 6), round(float(y), 6))
            for x, y in zip(_DF["foreign"], _DF["price"])}
    for fig in (std, srv):
        drawn = _drawn_labels(fig)
        assert drawn and not [d for d in drawn if (d[0], d[1]) in ends]


@pytest.mark.parametrize("ptype", _BOTH_ENDS + ("pcscatter", "pcarrow",
                                                 "pcbarrow"))
def test_the_label_options_reach_every_label(ptype):
    """mlabangle(), mlabcolor() and mlabposition() style both ends alike."""
    opts = {"mlabel": "make", "mlabangle": "45", "mlabcolor": "red",
            "mlabposition": "9"}
    std, srv, std_w, srv_w = _both([plot_for(ptype, opts)])
    assert std_w == srv_w
    for fig in (std, srv):
        sets = _labelsets(fig)
        assert sets and _drawn_labels(fig) == _expected(ptype, "make")
        for ls in sets:
            assert float(ls.angle) == pytest.approx(math.radians(45))
            assert str(ls.text_color).lower() == _hex("red")
            # WP-30 P1.12a (Evidence E5, twoway measured): 9 o'clock is
            # -(radius + default gap): radius 2.93334 px (half symbolsize
            # medium 1.52778 rs at 3.84 px per rs; pcarrow/pcbarrow use half
            # the scheme marker size) + gsize label_gap 2pt (2.66667 px).
            assert ls.x_offset == pytest.approx(
                -(1.52778 * 2.88 * (4 / 3) / 2 + 2 * (4 / 3)))
            assert ls.y_offset == 0


def test_an_out_of_range_angle_on_an_arrow_is_reported_and_drawn_flat():
    """Measured: on pcarrow and pcbarrow twoway prints "textangle must be
    between -360.000 and 360.000" for mlabangle(400), returns rc 0 and
    draws the arrows without their labels.  dash.ado passes it (twoway's
    rc is 0).  Flipped (WP-47 basic:PT-15): "the renderer names it and
    draws the labels horizontal" was wrong because twoway draws no label;
    dash prints twoway's line as a note and draws none
    (marker_fidelity_truth.json A01)."""
    for ptype in ("pcarrow", "pcbarrow"):
        std, srv, std_w, srv_w = _both([plot_for(ptype, {
            "mlabel": "make", "mlabangle": "400"})])
        want = ["dash: textangle must be between -360.000 and 360.000"]
        pick = lambda ws: [w for w in ws if "mlabangle" in w
                           or "textangle" in w]
        assert pick(std_w) == want, std_w
        assert pick(srv_w) == want, srv_w
        for fig in (std, srv):
            assert _drawn_labels(fig) == []


def test_a_per_plot_qualifier_labels_only_the_qualified_ends():
    """rscatter and pcscatter draw their labels from the rows their markers
    come from, so a qualified layer labels only the qualified rows."""
    for ptype in ("rscatter", "pcscatter", "pcarrow"):
        std, srv, _, _ = _both([plot_for(ptype, {"mlabel": "make"},
                                         if_expr="foreign==1")])
        sub = _DF[_DF["foreign"] == 1]
        want = _expected(ptype, "make", df=sub)
        assert _drawn_labels(std) == want, ptype
        assert _drawn_labels(srv) == want, ptype


def test_each_end_of_a_range_is_labelled_on_its_own():
    """Measured (m6): with hi missing on observation 1 and lo missing on
    observation 2, rcapsym, rconnected and rscatter label observation 1 at
    its low end only and observation 2 at its high end only -- 18 labels,
    as the saved dashboard draws them.  (The served app's range source
    drops an observation with either end missing, markers and all -- a
    divergence of the markers reported separately; there, as everywhere,
    no label is drawn without its marker.)"""
    df = _DF.copy()
    df.loc[0, "price"] = np.nan
    df.loc[1, "mpg"] = np.nan
    for ptype in _BOTH_ENDS:
        std, srv, _, _ = _both([plot_for(ptype, {"mlabel": "make"})], df=df)
        drawn = _drawn_labels(std)
        assert len(drawn) == 2 * len(df) - 2, (ptype, len(drawn))
        assert [d for d in drawn if d[2] == "AMC Concord"] == [
            (2930.0, 22.0, "AMC Concord")], ptype
        assert [d for d in drawn if d[2] == "AMC Pacer"] == [
            (3350.0, 4749.0, "AMC Pacer")], ptype
        for fig in (std, srv):
            pts = _marker_points(fig)
            assert _drawn_labels(fig) and all(
                (x, y) in pts for x, y, _ in _drawn_labels(fig)), ptype


def test_a_paired_coordinate_label_goes_with_its_observation():
    """dash draws a paired-coordinate observation only when all four of its
    coordinates are present, and its label with it -- never a label with no
    point under it.  (twoway draws the first point, and its label, when only
    the second point is missing: measured, nine labels for ten observations
    with one second point and one first point missing.  The help says so.)"""
    df = _DF.copy()
    df.loc[0, "price"] = np.nan
    for ptype in ("pcscatter", "pcarrow", "pcbarrow"):
        std, srv, _, _ = _both([plot_for(ptype, {"mlabel": "make"})], df=df)
        for fig in (std, srv):
            drawn = _drawn_labels(fig)
            if ptype == "pcscatter":
                # Flipped (WP-47 basic:PT-15): dropping the row was wrong
                # because twoway labels the first point of a row missing
                # only its second (marker_fidelity_truth.json H01).
                assert len(drawn) == len(df), (ptype, len(drawn))
                assert "AMC Concord" in [d[2] for d in drawn], ptype
                continue
            assert len(drawn) == len(df) - 1, (ptype, len(drawn))
            assert "AMC Concord" not in [d[2] for d in drawn], ptype


def test_a_missing_label_variable_is_named_on_the_new_types():
    """A spec written by hand that names a variable the data lacks is named
    once, as on scatter (dash.ado refuses it from a command)."""
    for ptype in ("rscatter", "pcscatter", "pcarrow", "pcbarrow"):
        std, srv, std_w, srv_w = _both([plot_for(ptype,
                                                 {"mlabel": "nosuchvar"})])
        want = ["dash: mlabel(nosuchvar): the variable is not in the data; "
                "drawing no labels."]
        assert [w for w in std_w if "mlabel" in w] == want, (ptype, std_w)
        assert [w for w in srv_w if "mlabel" in w] == want, (ptype, srv_w)
        assert _labelsets(std) == [] and _labelsets(srv) == []


def test_a_label_variable_named_x_or_y_does_not_move_the_labels():
    """rscatter and pcscatter stack their points in columns named x and y;
    a label variable of that name must not take their place."""
    df = _DF.copy()
    df["x"] = [f"L{i}" for i in range(len(df))]
    df["y"] = [f"M{i}" for i in range(len(df))]
    for ptype in ("rscatter", "pcscatter"):
        for lab in ("x", "y"):
            std, srv, _, _ = _both([plot_for(ptype, {"mlabel": lab})], df=df)
            assert _drawn_labels(std) == _expected(ptype, lab, df=df), (
                ptype, lab)
            assert _drawn_labels(srv) == _expected(ptype, lab, df=df)


@pytest.mark.parametrize("ptype", _AT_POINT + _BOTH_ENDS + _FIRST_POINT
                         + _AT_Y3)
def test_a_value_labelled_variable_draws_its_labels(ptype):
    std, srv, std_w, srv_w = _both([plot_for(ptype, {"mlabel": "foreign"})])
    assert std_w == srv_w
    want = sorted(t for _, _, t in _expected(ptype, "foreign"))
    want = sorted({"0": "Domestic", "1": "Foreign"}[t] for t in want)
    for fig in (std, srv):
        assert sorted(_texts_of(fig)) == want, ptype


def test_jsonio_keys_the_labels_by_variable():
    """valueLabels {"foreign": {...}}, valueLabelNames {"foreign": "origin"}:
    what jsonio out ... metaprint(vallabs labelnames) writes."""
    std, srv, _, _ = _both([plot_for("scatter", {"mlabel": "foreign"})],
                           value_labels={"foreign": dict(_ORIGIN)})
    for fig in (std, srv):
        assert set(_texts_of(fig)) == {"Domestic", "Foreign"}


def test_an_unlabelled_value_is_its_number_whatever_the_format():
    """Measured: label define part 0 "Zero" 1 "One", format %9.2f -- 2 and 3
    are drawn "2" and "3", not "2.00"."""
    std, srv, _, _ = _both([plot_for("scatter", {"mlabel": "rep"})],
                           value_labels={"quality": {"3": "Fair"}},
                           label_names={"rep": "quality"},
                           formats={"rep": "%9.2f"})
    want = sorted({3.0: "Fair", 4.0: "4", 5.0: "5"}[v] for v in _DF["rep"])
    for fig in (std, srv):
        assert sorted(_texts_of(fig)) == want


def test_mlabformat_does_not_touch_a_value_label():
    std, srv, std_w, srv_w = _both([plot_for("scatter", {
        "mlabel": "foreign", "mlabformat": "%9.2f"})])
    assert not std_w and not srv_w, (std_w, srv_w)
    for fig in (std, srv):
        assert set(_texts_of(fig)) == {"Domestic", "Foreign"}


@pytest.mark.parametrize("fmt,present", [
    (None, ["1.5", "2.25", "3", "4.5", "5", "6.75", "7", "8"]),
    ("%9.2f", ["1.50", "2.25", "3.00", "4.50", "5.00", "6.75", "7.00",
               "8.00"]),
], ids=["no format", "%9.2f"])
def test_a_missing_numeric_label_is_a_dot(fmt, present):
    """Measured: "." whatever the format; dash drew NaN, or nothing."""
    std, srv, _, _ = _both([plot_for("scatter", {"mlabel": "gap"})],
                           formats={"gap": fmt} if fmt else None)
    for fig in (std, srv):
        assert sorted(_texts_of(fig)) == sorted(present + [".", "."])


def test_a_missing_value_labelled_value_is_a_dot():
    df = _DF.copy()
    df.loc[[2, 5], "foreign"] = np.nan
    std, srv, _, _ = _both([plot_for("scatter", {"mlabel": "foreign"})],
                           df=df)
    for fig in (std, srv):
        texts = _texts_of(fig)
        assert texts.count(".") == 2 and "NaN" not in texts, texts


@pytest.mark.parametrize("ptype", ["rscatter", "pcscatter", "dropline"])
def test_a_served_filter_keeps_the_label_column(ptype):
    """The text column a LabelSet draws is named by the variable alone,
    never by whether the rows hold a missing value: a served filter redraws
    rscatter's, pcscatter's and dropline's sources through the mapper, and
    a column that exists only while a missing label is in view would leave
    the live LabelSet naming a column its source no longer has."""
    df = _DF.copy()
    df["gap"] = [np.nan, 2.0, 3.0, 4.0, np.nan, 6.0, 7.0, 8.0, 9.0, 10.0]
    fig, fields = _served_after_filter(ptype, df, "gap", "1.0")
    assert fields, ptype
    for field, cols in fields:
        assert field in cols, (ptype, field, cols)
    want = _expected(ptype, "gap", df=df[df["foreign"] == 1])
    assert _drawn_labels(fig) == want, ptype


def test_mlabformat_writes_a_missing_value_as_a_dot():
    std, srv, _, _ = _both([plot_for("scatter", {"mlabel": "gap",
                                                 "mlabformat": "%9.1f"})])
    for fig in (std, srv):
        texts = _texts_of(fig)
        assert texts.count(".") == 2 and "" not in texts, texts


class TestAdversarialMarkerLabels(helpers_of(_src.TestAdversarialMarkerLabels)):
    # ---- injection: markup and code in a value label ----------------------
    def test_markup_in_a_value_label_is_carried_as_text(self):
        """A LabelSet is canvas text: the label is drawn as written and
        never reaches the page as markup."""
        bad = "</script><script>alert(1)</script>"
        hostile = {"origin": {"0": bad, "1": "Foreign"}}
        std, srv, _, _ = _both([plot_for("scatter", {"mlabel": "foreign"})],
                               value_labels=hostile)
        for fig in (std, srv):
            assert bad in _texts_of(fig)
        # The page is written from the SAME hostile labels.  It was
        # test_mode_parity's page, whose data labels foreign
        # Domestic/Foreign, so the payload never entered it and the absence
        # check below could not fail (measured 24sep2026).
        spec = tp._spec([plot_for("scatter", {"mlabel": "foreign"})])
        _, sp, dp = _write(spec, _DF, hostile, {"foreign": "origin"})
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            page = dr.DashRenderer(sp, dp).render()
        assert bad not in page and "<script>alert(1)" not in page
        # ...and it is IN the page, as text: the embedded document (which
        # Bokeh HTML-escapes, so only its decoded form holds the raw text)
        # draws it, or the absence above is of a label that was dropped.
        blocks = re.findall(r'<script type="application/json" id="[^"]+">'
                            r'\s*(.*?)\s*</script>', page, re.S)
        docs = [d for b in blocks
                for d in json.loads(html.unescape(b)).values()]
        assert len(docs) == 1, f"{len(docs)} embedded documents"
        figs = [m for m in tp._walk_models(Document.from_json(docs[0]))
                if type(m).__name__ == "figure"]
        assert figs and bad in _texts_of(figs[0])
