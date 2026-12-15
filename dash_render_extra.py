"""dash_render_extra.py -- a part of dash's renderer: the graph types Stata does not have (hexbin, heatmap, ridgeline, violin, ellipse, strip, stackarea, streamgraph, donut, radialbar, treemap, waterfall, candlestick, parallel): their table of plot types.

Not a module: dash_render.py runs this file in its own namespace, after the
parts its ``_DASH_RENDER_PARTS`` lists before it (ARCH-7).  A name not
defined here is defined in another part or in dash_render.py.

WP-59; the twoway types' tables are in dash_render_core.py, the graph
families' in dash_render_graph.py, the command forms' in
dash_render_cmd.py.
"""
from __future__ import annotations


def _dash_extra_dispatch(mapper):
    """The table of the plot types Stata does not have: a new dict of type
    name (``hexbin``, ``heatmap``, ...) to the function that draws the
    type on *mapper*, with the signature every twoway mapper has.

    No key may be a name ``_dash_plot_type_names()`` returns (twoway's
    types), a key of ``_dash_family_dispatch`` (the graph families') or a
    key of ``_dash_cmd_dispatch`` (the command forms').  The table gains a
    row in the section that lands the type's drawing code.
    """
    return {}
