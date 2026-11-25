# ARCH-1 trial run 1-T1: how the served app carries the renderer

25nov2026, on `architecture-consolidation` at `87a63d8b`.  No product file was changed: the two new routes were made in a scratch script by replacing functions of the imported module in one process.

## The question

Today a generated app is 94% copied renderer source (63,800 of 67,949 lines for the entry measured), chosen by a list kept by hand inside `ServerAppBuilder._glyph_layer_lines` and `_shared_stat_lines` (809 names, about 1,400 lines of list and comment), with `_supply_missing_constants` adding any constant the list forgot.  ARCH-1 will move page assembly into shared functions the app must also carry, so the list would have to grow by hand with every function moved.  Two ways to stop keeping it by hand:

- **Route A:** the app carries the renderer module's text whole (its command-line tail left out), followed by the app's own text.
- **Route B:** the list is derived: start from the names the app's own text uses, and follow what each function and class reads, to the end.  The app then carries exactly what it can reach, copied as today.

## Measurements

One app, the frozen entry `corpus/everything at once`, Bokeh 3.9, medians of three.

| | Today | Route A | Route B |
|---|---|---|---|
| App size | 4,066,886 bytes | 5,281,086 (+30%) | as today less 451 lines (see below) |
| App lines | 67,949 | 102,698 | about 67,500 |
| Time to compile the app's text | 0.50 s | 0.87 s (+0.36 s, +72%) | as today |
| Time to define everything | 0.005 s | 0.006 s | as today |
| Time to draw the first document | 0.17 s | 0.12 s | 0.12 s in the trial's form |
| Compressed size (zlib) | 1.15 MB | 1.48 MB | as today |

The compile time is paid once by every `dash build, server` (its trial drawing compiles the text) and once by every `dash serve` start.

Route B was measured in a rough form (the module's text with unreachable functions cut out, comments between functions kept: 4,156,396 bytes, 0.63 s to compile).  Built properly it copies each reachable object's own source, as today's list does, so its size and compile time are today's, less the 17 functions below.

## Does the derived list match the hand-kept one?

| | Functions and classes | Lines |
|---|---|---|
| Copied into today's app | 931 | 61,081 |
| Derived from the app's own text (by scope, from source) | 916 | 60,646 |
| Derived from compiled code alone (no source read) | 914 | |

- **Derived but not in today's app: 2** (`_dash_batched_js`, `_dash_so_stage`).  Both are used only while the module is defining its constants; the app carries those constants by value, so it needs neither.  The derivation from compiled code leaves them out by itself.
- **In today's app but not reachable: 17** (451 lines), among them `_dash_parse_filter_raw`, `_dash_filter_split`, `_dash_route_axis_titles`, `_rarea_closing_edges`, `_dash_link_names`.  They are carried by every app and called by nothing in it.
- A first, cruder derivation went wrong in an instructive way: it took a local variable called `main` for the module's `main()` and pulled in `DashRenderer` and `ServerAppBuilder`.  Reading names by scope, or from compiled code (which lists only global names), does not make that mistake.

So the hand-kept list is, today, exactly what a derivation gives, plus 17 dead entries.

## Do apps built the new ways draw the same thing?

Each route's apps were drawn for the 186 entries of the every-commit subset and compared with the committed baseline (served document, and served document after a move).

| Route | Entries | Differences from the baseline | Errors |
|---|---|---|---|
| A | 186 | 0 | 0 |
| B (rough form) | 186 | 0 | 0 |

## A renderer with no source file

Today such a renderer writes each copied object as a stub bound to its compiled code (`_dash_stub_source`), and the app then runs only on the Python version that compiled it.

- **Route A** needs the module's text.  Without it the whole module's compiled code would have to be embedded, a new mechanism.
- **Route B** keeps the stub mechanism as it is.  The derivation itself does not need source: taken from compiled code it gives the same list (914 of 914 reachable functions).

## Recommendation: route B

| | Route A | Route B |
|---|---|---|
| Hand-kept list | gone | gone |
| App size, compile time | +30%, +72%: outside the 5% guard | unchanged (slightly smaller) |
| Self-contained, movable app | yes | yes |
| No-source renderer | needs a new mechanism | works as today |
| What the app carries | everything, including the saved-page builder, the app builder itself and the command line | only what it can reach |
| Risk | the module's top-level code runs inside every app | the derivation must see every use; a function reached only through a name built at run time would be missed |

The one risk of route B is checked mechanically: the derived list must contain every function today's list holds that the app can reach (it does), and the output record must stay identical with the hand list replaced.  A function looked up by a computed name would show as a `NameError` in the record at once, because the record draws every plot type in the served app.

Route A's only advantage is simplicity of the builder, and it costs every user 0.36 s on every build and serve start and 1.2 MB a file.

## What route B changes in the code (for ARCH-1 task 6)

- `_glyph_layer_lines` and `_shared_stat_lines` lose their name lists; one function derives the objects to copy from the app's own text and writes them in the module's order.
- Constants: derived the same way (a module-level name that is not a function or class), written as today.
- `_supply_missing_constants` becomes unnecessary once constants are derived; it is removed only when the record shows no constant missing.
- The 17 unreachable functions stop being copied.  That changes the app's text, which is allowed to differ; the documents it draws may not.
- A test replaces the hand list's guard (`TestTheCopiedHelpersBringTheirCallees`): every name the app's text and its copied code read is defined in the app.

## Decision needed

Route A or route B.  Nothing else in ARCH-1 depends on the choice until task 6, so the inventory (task 2) and the first folds (tasks 3 to 5) can proceed either way.
