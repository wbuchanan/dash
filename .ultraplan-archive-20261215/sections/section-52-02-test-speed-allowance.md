# Section 52-02: Test speed and the per-WP allowance

> Updated 03dec2026 for index.md "Update of 03dec2026" (A-25 to A-36).

**Retired 03dec2026** (index A-27). Nothing in this file is to be built. It is kept as the record of what was planned and why it was dropped.

## What it planned

- **TS-1, the speed cut.** Give the everyday run (`make test`) room under its 300 s limit by cuts ranked from trial T-7's profile: 30 s as first written, 45 s after ruling P4-1; shared renders and fixtures first, a file moved to the batch tier only on a ruling, no case dropped (`FROZEN` in `test/test_suite_cases_kept.py`). Requirements BR-52-02.1 to .3, TR-52-02.5 and .7, AC-52-02.1 to .4, tasks 52-02-01 to 07.
- **TS-2, the allowance.** `test/wp_allowance.json` with a per-package allowance of everyday seconds (12 s for WP-52 and 6 s for each later package in this file; 9 s and 4 s after P4-1 and A-13), written by `scripts/wp_allowance.py` and held by `test/test_wp_allowance.py`. Requirements BR-52-02.4 to .6, TR-52-02.1 to .4 and .6, AC-52-02.5, tasks 52-02-08 to 11.
- User stories US-52-02.1 to .4, decisions D-52-02.a to .j and proposed amendments IA-52-02.1 to .4 went with them. Every id above is withdrawn (A-27; A-26 for the tests).

## Why it is retired

- The cut and the allowance were sized for an everyday run of 284.6 s, about 15 s under the limit (13nov2026).
- The handover measured the everyday run at 24,304 tests in 196 s after the served tests left it, about 104 s of room; the index gives 182 s at the consolidation's close. About 3,700 cases have been removed since (the run was not timed again).
- The pieces it stood on are gone: trial T-7 is withdrawn, and `test/test_suite_cases_kept.py` and `test/test_test_tiers.py` were deleted on 03dec2026.
- The allowance test and its file would be tests of the suite itself, which ruling U-2 does not allow (A-26); `test/wp_allowance.json`, `test/test_wp_allowance.py` and `scripts/wp_allowance.py` are withdrawn names.

## What stays

- **M16 and U-4.** The everyday run must finish in under five minutes; a run that does not is reported with its bottlenecks.
- The everyday run's time is recorded at each work package's start and close, when the maintainer asks for the run. No section makes a whole-suite run on its own.
- A test that makes the everyday run slow goes to the batch or release tier.

## Dependencies

No other section depends on this one, and it depends on none. Batch 52.1 is section 52-03 alone; sections 52-03 to 52-08 and the outlines for WP-53 to WP-60 carry no allowance line and no seconds budget.
