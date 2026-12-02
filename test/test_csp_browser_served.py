"""The served application's tests of test_csp_browser.py.

Split from test_csp_browser.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_csp_browser.py.
"""
import pytest  # noqa: F401

import test_csp_browser as _src
from split_helpers import helpers_of
from csp_browser_helpers import _CspProbe, _READY_JS, _url
from test_csp_browser import (
    _INJECTED,
    _LENGTHS_JS,
    _Launched,
    _MOVE_CLOSE_JS,
    _MOVE_SELECT_JS,
    _S05_JS,
    _TICKS_JS,
    _WORK,
    _X_RANGE_JS,
    _check_labels_follow_the_frame,
    _check_labels_run_past_the_frame,
    _check_markers_paint,
    _check_mixed,
    _check_off_date,
    _check_s05,
    _check_zero_weights_paint,
    _date_app,
    _saved_page,
    _served_url,
    dr,
    json,
    os,
    servers,
    tempfile,
    time)

pytestmark = pytest.mark.release


class TestSavedPageInChrome(helpers_of(_src.TestSavedPageInChrome)):
    def test_zero_weights_paint(self):
        """WP-47 DG-12: a zero- or missing-weight marker paints a dot
        (twoway's size-zero marker), before and after a move."""
        with _CspProbe(_url(_saved_page("wzero"))) as p:
            _check_zero_weights_paint(p)
            p.in_task(_MOVE_SELECT_JS)
            time.sleep(1.0)
            assert p.violations() == [], p.violations()
            assert p.js_errors() == [], p.js_errors()


@pytest.mark.serve
@pytest.mark.parametrize("kind", ["launcher", "bokeh_serve"])
class TestServedPageInChrome:

    def test_an_injected_script_and_handler_do_not_run(self, servers, kind):
        with _CspProbe(_served_url(servers(kind, "rich"))) as p:
            p.inject()
            assert p.ran() == [False, False], (
                f"{kind}: an injected handler or script ran: {p.ran()}")
            assert set(p.violations()) == _INJECTED, p.violations()

    def test_a_same_origin_script_without_the_nonce_is_refused(
            self, servers, kind):
        """Nonce-only (A102): a script from the server itself runs only
        with the page's nonce."""
        with _CspProbe(_served_url(servers(kind, "rich"))) as p:
            src = p._eval("document.querySelector("
                          "'script[src*=\"bokeh.min.js\"]').src")
            assert src.startswith("http://"), src
            p._eval("(() => { const s = document.createElement('script'); "
                    "s.onload = () => { window.__inj_src = 1; }; s.src = %s; "
                    "document.body.appendChild(s); return 0; })()"
                    % json.dumps(src))
            time.sleep(1.0)
            assert not p._eval("!!window.__inj_src"), (
                "a same-origin script without the nonce loaded")
            assert "script-src-elem " + src in p.violations(), p.violations()

    @pytest.mark.parametrize("name", ["rich", "big", "outlines", "markers"])
    def test_it_renders_filters_and_round_trips(self, servers, kind, name):
        with _CspProbe(_served_url(servers(kind, name))) as p:
            assert p.violations() == [], p.violations()
            before = p.read(_LENGTHS_JS)
            p.in_task(_MOVE_SELECT_JS)
            after = p.wait_change(_LENGTHS_JS, before, timeout=20)
            assert after != before, "the server's update changed no source"
            assert p.violations() == [], p.violations()
            assert p.js_errors() == [], p.js_errors()
            p.inject()
            assert p.ran() == [False, False], p.ran()
            assert set(p.violations()) == _INJECTED, p.violations()


    def test_marker_labels_run_past_the_frame(self, servers, kind):
        """WP-47 MS-15: the served page's marker labels too."""
        with _CspProbe(_served_url(servers(kind, "mlabels"))) as p:
            _check_labels_run_past_the_frame(p)

    def test_a_pan_takes_a_label_out_with_its_point(self, servers, kind):
        """WP-47 MS-15: the served page's labels follow a pan too."""
        with _CspProbe(_served_url(servers(kind, "mlabels"))) as p:
            _check_labels_follow_the_frame(p)

    def test_custom_markers_paint(self, servers, kind):
        """WP-47 PIC-2: the served page's defs markers paint too."""
        with _CspProbe(_served_url(servers(kind, "markers"))) as p:
            _check_markers_paint(p)
            assert p.js_errors() == [], p.js_errors()

    def test_back_markers_and_spanning_bars(self, servers, kind):
        """WP-47 basic:PT-11: the served page's back markers and spanning
        bars, before and after the server's redraw of a move."""
        with _CspProbe(_served_url(servers(kind, "s05"))) as p:
            p.wait_change(_S05_JS, None, timeout=20)
            _check_s05(p)
            before = p.read(_S05_JS)
            p.in_task(_MOVE_SELECT_JS)
            p.wait_change(_S05_JS, before, timeout=40)
            time.sleep(0.5)
            _check_s05(p)

    def test_zero_weights_paint(self, servers, kind):
        """WP-47 DG-12: the served page's zero-weight dots paint too."""
        with _CspProbe(_served_url(servers(kind, "wzero"))) as p:
            _check_zero_weights_paint(p)
            assert p.js_errors() == [], p.js_errors()


@pytest.mark.serve
class TestTheRedirectPageInChrome:

    def test_it_still_forwards(self, servers):
        srv = servers("launcher", "rich")
        target = srv.url("/")
        path = os.path.join(tempfile.mkdtemp(dir=_WORK), "open.html")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(dr._dash_redirect_page(target))
        with _CspProbe(_url(path), ready=(
                "location.href.startsWith('http://') && " + _READY_JS)) as p:
            assert p._eval("location.href") == target
            assert p.console == [], p.console
            assert p.violations() == [], p.violations()


class TestTheDateTransformUnderTheCsp(helpers_of(_src.TestTheDateTransformUnderTheCsp)):
    @pytest.mark.serve
    def test_served_page(self):
        with _Launched(_date_app("mixed")) as srv:
            with _CspProbe(srv.url("/")) as p:
                assert p.violations() == [], p.violations()
                _check_mixed(p)
                before = p.read(_X_RANGE_JS)
                p.in_task(_MOVE_CLOSE_JS)
                p.wait_change(_X_RANGE_JS, before, timeout=20)
                _check_mixed(p)
                assert p.violations() == [], p.violations()
                assert p.js_errors() == [], p.js_errors()


class TestOffDateAxesInTheBrowser(helpers_of(_src.TestOffDateAxesInTheBrowser)):
    @pytest.mark.serve
    def test_served_page(self, name):
        with _Launched(_date_app(name)) as srv:
            with _CspProbe(srv.url("/")) as p:
                assert p.violations() == [] and p.js_errors() == []
                _check_off_date(p, name)
                before = p.read(_TICKS_JS)
                p.in_task(_MOVE_CLOSE_JS)
                p.wait_change(_TICKS_JS, before, timeout=20)
                _check_off_date(p, name)
                assert p.violations() == [] and p.js_errors() == []


class TestSaveAsSvgUnderThePolicy(helpers_of(_src.TestSaveAsSvgUnderThePolicy)):
    # Parametrized over both formats: written in test_csp_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_action_runs_with_no_violation = _src.TestSaveAsSvgUnderThePolicy.test_the_action_runs_with_no_violation
