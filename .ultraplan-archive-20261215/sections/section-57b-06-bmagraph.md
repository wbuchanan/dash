# Section 57b-06: bmagraph

## Overview
`dash bmagraph pmp | msize | varmap | coefdensity` after `bmaregress`: Stata's own graphs, read from the graph Stata draws (the stored-points route), in saved pages.

## Risk: [green] - the route exists; the section's work was the route's faults bmagraph met first (A-88)

## Dependencies
- Depends on: 57b-01 (trial run), 57b-05 (graphics-off runs, several graphs a command)
- Blocks: 57b-07 (graphs under a filter), 57b-08 (documents, close)

## User stories
- After `bmaregress`, I type `dash bmagraph pmp` (or msize, varmap, coefdensity) and get the picture Stata draws, as a page.
- A command Stata refuses is refused by dash with the same return code.

## Requirements
- Business: every graph Stata draws for bmagraph is drawn (D133); none is refused for a limit of dash's own.
- Technical: row in tables/first_words.tsv (key c_bmagraph), program `_dash_cmd_k_c_bmagraph` (flag goff), key in `_dc_own` and `_DASH_CMD_KEYS`, overlay refusals in `_dash_graph_overlay`.

## Test plan
- test_wp57b_truth.cscript block S06: Q57b06-1 thirteen forms hold Stata's plots and points; Q57b06-2 a graph a coefficient under Stata's names, second axis, panels' own titles, value labels, working graphs not left, results and graphics setting kept; Q57b06-3 sixteen refusals, code for code.
- Pairs `bma-*` (16) in scripts/corpus/teib_pairs.jsonl, each picture looked at.

## As built (14dec2026, branch wp57)
- Measured 43 forms against Stata (codes and graphs left): all agree.
- pmp, msize, varmap leave one twoway graph; coefdensity a graph a coefficient (`<name>1`, `<name>2`; one coefficient: the name typed), or one combined graph under `combine`.
- Route faults fixed here: `||` between parenthesised plots in Stata's stored command; `name(<name>, )`; `ylabel(1/5, valuelabel angle(0))` and a horizontal plot's labels (read from its x variable); a combined panel keeps t2title(), `yscale(axis(2) ...)` and `yline(#, axis(2))` of its own.
- Stata's working graphs (Graph, Graph__k, _k_dens) are dropped after the run; a graph in memory before stays; r() held across the cleanup.
- `||` refusals as Stata's three: after a comma r(198) "| is not a twoway plot type"; coefdensity r(198) "invalid name ||"; otherwise r(101) "varlist not allowed".
- test_graph_family.cscript Q5204-6: the last-word check reads the log with its wrapped lines joined (the Also: line grew by a word).
- Checks run: test_wp57b_truth (whole), test_wp57_truth, test_wp56_truth, test_wp55_truth, test_graph_family; pytest test_cmd_forms, test_function_test_map, test_cert_truth, test_dependency_guards, test_function_expr. Full suites not run.
