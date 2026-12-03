# dash's test entry points (WP-25).
#
# `make check' runs pytest under the Python Stata ships -- c(python_exec),
# which every Stata-built dashboard is rendered with -- and under the
# development interpreter, both strict (DASH_STRICT=1: a skip is not a pass,
# and a drifted environment stops the run before any test), then the
# certification suite through the console binary.  Any failure or unexpected
# skip makes it fail.  `make hooks' has `git push' run it first.
#
# Stata is run only through the console binary, in batch, started by scripts/stata_batch.sh.

PYTHON      ?= python3
STATA_BIN   ?= /usr/local/bin/stata-mp
PYTEST_ARGS ?= -q -p no:cacheprovider
# The certification suite's Stata sessions, side by side (1 to 8; WP-30).
DASH_CERT_SESSIONS ?= 3

ifeq ($(origin STATA),command line)
$(error STATA was renamed STATA_BIN (WP-30); run make $(MAKECMDGOALS) STATA_BIN=$(STATA))
endif

.PHONY: help check test test-dev test-batch test-release test-notebook test-all test-floor cert cert-release cert-all gate release hooks truth truth-check lint corpus gallery guide guide-notebook

help:
	@echo "make check     make test, make test-dev and make cert, in that order"
	@echo "make test      pytest under Stata's Python, strict"
	@echo "make test-dev  pytest under the development interpreter ($(PYTHON)), strict"
	@echo "make test-release  the release tier, the tests marked release, which make test and make test-dev leave out"
	@echo "make test-batch  the batch tier (test_mode_parity.py and the files test/test_test_tiers.py lists), which make test, make test-dev and make test-all leave out"
	@echo "make test-notebook  the notebook tier (tests marked notebook or notebook_e2e) under .venv-notebook's Python, one process; refuses a missing environment or one built on another Python (NB_PY=<path> names it from a worktree)"
	@echo "make test-all  the batch-end suite: pytest's default tier under the development interpreter, the certification scripts' default tier with the notebook tier less test_notebook_frontends.py beside it, never more than 12 workers at once (PYTEST_WORKERS, default 12; DASH_CERT_SESSIONS, default 8); make release runs what it leaves out"
	@echo "make test-floor  one floor-matrix leg, run by hand (not part of make gate): FLOOR_VENV=<dir> FLOOR_BASELINE=<name>"
	@echo "make cert      the certification suite, through the console binary, as DASH_CERT_SESSIONS (default 3, 1 to 8) sessions side by side; DASH_CERT_REMEASURE=1 asks twoway again (release)"
	@echo "make cert-release  the certification suite's release tier alone: the closed work packages' truth scripts (test_wp29_truth to test_wp51_truth), which make cert and make test-all leave out"
	@echo "make cert-all  every certification script, both tiers (a work package's closeout)"
	@echo "make gate      net install, then every example and scheme from the install, then the certification scripts (GATE_CERT_TIER, default all; make release runs the release tier, its make check having run the default)"
	@echo "make release   make check, then make test-batch, make test-release and make test-notebook, then make gate"
	@echo "make hooks     have 'git push' run 'make check' first"
	@echo "make lint      ruff over dash_render.py, dash_setup_lib.py, test/ and scripts/ with ruff.toml (RUFF=<command> names ruff; it is not a runtime dependency)"
	@echo "make truth     regenerate every truth fixture: each scripts/extract_*.do through one Stata slot, one at a time, then the Python generators (hours; never part of make test)"
	@echo "make truth-check  the fixture guard: every fixture names its generator, carries complete _meta and holds no absolute path"
	@echo "make corpus    compare every twoway example (help files, g.pdf, examples/, the audit's probes; one per combination of plot types and options) with dash into CORPUS_DIR (default $$TMPDIR/dash_corpus; hours, Stata and Chrome; never part of make test)"
	@echo "make gallery   write docs/gallery/ (SVG pairs, corpus.json, one dash page per plot type and an index page) and README.md's gallery block from CORPUS_DIR (run at WP-50's closeout)"
	@echo "make guide     build the user's guide examples: each docs/guide/examples/*.do in batch Stata, its page beside it, and BUILD.md (Stata; never part of make test)"
	@echo "make guide-notebook  run the guide's example notebook under pystata and export it to docs/guide/examples (Stata and .venv-notebook; make guide runs it too; never part of make test)"
	@echo "make arch-check-fast  the output record's every-commit check: the drawn models of a fixed subset of the frozen inputs against the baseline (scripts/arch/record.py; .archplan/PLAN.md 3.1), then the page script's functions on their recorded inputs (scripts/arch/jsvec.py)"
	@echo "make arch-check  the output record in full: every frozen input's drawn models and after-move models under ARCH_PYTHONS, then the Stata units (console Stata, three sessions at most) into ARCH_RUN"
	@echo "make arch-check-stata  the Stata units alone, into ARCH_RUN (ARCH_GROUP=corpus|help|cert|examples for one group)"
	@echo "make arch-check-pixels  the corpus pages of ARCH_RUN exported through headless Chrome and compared (after make arch-check or make arch-check-stata)"
	@echo "make arch-metrics  the architecture metrics, with the timed guard metrics (scripts/arch/metrics.py)"
	@echo "STATA_BIN=<path> names the console Stata (default /usr/local/bin/stata-mp); STATA_ARCH=auto|none|arm64|x86_64"

