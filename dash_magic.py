"""dash_magic.py -- twoway in Jupyter notebooks, drawn by dash (WP-51).

The cell rewriter (NB-1, NB-2).  It reads the Stata text of a notebook cell
and, at the start of each statement, turns every twoway command into a dash
command, and graph export, combine, save and display into _dash_skip:

* ``twoway``/``tw``/``two``, and ``graph``/``gr`` + every twoway spelling
  Stata accepts, become ``dash``; ``scatter``, ``sc``, ``line``, ``tsline``
  and ``tsrline`` gain ``dash`` in front -- each only with an argument, and
  never before one of dash's own subcommand words;
* ``graph export``/``combine``/``save``/``display``, in every spelling
  Stata accepts, become ``_dash_skip <n> <the command as typed>``, ``<n>``
  being the notebook line number (0 inside a program body), which
  _dash_skip.ado appends to the global dash__nbskip;
* comments, strings, Mata, Python, Java and input blocks, and every other
  byte (``\\r\\n`` and ``\\r`` line ends included), are kept, and so is the
  cell's line count; commands inside loops, if-blocks and program bodies
  are rewritten.

The word sets are Stata's, measured by scripts/extract_wp51_truth.do into
test/fixtures/wp51_command_words_truth.json and copied here by hand: this
module reads no file (index PD-51.3).  Only the standard library is imported
at module level (index PD-51.4), so the rewriter runs, and is tested,
without IPython.

The IPython part (NB-5), loaded by ``%load_ext dash_magic`` or ``dash
notebook``: one ``dash`` magic, line and cell (``%dash <command>``,
``%%dash``), which rewrites its Stata text and runs it through pystata's
own ``%%stata``/``%stata``, then shows the pages dash queued; the switch
``%dash on|off|status``; and a cleanup input transformer that, while the
switch is on, gives every ``%%stata`` cell and ``%stata`` line to the
magic, and always strips ``-nodash``.  IPython, sfi and pystata are
imported or looked up inside functions only.

Interface (index "Interfaces"): Statement, Event, RewriteResult,
EVENT_KINDS, split_statements(text), strip_prefixes(masked, pos),
rewrite_cell(text, *, first_line=1), rewrite_line(text); DashSession,
SESSION, set_switch(on, *, announce=True), load_ipython_extension(ip),
unload_ipython_extension(ip).
"""
import re
import sys
from dataclasses import dataclass


@dataclass(frozen=True)
class Statement:
    """One statement of a cell: its first code line (1-based), its offsets
    in the cell (end exclusive, the terminator left out), its text, and its
    text with comments and string contents blanked (same length)."""
    line: int
    start: int
    end: int
    text: str
    masked: str


@dataclass(frozen=True)
class Event:
    """What the rewriter did on a line: kind is one of EVENT_KINDS; detail
    is the span as typed, the do-file word, or a program's name (followed
    by " skips" when its body had a skip)."""
    line: int
    kind: str
    detail: str


@dataclass(frozen=True)
class RewriteResult:
    text: str
    events: tuple


EVENT_KINDS = ("rewritten", "skipped-export", "skipped-combine",
               "skipped-save", "skipped-display", "do-file", "program")

# measured: test/fixtures/wp51_command_words_truth.json
_TWOWAY_WORDS = frozenset({"tw", "two", "twoway"})
# measured: test/fixtures/wp51_command_words_truth.json
_GRAPH_WORDS = frozenset({"gr", "graph"})
# measured: test/fixtures/wp51_command_words_truth.json
_GRAPH_TWOWAY_WORDS = frozenset({"tw", "two", "twow", "twowa", "twoway"})
# measured: test/fixtures/wp51_command_words_truth.json
_SHORTCUT_WORDS = frozenset({"sc", "scatter", "line", "tsline", "tsrline"})
# measured: test/fixtures/wp51_command_words_truth.json
_CAPTURE_WORDS = frozenset({"cap", "capt", "captu", "captur", "capture"})
# measured: test/fixtures/wp51_command_words_truth.json
_QUIETLY_WORDS = frozenset({"qui", "quie", "quiet", "quietl", "quietly"})
# measured: test/fixtures/wp51_command_words_truth.json
_NOISILY_WORDS = frozenset({"n", "no", "noi", "nois", "noisi", "noisil",
                            "noisily"})
# measured: test/fixtures/wp51_command_words_truth.json
_FRAME_WORDS = frozenset({"frame", "frames"})
# measured: test/fixtures/wp51_command_words_truth.json
_VERSION_WORDS = frozenset({"vers", "versi", "versio", "version"})
# measured: test/fixtures/wp51_command_words_truth.json
_DO_WORDS = frozenset({"do", "ru", "run", "include"})
# measured: test/fixtures/wp51_command_words_truth.json
_PROGRAM_WORDS = frozenset({"pr", "pro", "prog", "progr", "progra",
                            "program"})
# measured: test/fixtures/wp51_command_words_truth.json
_DEFINE_WORDS = frozenset({"de", "def", "defi", "defin", "define"})
# measured: test/fixtures/wp51_command_words_truth.json
_EXPORT_WORDS = frozenset({"expor", "export"})
# measured: test/fixtures/wp51_command_words_truth.json
_COMBINE_WORDS = frozenset({"combine"})
# measured: test/fixtures/wp51_command_words_truth.json
_SAVE_WORDS = frozenset({"save"})
# measured: test/fixtures/wp51_command_words_truth.json
_DISPLAY_WORDS = frozenset({"di", "dis", "disp", "displ", "displa",
                            "display"})
