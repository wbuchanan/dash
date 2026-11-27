"""The served application's tests of test_kpi_security.py.

Split from test_kpi_security.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_kpi_security.py.
"""
import pytest  # noqa: F401

import test_kpi_security as _src
from split_helpers import helpers_of
from test_kpi_security import (  # noqa: F401
    _FOREIGN_MEAN, _KPI_TEXT_PAYLOADS, _cards, _html, _kpi_spec,
    _pick_foreign_one, _saved, _served_doc, _tags, json)


class TestKpiTextIsNeverMarkupOrMaths(helpers_of(_src.TestKpiTextIsNeverMarkupOrMaths)):
    @pytest.mark.parametrize("field", ["title", "subtitle"])
    @pytest.mark.parametrize("payload", _KPI_TEXT_PAYLOADS)
    def test_the_served_card_before_and_after_a_filter_moves(
            self, tmp_path, field, payload):
        doc = _served_doc(tmp_path, _kpi_spec(**{field: payload}))
        cards = _cards(doc)
        assert cards, "no KPI card in the served document"
        _pick_foreign_one(doc)
        after = _cards(doc)
        assert _FOREIGN_MEAN in " ".join(d.text for d in after), (
            "the recompute did not run, so the check after it would be "
            "vacuous")
        for div in cards + after:
            assert div.disable_math is True, "the card is read as maths"
            assert _tags(div.text) == {"div"}, div.text
            assert _html.escape(payload) in div.text

    def test_a_hostile_name_stays_inside_its_attribute(self, tmp_path):
        """A hand-written spec's KPI name goes into the value div's id."""
        name = 'k1"><img src=x onerror=5>'
        r = _saved(tmp_path, _kpi_spec(name=name))
        text = "\n".join(d.text for d in r.kpi_divs.values())
        assert _tags(text) == {"div"}, text
        # The name did reach the card -- in the value div's id, escaped --
        # or the check above would be about a card that dropped it.
        assert f'id="kpi_val_{_html.escape(name)}"' in text, text
        cfg = json.loads(r.filter_callbacks[0].args["kpi_config_json"])
        assert cfg[0]["name_html"] == _html.escape(name)
        doc = _served_doc(tmp_path, _kpi_spec(name=name))
        _pick_foreign_one(doc)
        # A served app that drew no card for this name passed the loop
        # below with nothing in it; the card must be there, rebuilt by the
        # recompute (its value is the foreign == 1 mean), holding the name.
        cards = _cards(doc)
        assert cards, "no KPI card in the served document"
        served = " ".join(d.text for d in cards)
        assert _FOREIGN_MEAN in served, "the recompute did not run"
        assert f'id="kpi_val_{_html.escape(name)}"' in served, served
        for div in cards:
            assert _tags(div.text) == {"div"}, div.text


class TestAKpiFormatCannotBuildAHugeCard(helpers_of(_src.TestAKpiFormatCannotBuildAHugeCard)):
    @pytest.mark.parametrize("fmt", ["%9.999999999f", "%2046.2f",
                                     "%99999999999.1f", "%9.30fc"])
    def test_both_modes_before_and_after_a_filter_moves(self, tmp_path, fmt):
        r = _saved(tmp_path, _kpi_spec(fmt=fmt))
        # The card is held to the bounds, not dropped: an empty kpi_divs
        # made the all() below true, where the served half already asks
        # for its card.
        assert r.kpi_divs, f"fmt({fmt}) left the saved page with no card"
        assert all(len(d.text) < 5000 for d in r.kpi_divs.values())
        doc = _served_doc(tmp_path, _kpi_spec(fmt=fmt))
        _pick_foreign_one(doc)
        cards = _cards(doc)
        assert cards and all(len(d.text) < 5000 for d in cards)

    def test_an_ordinary_format_is_still_applied(self, tmp_path):
        doc = _served_doc(tmp_path, _kpi_spec(fmt="%9.1f"))
        _pick_foreign_one(doc)
        assert _FOREIGN_MEAN in " ".join(d.text for d in _cards(doc))
