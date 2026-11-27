"""The served application's tests of test_bystyles.py.

Split from test_bystyles.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_bystyles.py.
"""
import pytest  # noqa: F401

import test_bystyles as _src
from split_helpers import helpers_of


class TestDrawn(helpers_of(_src.TestDrawn)):
    # Parametrized over both formats: written in test_bystyles.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_as_its_expansion = _src.TestDrawn.test_as_its_expansion
    test_combine_names_its_regions = _src.TestDrawn.test_combine_names_its_regions


class TestTheNamedPartsDrawn(helpers_of(_src.TestTheNamedPartsDrawn)):
    # Parametrized over both formats: written in test_bystyles.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_econ_label_margin = _src.TestTheNamedPartsDrawn.test_econ_label_margin
    test_rescale_outline_is_the_foreground_line = _src.TestTheNamedPartsDrawn.test_rescale_outline_is_the_foreground_line
    test_stata7_minor_ticks_take_the_major_length = _src.TestTheNamedPartsDrawn.test_stata7_minor_ticks_take_the_major_length
