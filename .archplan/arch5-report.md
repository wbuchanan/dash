# ARCH-5 report: plot mappers by family

02dec2026, branch `architecture-consolidation`.  Commits `49e41b2e` (fit), `52c09b02` (fit with interval), `8b94ff35` (arrows, range-point types, variants), `02bcd08c` (shared readers), then the commit that holds this report.

## 1. What was done

| Plan item | Done | How |
|---|---|---|
| TR-5.1 one skeleton a family: fit | yes, all 7 types | `GlyphMapper._map_fit`; rows `_FIT_ROWS`; compute functions `_fit_lfit`, `_fit_qfit`, `_fit_fpfit`, `_fit_lowess`, `_fit_lpoly`, `_fit_mspline`, `_fit_mband` |
| TR-5.1 fit with interval | yes for 3 of 4; lpolyci stays (section 3) | `_map_fitci`; rows `_FITCI_ROWS`; `_fitci_lfitci`, `_fitci_qfitci`, `_fitci_fpfitci` |
| TR-5.1 range | in part (section 3) | `_map_range_point` for rpcap and rpspike; `_range_rows` shared by rcap, rcapsym and rscatter; tsrline a row of `_variant_mapper` |
| TR-5.1 paired coordinate | in part (section 3) | `_map_pc_arrow` for pcarrow and pcbarrow (`_PC_ARROW_ROWS`); pccapsym reads its rows through `_pc_clean_with_label` |
| TR-5.2 every exception in a table in the skeleton's docstring, with its test | yes | the docstrings of `_map_fit`, `_map_fitci`, `_map_pc_arrow`, `_map_range_point`; `test/test_fit_family.py` |
| TR-5.3 low-overlap mappers left alone | yes | `map_contour`, `map_histogram`, `map_function`, `map_bar`, `map_area`, `map_rarea`, `map_kdensity` and the rest are untouched |
| Tasks: gate L2 with code strings after each family | yes | the output record, 1,002 entries, identical under Bokeh 3.9 and 3.8 after each of the four commits, callback code included |
| Tasks: mapper unit tests reduced to per-family tests plus a row a type, on approval | yes, approved 02dec2026 | 66 test functions removed (section 5; the list is `.archplan/arch5-test-reduction.md`) |

17 of the 44 types are now a row: 7 fits, 3 fits with interval, 2 arrows, 2 range-point types, and tsline, tsrline and contourline (another type with one argument fixed, `_variant_mapper`).

## 2. How a family is held

A type is three things, as the plan's user story asks ("a new fit, range or paired-coordinate type is a row and a compute function"):

1. a **row** in the family's table: the layer's columns and only what the type does differently (lfit's solid pattern; the median types' line width and list result; fpfit's tagger; columns held as lists; nofit on an empty interval layer; the band's own split copy; the number of arrowheads);
2. a **compute function** (`_fit_<type>`, `_fitci_<type>`): it reads the layer's rows and options in the type's own order (so every note comes in the order it came), builds the page's refit config and estimates.  It answers `("drawn", result)`, `("empty", config, marks)` or `("line", xs, ys, config, marks)` (`"band"` with the limits for an interval);
3. **one line** naming both: `map_lfit = _fit_mapper("lfit", _fit_lfit, "...")`.

The skeleton does what every type of the family did by hand: the empty line or band in the populated branch's style, its marks and tag; the fitted points placed on the figure's axes; a point with no date there dropped with one note; the layer's source; recast()'s target, untagged; the joined line or the band and line; the tag for the saved page's refit.

`map_<type>` is still an attribute of `GlyphMapper` with that name and signature, so the dispatch tables, the type-name oracle (`_dash_plot_type_names`) and the 589 direct calls in the tests are unchanged.  The class is copied whole into a generated app, rows and factories with it (the record's served layers build it).

## 3. What was left, and why

The plan's stop rule: a family whose fold cannot give an identical record stays as it is.  Nothing failed the record; these stay because folding them would move text without removing a second copy of anything.

- **lpolyci.**  Its line and its band draw from two sources over different grid points (a band only where its limits exist), and each is tagged by role for the refit.  The interval skeleton has one source; a row for lpolyci would be the mapper under another name.
- **rspike, rcap, rline, rconnected, rbar, rcapsym, rscatter, rarea.**  The plan expected a range skeleton.  Read side by side they share a signature and little else: a segment over the shared source; a copy with two cap markers; two sources, one a bound, joined in twoway's order; two lines and two markers composed from `map_line` and `map_scatter`; a bar; a spine and two symbols with jitter; stacked points; a filled band.  What three of them did the same way (the layer's own rows) is now `_range_rows`.
- **pcspike, pcscatter, pccapsym, pcarrowi, pci.**  Each keeps its rows by its own measured rule (every coordinate; the first point alone; with the label column or without) and draws different glyphs.  pccapsym now reads its rows through the arrows' cleaner, which takes the columns a row must hold.