check: test test-dev cert

# Stata's Python is read from Stata itself each time: STATA_PYTHON overrides.
test:
	@py="$${STATA_PYTHON:-$$(STATA_BIN='$(STATA_BIN)' sh scripts/stata_python_exec.sh)}"; \
	if [ -z "$$py" ]; then \
	    echo "make test: could not read c(python_exec) from $(STATA_BIN)"; exit 1; \
	fi; \
	echo "pytest under Stata's Python: $$py"; \
	DASH_STRICT=1 DASH_BASELINE=stata "$$py" -m pytest test/ $(PYTEST_ARGS)

# DEV_STRICT and DEV_BASELINE (WP-31 I6): the CI workflow runs on a Linux
# runner with no Stata, node or Chrome, so tests that need them skip, and
# its Python 3.11 is the py311 baseline; it sets DEV_STRICT=0
# DEV_BASELINE=py311.  On the certified machine both keep their defaults.
DEV_STRICT   ?= 1
DEV_BASELINE ?= dev
test-dev:
	@echo "pytest under the development interpreter: $(PYTHON)"
	@DASH_STRICT=$(DEV_STRICT) DASH_BASELINE=$(DEV_BASELINE) $(PYTHON) -m pytest test/ $(PYTEST_ARGS)

# The release tier (WP-30 test performance D): the tests marked release --
# headless Chrome, nested pytest runs, the scipy/statsmodels-free subprocess
# sweeps, datasets over the size threshold -- which a run of the whole suite
# leaves out (test/conftest.py).  make release runs it after make check.
test-release:
	@echo "pytest's release tier under the development interpreter: $(PYTHON)"
	@DASH_STRICT=1 DASH_BASELINE=dev DASH_TEST_TIER=release $(PYTHON) -m pytest test/ -m release $(PYTEST_ARGS)

# The batch tier: test_mode_parity.py and the files test/test_test_tiers.py
# lists (moved by WP-50 50-03), which a run of the whole suite leaves out
# (test/conftest.py).  make release runs it; make test-all did until
# 22nov2026, when the batch-end suite took 1,255 s against five minutes.
test-batch:
	@echo "pytest's batch tier under the development interpreter: $(PYTHON)"
	@DASH_STRICT=1 DASH_BASELINE=dev DASH_TEST_TIER=batch $(PYTHON) -m pytest test/ -m batch $(PYTEST_ARGS)

