# The served application: design for its return

Written 25nov2026 as ARCH-1 of the architecture plan (commit `274db527`), on the maintainer's rulings of that day; set aside the same day when the served application was suspended.  Kept as written, as the starting point for bringing it back.

### ARCH-1: one page for every format

Rewritten 25nov2026 after trial 1-T1, the inventory (`.archplan/arch1-inventory.md`) and the maintainer's rulings of that day.  The first version of this package (fold two builders, both records identical) is in the history at `64dd5350`.

**The rulings**

1. For each of the 19 parts the two builders build differently (inventory parts 5, 7, 8, 18, 19, 20, 21, 23, 24, 27, 28, 29, 30, 32, 33, 34, 36, 42, 45 and the `layout(bs)` half of 48), the saved page's way is kept.
2. Interactions run in the browser.
3. The data sits in the page.
4. Sessions are handled in the most efficient way those allow.
5. Nothing the served app does today is lost.

**What follows from them**

There is one builder, `DashRenderer`, and one page.  A saved file, a notebook cell and `dash serve` all show that page.  `dash serve` becomes a small server that checks the link's key and returns the page; it builds no document per viewer and holds no data.

The page cannot compute a few layers itself after a filter move (list below).  Under `dash serve`, and only then, the page sends that layer's kept rows to the server, the server runs the Python that computes the layer and returns the new values.  The request carries the rows, so the server still holds nothing.  A saved file, with no server, marks those layers as it does today.

**The layers the server computes on request** (what the served app does today and the page does not):

| # | Case | Page today |
|---|---|---|
| 1 | `contour`, `contourline` over 1,000 distinct points | kept as built, marked "(grid unfiltered)" |
| 2 | `lowess` over 200 million window operations | line left empty |
| 3 | `histogram` of a date variable | bins kept, marked "(bins unfiltered)" |
| 4 | A fit drawn with `recast()`; a confidence layer whose band or line is drawn as another type | marked "(unfiltered)" |
| 5 | `lpoly`, `lpolyci` where the default bandwidth is Stata's round-off of an exact fit | marked "(unfiltered)" |
| 6 | Any other layer `_dash_stale_kind` marks | marked |

Two further things are kept: a selection on histogram bars after a filter move (task 6), and the generated `app.py` as one file that runs on another machine (task 7).  A fit drawn from Stata's own points (`estopts()`, `predopts()`, `estcmd()`) is marked in both formats today and stays marked.

**User stories**
- As a user, a dashboard behaves the same saved, in a notebook and served, because it is the same page.
- As a user of `dash serve`, every layer the served app recomputes today is still recomputed.
- As a developer adding a graph type, I write how it is assembled once.  Under `dash serve` it is recomputed after a move without a JavaScript version being written first.
- As the maintainer, a fix to page assembly is made in one place and there is no second builder to keep in step.

**Business requirements**
- BR-1.1 The saved page is identical to the baseline (drawn model, after a move, Stata surface, pixels).
- BR-1.2 The page `dash serve` returns is the saved page of the same registry, except its security-policy line (TR-1.3).
- BR-1.3 Every layer of the table above holds, after a move under `dash serve`, the values the served app gives today.
- BR-1.4 `dash build, server` still writes one self-contained `app.py`; `python app.py` and `dash serve` still open the dashboard behind a key made new at each launch.
- BR-1.5 A selection on histogram bars keeps working after a filter move under `dash serve`.
- BR-1.6 The help's saved-and-served comparison stays true line by line, or is changed in the same commit as the behaviour.

