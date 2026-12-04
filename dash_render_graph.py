"""dash_render_graph.py -- a part of dash's renderer: the graph families (graph bar, hbar, graph dot): their table of plot types and what only they use.

Not a module: dash_render.py runs this file in its own namespace, after the
parts its ``_DASH_RENDER_PARTS`` lists before it (ARCH-7).  A name not
defined here is defined in another part or in dash_render.py.

WP-52; the twoway types' tables are in dash_render_core.py.
"""
from __future__ import annotations


def _dash_family_dispatch(mapper):
    """The graph families' table of plot types: a new dict of internal key
    to bound ``GlyphMapper`` method.

    The keys are the families' internal keys (``gbar``, ``ghbar`` and
    ``gdot`` in WP-52).  No key may be a name ``_dash_plot_type_names()``
    returns: those are twoway's types.  A value is read as a plain
    attribute of *mapper* (``mapper.map_gbar``), so a probe object works
    here as it does for ``_dash_glyph_dispatch``.  ``_dash_add_glyph``
    reads this table only after twoway's tables hold no such type.
    """
    return {}