#: The first words that are graph types of their own
#: (tables/first_words.tsv): the spellings of the word, those of its second
#: word, the type's key, and whether dash routes it.
_FIRST_WORDS = (
    # BEGIN table first_words (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    (("hbar",), (), "ghbar", True),
    (("gr", "graph"), ("bar",), "gbar", True),
    (("gr", "graph"), ("dot",), "gdot", True),
    (("pie",), (), "gpie", True),
    (("box",), (), "gbox", True),
    (("hbox",), (), "ghbox", True),
    (("mat", "matr", "matri", "matrix"), (), "gmatrix", True),
    (("qnorm",), (), "c_qnorm", True),
    (("pnorm",), (), "c_pnorm", True),
    (("qchi",), (), "c_qchi", True),
    (("pchi",), (), "c_pchi", True),
    (("qqplot",), (), "c_qqplot", True),
    (("quantile",), (), "c_quantile", True),
    (("symplot",), (), "c_symplot", True),
    (("spikeplot",), (), "c_spikeplot", True),
    (("dotplot",), (), "c_dotplot", True),
    (("grmeanby",), (), "c_grmeanby", True),
    (("gladder",), (), "c_gladder", True),
    (("qladder",), (), "c_qladder", True),
    (("rvfplot",), (), "c_rvfplot", True),
    (("rvpplot",), (), "c_rvpplot", True),
    (("lvr2plot",), (), "c_lvr2plot", True),
    (("avplot",), (), "c_avplot", True),
    (("cprplot",), (), "c_cprplot", True),
    (("acprplot",), (), "c_acprplot", True),
    (("lroc",), (), "c_lroc", True),
    (("lsens",), (), "c_lsens", True),
    (("roctab",), (), "c_roctab", True),
    (("roccomp",), (), "c_roccomp", True),
    (("rocplot",), (), "c_rocplot", True),
    (("rocregplot",), (), "c_rocregplot", True),
    (("npgraph",), (), "c_npgraph", True),
    (("fracplot",), (), "c_fracplot", True),
    (("fp",), ("plot",), "c_fp_plot", True),
    (("avplots",), (), "c_avplots", True),
    (("marginsplot",), (), "c_marginsplot", True),
    (("estat",), ("coefplot",), "c_estat_coefplot", True),
    (("estat",), ("waldplot",), "c_estat_waldplot", True),
    (("ac",), (), "c_ac", True),
    (("pac",), (), "c_pac", True),
    (("xcorr",), (), "c_xcorr", True),
    (("pergram",), (), "c_pergram", True),
    (("cumsp",), (), "c_cumsp", True),
    (("wntestb",), (), "c_wntestb", True),
    (("xtline",), (), "c_xtline", True),
    (("fcast",), ("g", "gr", "gra", "grap", "graph"), "c_fcast_graph", True),
    (("irf",), ("g", "gr", "gra", "grap", "graph"), "c_irf_graph", True),
    (("irf",), ("cg", "cgr", "cgra", "cgrap", "cgraph"), "c_irf_cgraph", True),
    (("irf",), ("og", "ogr", "ogra", "ograp", "ograph"), "c_irf_ograph", True),
    (("estat",), ("sbcusum",), "c_estat_sbcusum", True),
    (("estat",), ("aroots",), "c_estat_aroots", True),
    (("estat",), ("acplot",), "c_estat_acplot", True),
    (("varstable",), (), "c_varstable", True),
    (("vecstable",), (), "c_vecstable", True),
    (("bayesfcast",), ("g", "gr", "gra", "grap", "graph"), "c_bayesfcast_graph", True),
    (("bayesirf",), ("g", "gr", "gra", "grap", "graph"), "c_bayesirf_graph", True),
    (("bayesirf",), ("cg", "cgr", "cgra", "cgrap", "cgraph"), "c_bayesirf_cgraph", True),
    (("bayesirf",), ("og", "ogr", "ogra", "ograp", "ograph"), "c_bayesirf_ograph", True),
    (("sts",), ("g", "gr", "gra", "grap", "graph"), "c_sts_graph", True),
    (("sts",), (), "c_sts", True),
    (("ltable",), (), "c_ltable", True),
    (("stcurv", "stcurve"), (), "c_stcurve", True),
    (("stphplot",), (), "c_stphplot", True),
    (("stcoxkm",), (), "c_stcoxkm", True),
    (("stintphplot",), (), "c_stintphplot", True),
    (("stintcoxnp",), (), "c_stintcoxnp", True),
    (("estat",), ("gofplot",), "c_estat_gofplot", True),
    (("estat",), ("pht", "phte", "phtes", "phtest"), "c_estat_phtest", True),
    (("tabodds",), (), "c_tabodds", True),
    (("strate",), (), "c_strate", True),
    (("stci",), (), "c_stci", True),
    (("pkexamine",), (), "c_pkexamine", True),
    (("cchart",), (), "c_cchart", True),
    (("pchart",), (), "c_pchart", True),
    (("rchart",), (), "c_rchart", True),
    (("xchart",), (), "c_xchart", True),
    (("shewhart",), (), "c_shewhart", True),
    (("serrbar",), (), "c_serrbar", True),
    (("cusum",), (), "c_cusum", True),
    (("screeplot",), (), "c_screeplot", True),
    (("scree",), (), "c_scree", True),
    (("biplot",), (), "c_biplot", True),
    (("cluster",), ("dend", "dendr", "dendro", "dendrog", "dendrogr", "dendrogra", "dendrogram"), "c_cluster_dendrogram", True),
    (("cluster",), ("tr", "tre", "tree"), "c_cluster_tree", True),
    (("meta",), ("funnel", "funnelp", "funnelpl", "funnelplo", "funnelplot"), "c_meta_funnelplot", True),
    (("meta",), ("labbe", "labbep", "labbepl", "labbeplo", "labbeplot"), "c_meta_labbeplot", True),
    (("meta",), ("galbr", "galbra", "galbrai", "galbrait", "galbraith", "galbraithp", "galbraithpl", "galbraithplo", "galbraithplot"), "c_meta_galbraithplot", True),
    (("meta",), ("forest", "forestp", "forestpl", "forestplo", "forestplot"), "c_meta_forestplot", True),
    (("estat",), ("bubble", "bubblep", "bubblepl", "bubbleplo", "bubbleplot"), "c_estat_bubbleplot", True),
    (("power",), (), "c_power", True),
    (("ciwidth",), (), "c_ciwidth", True),
    (("gsdesign",), (), "c_gsdesign", True),
    (("gsbound", "gsbounds"), (), "c_gsbounds", True),
    (("coefpath",), (), "c_coefpath", True),
    (("cvplot",), (), "c_cvplot", True),
    (("bicplot",), (), "c_bicplot", True),
    (("loadingplot",), (), "c_loadingplot", True),
    (("scoreplot",), (), "c_scoreplot", True),
    (("cabiplot",), (), "c_cabiplot", True),
    (("caprojection",), (), "c_caprojection", True),
    (("mcaplot",), (), "c_mcaplot", True),
    (("mcaprojection",), (), "c_mcaprojection", True),
    (("mdsconfig",), (), "c_mdsconfig", True),
    (("mdsshepard",), (), "c_mdsshepard", True),
    (("procoverlay",), (), "c_procoverlay", True),
    (("tebalance",), ("box",), "c_tebalance_box", True),
    (("tebalance",), ("den", "dens", "densi", "densit", "density"), "c_tebalance_density", True),
    (("teffects",), ("overlap",), "c_teffects_overlap", True),
    (("teoverlap",), (), "c_teoverlap", True),
    (("lateoverlap",), (), "c_lateoverlap", True),
    (("latebalance",), ("den", "dens", "densi", "densit", "density"), "c_latebal_density", True),
    (("estat",), ("trendplot", "trendplots"), "c_estat_trendplots", True),
    (("estat",), ("grangerplot",), "c_estat_grangerplot", True),
    (("estat",), ("atetp", "atetpl", "atetplo", "atetplot"), "c_estat_atetplot", True),
    (("estat",), ("aggreg", "aggrega", "aggregat", "aggregati", "aggregatio", "aggregation"), "c_estat_aggregation", True),
    (("estat",), ("effectsp", "effectspl", "effectsplo", "effectsplot"), "c_estat_effectsplot", True),
    (("categraph",), (), "c_categraph", True),
    (("irtgraph",), (), "c_irtgraph", True),
    (("bayesgraph",), (), "c_bayesgraph", True),
    (("bmagraph",), (), "c_bmagraph", True),
    (("grmap",), (), "c_grmap", True),
    (("hexbin",), (), "hexbin", True),
    (("sunflower",), (), "sunflower", True),
    (("heatmap",), (), "heatmap", True),
    (("ridgeline",), (), "ridgeline", True),
    (("violin",), (), "violin", True),
    (("ellipse",), (), "ellipse", True),
    (("strip",), (), "strip", True),
    (("stackarea",), (), "stackarea", True),
    (("streamgraph",), (), "streamgraph", True),
    (("donut",), (), "donut", True),
    (("radialbar",), (), "radialbar", True),
    (("treemap",), (), "treemap", True),
    (("waterfall",), (), "waterfall", True),
    (("candlestick",), (), "candlestick", True),
    (("parallel",), (), "parallel", True),
    (("network",), (), "network", True),
    (("map",), (), "map", True),
    # END table first_words
)

#: The second words Stata takes as graph bar and graph dot, and the one
#: word dash takes for graph hbar (which Stata types `graph hbar'): the
#: spellings of the rows dash routes.
_GRAPH_BAR_WORDS = frozenset(w for _f, two, k, on in _FIRST_WORDS
                             if on and k == "gbar" for w in two)
_GRAPH_DOT_WORDS = frozenset(w for _f, two, k, on in _FIRST_WORDS
                             if on and k == "gdot" for w in two)
_GRAPH_HBAR_WORDS = frozenset(w for first, two, k, on in _FIRST_WORDS
                              if on and k == "ghbar" and not two
                              for w in first)
#: The first words that are a graph family of their own under dash.
_FAMILY_FIRST_WORDS = frozenset(w for first, two, _k, on in _FIRST_WORDS
                                if on and not two for w in first)
#: The Stata commands dash draws under their own word (WP-54): a line
#: that begins with one gains `dash '.  graph does not take them as a
#: second word (`graph qnorm mpg' is refused), so they are parted from
#: graph's family words.
_COMMAND_WORDS = frozenset(w for first, two, k, on in _FIRST_WORDS
                           if on and not two and k.startswith("c_")
                           for w in first)
#: The graph types Stata does not have (WP-59): the rows whose key is
#: their word.  They are dash's own words, never graph's second word; a
#: line that begins with one and goes on gains `dash ' (US-59.6).
_EXTRA_WORDS = frozenset(w for first, two, k, on in _FIRST_WORDS
                         if on and not two and first == (k,)
                         for w in first)
_GRAPH_FAMILY_WORDS = _FAMILY_FIRST_WORDS - _COMMAND_WORDS - _EXTRA_WORDS
#: `parallel' is also a community-contributed command that runs Stata in
#: several processes: its own lines -- these subcommands, its prefix
#: form `parallel ...:', and `parallel' before a comma, which dash's
#: type never is -- are left to Stata.
_PARALLEL_OWN = frozenset({
    "setclusters", "initialize", "do", "bs", "sim", "append", "clean",
    "version", "printlog", "viewlog", "seelog", "numprocessors", "break"})
