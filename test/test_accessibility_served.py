"""The served application's tests of test_accessibility.py.

Split from test_accessibility.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_accessibility.py.
"""
import pytest  # noqa: F401

import test_accessibility as _src
from split_helpers import helpers_of
from accessibility_helpers import SPEC_A, SPEC_B, _SCATTER
from test_accessibility import (
    Button,
    DataTable,
    MultiChoice,
    RangeSlider,
    Select,
    Slider,
    Tabs,
    Toggle,
    _attrs,
    _both,
    _cards,
    _figures,
    _hooks_of,
    _kpi,
    _render_pair,
    _served_models,
    _spec,
    _standalone_page,
    dr)


class TestFigureNames(helpers_of(_src.TestFigureNames)):
    def test_role_img_and_title_name_both_modes(self):
        for mode, models in _both(SPEC_A).items():
            names = sorted(_attrs(f).get("aria-label", "")
                           for f in _figures(models))
            roles = {_attrs(f).get("role") for f in _figures(models)}
            # Flipped: was {"img"}.  A figure built with its own toolbar
            # holds focusable controls (the toolbar's Bokeh logo link), and
            # role="img" makes its children presentational: axe's
            # nested-interactive on six example pages (WP-31 K6 follow-up).
            assert roles == {"group"}, (mode, roles)
            assert names == ["Mileage by weight",
                             "scatter of mpg versus weight, 1 more layer"], (
                mode, names)


class TestWidgetNames(helpers_of(_src.TestWidgetNames)):
    def test_every_filter_type_has_an_aria_label(self):
        for spec in (SPEC_A, SPEC_B):
            for mode, models in _both(spec).items():
                ws = [m for m in models if isinstance(
                    m, (Select, MultiChoice, RangeSlider, Slider))]
                assert ws, mode
                for w in ws:
                    assert _attrs(w) == {"role": "group",
                                         "aria-label": w.title}, (
                        mode, type(w).__name__, _attrs(w))
        kinds = {type(m).__name__ for m in _both(SPEC_B)["saved"]}
        assert {"MultiChoice", "RangeSlider", "Slider"} <= kinds, kinds

    def test_reset_table_toggle_and_table(self):
        for mode, models in _both(SPEC_B).items():
            reset = [m for m in models if isinstance(m, Button)
                     and "dash_filter_reset" in (m.tags or [])]
            assert [_attrs(b) for b in reset] == [
                {"role": "group", "aria-label": "Reset filters"}], mode
            tog = [m for m in models if isinstance(m, Toggle)]
            assert [_attrs(t) for t in tog] == [
                {"role": "group",
                 "aria-label": "Show or hide the data table"}], mode
            dts = [m for m in models if isinstance(m, DataTable)]
            assert [_attrs(t) for t in dts] == [
                {"role": "region",
                 "aria-label": "Data table of scatter of mpg versus weight"}
            ], mode

    def test_the_slider_handles_are_named_once_both_modes(self):
        _r, _w, page = _standalone_page(SPEC_B)
        assert page.count('"name":"dash_slider_names"') == 1
        doc, models = _served_models(SPEC_B)
        hooks = [c for c in doc.callbacks._js_event_callbacks.get(
            "document_ready", []) if c.name == "dash_slider_names"]
        assert len(hooks) == 1
        assert sorted(type(s).__name__ for s in hooks[0].args["sliders"]) \
            == ["RangeSlider", "Slider"]
        assert hooks[0].code == dr._DASH_SLIDER_NAMES_JS
        assert dr._dash_slider_names_hook([]) == []
        assert "dash_slider_names" not in _standalone_page(SPEC_A)[2]


class TestKpiCards(helpers_of(_src.TestKpiCards)):
    def test_role_group_and_name_both_modes(self):
        for mode, models in _both(SPEC_A).items():
            cards = _cards(models)
            assert [_attrs(c) for c in cards] == [
                {"role": "group", "aria-label": "Average mileage"}], mode

    def test_an_untitled_card_is_named_by_its_name(self):
        spec = _spec([_SCATTER], kpis=[_kpi("k9", title="")])
        for mode, models in _both(spec).items():
            assert [_attrs(c) for c in _cards(models)] == [
                {"role": "group", "aria-label": "k9"}], mode


class TestTabsAndHeader(helpers_of(_src.TestTabsAndHeader)):
    def test_tablist_region_and_status(self):
        for mode, models in _both(SPEC_A).items():
            tabs = [m for m in models if isinstance(m, Tabs)]
            assert [_attrs(t) for t in tabs] == [
                {"role": "region", "aria-label": "Dashboard tabs"}], mode
        # The served recompute cue exists only under a live session
        # (_dash_worker_wanted), so its line in the generated app is read.
        import inspect
        tmpl = dr._dash_source_of(dr.ServerAppBuilder)
        i = tmpl.index("name='dash_updating'")
        assert ("html_attributes={'role': 'status', 'aria-live': 'polite'}"
                in tmpl[i:i + 300])

    def test_the_keys_hook_is_registered_once_both_modes(self):
        _r, _w, page = _standalone_page(SPEC_A)
        assert page.count('"name":"dash_tabs_keys"') == 1, \
            page.count("dash_tabs_keys")
        doc, _models = _served_models(SPEC_A)
        hooks = _hooks_of(doc)
        assert len(hooks) == 1
        assert [t.id for t in hooks[0].args["tabs"]] == [
            m.id for m in _models if isinstance(m, Tabs)]

    def test_no_tabs_no_hook(self):
        assert dr._dash_tabs_keys_hook([]) == []
        doc, _m = _served_models(SPEC_B)
        assert _hooks_of(doc) == []
        _r, _w, page = _standalone_page(SPEC_B)
        assert "dash_tabs_keys" not in page


@pytest.mark.parametrize("name,spec", [("a11y_a", SPEC_A),
                                       ("a11y_b", SPEC_B)])
def test_both_modes_carry_the_same_attributes(name, spec):
    pair = _render_pair(name, spec)

    def attrs(tree, out):
        if isinstance(tree, tuple) and tree and isinstance(tree[-1], tuple) \
                and tree[-1][:1] == ("attrs",):
            out.append((tree[0], tree[-1][1]))
        if isinstance(tree, (list, tuple)):
            for x in tree:
                attrs(x, out)
        return out
    std = attrs(pair["std"]["tree"], [])
    srv = attrs(pair["srv"]["tree"], [])
    assert std and std == srv, (std, srv)