# WP-51 (PD-51.9): the notebook tier -- the tests marked notebook (IPython,
# no Stata) and notebook_e2e (a kernel on .venv-notebook, most with
# pystata, Stata and Chrome) -- under the project's .venv-notebook, built
# on Stata's Python.  scripts/notebook_python.sh refuses a missing
# environment or one built on another Python.  One process: the
# end-to-end tests hold one Stata slot.  A worktree has no .venv-notebook:
# pass NB_PY=<main checkout>/.venv-notebook/bin/python.  make test-all
# runs it after its pytest leg, less test_notebook_frontends.py (22nov2026),
# which make release runs here with the rest.  Unlike the other targets it keeps pytest's
# cache on, in a folder of its own, so the names of its last failures
# survive the run (F-5, 20nov2026): rerun them with PYTEST_ARGS=--lf.
NB_PY := $(CURDIR)/.venv-notebook/bin/python
test-notebook:
	@py="$$(sh scripts/notebook_python.sh '$(NB_PY)')" || exit 2; \
	echo "pytest's notebook tier under $$py"; \
	DASH_NOTEBOOK=1 DASH_STRICT=1 DASH_BASELINE=stata "$$py" -m pytest test/ -m "notebook or notebook_e2e" -n 0 -o cache_dir=.pytest_cache_notebook $(subst -p no:cacheprovider,,$(PYTEST_ARGS))

# The batch-end suite in one command: pytest's default tier under the
# development interpreter, then the certification scripts' default tier
# with the notebook tier less its front-end check beside it, never
# on more than twelve workers at once (scripts/run_all_tests.sh refuses
# more; eight until 27nov2026).  Run at the end of every batch of work and
# before a release.
test-all:
	@PYTHON='$(PYTHON)' STATA_BIN='$(STATA_BIN)' sh scripts/run_all_tests.sh

# WP-30 P1.33: one leg of the Python floor matrix, run by hand; make gate
# never runs it.  FLOOR_VENV is a venv directory scripts/floor_matrix.sh make
# prepared, FLOOR_BASELINE the test/conftest.py baseline it is held to.
test-floor:
	@if [ -z "$(FLOOR_VENV)" ] || [ -z "$(FLOOR_BASELINE)" ]; then \
	    echo "make test-floor: set FLOOR_VENV (prepared by scripts/floor_matrix.sh make) and FLOOR_BASELINE (e.g. py311)"; \
	    exit 2; \
	fi; \
	PYTEST_ARGS='$(PYTEST_ARGS)' sh scripts/floor_matrix.sh run "$(FLOOR_VENV)" "$(FLOOR_BASELINE)"

cert:
	@STATA_BIN='$(STATA_BIN)' PYTHON='$(PYTHON)' DASH_CERT_SESSIONS='$(DASH_CERT_SESSIONS)' sh scripts/run_cert_suite.sh

# The release tier (22oct2026): the closed work packages' truth scripts
# (the runner's _cert_release line), which make cert and make test-all
# leave out.  make cert-release runs them alone, make cert-all every
# certification script -- the run of a work package's closeout.
cert-release:
	@STATA_BIN='$(STATA_BIN)' PYTHON='$(PYTHON)' DASH_CERT_SESSIONS='$(DASH_CERT_SESSIONS)' DASH_CERT_TIER=release sh scripts/run_cert_suite.sh

cert-all:
	@STATA_BIN='$(STATA_BIN)' PYTHON='$(PYTHON)' DASH_CERT_SESSIONS='$(DASH_CERT_SESSIONS)' DASH_CERT_TIER=all sh scripts/run_cert_suite.sh

# The gate runs the certification scripts of GATE_CERT_TIER after the
# install: every one when run alone; under make release, whose make check
# ran the default tier, the release tier, so that each runs once.
GATE_CERT_TIER ?= all
gate:
	@STATA_BIN='$(STATA_BIN)' PYTHON='$(PYTHON)' DASH_CERT_SESSIONS='$(DASH_CERT_SESSIONS)' DASH_CERT_TIER='$(GATE_CERT_TIER)' sh scripts/run_release_gate.sh

release: GATE_CERT_TIER = release
# WP-51 (P4-21): the notebook tier runs in the release tier too.
release: check test-batch test-release test-notebook gate

