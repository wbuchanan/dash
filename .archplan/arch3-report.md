# ARCH-3 report: one option table and one plot-type table

27nov2026, branch `architecture-consolidation`.  First commit `1d1f4060`, last code commit `a56bc46e`, the guide `f22f0ad9`, test commits `0dae842f` and `a4943f3e`, then the commit that holds this report.  Nothing is merged to `main`.

## 1. What was done

| Plan item | Done | How |
|---|---|---|
| TR-3.1 tables under `tables/` | yes | `options.tsv` (298 rows), `plot_types.tsv` (44), and a third, `suboptions.tsv` (312), agreed on 27nov2026.  `tables/README.md` describes every column. |
| TR-3.2 Phase A: the tables describe today's code | yes | `test/test_tables_agree.py` holds 93 lists to the tables. |
| TR-3.3 Phase B: a generator writes each consumer | yes, for 92 blocks; nine consumers stay by hand (section 3) | `scripts/gen_tables.py` writes between `BEGIN table <id>` and `END table <id>` comment lines: 25 blocks in `dash.ado`, 14 in `dash_parse.mata`, 53 constants of `dash_render.py`. |
| TR-3.4 drift guard | yes | `test/test_tables_generated.py`: a block or a tagged line that differs from the tables, or loses its markers, fails. |
| TR-3.5 the hand lists of plot types | yes | 68 named lists in the plot-type table's `lists` column, written on 88 tagged lines and in 13 blocks (section 4). |
| Task 2 and 5: the edit-site trial, before and after | yes | section 5 |
| Task 5: retirement list | yes | section 7: two tests retired on the maintainer's ruling |

## 2. How the first generation kept the text

The plan asks that the commit which switches a consumer to generated text has an empty diff inside the markers.  The hand lists were wrapped by hand, each its own way, so no generator could give their text exactly.  Each was therefore changed in two commits:

1. `10bad528`, layout only: every list is re-wrapped in the one layout the generator gives, and a comment that stood inside a list stands above it.  No word and no order changes.
2. `c605985f`: the marker lines are added.  The text between them is unchanged (the diff of the three files holds marker lines only; counted, 0 other lines).

This is my reading of the plan's stop rule ("a consumer whose first generation cannot reproduce the existing text stays by hand"): read strictly it would have left every consumer by hand.  The proof that the layout commit changed nothing is the Stata record and the agreement test, both run on it.

## 3. What stays written by hand, and why

All are still held to the tables by `test_tables_agree.py`.

| Consumer | Why |
|---|---|
| `p()`'s drop list (`_dash_p_drops`) | built over five lines, each with its reason beside it |
| `_dash_so_family` | a rule over the repeat categories, not a list |
| `_dash_dashonly_list` | its rows hold messages the table does not |
| four dict constants of the renderer | their values are not the tables' |
| `_DASH_CLEGEND_SUBOPTS` | its order differs from the table's row order; a dict's order may matter, so it was not re-ordered |
| the renderer's seven twin sub-option tables | written as calls by stage, not as rows |
| `_DASH_KEY_STYLE_OPTS` | holds five words that are not options |
| the help's plot-type table and its underlines | prose |
| the "Supported:" line of the refusal for an unknown plot type | a message: its line breaks cannot change |
| `rule_applies` | already written by `scripts/gen_applicability_table.py` from measured truth |

## 4. The lists of plot types

A list written where it is used (`local ci_types "lfitci qfitci lpolyci fpfitci"`) now has a name in the table, and the line ends in the comment `types: <name>`; a list too long for one line stands in a `types.<name>` block.  The generator writes the names from the table, so a new plot type's row says which lists it joins and every place follows.  Lists with the same types in the same order share a name; the same types in another order are another name (the four ci types are written in twelve places under two orders, so `ci` and `ci_b`), because whether order matters at each place was not proven.

Lists were given the name of the local or constant that holds them, or a name for what they decide.  The names are mine and can be changed in the table.

## 5. Edit-site trial

Two throwaway options, `zzplot(string)` on a plot and `zzgraph(string)` on the graph, were added on a scratch branch before the generator and again after it, until their values reached the page's spec (checked in console Stata: return code 0, both values present).

| | Before | After |
|---|---|---|
| Per-plot option: places edited by hand | 3 in `dash.ado` (syntax, sreturn list, JSON key list) | 1 table row |
| Graph-wide option: places edited by hand | 4 in `dash.ado` (two syntax statements, sreturn list, graph key list) | 1 table row |
| Lines the generator then writes | none | 6 hunks in `dash.ado` |

The plan's baseline of 12 to 14 places for a graph-wide option was counted before ARCH-2 folded the graph key list from eight copies to one.

After the row, six tests still fail until the rest of the job is done.  Two are the work a new option needs: its shortest spelling is not measured against twoway (`test_abbreviations::TestEveryDeclaredOptionIsMeasured`) and it is not in the help (`test_help_conformance::TestEveryDashOnlyOptionIsDocumented`).  Four pin a count: the graph key list's 88 keys, the comment lines of the two parsers, the size of the parsed surface, and one file's case count.

## 6. Metrics