#: `network' is also a community-contributed suite for network
#: meta-analysis: a line whose second word is one of its subcommands is
#: left to Stata (WP-60).
_NETWORK_OWN = frozenset({
    "setup", "import", "convert", "query", "unset", "table", "pattern",
    "map", "meta", "rank", "sidesplit", "forest", "compare", "bayes",
    "loopsplit"})
#: The four commands that are twoway plot types too, in the spellings
#: Stata takes for the command (measured:
#: test/fixtures/wp54_command_words_truth.json).  `dash histogram v' is
#: twoway's histogram; a cell's `histogram v' asked for the command's
#: picture, so it gains `dash __command ' (P4-7; dash.ado reads the
#: marker and takes the command's route).
_BARE_COMMAND_WORDS = frozenset({"histogram", "hist", "kdensity", "lowess",
                                 "lpoly"})
#: The marker.
_COMMAND_MARK = "__command"
#: The commands Stata draws from with nothing after the word: a fitted
#: model or margins' results are what WP-55's read, the st settings what
#: `sts' reads, the last estimation, cluster analysis or meta settings
#: what WP-57's read (measured: test/fixtures/
#: wp55_command_words_truth.json, wp56_command_words_truth.json and
#: wp57_command_words_truth.json, group "alone").
_ALONE_COMMAND_WORDS = frozenset({
    "rvfplot", "lvr2plot", "avplots", "lroc", "lsens", "rocplot",
    "rocregplot", "npgraph", "fracplot", "marginsplot", "sts",
    "screeplot", "scree", "loadingplot", "scoreplot", "coefpath", "cvplot",
    "bicplot", "cabiplot", "caprojection", "mcaplot", "mcaprojection",
    "mdsconfig", "mdsshepard", "procoverlay", "teoverlap", "lateoverlap"})
#: The two-word commands, in the spellings Stata takes for the second
#: word (the first-words table's), and each line's key in that table.
_TWO_WORD_COMMANDS = frozenset(
    (a, b) for first, two, k, on in _FIRST_WORDS
    if on and two and k.startswith("c_") for a in first for b in two)
_KEY_OF = dict(
    [((a,), k) for first, two, k, on in _FIRST_WORDS
     if on and not two for a in first]
    + [((a, b), k) for first, two, k, on in _FIRST_WORDS
       if on and two for a in first for b in two])
#: The two-word commands Stata draws from with nothing after them.
_TWO_WORD_ALONE_KEYS = frozenset({
    "c_estat_coefplot", "c_estat_waldplot", "c_sts_graph",
    "c_estat_aroots", "c_estat_acplot", "c_estat_sbcusum",
    "c_estat_gofplot", "c_cluster_dendrogram", "c_cluster_tree",
    "c_meta_funnelplot", "c_meta_labbeplot", "c_meta_galbraithplot",
    "c_meta_forestplot",
    "c_estat_bubbleplot", "c_tebalance_box", "c_tebalance_density",
    "c_teffects_overlap", "c_estat_trendplots", "c_estat_grangerplot",
    "c_estat_atetplot", "c_estat_aggregation", "c_estat_effectsplot"})
#: The commands whose graph is named by their second word (WP-57b):
#: ``{table key: ((subcommand, the letters Stata needs of it, whether
#: Stata needs something after it), ...)}``, as measured
#: (test/fixtures/wp57b_command_words_truth.json).  Stata refuses the
#: word alone and any other second word; bayesgraph draws nothing
#: without a parameter, bmagraph coefdensity and categraph iateplot
#: nothing without a variable.
_SUBCOMMANDS = {
    "c_categraph": (("histogram", 4, False), ("iateplot", 5, True),
                    ("gateplot", 5, False)),
    "c_irtgraph": (("icc", 3, False), ("tcc", 3, False),
                   ("iif", 3, False), ("tif", 3, False)),
    "c_bayesgraph": (("trace", 5, True), ("ac", 2, True),
                     ("cusum", 5, True), ("histogram", 4, True),
                     ("kdensity", 5, True), ("matrix", 6, True),
                     ("diagnostics", 4, True)),
    "c_bmagraph": (("pmp", 3, False), ("msize", 2, False),
                   ("varmap", 6, False), ("coefdensity", 8, True))}
#: The commands that draw only with an option, and those that do not
#: draw with one: ``{table key: ((option, the letters Stata needs of
#: it), ...)}``, as measured (groups "graph", "nograph", "opt",
#: "noopt").  In ``_DRAWS_WITHOUT`` the letters are those from which
#: Stata no longer draws: it takes table from `tab' (xcorr) or `ta'
#: (wntestb) and estat aroots's nograph from `nogra', and refuses the
#: shorter spellings, as it refuses nograph on ac and pac.  A line that
#: draws nothing is left to Stata (D-55-11.a).
_DRAWS_WITH = {
    "c_roctab": (("graph", 1),), "c_roccomp": (("graph", 1),),
    "c_ltable": (("graph", 1),), "c_strate": (("graph", 1),),
    "c_stci": (("graph", 1),), "c_pkexamine": (("graph", 1),),
    "c_tabodds": (("graph", 1), ("ciplot", 2)),
    "c_varstable": (("graph", 3),), "c_vecstable": (("graph", 3),),
    "c_estat_phtest": (("plot", 4),),
    # (WP-57: power and ciwidth draw with graph, gr at the least;
    # gsdesign and gsbounds with graphbounds, graphb at the least.)
    "c_power": (("graph", 2),), "c_ciwidth": (("graph", 2),),
    "c_gsdesign": (("graphbounds", 6),),
    "c_gsbounds": (("graphbounds", 6),),
    # (WP-57b: estat aggregation draws with graph, whole.)
    "c_estat_aggregation": (("graph", 5),)}
_DRAWS_WITHOUT = {
    "c_lroc": (("nograph", 3),), "c_lsens": (("nograph", 3),),
    "c_ac": (("nograph", 7),), "c_pac": (("nograph", 7),),
    "c_pergram": (("nograph", 7),), "c_xcorr": (("table", 1),),
    "c_wntestb": (("table", 1),), "c_estat_aroots": (("nograph", 2),),
    "c_estat_sbcusum": (("nograph", 7),),
    # (The control charts and cusum: Stata draws nothing from `no' on,
    # refusing what is shorter than it takes -- `nogr' for the charts,
    # `nog' for cusum; serrbar refuses nograph whole.)
    "c_cchart": (("nograph", 2),), "c_pchart": (("nograph", 2),),
    "c_rchart": (("nograph", 2),), "c_xchart": (("nograph", 2),),
    "c_shewhart": (("nograph", 2),), "c_cusum": (("nograph", 2),),
    "c_serrbar": (("nograph", 7),), "c_biplot": (("nograph", 7),),
    # (WP-58: grmap, activate draws nothing and is Stata's to run.)
    "c_grmap": (("activate", 3),)}
#: What may follow `sts' on a line that draws: sts's other subcommands
#: (list, test, generate) draw nothing (measured, group "sub").
_STS_GRAPH_WORDS = frozenset(
    b for first, two, k, on in _FIRST_WORDS if on and k == "c_sts_graph"
    for b in two) | {"if", "in"}
#: graph's family words dash draws: insert `dash ' (bar, dot; WP-52 DC-1)
#: or replace the graph word with `dash' (hbar, and box, hbox, pie and
#: matrix with its short spellings: every word of _FAMILY_FIRST_WORDS;
#: WP-53 DC-1).
_FAMILY_INSERT = _GRAPH_BAR_WORDS | _GRAPH_DOT_WORDS
#: graph's subcommands a cell dash draws skips (NB-2), and their events.
_SKIP_KINDS = ((_EXPORT_WORDS, "skipped-export"),
               (_COMBINE_WORDS, "skipped-combine"),
               (_SAVE_WORDS, "skipped-save"),
               (_DISPLAY_WORDS, "skipped-display"))

#: Every prefix of twoway and of graph, for the guard that never writes
#: `dash twoway' (compared with the next word lower-cased).
_ALL_TWOWAY_PREFIXES = frozenset({"t", "tw", "two", "twow", "twowa",
                                  "twoway"})
_ALL_GRAPH_PREFIXES = frozenset({"g", "gr", "gra", "grap", "graph"})
#: dash's own subcommand words (dash.ado's routing): a twoway word before
#: one of them is left to Stata's refusal, never made a dash subcommand.
_DASH_SUBCOMMANDS = frozenset({"clear", "build", "serve", "kpi", "image",
                               "notebook"})
