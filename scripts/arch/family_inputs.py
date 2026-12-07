"""Entries added to the frozen inputs for the graph families (WP-52).

The frozen list held twoway's plot types alone.  These entries are the
graphs dash itself stored for a family's commands
(test/fixtures/gbar_spec_samples.json; graph dot's,
gdot_spec_samples.json), over that fixture's rows: one
drawn entry for each type and one move entry, a dropdown filter moved to
Foreign, in the move form test_mode_parity uses.

    <python> -m scripts.arch.family_inputs        add them to inputs.json
"""
import json
import os
import sys

from . import inputs

#: (group, name, sample id, filter, move[, the samples' file])
_CASES = (
    ("family", "graph bar price, over(rep78)", "b2", "", None),
    ("family", "hbar price, over(rep78)", "h2", "", None),
    ("move", "family: graph bar price, over(rep78), dropdown to Foreign",
     "b2", "foreign, type(dropdown)", ("Select", "Foreign")),
    ("family", "graph dot mpg, over(rep78)", "d_base", "", None,
     "gdot_spec_samples.json"),
    ("move", "family: graph dot mpg, over(rep78), dropdown to Foreign",
     "d_base", "foreign, type(dropdown)", ("Select", "Foreign"),
     "gdot_spec_samples.json"),
)


def cases(helpers, make_data_json):
    """[(group, name, spec, data bytes, move)] from the family samples
    (*helpers* is test/graph_shapes_helpers.py)."""
    out = []
    for group, name, cid, filt, move, *file in _CASES:
        spec, df, labels = helpers.family_spec(
            [cid], filters=filt,
            samples=helpers.family_samples(*file) if file else None)
        data = json.dumps(make_data_json(df, **labels)).encode("utf-8")
        out.append((group, name, spec, data, move))
    return out


def main():
    sys.path.insert(0, os.path.join(inputs.REPO, "test"))
    sys.path.insert(0, inputs.REPO)
    import graph_shapes_helpers
    from conftest import make_data_json
    added = inputs.append_entries(cases(graph_shapes_helpers, make_data_json))
    for i in added:
        print("added: %s" % i)
    print("%d entries added" % len(added))
    return 0


if __name__ == "__main__":
    sys.exit(main())
