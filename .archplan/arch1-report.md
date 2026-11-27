# ARCH-1 report: the served application is suspended

25nov2026, branch `architecture-consolidation`.  Commits: `64dd5350` (trial 1-T1 and the inventory), `274db527` (the one-page design, now `.archplan/served-revival.md`), `3ca1c4b7` (the suspension), and the commit this report is in (the fixes the suite runs called for).

## 1. What was decided

The inventory (`.archplan/arch1-inventory.md`) showed the served builder builds 19 of its 50 parts differently from the saved page.  The maintainer first ruled the saved page's way for all 19, then suspended the served application altogether, to be revisited: no served code removed, `dash serve` and `dash build, server` refused, every served test off except the test of the refusal.

## 2. What changed

| Area | Change |
|---|---|
| `dash.ado` | `_dash_served_suspended`; `dash serve` stops with r(199), `dash build, server` with r(198), before anything is read or written |
| `dash_render.py` | nothing |
| `dash.sthlp` | "Not available in this version" at the two syntax entries, the `dash serve` subcommand, the `server` option and the Server Mode section |
| `examples/serve_dashboard.do` | header says it stops with r(198); kept |
| Python tests | a `served` tier: `scripts/served_tests.py` writes `test/served_suspended.json`; `test/conftest.py` deselects the listed tests and fails any unlisted test that builds the app |
| Certification | `local _cert_suspended` (5 scripts) in `test/run_all_cscripts.do`; served blocks in 44 other scripts under `if "$DASH_SERVED_TESTS" == "1"`; the verdict reports suspended scripts as not run and not passed |
| The one active served test | `test/test_served_suspended.cscript`, SUS-01 to SUS-05 |
| Switch | `DASH_SERVED_TESTS=1` in the environment turns every served test back on |

## 3. Proof that output did not change

| Check | Result |
|---|---|
| Drawn model and after a move, 186 entries, Bokeh 3.8 and 3.9, served layers included | identical |
| Stata surface, 1,264 units | identical except three units (`BASELINE-CHANGES.md` row 2): the two that build an app now record the refusal; one example's printed run time is now masked |
| Pixels | not re-run: no page changed |

## 4. The suites (run on the maintainer's request)

| Gate | Result | Time | 13nov2026 |
|---|---|---|---|
| `make test-all`, first run | 6 failures of 22,148 Python and notebook tests; certification leg PASS | 385 s | 802 to 835 s |
| `make test-all`, after the fixes | green: 22,147 Python + 148 notebook passed; certification PASS | 375 s (Python 166 s, notebook 45 s, certification 164 s) | Python 555 to 583 s, certification 234 to 238 s |
| `make cert-release` | PASS, 19 of 19 | 366 s | 547 to 550 s |

The six first-run failures were edges of the suspension: three pinned counts of help entries, links and shown commands; one served test the scanner did not see (caught by the run-time check, now listed); one registry check that did not read a case line printed under the switch; one notebook test that expected `dash serve`'s old notebook message.

## 5. Metrics

| Metric | Before | After |
|---|---|---|
| Live page builders | 2 | 1 |
| Python test items collected (all tiers) | 51,109 | 29,652 active, 21,457 suspended |
| Tests in the everyday Python run | 46,334 (13nov2026) | 22,147 |
| `make test-all` | 802 s | 375 s |
| `make cert-release` | 547 s | 366 s |
| Served code removed | | 0 lines, by decision |

## 6. Left open

- 786 or more Python tests exercise both formats in one test body and are suspended whole; their saved-page half does not run.
- `_dash_serve_spec` is still called as a spec writer by many non-served checks (93 calls in `test_wp31_truth.cscript`); left running.
- Six programs have no active certification case while suspended (`SUSPENDED_COVERAGE` in `test/program_coverage_map.py`), four of them not served-only; 51 shared Python functions have no active named test (`NAMED_TEST_SUSPENDED`).
- CI shard weights and the certification shard balance still count suspended files.

### 6a. What was closed on 27nov2026