_PREFIX_WORDS = _CAPTURE_WORDS | _QUIETLY_WORDS | _NOISILY_WORDS

_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_BLANKS = re.compile(r"[ \t\r\n]*")
_NUMBER = re.compile(r"\d+(?:\.\d+)?")
_OPERAND_NUMBER = re.compile(r"\d+\.?\d*|\.\d+|\.[a-z]?")
_OPERATOR = re.compile(r"==|!=|~=|>=|<=|[><&|!~+\-*/^]")
_DELIMIT = re.compile(
    r"[ \t]*#d(?:e|el|eli|elim|elimi|elimit)?(?:[ \t]*(;)|[ \t]+(cr))"
    r"[ \t\r]*")
_END = re.compile(r"[ \t]*end[ \t]*;?[ \t]*(?://.*|/\*.*)?\r?")
_BOUNDARY = " \t\r\n(,|"


def _delimit_mode(line):
    """The mode a #delimit line sets, ";" or "cr", or None when *line* is
    not one: a prefix of #delimit at least #d long, then ; or blanks and
    cr, and nothing else but blanks (a trailing \\r is a blank)."""
    m = _DELIMIT.fullmatch(line)
    if not m:
        return None
    return ";" if m.group(1) else "cr"


def _is_end(line):
    """True when *line* closes a Mata, Python, Java or input block: `end',
    optionally `;', optionally a comment (a trailing \\r is a blank)."""
    return _END.fullmatch(line) is not None


def _word(masked, pos):
    """The name at *pos* and its end, or ("", pos) when none starts there."""
    m = _NAME.match(masked, pos)
    if not m:
        return "", pos
    return m.group(0), m.end()


def _skip(masked, pos):
    return _BLANKS.match(masked, pos).end()


def _block_kind(masked, pos):
    """"mata", "python" or "java" when the command at *pos* is that word
    with nothing but an optional colon after it, "input" for a prefix of
    input at least inp long (with anything after it), else None: a block
    whose lines Stata reads as they are, up to its end line."""
    w, e = _word(masked, pos)
    if w in ("mata", "python", "java"):
        rest = masked[e:].strip(" \t\r\n")
        return w if rest in ("", ":") else None
    if len(w) >= 3 and "input".startswith(w):
        return "input"
    return None


def _if_command(masked, pos):
    """The command position of a one-line `if exp command', *pos* just
    after `if', or None (an `if exp {' block header, or `if exp' alone).

    The operand rule (D-51-03.d): at depth 0 the expression is operands
    (a name, a name followed by (...) or [...], a number, a string, a
    macro, a (...) group) joined by operators; the command is the first
    name that directly follows an operand with no operator between."""
    n = len(masked)
    p = _skip(masked, pos)
    want_operand = True
    while p < n:
        c = masked[p]
        if want_operand:
            q = _operand_end(masked, p)
            if q is None:
                m = _OPERATOR.match(masked, p)
                if m and m.group(0) in ("!", "~", "-", "+"):
                    p = _skip(masked, m.end())
                    continue
                return None
            p = _skip(masked, q)
            want_operand = False
            continue
        m = _OPERATOR.match(masked, p)
        if m:
            p = _skip(masked, m.end())
            want_operand = True
            continue
        if _NAME.match(masked, p) and not c.isdigit():
            return p
        return None
    return None


def _operand_end(masked, p):
    """The end of the operand starting at *p*, or None when none does."""
    n = len(masked)
    c = masked[p]
    m = _NAME.match(masked, p)
    if m:
        q = m.end()
        if q < n and masked[q] in "([":
            return _close(masked, q)
        return q
    if c.isdigit() or c == ".":
        m = _OPERAND_NUMBER.match(masked, p)
        return m.end() if m else None
    if c == '"':
        q = masked.find('"', p + 1)
        return n if q < 0 else q + 1
    if c == "`":
        if masked.startswith('`"', p):
            q = masked.find("\"'", p + 2)
            return n if q < 0 else q + 2
        depth, q = 0, p
        while q < n:
            if masked[q] == "`":
                depth += 1
            elif masked[q] == "'":
                depth -= 1
                if depth == 0:
                    return q + 1
            q += 1
        return n
    if c == "$":
        if masked.startswith("${", p):
            q = masked.find("}", p + 2)
            return n if q < 0 else q + 1
        m = _NAME.match(masked, p + 1)
        return m.end() if m else None
    if c == "(":
        return _close(masked, p)
    return None


def _close(masked, p):
    """The end of the bracketed group opening at *p* ( or [, nested."""
    pairs = {"(": ")", "[": "]"}
    stack = []
    q = p
    while q < len(masked):
        c = masked[q]
        if c in pairs:
            stack.append(pairs[c])
        elif stack and c == stack[-1]:
            stack.pop()
            if not stack:
                return q + 1
        q += 1
    return len(masked)


def strip_prefixes(masked, pos):
    """The command position of the statement *masked* from *pos*: past the
    blanks, then repeatedly past capture/quietly/noisily (and a colon),
    frame <name>:, version <number>:, `}' before else, else, and the
    expression of a one-line if (D-51-03.d)."""
    p = _skip(masked, pos)
    while True:
        w, e = _word(masked, p)
        if w in _PREFIX_WORDS:
            q = _skip(masked, e)
            if masked.startswith(":", q):
                q = _skip(masked, q + 1)
            p = q
            continue
        if w in _FRAME_WORDS:
            q = _skip(masked, e)
            name, e2 = _word(masked, q)
            r = _skip(masked, e2)
            if name and masked.startswith(":", r):
                p = _skip(masked, r + 1)
                continue
            return p
        if w in _VERSION_WORDS:
            q = _skip(masked, e)
            m = _NUMBER.match(masked, q)
            if m:
                r = _skip(masked, m.end())
                if masked.startswith(":", r):
                    p = _skip(masked, r + 1)
                    continue
            return p
        if not w and masked.startswith("}", p):
            q = _skip(masked, p + 1)
            if _word(masked, q)[0] == "else":
                p = q
                continue
            return p
        if w == "else":
            p = _skip(masked, e)
            continue
        if w == "if":
            c = _if_command(masked, e)
            if c is None:
                return p
            p = c
            continue
        return p


def _program_name(masked, pos):
    """The name a program definition at command position *pos* defines:
    `program <define word> <name>' or `program <name>', the name not dir,
    drop, list or _all; else None (D-51-03.j)."""
    w, e = _word(masked, pos)
    if w not in _PROGRAM_WORDS:
        return None
    n2, e2 = _word(masked, _skip(masked, e))
    if n2 in _DEFINE_WORDS:
        n3, _ = _word(masked, _skip(masked, e2))
        return n3 or None
    if not n2 or n2 in ("dir", "drop", "list", "_all"):
        return None
    return n2


def _bounded(masked, end):
    return end >= len(masked) or masked[end] in _BOUNDARY


def _top_options(masked, pos):
    """The option words of the statement *masked* typed outside every
    parenthesis after its first comma outside one, from *pos* on."""
    depth, seen, out, p = 0, False, [], pos
    while p < len(masked):
        ch = masked[p]
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth = max(0, depth - 1)
        elif ch == "," and not depth:
            seen = True
        elif seen and not depth:
            m = _NAME.match(masked, p)
            if m:
                out.append(m.group(0))
                p = m.end()
                continue
        p += 1
    return out


def _draws(key, masked, end):
    """Whether Stata draws from the line of the command of the table key
    *key* whose words end at *end* of *masked*, as far as its options
    say: a command of ``_DRAWS_WITH`` with one of its options, one of
    ``_DRAWS_WITHOUT`` with none of its, each option from the letters
    Stata needs of it."""
    opts = _top_options(masked, end)

    def typed(pairs):
        return any(len(o) >= least and name.startswith(o)
                   for name, least in pairs for o in opts)

    if key in _DRAWS_WITH:
        return typed(_DRAWS_WITH[key])
    return not typed(_DRAWS_WITHOUT.get(key, ()))


