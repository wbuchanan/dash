"""dash_render_cmd.py -- a part of dash's renderer: the command forms (histogram, kdensity, lowess and lpoly as Stata's commands draw them, and the distribution commands): their table of plot types.

Not a module: dash_render.py runs this file in its own namespace, after the
parts its ``_DASH_RENDER_PARTS`` lists before it (ARCH-7).  A name not
defined here is defined in another part or in dash_render.py.

WP-54; the twoway types' tables are in dash_render_core.py, the graph
families' in dash_render_graph.py.
"""
from __future__ import annotations


def _dash_cmd_dispatch(mapper):
    """The command forms' table of plot types: a new dict of internal key
    (``c_<command>``) to the function that draws the command's layers on
    *mapper*.

    No key may be a name ``_dash_plot_type_names()`` returns (twoway's
    types) or a key of ``_dash_family_dispatch`` (the graph families').  A
    command's function draws each of its layers through the mappers of the
    earlier parts, registers every layer's source for the recount and
    builds its own legend entries, hover lines and table rows (WP-54 trial
    T-54.3, A-60).  The table gains a row in the section that lands the
    command's drawing code.
    """
    return {}
