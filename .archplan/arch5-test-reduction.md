# ARCH-5: per-type mapper tests that can be reduced

02dec2026.  Approved and carried out the same day (all seven groups); the text below is the list as it was approved.  66 test functions in two files, in seven groups.  Each is a per-type test of something a family skeleton now does once.  `F` is `test/test_fit_family.py`; `G` is `test/test_glyphs.py`; `P` is `test/test_phase4_plots.py`.

Effect if all are approved: 66 functions out, 2 parametrized tests in (20 cases), 4 assertions added to `F`; about 430 lines; no measurable change in run time.  The gain is less text to keep, not speed.

## 1. Arrows: 14 to remove, nothing to add

pcarrow and pcbarrow are one function; the row decides only the number of heads (`F::TestTheArrowRows::test_the_heads` checks the segment, the default colour and the heads for both).  pcarrow's own tests of width, head width, missing rows and head form stay.

| File | Class | Tests | Covered by |
|---|---|---|---|
| G | TestMapPcbarrow | `returns_result`, `lwidth_applied`, `lcolor_applied`, `lwidth_applies_to_arrow_annotations` (the whole class) | the same four on pcarrow; same function |
| G | TestMapPcarrow | `returns_result` | `F` test_the_heads |
| G | TestMapPcarrow | `lcolor_applied` | `P::TestMapPcarrow::test_pcarrow_lcolor_option` (the same assertion and the head's colour) |
| P | TestMapPcarrow | `returns_list`, `contains_glyph_renderer`, `segment_glyph` | `F` test_the_heads |
| P | TestMapPcbarrow | `returns_list`, `contains_segment`, `adds_arrow_layouts`, `drops_nan_rows` | pcarrow's; same function |
| P | TestMapPcbarrow | `differs_from_pcarrow_head_type` | `F` test_the_heads (ends 1 and 2) |

Kept: `P::TestMapPcbarrow::test_pcbarrow_uses_normal_head_on_both_ends` (the filled head under barbsize()).

## 2. tsline and tsrline: 15 to remove, nothing to add

Each is its base mapper with one argument fixed (`F::TestTheVariantRows`: the factory, and time order for both); `test_join_order.py` covers the order on every input.  These tests re-test `map_line` and `map_rline`.

| File | Class | Tests |
|---|---|---|
| G | TestMapTsline (whole class) | `returns_renderer`, `line_glyph`, `lcolor_applied` |
| G | TestMapTsrline (whole class) | `returns_list`, `has_lines` |
| P | TestMapTsline (whole class) | `returns_glyph_renderer`, `produces_line_glyph`, `matches_map_line_output`, `lcolor_option_applied`, `sorts_by_x` |
| P | TestMapTsrline (whole class) | `returns_list`, `returns_two_renderers`, `both_are_line_glyphs`, `matches_rline_output_count`, `lcolor_propagates_to_renderers` |

## 3. A fit's shape: 14 to remove, 2 assertions to add

`F::TestTheFitMappers::test_the_skeleton_draws_the_line_in_the_row_s_columns` runs for all seven types and checks the result's form, its columns and its tag.  To cover these in full it needs two more lines: the glyph is a Line; the figure holds that one renderer.

| File | Class | Tests |
|---|---|---|
| G | TestMapLfit | `lfit_produces_line_renderer` |
| G | TestMapLowess | `lowess_returns_renderer`, `lowess_line_glyph` |
| G | TestMapMspline | `mspline_returns_list`, `mspline_line_glyph` |
| G | TestNewPlotTypes | `map_mband_adds_line_renderer` |
| G | TestLpolyFpfit | `map_lpoly_returns_renderer`, `map_lpoly_adds_one_renderer`, `map_lpoly_bwidth_option`, `map_lpoly_degree_1`, `map_fpfit_returns_renderer`, `map_fpfit_adds_one_renderer` |
| P | TestMapMspline | `mspline_returns_list`, `mspline_contains_line_renderer` |

`map_lpoly_bwidth_option` and `map_lpoly_degree_1` assert only that a renderer comes back; what bwidth() and degree() do is measured in `test_statistical_defaults.py` and `test_statistical_helpers.py`.

## 4. An interval's shape: 6 to remove, 2 assertions to add

`F::TestTheIntervalMappers::test_the_skeleton_draws_band_and_line_from_the_row_s_columns` runs for the three types.  To add: the band is a VArea; the figure gains the band, its outline and the line (to be confirmed for lfitci and qfitci when written).

| File | Class | Tests |
|---|---|---|
| G | TestMapLfitci | `lfitci_produces_line_and_varea` |
| G | TestMapQfitci | `returns_two_renderers`, `line_renderer_is_line`, `band_renderer_is_varea` |
| G | TestLpolyFpfit | `map_fpfitci_returns_list`, `map_fpfitci_adds_three_renderers` |

## 5. lcolor() on a fit: 6 to remove, 1 parametrized test to add

The skeleton styles the line for every type; `F` does not check it yet.  One test over the ten fit and interval rows replaces these and adds lfit, qfit, mband, lfitci and fpfitci, which have none.

| File | Tests |
|---|---|
| G | `TestMapLowess::lowess_lcolor_applied`, `TestMapMspline::mspline_lcolor_applied`, `TestLpolyFpfit::map_lpoly_line_color`, `TestLpolyFpfit::map_fpfit_line_color`, `TestMapQfitci::qfitci_lcolor_applied_to_line` |
| P | `TestMapMspline::mspline_lcolor_option_applied` |

## 6. The legend entry: 7 to remove, 1 parametrized test to add

As group 5: one test over the ten rows replaces these and adds fpfit, lpoly, mband and fpfitci.

| File | Class | Tests |
|---|---|---|
| G | TestLegendLabelCoverage | `lfit_legend`, `qfit_legend`, `lfitci_legend`, `qfitci_legend`, `lowess_legend`, `mspline_legend`, `pcbarrow_legend` (pcarrow's stays) |

## 7. "Does not fail" on a small layer: 4 to remove, nothing to add

Each asserts only that something comes back, and a test beside it asserts more on the same input.

| File | Test | Covered by |
|---|---|---|
| G | `TestLowessConstantX::test_constant_x_returns_renderer` | `test_constant_x_produces_empty_line`, the next test, same data |
| G | `TestLpolyFpfit::test_map_lpoly_empty_data` | `F::TestTheRows::test_the_silent_lines` (one row: the mark and the config) |
| G | `TestLpolyFpfit::test_map_fpfit_empty_data` | `F` skeleton test for fpfit (three rows draw a line) |
| G | `TestLpolyFpfit::test_map_fpfitci_empty_data` | `F::TestTheIntervalRows::test_fpfitci` |

## Not candidates

- `test_statistical_truth.py`, `test_statistical_helpers.py`, `test_statistical_defaults.py`, `test_lpoly_edges.py`, `test_lpolyci_options.py`, `test_fit_grid_parity.py`: what a type computes, against Stata.  That is the compute function, a type's own.
- `test_recast_refit.py` and `test_polyline_ordering.py`: already one parametrized test with a case a type.
- `test_js_fit_refit.py`: the contents of each type's refit config, a type's own.  (The ARCH-5 report named these three files as candidates; on reading they are not.)
- `test_dependency_guards.py`, `test_emptied_layer_style.py`, `test_ci_band_style.py`, `test_resource_limits.py`: each pins a reported bug or a rule of one type.
- In `G` and `P`: every test of a number (lfit's slope, mspline's points between knots, mband's medians), of a degenerate layer's contents (lfit on missing rows, qfit on two points, lowess on one), and the fill options of an interval's band.
- lpolyci, the range types and pcspike, pcscatter, pccapsym: not rows, so their tests stand.

## If approved

Each removal is checked first by breaking the skeleton's behaviour and seeing the covering test fail.  `test/function_test_map.py` and `test_suite_cases_kept.py`'s list are updated for the names that go, and the direct-call count in the ARCH-5 report is restated.