def _match(masked, pos):
    """The edit for the statement *masked* whose command is at *pos*:
    (start, end, new_text, kind), offsets relative to the statement and
    start == end for an insertion; None when nothing applies (D-51-03.c).
    A skip's new_text holds the literal `{n}', which rewrite_cell fills.

    The rules, in order: a twoway word, or a graph word and a twoway
    word, is replaced by `dash' (never before a dash subcommand word, a
    graph family's own first word, or another twoway or graph word);
    `graph bar' and `graph dot' with something after them gain `dash '
    in front, and the graph word of `graph hbar', `graph box', `graph
    hbox', `graph pie' and `graph matrix' becomes `dash' (WP-52 DC-1,
    WP-53 DC-1); graph export, combine, save and display are skipped; a
    shortcut plot type or one of WP-54's commands with something after
    it gains `dash ', and histogram, kdensity, lowess and lpoly gain `dash
    __command ' (P4-7); a command of WP-55 or WP-56 gains `dash ' where
    Stata draws from the line -- alone where its words are enough, with
    the option it draws with (roctab, ltable, tabodds, estat phtest
    ...), without the one that stops its graph (lroc, xcorr, estat
    aroots ...), `sts' not before another subcommand, and the two-word
    commands (55-11 DC-1, 56-08 DC-1); categraph, irtgraph, bayesgraph
    and bmagraph before a second word Stata draws from (57b-08); one of
    the graph types Stata does not have with something after it gains
    `dash ' (WP-59; not the community-contributed `parallel' command's
    own lines); a do-file line is reported."""
    w1, e1 = _word(masked, pos)
    if not w1 or not _bounded(masked, e1):
        return None
    end = None
    if w1 in _TWOWAY_WORDS:
        end = e1
    elif w1 in _GRAPH_WORDS:
        w2, e2 = _word(masked, _skip(masked, e1))
        if w2 and e1 < len(masked) and masked[e1] in " \t\r\n" \
                and _bounded(masked, e2):
            if w2 in _GRAPH_TWOWAY_WORDS:
                end = e2
            if w2 in _FAMILY_INSERT or w2 in _GRAPH_FAMILY_WORDS:
                if not masked[e2:].strip(" \t\r\n"):
                    return None
                if w2 in _FAMILY_INSERT:
                    return pos, pos, "dash ", "rewritten"
                return pos, e1, "dash", "rewritten"
            for words, kind in _SKIP_KINDS:
                if w2 in words:
                    return pos, pos, "_dash_skip {n} ", kind
    if end is not None:
        nxt = _skip(masked, end)
        if nxt >= len(masked):
            return None
        after, _ = _word(masked, nxt)
        if after in _DASH_SUBCOMMANDS or after in _FAMILY_FIRST_WORDS:
            return None
        low = after.lower()
        if low in _ALL_TWOWAY_PREFIXES or low in _ALL_GRAPH_PREFIXES:
            return None
        new = "dash" if masked[end] in " \t\r\n" else "dash "
        return pos, end, new, "rewritten"
    w2, e2 = _word(masked, _skip(masked, e1))
    if (w1, w2) in _TWO_WORD_COMMANDS and _bounded(masked, e2):
        key = _KEY_OF[(w1, w2)]
        if (masked[e2:].strip(" \t\r\n") or key in _TWO_WORD_ALONE_KEYS) \
                and _draws(key, masked, e2):
            return pos, pos, "dash ", "rewritten"
        return None
    if w1 in _SHORTCUT_WORDS or w1 in _COMMAND_WORDS:
        if w1 == "sts" and w2 and w2 not in _STS_GRAPH_WORDS:
            return None
        subs = _SUBCOMMANDS.get(_KEY_OF.get((w1,)))
        if subs is not None:
            # A command whose second word names its graph: sent to
            # dash in the spellings Stata draws from.
            for name, least, more in subs:
                if len(w2) >= least and name.startswith(w2) \
                        and _bounded(masked, e2):
                    rest = masked[e2:].strip(" \t\r\n")
                    if more and (not rest or rest.startswith(",")):
                        return None
                    return pos, pos, "dash ", "rewritten"
            return None
        if (masked[e1:].strip(" \t\r\n") or w1 in _ALONE_COMMAND_WORDS) \
                and _draws(_KEY_OF.get((w1,)), masked, e1):
            return pos, pos, "dash ", "rewritten"
        return None
    if w1 in _EXTRA_WORDS:
        rest = masked[e1:].strip(" \t\r\n")
        if not rest or (w1 == "parallel" and (
                w2 in _PARALLEL_OWN or rest[0] in ":,")) or (
                w1 == "network" and w2 in _NETWORK_OWN):
            return None
        return pos, pos, "dash ", "rewritten"
    if w1 in _BARE_COMMAND_WORDS:
        if masked[e1:].strip(" \t\r\n"):
            return pos, pos, "dash %s " % _COMMAND_MARK, "rewritten"
        return None
    if w1 in _DO_WORDS:
        if masked[e1:].strip(" \t\r\n"):
            return pos, pos, "", "do-file"
        return None
    return None


def _line_of(text, offset):
    """The 1-based physical line of *offset* in *text* (\\r\\n, \\r and \\n
    each end one line)."""
    return 1 + len(re.findall(r"\r\n|\r|\n", text[:offset]))


def split_statements(text):
    """The statements of the cell *text*, in order (D-51-03.e).

    One scan, with the delimiter (cr or ;), the block-comment depth, the
    string state and the verbatim block: \\r\\n, \\r and \\n each end a
    physical line; /* */ nests and spans lines; // and /// start a comment
    only at a line start or after a blank, /// joining the next line; * as
    a statement's first character is a comment to its end; #delimit lines
    switch the mode and are not statements; the lines of a mata, python,
    java or input block are skipped up to its end line.  A statement whose
    masked text is blank is not returned."""
    n = len(text)
    mask = list(text)
    out = []
    mode = "cr"
    depth = 0         # /* */ nesting
    st = 0            # the current statement's start
    i = 0
    at_line = True    # i is at a physical line's start
    join = False      # this line ends in ///: its line end is not an end
    joined = False    # the line at i was joined to the one before
    verbatim = False  # skipping a mata, python, java or input block
    star = False      # inside a * comment
    instr = None      # None, '"', or the depth of compound quotes (int)

    def blank(a, b):
        return not "".join(mask[a:b]).strip(" \t\r\n")

    def finish(a, b):
        nonlocal verbatim
        if blank(a, b):
            return
        masked = "".join(mask[a:b])
        first = a + len(masked) - len(masked.lstrip(" \t\r\n"))
        out.append(Statement(_line_of(text, first), a, b, text[a:b], masked))
        if _block_kind(masked, strip_prefixes(masked, 0)):
            verbatim = True

    def after_line(p):
        """The start of the line after the line end at *p*."""
        return p + 2 if text.startswith("\r\n", p) else p + 1

    while i < n:
        if at_line:
            at_line = False
            j = i
            while j < n and text[j] not in "\r\n":
                j += 1
            line = text[i:j]
            if verbatim:
                if _is_end(line):
                    verbatim = False
                i = after_line(j) if j < n else n
                st = i
                at_line = True
                continue
            if depth == 0 and not joined and instr is None and not star \
                    and blank(st, i):
                d = _delimit_mode(line)
                if d is not None:
                    mode = d
                    i = after_line(j) if j < n else n
                    st = i
                    at_line = True
                    continue
        c = text[i]
        if c in "\r\n":
            nxt = after_line(i)
            if mode == "cr" and depth == 0 and not join:
                star = False
                instr = None
                finish(st, i)
                st = nxt
            joined = join
            join = False
            i = nxt
            at_line = True
            continue
        if star:
            if mode == "cr" and text.startswith("///", i) and (
                    i == 0 or text[i - 1] in " \t"):
                join = True
            if mode == ";" and c == ";":
                star = False
                finish(st, i)
                st = i + 1
            else:
                mask[i] = " "
            i += 1
            continue
        if depth > 0:
            if text.startswith("*/", i) or text.startswith("/*", i):
                depth += -1 if text[i] == "*" else 1
                mask[i] = mask[i + 1] = " "
                i += 2
                continue
            mask[i] = " "
            i += 1
            continue
        if instr == '"':
            if c == '"':
                instr = None
            else:
                mask[i] = " "
            i += 1
            continue
        if instr is not None:
            if text.startswith('`"', i):
                instr += 1
                mask[i] = mask[i + 1] = " "
                i += 2
                continue
            if text.startswith('"\'', i):
                instr -= 1
                if instr == 0:
                    instr = None
                else:
                    mask[i] = mask[i + 1] = " "
                i += 2
                continue
            mask[i] = " "
            i += 1
            continue
        if text.startswith("/*", i):
            depth = 1
            mask[i] = mask[i + 1] = " "
            i += 2
            continue
        if text.startswith("//", i) and (
                i == 0 or text[i - 1] in " \t\r\n"):
            join = text.startswith("///", i)
            while i < n and text[i] not in "\r\n":
                mask[i] = " "
                i += 1
            continue
        if c == "*" and blank(st, i):
            star = True
            mask[i] = " "
            i += 1
            continue
        if c == '"':
            instr = '"'
            i += 1
            continue
        if text.startswith('`"', i):
            instr = 1
            i += 2
            continue
        if mode == ";" and c == ";":
            finish(st, i)
            st = i + 1
        i += 1
    finish(st, n)
    return out


