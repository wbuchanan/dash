# Section 53-02: scheme entries for the graph families (SC-1)

Status: DONE 09dec2026, commit `f76516c3` on `wp53`.  Written out from the outline (section-53-00-outline.md) as the section was worked.

## Overview

Every one of the 26 `dash-*.scheme` files carries the keys Stata's graph bar, graph dot, graph box, graph pie and graph matrix read; `SchemeParser` reads them; bar and dot are compared with Stata's pictures under the 25 schemes other than stcolor.

## Risk: yellow - 26 generated files; a wrong key shows only in a picture

## Dependencies

- Depends on: 53-01 (trial T-53.10, the scheme chain measurement; rulings D106, D110).
- Blocks: 53-04 (box look), 53-05/53-06 (pie look), 53-07 (matrix look).
- Batch 53.1, beside 53-03.

## User story

As a user who names `scheme()`, I get a bar, dot, box, pie or matrix graph in that scheme's own gaps, fills, outlines and axis sides, as Stata draws it.

## Business requirements

- BR-1 All 26 schemes carry the family keys (D106); no scheme falls back to s2color's values silently.
- BR-2 A bar or dot graph under any scheme cannot be told from Stata's (D89 bounds), on the whole picture.

## Technical requirements (as built)

- TR-1 `scripts/extract_scheme_truth.py`: `FAMILY_BOX_KEYS`, `FAMILY_PIE_KEYS`, `FAMILY_MATRIX_KEYS`; `FAMILY_SCHEMES_WRITTEN` is every scheme; `family_truth()` writes `box`, `pie`, `matrix` into `test/fixtures/scheme_truth.json`; three directive groups appended to each scheme file.
- TR-2 Keys added after the pairs (below): `yesno swap_bar_scaleaxis`, `swap_dot_scaleaxis`, `swap_box_scaleaxis`; `axisstyle dot_scale_horiz`; `dottypestyle dot`; `linestyle axis_withgrid`; `ticksetstyle major_horiz_withgrid`, `major_vert_withgrid`.  `axis_style_flags` follows `set linestyle scheme <key>`.
- TR-3 `SchemeParser`: `_init_box_family` (`box_gap`, `box_group_gap`, `box_supgroup_gap`, `box_outer_gap`, `box_fill_intensity`, `box_fill`, `box_line`, `box_line_width`, `box_medtype`, `box_margin_sides`, `hbox_margin_sides`), `_init_pie_family` (`pie_angle`, `pie_clockwise`, `pie_explode_rs`, `pie_label_gap_rs`, `pie_label_style`, `pie_fill_intensity`, `pie_fill`, `pie_margin_sides`, `pie_region_margin_sides`), `_init_matrix_family` (`matrix_symbol`, `matrix_symbolsize`, `matrix_color`, `matrix_label_box_color`, `matrix_label_boxed`, `matrix_plotregion_color`, `matrix_plotreg_margin_sides`, `matrix_mlabel_gap_rs`, `matrix_slope1`, `matrix_knot1`, `matrix_slope2`); dot family: `dot_type`, `dot_scale_grid`, `scale_axis` (`{"x": (line, ticks), "y": ...}`), `swap_scaleaxis` (`{"bar", "dot", "box"}`).
- TR-4 Fills: a box or slice is the p# colour at `intensity box` / `intensity pie` through `GlyphMapper._blend_intensity(c, f, naturally_white)`.  This reproduces s1rcolor too (blend toward black), so amendment A-54's special case is not needed.
- TR-5 Axis sides of a family (`_dash_cat_axis`, `_dash_gbar_value_axis`): the categories keep their own side; the value axis is on the far side when the family's swap key is yes, turned round by `yalternate`; its line and ticks are the with-grid style's; a dot graph's grid and default guide are the scheme's.
- TR-6 The matrix shrink rule (slope1, knot1, slope2) is read but has no function yet: 53-07 adds `matrix_scale(k)` with its caller (scale = 1 - slope1 (1 - 1/k) up to knot1 variables, then times (knot1/k)^slope2).

## Tests (as built)

- `test/test_family_schemes.py::TestFamilySchemeEntries` (fills equal the colours Stata draws under all 26 schemes, `test/fixtures/family_scheme_chain_truth.json`; values equal the scheme files).
- `test/test_graph_bar.py::TestScheme::test_drawn_look_equals_the_scheme` (26 schemes).
- `test/test_gdot_draw.py::TestGdotOptions::test_scheme_entries` (gaps, axis sides, grid, guide, axis lines under stcolor, s2color, economist).
- `test/test_scheme_fidelity.py`, `test/test_help_claims_8.py`: carried-key lists updated.
- Pairs: `scripts/corpus/family_scheme_pairs.jsonl` (51 rows), `docs/bugs/pairs/family-schemes-summary.md`.  One visible difference found and fixed (BUGS.md: graph dot and hbar under economist).

## Tasks

<task type="auto" id="53-02-01"><name>Family keys in the extractor and the 26 files</name><files>scripts/extract_scheme_truth.py, dash-*.scheme, test/fixtures/scheme_truth.json</files><action>Add the key lists, resolve them per scheme, append the directive groups.</action><verify>test_scheme*.py pass</verify><done>Done.</done></task>
<task type="auto" id="53-02-02"><name>SchemeParser reads the keys</name><files>dash_render_scheme.py, test/test_family_schemes.py</files><action>The three _init_*_family methods and the fill rule.</action><verify>test_family_schemes.py</verify><done>Done.</done></task>
<task type="auto" id="53-02-03"><name>Pairs under 25 schemes</name><files>scripts/corpus/family_scheme_pairs.jsonl, docs/bugs/pairs/family-schemes-summary.md</files><action>Run pairs.py; look at whole images; fix or file.</action><verify>every verdict D89</verify><done>Done; economist fix in dash_render_graph.py.</done></task>

## Left for later sections

- hbox under economist shows 0 on its value axis in Stata's picture (measure in 53-04).
- economist's rectangle guide is 1-2 px taller in dash than Stata's (inside D89).
