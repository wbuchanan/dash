"""Server mode ignored the scheme entirely.

``grep scheme`` over the generated app returned nothing: the builder never
read ``build_options['scheme']`` or ``['theme']``, and the app hardcoded
``color = '#1f77b4'`` for every plot. Measured — two apps whose specs
differed only in ``scheme`` were byte-identical apart from the base64 spec
blob, which the app decodes and then does not consult for this.

So a user who set a scheme, or simply had one set in their Stata session,
got Bokeh's default blue on a white plot region in server mode and their
scheme's colours in standalone. The same command, two colours.

The precedence — scheme(), then theme(), then c(scheme); a scheme named on
a graph draws that graph only (14nov2026) — is resolved by one function now
(``_resolve_scheme_name``), so the two modes cannot disagree about which
scheme was asked for.
"""
import json
import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

import dash_render as dr

from server_scheme_helpers import (  # noqa: E402,F401
    _DF, _SEQ, _build_doc, _figures, _first_glyph_colour)


class TestPrecedenceIsSharedWithStandalone:
    @pytest.mark.parametrize("bo,expected", [
        ({"scheme": "s1mono", "theme": "economist",
          "session_scheme": "s2color"}, "s1mono"),
        ({"theme": "economist", "session_scheme": "s2color"}, "economist"),
        ({"session_scheme": "s1rcolor"}, "s1rcolor"),
        ({}, "s2color"),
    ])
    def test_one_function_answers_for_both_modes(self, bo, expected):
        spec = {"graphs": [], "build_options": bo}
        assert dr._resolve_scheme_name(spec) == expected