def rewrite_cell(text, *, first_line=1):
    """The cell *text* with its twoway commands rewritten to dash and its
    graph export/combine/save/display commands to _dash_skip, and the
    events, ordered by offset (D-51-03.c/f/j/k/l).  Event lines and skip
    numbers count the cell's physical lines from *first_line*."""
    if first_line < 1:
        raise ValueError("first_line must be 1 or more")
    edits = []
    events = []
    body = None
    for s in split_statements(text):
        pos = strip_prefixes(s.masked, 0)
        word, _ = _word(s.masked, pos)
        if body is not None and word == "end":
            if body["changed"]:
                detail = body["name"] + (" skips" if body["skips"] else "")
                events.append((body["at"],
                               Event(body["line"], "program", detail)))
            body = None
            continue
        if body is None:
            name = _program_name(s.masked, pos)
            if name is not None:
                body = {"name": name, "at": s.start + pos, "changed": False,
                        "skips": False,
                        "line": _line_of(text, s.start + pos)
                        + first_line - 1}
                continue
        hit = _match(s.masked, pos)
        if hit is None:
            continue
        a, b, new, kind = hit
        line = _line_of(text, s.start + a) + first_line - 1
        if a == b:
            _w, e = _word(s.masked, a)
            if kind.startswith("skipped-"):
                _w, e = _word(s.masked, _skip(s.masked, e))
            detail = s.text[a:e]
        else:
            detail = s.text[a:b]
        if kind.startswith("skipped-"):
            new = new.replace("{n}", "0" if body is not None else str(line))
        if body is not None:
            if kind == "do-file":
                continue
            body["changed"] = True
            body["skips"] = body["skips"] or kind.startswith("skipped-")
        else:
            events.append((s.start + a, Event(line, kind, detail)))
        if new or a != b:
            edits.append((s.start + a, s.start + b, new))
    out = text
    for a, b, new in sorted(edits, reverse=True):
        out = out[:a] + new + out[b:]
    events.sort(key=lambda t: t[0])
    return RewriteResult(out, tuple(e for _at, e in events))


def rewrite_line(text):
    """rewrite_cell of one statement (the %dash line form): one trailing
    line end (\\r\\n, \\n or \\r) is stripped and put back; any other line
    end raises ValueError (D-51-03.g)."""
    end = ""
    for le in ("\r\n", "\n", "\r"):
        if text.endswith(le):
            end = le
            text = text[:-len(le)]
            break
    if "\n" in text or "\r" in text:
        raise ValueError("rewrite_line takes one line")
    got = rewrite_cell(text)
    return RewriteResult(got.text + end, got.events)


# ---- the IPython part (NB-5, NB-6): the magics, the switch, the
# transformer, and the notices and notes they print ----
# IPython, sfi and pystata are imported or looked up inside the functions
# that use them (index PD-51.4): the module itself loads the standard
# library alone.


@dataclass
class DashSession:
    """The kernel's dash state (index A-51-05.1): the switch, and whether
    the notices N1 and N2 have been shown."""
    switch: bool = False
    n1_shown: bool = False
    n2_shown: bool = False


SESSION = DashSession()

# The index's exact text (TR-51-05.2); tests pin it literally.
N1 = ("dash: from here on, graphs in %%stata cells are drawn by dash.\n"
      "      graph export, combine, save and display cannot use a graph dash\n"
      "      draws, so in these cells they are skipped, with a note below the\n"
      "      graphs.  Each graph carries the data it plots into the notebook.\n"
      "      The notebook holds one copy of the plotting library, which the\n"
      "      graphs share; they are drawn in the notebook's own page.  To seal\n"
      "      each graph in its own frame under its own security policy, at\n"
      "      about 1.2 MB more a graph, type: global dash_nbdisplay notshared\n"
      "      Run a cell as %%stata -nodash to have Stata draw it; %dash off\n"
      "      turns dash off.  A notebook you did not run yourself shows its\n"
      "      graphs once you trust it.")
OFF = "dash: off; %%stata cells are drawn by Stata again."
STATUS_OFF = ("dash: the switch is off; %%dash cells and %dash lines are "
              "drawn by dash.")
DISPLAY = {
    "": "dash: graphs are shown in the notebook, sharing one copy of the "
        "plotting library (global dash_nbdisplay: shared).",
    "notshared": "dash: graphs are shown in the notebook, each sealed in its "
                 "own frame (global dash_nbdisplay: notshared).",
    "text": "dash: graphs are shown as a line of text (global "
            "dash_nbdisplay: text).",
    "browser": "dash: graphs are shown in a browser window (global "
               "dash_nbdisplay: browser).",
}
BAD_DISPLAY = ('dash: global dash_nbdisplay must be empty, notshared, text or '
               'browser, not "{value}".')
NO_PYSTATA = ("dash: run stata_setup.config() first; %%dash runs its cell "
              "through pystata's %%stata.")
LIBRARY = ("dash: the plotting library is written in this cell's output; "
           "the notebook's graphs share it.")
NO_LIBRARY = ("dash: no graph has been drawn in this session yet; the "
              "plotting library is written with the first graph.")
IPY_OLD = "dash notebook needs IPython 8 or later; this kernel has {version}."
WAY = {"switch-cell": "run the cell as %%stata -nodash, or turn dash off "
                      "with %dash off",
       "switch-line": "run the line as %stata -nodash, or turn dash off "
                      "with %dash off",
       "cell": "run the cell as %%stata",
       "line": "run the line with %stata"}
# NB-6: the first use of %%dash or %dash, and the notes below the graphs.
N2 = ("dash: graphs in %%dash cells and %dash lines are drawn by dash.\n"
      "      graph export, combine, save and display cannot use a graph dash\n"
      "      draws, so there they are skipped, with a note below the graphs.\n"
      "      Each graph carries the data it plots into the notebook.\n"
      "      The notebook holds one copy of the plotting library, which the\n"
      "      graphs share; they are drawn in the notebook's own page.  To seal\n"
      "      each graph in its own frame under its own security policy, at\n"
      "      about 1.2 MB more a graph, type: global dash_nbdisplay notshared\n"
      "      Use %%stata or %stata to have Stata draw them.  A notebook you did\n"
      "      not run yourself shows its graphs once you trust it.")
SKIP = {
    "skipped-export": (
        "dash: graph export on {lines} was skipped: it cannot export a graph "
        "dash draws.  Save a dash graph with the save button on its "
        "toolbar.  To have Stata's twoway draw this cell's graphs, so that "
        "graph export writes a file, {way}."),
    "skipped-combine": (
        "dash: graph combine on {lines} was skipped: it cannot combine "
        "graphs dash draws.  To put several dash graphs on one page, give "
        "each a name() and run dash build.  To have Stata's twoway draw this "
        "cell's graphs, so that graph combine draws them, {way}."),
    "skipped-save": (
        "dash: graph save on {lines} was skipped: a graph dash draws is not "
        "in Stata's graph memory.  dash saves a page with saving(file.html).  "
        "To have Stata's twoway draw this cell's graphs, so that graph save "
        "writes a .gph file, {way}."),
    "skipped-display": (
        "dash: graph display on {lines} was skipped: a graph dash draws is "
        "not in Stata's graph memory; a named dash graph is drawn by dash "
        "build.  To have Stata's twoway draw this cell's graphs, so that "
        "graph display shows them, {way}."),
    "do-file": (
        "dash: {lines} runs a do-file; only this cell's text is rewritten, so "
        "the do-file's graphs are drawn by Stata, and its graph export, "
        "combine, save and display run."),
}
DOFILES = ("dash: {lines} run do-files; only this cell's text is rewritten, "
           "so their graphs are drawn by Stata, and their graph export, "
           "combine, save and display run.")
PROGRAM = ("dash: program {name}, defined on line {line}, draws its twoway "
           "graphs with dash wherever it runs.")