hooks:
	git config core.hooksPath scripts/git-hooks
	@echo "git push now runs 'make check' first; 'git push --no-verify' skips it."

# WP-31 K3: every truth fixture from its committed generator.  Each
# scripts/extract_*.do runs through scripts/stata_slot.sh, one at a time
# (concurrent Stata sessions can unlink Python from Stata's settings),
# from TRUTH_DIR with DASH_REPO naming this checkout; then the Python
# generators that need no arguments.  pip_refusals.json takes arguments
# (scripts/extract_pip_refusals.py --managed/--plain; WP-32 used
# /opt/homebrew/bin/python3.13 and /opt/anaconda3/bin/python3) and is named,
# not run.
TRUTH_DIR ?= $(or $(TMPDIR),/tmp)/dash_truth
truth:
	@mkdir -p "$(TRUTH_DIR)"; failed=0; \
	for f in scripts/extract_*.do; do \
	    echo "make truth: $$f"; \
	    DASH_REPO='$(CURDIR)' sh scripts/stata_slot.sh "$(TRUTH_DIR)" "$(CURDIR)/$$f" >/dev/null 2>&1 || failed=1; \
	    log="$(TRUTH_DIR)/$$(basename "$$f" .do).log"; \
	    if grep -q '^r([0-9]*);' "$$log" 2>/dev/null; then echo "make truth: $$f failed, see $$log"; failed=1; fi; \
	done; \
	for py in scripts/extract_scheme_truth.py scripts/extract_color_truth.py scripts/gen_utf8_cases.py scripts/make_notebook_e2e.py; do \
	    echo "make truth: $$py"; $(PYTHON) "$$py" || failed=1; \
	done; \
	echo "make truth: run by hand: $(PYTHON) scripts/extract_pip_refusals.py --managed <python> --plain <python> --out test/fixtures/pip_refusals.json"; \
	echo "make truth: run by hand after a corpus run: $(PYTHON) scripts/corpus/calibrate.py --write <run>; $(PYTHON) scripts/corpus/ledger.py --run <run>"; \
	echo "make truth: run by hand after make corpus: $(PYTHON) scripts/corpus/summary.py --run <run> --out test/fixtures/corpus_baseline.json"; \
	git status --short -- test/fixtures; \
	exit $$failed

truth-check:
	@$(PYTHON) -m pytest test/test_fixtures_are_committed.py -q -p no:cacheprovider

# WP-33 33-08: the corpus comparison and its publication.  make corpus runs
# the five stages into CORPUS_DIR, outside the repository (make stops at a
# failing stage, which reruns alone); make gallery builds docs/gallery/ and
# README.md's gallery block from it, at WP-50's closeout only.  Neither is
# part of make test, make test-all, make check or make cert.
CORPUS_DIR ?= $(or $(TMPDIR),/tmp)/dash_corpus
GALLERY_DIR ?= $(CURDIR)/docs/gallery
# Where GitHub Pages serves docs/gallery (.github/workflows/pages.yml): the
# README block's link to the gallery pages.
GALLERY_URL ?= https://wbuchanan.github.io/dash/gallery/
corpus:
	@mkdir -p "$(CORPUS_DIR)"
	$(PYTHON) scripts/corpus/extract.py --out "$(CORPUS_DIR)"
	$(PYTHON) scripts/corpus/datasets.py --fetch "$(CORPUS_DIR)"
	$(PYTHON) scripts/corpus/twoway_run.py --run "$(CORPUS_DIR)"
	$(PYTHON) scripts/corpus/dash_run.py --run "$(CORPUS_DIR)"
	$(PYTHON) scripts/corpus/verdict.py --run "$(CORPUS_DIR)"
	$(PYTHON) scripts/corpus/summary.py --run "$(CORPUS_DIR)"
	@echo "make corpus: results in $(CORPUS_DIR)"

gallery:
	$(PYTHON) scripts/corpus/gallery.py --run "$(CORPUS_DIR)" --gallery "$(GALLERY_DIR)" --readme README.md --pages-url "$(GALLERY_URL)"