| Metric | Baseline | Target | Now | Met |
|---|---|---|---|---|
| Edit sites, new per-plot option | 6-8 (3 measured) | 1 row, plus the drawing code | 1 row | yes |
| Edit sites, new graph-wide option | 12-14 (4 measured after ARCH-2) | 1 row, plus the drawing code | 1 row | yes |
| Hand lists of plot types, old counter | 338 lines | under 30 | 335 | **the counter cannot see it**: it counts a line a table writes like one typed by hand, and counts docstrings and the tables other generators write from measured fixtures |
| Hand lists of plot types, new counter `plot_type_lists_by_hand` | 156 lines | under 30 | 7 | yes |
| Other lines naming three or more types (maps from a type to a value, sentences in strings) | 32 | not in the plan | 26 | reported, not a target |
| Text-pin test cases retired | 0 | 1,300-1,800 (estimate) | 2 | **no**: section 7 |

The seven lists left are the six lines of the "Supported:" message and one line of `_dash_recast_opt` that names `pcline`, a recast target that is not a plot type.  The new counter was run on the baseline commit `965e20a2` to give its baseline.

Code lines: `dash.ado` 10,480 (10,425 after ARCH-2: the rule lists are now one word a line), `dash_parse.mata` 11,681, `dash_render.py` 63,525.  Guard metrics (`.archplan/arch_metrics-arch3.json`): a saved page builds in 0.166 s (baseline 0.168) and is 2,924,359 bytes (the same).  The time of one `dash scatter` in Stata was not measured again: the package changed comments and layout only.

## 6a. Proof that output did not change, and the suites at the close

| Check | Result |
|---|---|
| Stata record, 1,264 commands | identical (run after the layout and marker commits and again after the type lists) |
| Drawn-model record, 186 entries | identical (the same two runs) |
| Pictures of the 338 corpus pages | identical |
| `make test-all` | first run: 23 Python tests failed, each a test that read a list by its old wrapping; notebook tier 148 passed; default certification PASS.  After `a4943f3e` the Python suite was run again whole: 22,470 passed |
| `make test-batch` | first run: 2 failed, the same kind; after the fix 7,040 passed |
| `make cert-release` | PASS, 19 of 19 scripts |

No failure was in dash's code: all 25 were test readers.  The notebook tier and the two certification tiers were not run again after `a4943f3e`, which changed Python test files only.  The served application's tests stay switched off.

## 7. Retirement list

The plan estimated 1,300 to 1,800 text-pin test cases to retire.  A read-only survey of the tests that read these lists (27nov2026; reading and grep, no test run) found the estimate does not hold: almost none of them is made redundant by the drift guard.

| Kind of test | Found | Redundant now |
|---|---|---|
| Holds two copies written from the same table column in step | 1 test, 1 certification check | yes |
| Holds a list to a second copy typed in the test | 4 tests | no: the drift guard holds code to table, not the table to what is meant |
| Holds a relation between lists from different columns (declared, so returned, so written; a count) | 39 tests | no: the columns are filled in separately |
| Compares a list with twoway's measured truth, the help, or behaviour | 14 files, 4 certification checks | never retired (plan section 5) |

**Retired (2), on the maintainer's ruling of 27nov2026.**  Removed with their helpers; afterwards `test_pnum.py` passes and the sub-option section of `test_wp30_truth.cscript` passes in console Stata (SA-12 to SA-14 PASS; the script's other sections were not run again).

| Test | What it guarded | What guards it now |
|---|---|---|
| `test_pnum.py::TestTheKeyTable::test_minimums_match_the_declarations` | p()'s key table has the style-list keys and the declarations' shortest spellings | `test_tables_generated.py` (the three blocks) and `test_tables_agree.py::test_the_stylelist_keys_are_the_tables`, `::test_the_shortest_spellings_are_the_declarations_capitals` |
| `test_wp30_truth.cscript` SA-11, for six of its seven families | Mata's sub-option rows equal the renderer's twins | `test_tables_agree.py::test_matas_suboption_rows_are_the_tables`, `::test_the_renderers_suboption_rows_are_the_tables`; the seventh, textbox, had no other guard and now has `::test_the_renderers_textbox_spellings_are_the_tables` |

The survey's limits: case counts were read, not collected, for most tests; five files were seen only as search hits; the 53 constants were searched by assert lines naming them.

Twenty-five tests that read a list by the way it used to be wrapped were changed to read it through `test/table_reads.py` or `test/ado_reads.py` (`a4943f3e`); what each checks is unchanged.

## 8. Bugs found

None in this part of the package.  The two found during task 1 (clegend()'s shorter spellings; `nam()` on `dash kpi` and `dash image`) are in BUGS.md and `.archplan/BASELINE-CHANGES.md` row 3.

## 9. Left open

- The names of the 68 lists and the family of six sub-option constants are my choices.
- The clegend() fix of task 1 now has a certification case (A9 in `test_abbreviations.cscript`, `c65626d5`): each short spelling gives its full spelling's page, and the four that draw differ from the page with no sub-option.
- `_dash_rep_cat`'s tests are now written from the table (block `repeat`, `bea86a71`; Stata record identical), so nine consumers stay by hand, not ten.  The others were looked at again and stay: p()'s drop list keeps each chunk beside the measurement that shows it; the clegend dict is read first match first, so its order matters; the twin tables share row groups between families.
- After the two retirements the whole Python suite (22,587 passed), the notebook tier (148), the default certification tier (PASS) and the batch tier (7,040 passed) were run again on 27nov2026.
- GitNexus's text search still does not build (`analyze` prints the same repair advice); graph queries work.
- ARCH-2's two counters that read high (`arch2-report.md` section 8) are unchanged.
- Nothing is merged: `git checkout main && git merge --ff-only architecture-consolidation`.