PROGRAM_SKIPS = "  Its graph export, combine, save and display are skipped."
FAILED = ("dash: this cell stopped with an error.  If dash refused a command "
          "it was given in place of twoway, {way} to have Stata's twoway "
          "draw it.")
#: The skip notes' order (index "Skip messages").
_SKIP_ORDER = ("skipped-export", "skipped-combine", "skipped-save",
               "skipped-display")
_LINE_MODES = ("line", "switch-line")

#: The first token --switch of the magic's line (D-51-05.b).
_SWITCH = re.compile(r"[ \t]*--switch(?:[ \t]+|$)")
#: The transformer's patterns (D-51-05.d).
_CELL_STATA = re.compile(r"%%stata(?=[ \t]|\r?\n|$)")
_NODASH = re.compile(r"[ \t]+-nodash(?=[ \t]|\r?\n|$)")
_LINE_STATA = re.compile(
    r"(?P<ind>[ \t]*)%stata(?P<rest>[ \t][^\r\n]*|)(?P<nl>\r?\n?)")
_LEAD_NODASH = re.compile(r"[ \t]+-nodash(?=[ \t]|$)")


def set_switch(on, *, announce=True):
    """Turn the switch on or off (``%dash on|off``; 51-06's ``dash
    notebook, on`` and the preference).  With *announce*, on prints N1 and
    marks it shown, off prints the off line; without, nothing prints."""
    SESSION.switch = bool(on)
    if not announce:
        return
    if SESSION.switch:
        print(N1)
        SESSION.n1_shown = True
    else:
        print(OFF)


def _global(name):
    """Stata's global *name* through sfi, or "" when sfi is not there yet
    (before ``stata_setup.config()``) or the read fails."""
    try:
        sfi = sys.modules.get("sfi") or __import__("sfi")
        value = sfi.Macro.getGlobal(name)
    except Exception:
        return ""
    return value if isinstance(value, str) else ""


def _set_global(name, value):
    """Set Stata's global *name* through sfi; nothing when it fails."""
    try:
        sfi = sys.modules.get("sfi") or __import__("sfi")
        sfi.Macro.setGlobal(name, value)
    except Exception:
        pass


def _display_line():
    """``%dash status``'s last line: how ``$dash_nbdisplay`` shows graphs,
    or the refusal the next dash command would print (D-51-05.l)."""
    value = _global("dash_nbdisplay")
    if value in DISPLAY:
        return DISPLAY[value]
    return BAD_DISPLAY.format(value=value)


def _status():
    """``%dash status`` (and ``%dash`` alone): N1 while on, the off line
    while off, then the display line."""
    if SESSION.switch:
        print(N1)
        SESSION.n1_shown = True
    else:
        print(STATUS_OFF)
    print(_display_line())


def _library():
    """``%dash library``: the library parts and code strings this session's
    shared graphs use, written again in this cell's output (WP-61): 61-03's
    _dash_nb_library, found in sys.modules when called, never bound."""
    fn = getattr(sys.modules.get("_dash_render_export"), "_dash_nb_library",
                 None)
    print(LIBRARY if callable(fn) and fn() else NO_LIBRARY)


def _expand(shell, text, local_ns):
    """*text* with $name and {expr} expanded as IPython expands a magic's
    line: the user's namespace, then *local_ns*; *text* unchanged when the
    expansion fails (D-51-05.c)."""
    try:
        from IPython.utils.text import DollarFormatter
        ns = dict(shell.user_ns)
        ns.update(local_ns or {})
        return DollarFormatter().vformat(text, args=[], kwargs=ns)
    except Exception:
        return text


def _flush_pages():
    """Show the pages dash queued during the run: 51-04's _dash_nb_flush,
    found in sys.modules when called, never bound (PD-51.6).  Returns the
    exception it raised, else None."""
    fn = getattr(sys.modules.get("_dash_render_export"), "_dash_nb_flush",
                 None)
    if not callable(fn):
        return None
    try:
        fn()
    except Exception as exc:
        return exc
    return None


def _dash_cleanup(lines):
    """The switch, as an IPython cleanup transformer (PD-51.5, D-51-05.d).

    A first line ``%%stata [flags]`` holding ``-nodash`` loses every
    ``-nodash``; else, while the switch is on, it becomes ``%%dash --switch
    [flags]``.  Any other first line starting ``%%`` leaves the cell alone.
    Otherwise each line ``%stata ...`` loses a leading ``-nodash``, or,
    while the switch is on, becomes ``%dash --switch ...``.  Pure: it
    prints nothing, changes no state, never edits *lines*, and returns
    *lines* itself when nothing changes."""
    if not lines:
        return lines
    first = lines[0]
    if first.startswith("%%"):
        m = _CELL_STATA.match(first)
        if not m:
            return lines
        rest = first[m.end():]
        if _NODASH.search(rest):
            new = "%%stata" + _NODASH.sub("", rest)
        elif SESSION.switch:
            new = "%%dash --switch" + rest
        else:
            return lines
        return [new] + list(lines[1:])
    out = None
    for i, line in enumerate(lines):
        m = _LINE_STATA.fullmatch(line)
        if not m:
            continue
        rest = m.group("rest")
        lead = _LEAD_NODASH.match(rest)
        if lead:
            new = m.group("ind") + "%stata" + rest[lead.end():] + m.group("nl")
        elif SESSION.switch:
            new = m.group("ind") + "%dash --switch" + rest + m.group("nl")
        else:
            continue
        if out is None:
            out = list(lines)
        out[i] = new
    return lines if out is None else out


_dash_cleanup._dash_magic_cleanup = True


def _magics_class():
    """The ``dash`` line-and-cell magic's class, built on IPython's
    Magics (D-51-05.a)."""
    from IPython.core.magic import (Magics, line_cell_magic, magics_class,
                                    needs_local_scope, no_var_expand)

    @magics_class
    class DashMagics(Magics):

        @no_var_expand
        @needs_local_scope
        @line_cell_magic
        def dash(self, line, cell=None, local_ns=None):
            """Draw twoway graphs with dash in a Stata cell or line.

            %%dash [%%stata's flags]   run the cell as %%stata does, its
                                       twoway graphs drawn by dash
            %dash <command>            the same for one line
            %dash on | off             every later %%stata cell and %stata
                                       line drawn by dash, or by Stata
            %dash status               what the switch and
                                       $dash_nbdisplay do
            %dash library              write the plotting library the
                                       notebook's graphs share again

            %%stata -nodash runs one cell through Stata's twoway while the
            switch is on.  graph export, combine, save and display are
            skipped where dash draws, with a note below the graphs."""
            return _dash(self.shell, line, cell, local_ns)

    return DashMagics


def _dash(shell, line, cell, local_ns):
    """The magic's grammar (D-51-05.b).  Line form: "" or status, on, off,
    library;
    a first token --switch (the transformer's) makes mode switch-line;
    anything else is one command, mode line.  Cell form: a first token
    --switch makes mode switch-cell, the rest pystata's flags; else mode
    cell.  Only the switch modes expand $name and {expr}, as IPython would
    have for %stata/%%stata (D-51-05.c)."""
    if cell is None:
        word = line.strip()
        if word in ("", "status"):
            _status()
            return None
        if word in ("on", "off"):
            set_switch(word == "on")
            return None
        if word == "library":
            _library()
            return None
        m = _SWITCH.match(line)
        if m:
            return _run(shell, "switch-line", None,
                        _expand(shell, line[m.end():], local_ns), local_ns)
        return _run(shell, "line", None, line, local_ns)
    m = _SWITCH.match(line)
    if m:
        return _run(shell, "switch-cell",
                    _expand(shell, line[m.end():], local_ns), cell, local_ns)
    return _run(shell, "cell", line, cell, local_ns)


