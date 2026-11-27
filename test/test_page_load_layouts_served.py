"""The served application's tests of test_page_load_layouts.py.

Split from test_page_load_layouts.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_page_load_layouts.py.
"""
import pytest  # noqa: F401

import test_page_load_layouts as _src

pytestmark = pytest.mark.release


# Parametrized over both formats: written in test_page_load_layouts.py, whose rows here are
# the served application's (conftest._served_twin_rows).
test_a_repaint_leaves_nothing_of_the_paint_before_it = _src.test_a_repaint_leaves_nothing_of_the_paint_before_it
test_a_repaint_reads_no_visual_override_from_css = _src.test_a_repaint_reads_no_visual_override_from_css
test_layouts_do_not_grow_with_the_graph_count = _src.test_layouts_do_not_grow_with_the_graph_count
test_no_page_defines_a_visual_override = _src.test_no_page_defines_a_visual_override
test_the_width_scale_sets_each_model_once = _src.test_the_width_scale_sets_each_model_once