**Technical requirements**
- TR-1.1 The served document builder goes: the quoted app text of `ServerAppBuilder._generate_app_source_body` that builds sources, figures, filters, callbacks and layout, the session and recompute-worker text, and the Python filter and brush callbacks.
- TR-1.2 The server is plain HTTP on the loopback interface by default, with three routes: the page (key required), the compute request (key required, rate limited, one worker), and health (open, no data).  No websocket and no Bokeh session.  `--address` stays; `--allow-websocket-origin` is accepted, noted and ignored.
- TR-1.3 The served copy of the page differs from the saved file in one thing: its policy allows requests to its own server (`connect-src 'self'` where the saved file has `'none'`), and it carries the compute route's address.  Script hashes are made as for the saved page.
- TR-1.4 The compute request: the page posts the layer's name, the kept rows' values of the variables the layer reads, and nothing else.  The server computes with the same Python the first drawing used (the served app's `_dash_redraw_for` route, moved out of the app text into one module function) and returns the layer's source columns.  The page writes them into the layer's source where today it would mark the layer.
- TR-1.5 The page decides per layer: computed in the page as today; or, if it would be marked and a compute route is present, requested; or marked.  One place in the page's filter script makes the choice.
- TR-1.6 While a request is pending the layer is dimmed (today's stale look) and the filter row shows the served app's "updating" text; a failed request leaves the layer marked and says so in the status line.  A slider asks when released, as today.
- TR-1.7 `app.py` holds the specification, the data, the server, and the Python it needs to build the page and compute a layer.  That Python is found by derivation from the server's own text (trial 1-T1, route B); the hand-kept list of 809 names goes.  `_supply_missing_constants` goes once the record shows no constant missing.
- TR-1.8 Limits: the request rate limit and the single worker stay; the session cap, the recompute queue per session and idle close go with the sessions.

**Tasks**
1. *(done)* Trial 1-T1 and the inventory.
2. **Record what must be kept.**  Before anything is deleted, add to the record, from today's served app: for every layer of the table above, its source columns after each move.  Add move entries so each of the six cases, and histogram-bar selection after a move, has at least one (the 303 entries carry none with weights and may carry none of some cases).  This is the baseline BR-1.3 is proved against.
3. **Trial 1-T2: the compute request without a server.**  Take `_dash_redraw_for` out of the app text as a function of (specification, layer, rows).  For one entry of each case, call it with the rows the page would send and compare with task 2's baseline.  Measure the time and the request size for the largest case.  Maintainer checkpoint with the numbers and with any case that cannot be computed from the layer's rows alone.
4. **The page side.**  The choice of TR-1.5, the request, the pending and failed states.  The saved file is unchanged by this: gate, the saved record identical.
5. **The server.**  Routes, key, rate limit, worker, health, time-out.  Unit tests of each route; one real-browser test per case of the table, run as the existing real-serve tests are.
6. **Histogram bars after a move.**  Read why the page stops; if the bars' rows can be found in the page from the kept rows and the bin edges, fix it there (the saved file gains it; a ruling is needed, because the help says "until a move"); if not, the compute request returns each bar's rows.
7. **`app.py`.**  Written from the derived list; `dash serve` runs it as today.  Test: every name the app reads is defined in it; an app moved to an empty folder starts and serves.
8. **Delete the served builder** (TR-1.1) and what only it used.  Dead-code check; the function-test map follows.
9. **Help and messages.**  The served sections of `dash.sthlp`, the comparison table, the security paragraphs (no websocket, no session), the status line that says "dash serve does".
10. **Tests.**  Retirement list for the maintainer under section 5: the mode-parity tests and the served half of mode-parametrized tests (one mode is left), the copied-helper and compile-cache tests, the served-callback tests.  Kept or rewritten: every served-only behaviour that stays (key, rate limit, health, policy, time-out), the six cases, the real-serve browser tests.
11. **The record.**  Its served-document layer is replaced by: the served page equals the saved page but for TR-1.3; and the compute route's outputs equal task 2's baseline.  Row in `BASELINE-CHANGES.md`.
12. Package close: `make arch-check`; on request the pixel check, `make test-all`, `make cert-release`; metrics.

**Improvement targets**

| Metric | Baseline | Target |
|---|---|---|
| Quoted app-text lines | 3,877 | under 500 (server and compute route) |
| Copy-list names kept by hand | 809 | 0 |
| Page builders | 2 | 1 |
| Python filter, brush and recompute callbacks | all of them | 1 compute route |
| Parts built differently by format | 19 | 0 |
| Test cases retired after approval | 0 | to be counted at task 10; the first plan's estimate was 12,000-14,000 |

**Unchanged-output proof**
- Saved page: the whole record identical (drawn model with code strings, after a move, Stata surface for every command that does not serve, pixels at close).  Tasks 4 and 6 change the page's script, so for those two the drawn model is compared with callback text masked and the after-move record must be identical.
- Served: BR-1.2 by comparing the two pages; BR-1.3 by task 2's baseline.
- Allowed to differ, and listed in `BASELINE-CHANGES.md`: the text of `app.py`; the served page where the served app differed from the saved page (the seven disagreements of the inventory's section 5 now follow the saved page); the Stata surface of the commands that build or serve an app.

**Known change in numbers.**  Under `dash serve` today a fitted line after a move is Python's number; it becomes the page's.  The two are held equal by the existing two-language tests, to their tolerance, not to the last bit.  Task 2 measures the largest difference over the move entries and reports it before task 8.

**Test plan**: unit tests for the compute function (each case), the page's choice (TR-1.5), each server route, the derived list; real-browser tests for the six cases, a failed request and histogram-bar selection; the saved record on every commit.  Per CLAUDE.md rule 7, each of the inventory's seven disagreements that is a real difference from Stata gets a test of the saved behaviour before the served builder is deleted.

**Risks**
- A case cannot be computed from the layer's own rows (it needs another layer's or the whole frame).  Mitigation: trial 1-T2 before any deletion; the fallback is that the server keeps the data and the page sends row numbers.
- The page's numbers replace Python's under `dash serve`.  Mitigation: measured in task 2 and reported; ARCH-4 then makes the two one definition.
- A large request (a `lowess` over 15,000 rows, a contour over many points).  Mitigation: measured in trial 1-T2; rows are sent as packed numbers.
- Someone relies on `bokeh serve app.py`.  The app is no longer a Bokeh application; `python app.py` and `dash serve` are the ways to run it.  The help says so (task 9).
- **Stop rule**: nothing is deleted (task 8) until tasks 2 to 7 are green and the maintainer has seen trial 1-T2.

**Options where a ruling could not be followed exactly**

| Point | Why | Chosen | Other option |
|---|---|---|---|
| "Interactions run in the browser" | Six kinds of layer cannot be computed there, and ruling 5 keeps them | The page asks the server for those layers only | Write each in JavaScript (per type; for `lowess` and contour the limit is the browser's speed) |
| "The data sits in the page" | The server needs rows to compute those layers | The request carries the rows; the server holds none | The server keeps the data and is sent row numbers (smaller requests, data in two places) |
| The page is the same in every format | A page that may call its server needs one policy line different | The served copy differs in that line | None: a browser refuses the request otherwise |
| `app.py` is one small file | It must carry the Python that computes a layer, and that Python uses the plot mappers and Bokeh | Carried by a derived list | The app imports an installed dash (smaller file, not movable) |

---

### Deferred to the application's return

- **The contour key after a move ignores a graph `zlabel()`** (BUGS.md, "The served app's contour key after a move ignored a graph zlabel()"; found 01dec2026 in ARCH-4 task 5a; will not be fixed until the application is brought back, the maintainer's ruling of 02dec2026).  The served redraw's key falls back to #5 ticks in %9.0gc.  Suggested fix: hand the page's `dash_contour_key_follow` the rule's ticks and the key's format, which `_dash_ckey` does not carry.