# The user's guide examples: each docs/guide/examples/*.do run in batch Stata,
# its page kept beside it and BUILD.md rewritten (scripts/guide_examples.py).
# Run after changing an example, or dash, before publishing; not part of any
# test target.
guide:
	$(PYTHON) scripts/guide_examples.py
	$(MAKE) guide-notebook

# The guide's example notebook (WP-51 NB-10): docs/guide/examples/
# jupyter-notebook.ipynb written from scripts/guide_notebook.py's cells, run
# under pystata on .venv-notebook's Python (NB_PY from a worktree) and
# exported beside the examples, with NOTEBOOK-BUILD.md.
guide-notebook:
	@py="$$(sh scripts/notebook_python.sh '$(NB_PY)')" || exit 2; "$$py" scripts/guide_notebook.py

# WP-31 I6: ruff with the committed ruff.toml.  ruff is a development tool,
# not a dependency: RUFF names it, else $(PYTHON) -m ruff, else ruff on PATH.
LINT_PATHS = dash_render.py dash_setup_lib.py dash_magic.py test scripts
lint:
	@r='$(RUFF)'; \
	if [ -z "$$r" ]; then \
	    if $(PYTHON) -m ruff --version >/dev/null 2>&1; then r='$(PYTHON) -m ruff'; \
	    elif command -v ruff >/dev/null 2>&1; then r=ruff; fi; \
	fi; \
	if [ -z "$$r" ]; then \
	    echo "make lint: ruff is not installed; install it with '$(PYTHON) -m pip install ruff' (a development tool, not a dependency of dash), or name it with RUFF=<command>"; \
	    exit 2; \
	fi; \
	$$r check $(LINT_PATHS) --config ruff.toml && \
	$(PYTHON) scripts/render_parts.py --joined | $$r check --stdin-filename dash_render_joined.py --config ruff.toml -

# The output record of the architecture consolidation (.archplan/PLAN.md
# 3.1): what dash produces for a fixed set of inputs, compared with the
# baseline under scripts/arch/baseline.  None of these is part of make test,
# make test-all or make check.  ARCH_PYTHONS are the interpreters the drawn
# models are recorded under (one baseline per Bokeh version); ARCH_RUN is the
# folder the Stata units run in and the pixel check reads.
ARCH_PYTHONS ?= /opt/homebrew/bin/python3.14 /opt/anaconda3/bin/python3
ARCH_JOBS    ?= 6
ARCH_RUN     ?= $(patsubst %/,%,$(or $(TMPDIR),/tmp))/dash_arch_run
ARCH_GROUP   ?=
.PHONY: arch-check-fast arch-check arch-check-stata arch-check-pixels arch-metrics
arch-check-fast:
	@for py in $(ARCH_PYTHONS); do \
	    "$$py" scripts/arch/record.py check --set fast --jobs $(ARCH_JOBS) || exit 1; \
	done
	@set -- $(ARCH_PYTHONS); "$$1" -m scripts.arch.jsvec check

arch-check-stata:
	@rm -rf "$(ARCH_RUN)"
	@set -- $(ARCH_PYTHONS); "$$1" scripts/arch/record.py check-stata --run-dir "$(ARCH_RUN)" $(if $(ARCH_GROUP),--group $(ARCH_GROUP),)

arch-check:
	@for py in $(ARCH_PYTHONS); do \
	    "$$py" scripts/arch/record.py check --jobs $(ARCH_JOBS) || exit 1; \
	done
	@set -- $(ARCH_PYTHONS); "$$1" -m scripts.arch.jsvec check
	@$(MAKE) --no-print-directory arch-check-stata

arch-check-pixels:
	@set -- $(ARCH_PYTHONS); "$$1" scripts/arch/record.py check-pixels --run-dir "$(ARCH_RUN)"

arch-metrics:
	@set -- $(ARCH_PYTHONS); "$$1" scripts/arch/metrics.py --guards