def _run(shell, mode, flags, text, local_ns):
    """Rewrite *text* and run it through pystata's own magic, found now
    (D-51-05.i); *flags* None means a line form.  A cell's body is
    numbered from line 2, the %%-line being line 1 (P4-1), plus the blank
    lines IPython dropped above the %%-line, which the notebook numbers
    (``shell._dash_magic_above``, set by the pre_run_cell callback).  The queued
    pages are shown after the run, also when it fails; a failed cell
    gets back the grshow pystata's -nogr left changed (D-51-05.n).  A
    flush that fails after a good run raises its error last.

    The first-use notice prints before the run (D-51-05.h).  The notes
    print after the pages; after a failure they wait in the shell's
    ``_dash_magic_pending`` for the post_execute callback, so that they
    come after Stata's error, and name only the skipped lines that ran,
    read from $dash__nbskip, which is cleared before the run (P4-2,
    P4-10)."""
    cell = flags is not None
    fn = shell.find_cell_magic("stata") if cell else \
        shell.find_line_magic("stata")
    if fn is None:
        print(NO_PYSTATA)
        return None
    above = getattr(shell, "_dash_magic_above", 0) if cell else 0
    result = rewrite_cell(text, first_line=2 + (above if isinstance(
        above, int) else 0)) if cell else rewrite_line(text)
    notice = _first_use_notice(mode)
    if notice is not None:
        print(notice)
    args = (flags, result.text) if cell else (result.text,)
    kwargs = {"local_ns": local_ns} \
        if getattr(fn, "needs_local_scope", False) else {}
    config = sys.modules.get("pystata.config") if cell else None
    stconfig = getattr(config, "stconfig", None)
    before = stconfig.get("grshow") if isinstance(stconfig, dict) \
        and "grshow" in stconfig else None
    failed = False
    err = None
    _set_global("dash__nbskip", "")
    try:
        out = fn(*args, **kwargs)
    except BaseException:
        failed = True
        raise
    finally:
        if failed and before is not None:
            try:
                if config.stconfig.get("grshow") != before:
                    config.set_graph_show(before)
            except Exception:
                pass
        err = _flush_pages()
        events = _ran_events(result.events, _read_skips()) if failed \
            else result.events
        msgs = skip_messages(events, mode, failed)
        pending = getattr(shell, "_dash_magic_pending", None)
        if failed and isinstance(pending, list):
            pending.extend(msgs)
        else:
            for m in msgs:
                print(m)
    if err is not None:
        raise err
    return out


def _lines_phrase(lines):
    """``line 3``, ``lines 3 and 7``, ``lines 3, 7 and 9``: *lines*
    sorted, each once."""
    ns = sorted(set(lines))
    if len(ns) == 1:
        return "line %d" % ns[0]
    return "lines %s and %d" % (", ".join(str(n) for n in ns[:-1]), ns[-1])


def skip_messages(events, mode, failed):
    """The notes below a cell's graphs (NB-6; index "Skip messages"), in
    order: one per skipped kind, then the do-file note, then (after a good
    run) one line per program whose body dash draws, then (after a
    failure, when the cell had a rewrite) the failed-cell line.  Line
    numbers are the notebook's; a line mode says ``this line``.  Pure."""
    if mode not in WAY:
        raise ValueError("unknown mode %r: not one of %s"
                         % (mode, ", ".join(WAY)))
    way = WAY[mode]
    one = mode in _LINE_MODES
    out = []
    for kind in _SKIP_ORDER:
        lines = [e.line for e in events if e.kind == kind and e.line > 0]
        if lines:
            out.append(SKIP[kind].format(
                lines="this line" if one else _lines_phrase(lines), way=way))
    dos = [e.line for e in events if e.kind == "do-file"]
    if dos:
        text = SKIP["do-file"] if one or len(set(dos)) == 1 else DOFILES
        out.append(text.format(
            lines="this line" if one else _lines_phrase(dos)))
    if not failed:
        for e in events:
            if e.kind != "program":
                continue
            skips = e.detail.endswith(" skips")
            name = e.detail[:-len(" skips")] if skips else e.detail
            out.append(PROGRAM.format(name=name, line=e.line)
                       + (PROGRAM_SKIPS if skips else ""))
    elif any(e.kind in ("rewritten", "program") for e in events):
        out.append(FAILED.format(way=way))
    return out


def _read_skips():
    """The notebook lines whose skip ran, from $dash__nbskip (P4-2):
    tokens that are not digits are ignored; no record is the empty set."""
    return {int(t) for t in _global("dash__nbskip").split() if t.isdecimal()}


def _ran_events(events, recorded):
    """The events of a failed run that a note may name (D-51-05.g): every
    rewrite and program, and each skip whose line is in *recorded*; no
    do-file, since nothing records that one ran."""
    return tuple(e for e in events
                 if e.kind in ("rewritten", "program")
                 or (e.kind.startswith("skipped-") and e.line in recorded))


def _first_use_notice(mode):
    """The notice a first use prints, or None (D-51-05.h): N1 at the first
    switched cell or line while N1 has not been shown; N2 at the first
    %%dash or %dash while neither has.  Marks the one it returns shown."""
    if mode in ("switch-cell", "switch-line"):
        if SESSION.n1_shown:
            return None
        SESSION.n1_shown = True
        return N1
    if SESSION.n1_shown or SESSION.n2_shown:
        return None
    SESSION.n2_shown = True
    return N2


def _after_cell_for(shell):
    """The post_execute callback that prints, and clears, the notes a
    failed cell left in ``shell._dash_magic_pending``, after IPython has
    shown the error (P4-10).  It reads the shell's attribute, never a
    module global."""
    def _after_cell():
        pending = getattr(shell, "_dash_magic_pending", None)
        if not pending:
            return
        msgs = list(pending)
        del pending[:]
        for m in msgs:
            print(m)
    _after_cell._dash_magic_after = True
    return _after_cell


def _lines_above(raw):
    """The blank lines above a cell's first line when that line is a %%
    magic line, else 0.  IPython drops them (its leading_empty_lines
    cleanup) before the magic runs, but the notebook numbers them (P4-1);
    a line counts as blank as IPython counts it: empty or whitespace."""
    for i, line in enumerate((raw or "").splitlines()):
        if line and not line.isspace():
            return i if line.startswith("%%") else 0
    return 0


def _before_cell_for(shell):
    """The pre_run_cell callback that records, on *shell*, the blank lines
    above the cell's %% line (``_dash_magic_above``), read from the raw
    cell IPython hands it, before any transformer has run.  It reads no
    module global."""
    def _before_cell(info=None):
        shell._dash_magic_above = _lines_above(getattr(info, "raw_cell", ""))
    _before_cell._dash_magic_before = True
    return _before_cell


def _unhook(ip):
    """Unregister every post_execute and pre_run_cell callback dash_magic
    registered on *ip* (marked ``_dash_magic_after`` and
    ``_dash_magic_before``)."""
    callbacks = getattr(getattr(ip, "events", None), "callbacks", {})
    for event, mark in (("post_execute", "_dash_magic_after"),
                        ("pre_run_cell", "_dash_magic_before")):
        for cb in list(callbacks.get(event, ())):
            if getattr(cb, mark, False):
                ip.events.unregister(event, cb)


def load_ipython_extension(ip):
    """``%load_ext dash_magic`` (and 51-06's ``dash notebook``): register
    the ``dash`` magic, the switch's transformer and the post_execute
    callback that prints a failed cell's notes on *ip*, once however often
    it is called (D-51-05.j).  IPython below 8 is refused before anything
    is registered (P4-25)."""
    import IPython
    if IPython.version_info[0] < 8:
        raise ImportError(IPY_OLD.format(version=IPython.__version__))
    ip.register_magics(_magics_class())
    cleanup = ip.input_transformers_cleanup
    cleanup[:] = [t for t in cleanup
                  if not getattr(t, "_dash_magic_cleanup", False)]
    cleanup.append(_dash_cleanup)
    _unhook(ip)
    if not isinstance(getattr(ip, "_dash_magic_pending", None), list):
        ip._dash_magic_pending = []
    after = _after_cell_for(ip)
    ip.events.register("post_execute", after)
    ip._dash_magic_after = after
    ip.events.register("pre_run_cell", _before_cell_for(ip))


def unload_ipython_extension(ip):
    """``%unload_ext dash_magic``: remove the transformer, the ``dash``
    magic and the post_execute callback dash_magic registered, and turn
    the switch off; a second call does nothing."""
    _unhook(ip)
    for name in ("_dash_magic_after", "_dash_magic_pending",
                 "_dash_magic_above"):
        if name in vars(ip):
            delattr(ip, name)
    cleanup = ip.input_transformers_cleanup
    cleanup[:] = [t for t in cleanup
                  if not getattr(t, "_dash_magic_cleanup", False)]
    mm = ip.magics_manager
    for kind in ("line", "cell"):
        fn = mm.magics[kind].get("dash")
        if type(getattr(fn, "__self__", None)).__name__ == "DashMagics":
            del mm.magics[kind]["dash"]
    if type(mm.registry.get("DashMagics")).__name__ == "DashMagics":
        del mm.registry["DashMagics"]
    SESSION.switch = False