## 4. Measures

The plan's two targets, measured as the plan's numbers were (the code lines of `GlyphMapper`'s `map_*` methods, no blank, comment or docstring line; pairs of them whose code lines have a difflib ratio of 0.7 or more).  The measure gives 3,183 lines at ARCH-0, where the plan says 3,186.

| Measure | Start of ARCH-5 | Now | Target |
|---|---|---|---|
| Mapper code lines | 3,191 | 2,306 (down 885) | down by at least 900: **missed by 15** |
| Near-duplicate mapper pairs | 2 at 0.7 or more (rpcap and rpspike 0.88, pcarrow and pcbarrow 0.77) and lfitci with qfitci at 0.70 | 0 | 0: met |
| Code lines of `dash_render.py` as a whole | 63,919 | 63,666 (down 253) | none set |

The first measure counts a compute function as outside the mappers, so most of its fall is the fits' and intervals' text moving into `_fit_*` and `_fitci_*`; the third row is what was removed outright: the second copies (pcbarrow, the three interval tails and empty layers, seven fit tails and empty lines, rpspike, three one-line mappers' signatures, two kernel checks).  The 15 lines short of the target could be had only by reformatting or by renaming a mapper's body into a row that removes no copy, so they were not taken.

Guard metrics (`.archplan/arch_metrics-arch5.json`, against `arch_metrics-arch4.json`, entry `corpus/everything at once`): the saved page 2,691,999 bytes (the same), built in 0.169 s (0.168 s); the generated app 4,152,707 bytes (4,163,782).

## 5. Tests

- New: `test/test_fit_family.py` (the mappers a row makes; each skeleton per type; recast(); every row's exceptions; the shared readers).
- Changed readers: `test/table_reads.py` (`mapper_types`) and `scripts/arch/metrics.py` (`plot_types`) count a mapper a row makes; `test_statistical_truth.py` and `test_comments_true.py` read lowess's default and qfitci's note from their compute functions.
- Reduced on the maintainer's approval (02dec2026): the 66 per-type test functions listed in `.archplan/arch5-test-reduction.md` are removed from `test_glyphs.py` and `test_phase4_plots.py`.  `test_fit_family.py` gained what covers them: the line and the one renderer of a fit, the band's glyph and the three renderers of an interval, and `TestWhatEveryFitTakes` (lcolor() and the legend entry, over the ten fit rows).  Before the removal each covered behaviour was broken in `dash_render.py` in turn (the arrow row, tsline's and tsrline's order, a fit's legend, lcolor() and renderer count, an interval's legend, lcolor() and band) and the covering test failed each time; the arrow test compared the row with itself and was tightened first.  The 589 direct calls of section 2 were counted before this.

## 6. Checks at the close

| Check | Result |
|---|---|
| Output record, 1,002 entries, Bokeh 3.9 and 3.8, callback code included | identical (after each commit and at the end) |
| Page functions' record | identical |
| Stata surface, 1,264 units | identical |
| The whole-suite run | Python 24,205 passed; notebook 148 passed; certification PASS; 274 s |
| Batch tier | 8,228 passed, 1 failed: `test_arch_record.py`'s metrics test read the plot types from `def map_*` alone; `scripts/arch/metrics.py` now counts a row-made mapper, and the test passes |
| Release tier | 472 passed, 2 skipped (no built example pages; no scikit-image), as before |

Not run: the served suite (the maintainer's order of 01dec2026); the pictures (no page changed: the record and the Stata surface are identical with callback code included); the release certification tier (no Stata-side change).