| Open item | State |
|---|---|
| 51 shared Python functions with no active named test | closed (`17ccf72b`): 45 new tests in `test/test_shared_function_tests.py` (108 cases, none reaching the served application), 6 functions pointed at an existing active test; none is left |
| Six programs with no active certification case | closed for five (PC-40 in `test_program_coverage.cscript`): `_dash_display_on`, `_dash_dashboard_browser`, `_dash_cmd_metachar`, `_dash_launch_quote`, `_dash_launch_warn`.  `_dash_serve` stays without one: the command is refused before it is reached |
| CI shard weights count suspended files | closed (`60d0f678`): a wholly suspended file is no candidate; weights rewritten from a timed run |
| Certification shard balance | the table is rewritten from a one-session timed run of 27nov2026.  Suspended scripts keep their place by design (`scripts/cert_shards.py`: their return then moves no other script), so their shards carry that much less while they are off |
| Tests suspended whole whose saved-page half does not run | **open**, and re-counted: 1,811 tests are suspended whole; 674 of them mention the saved page.  Each compares the two formats or checks one property on both through a helper of its own file, so the saved half cannot be switched on mechanically; it is a rewrite test by test.  Awaiting the maintainer's ruling on whether to do it |
| `_dash_serve_spec` called as a spec writer by non-served checks | left as it is: those checks run and pass; nothing is wrong with them |

### 6b. The served tests in files of their own (27nov2026, on the maintainer's instruction)

The saved page's tests and the served application's tests no longer share a file (`c3f5e18f`, `d1ad8fc8`).

| | Before | After |
|---|---|---|
| Files holding both kinds | 344 | 0 |
| Served files | 20 | 364: the 20, and 344 named `test_<x>_served.py` beside their `test_<x>.py` |
| Served tests written in a saved-page file | 1,811 | 0 |
| Tests parametrized over both formats | 2,284, both formats' rows in one file | written once in `test_<x>.py`, reused by name in `test_<x>_served.py`; each file keeps its own format's rows (5,469 served rows moved) |

How it works:

- A test that needs the served application, a test of both formats in one body included, is in `test_<x>_served.py`.  `scripts/served_tests.py` lists every such file whole, so none is collected while the served application is suspended.
- A class that held both kinds keeps its helpers in `test_<x>.py`; the served file's class takes them through `test/split_helpers.py` (`helpers_of`), without the saved page's tests.
- A test parametrized over both formats is not copied.  The served file names it (`test_a = _src.test_a`) and `conftest._served_twin_rows` drops, in each file, the other format's rows.  A saved-page file therefore never runs a served row, whatever `DASH_SERVED_TESTS` says.
- A test that checks both formats in one body is a served test.  Its saved-page half is written as a saved-page test of the same name in `test_<x>.py` (`47e0d081`, on the maintainer's instruction): of 684 such tests, 567 have one, in 100 files, each building only the saved page and keeping the assertions that concern it.  117 have none: they only compare the two formats, use the saved page as the oracle for a served result, never build the saved page, or were already covered by an active test.  No saved-page check failed.  Where the original asserted a value on the served side and the equality of the two, the saved test asserts that value on the saved side (about twenty tests).

Proof: with the served tests switched on, collection (which runs nothing) lists the same 51,552 tests as before the move, each served test and served row under its `_served.py` file.  The saved-page suite passes whole (22,671), the batch tier (7,042) and the notebook tier (169).  **No served test was run**, so a moved test that fails for a reason collection cannot see (a name used only inside a body, for one) would show only when the served application returns; a static check of the names each moved test uses found none unbound.

## 7. Not verified

- A whole suite with `DASH_SERVED_TESTS=1` is still not run, and will not be by an agent: the served tests start local web servers, which the maintainer's standing rule forbids, and his instruction of 27nov2026 leaves server checks out.

- No run with `DASH_SERVED_TESTS=1` of a whole suite.  From Stata the served commands refuse, so the certification blocks under the switch cannot pass until the refusal is lifted; Python samples with the switch on passed (2,224 and 108 tests).
- Stata's own Python (pytest 8.4, Bokeh 3.8) ran only the record check, not the test suite.
- The pixel check and a sharded run of `test_wp30_truth` and `test_wp31_truth` on their own.
