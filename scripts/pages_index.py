"""Write the GitHub Pages site's pages: the landing page from README.md and
the user's guide from docs/guide, and give the gallery's pages the site's
bar, style and footer.

    python3 scripts/pages_index.py <README.md> <index.html>
    python3 scripts/pages_index.py --guide <docs/guide> <guide/index.html>
    python3 scripts/pages_index.py --gallery <docs/gallery>

.github/workflows/pages.yml runs the first two as it assembles the site, so
the pages are the README and guide of the commit CI passed on main.  The
site holds the Stata package at its root (the from() of net install),
docs/gallery as gallery/ and docs/guide/examples as guide/examples/.  The
landing page leads with a link to the gallery, then one to the guide.

Every page of the site but the guide's live examples has one bar
(nav_html): dash (the landing page), a Gallery menu holding the gallery's
front page and the overview page of each family of graph commands (GROUPS:
twoway, graph, postestimation ...), Guide, Install, Documentation and
GitHub, the same links on every page.  The gallery's front page (index.html)
and overview pages (overview-<family>.html) are written here from
docs/gallery's corpus.json (write_overviews): a card for each graph command
that opens its comparison page, and a search box that keeps the cards whose
command has a word starting with the text typed.  scripts/corpus/gallery.py builds each gallery page with dash
build and puts it in the site's chrome (dress): the bar, the stylesheet, a
heading and lead, dash's graphs on a white canvas and the footer.  --gallery
puts the current bar, stylesheet and footer on every gallery page again in
place (redress), keeping each page's heading, after the bar changes, and
writes the front page and overview pages; the gallery need not be rebuilt.

Each page is read as the Markdown it uses: # headings, paragraphs, "- "
lists, fenced code, `code`, **bold**, [text](url), <url> and <address>
autolinks, raw HTML blocks, and the README's gallery block between
gallery.py's markers; the guide adds "@example <name> <height>" lines, each
drawing docs/guide/examples/<name>.do beside the live page it built (see
example_html).  Anything else is refused with the file and line it is on
(ValueError), so a page that cannot be shown fails the test suite
(test/test_pages_index.py, test/test_guide_examples.py) before it reaches a
deploy, instead of being published as literal text.

Paths are rewritten for the site (site_url): docs/gallery/ is gallery/,
docs/guide/examples/ is guide/examples/ (examples/ on the guide itself), an
address on the Pages site is made relative, and any other relative link --
a file the site does not hold -- goes to that file on GitHub's main branch.

The landing page and the guide run no script, so the Gallery menu is a
<details> disclosure, which opens without one.  Each one's
Content-Security-Policy allows only images from the site itself and the one
stylesheet, named by hash; the guide may also frame pages of the site (its
examples).  The gallery's front page and overview pages run one script, the
search (SEARCH_JS), named by hash too; without it every card is shown.  A gallery page keeps dash's own policy.  Standard library only,
Python 3.11 or later.
"""
import base64
import hashlib
import html
import json
import os
import re
import sys

REPO_URL = "https://github.com/wbuchanan/dash"
PAGES_URL = "https://wbuchanan.github.io/dash/"
#: The gallery the bar's Gallery menu lists (its corpus.json's pages).
GALLERY_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                           "docs", "gallery")
#: The footer's first sentence on a gallery page.
GALLERY_NOTE = ("Each page is a dash build of examples of Stata's graph commands: "
                "Stata's own graph of each command beside the live graph dash "
                "draws from it. The pages of the graph types Stata does not have "
                "hold dash's graph alone.")
#: The pages of Stata's other graph commands, in the menu's order: page
#: name -> the Stata command it shows (bar.html and dot.html are twoway's).
FAMILY_LABELS = {"graphbar": "graph bar", "hbar": "graph hbar", "graphdot": "graph dot",
                 "box": "graph box", "hbox": "graph hbox", "pie": "graph pie",
                 "matrix": "graph matrix",
                 # WP-54: the four commands that are twoway plot types too
                 # (their twoway pages keep the bare names), then the
                 # distribution commands.
                 "histogramcmd": "the histogram command",
                 "kdensitycmd": "the kdensity command",
                 "lowesscmd": "the lowess command", "lpolycmd": "the lpoly command",
                 "quantile": "quantile", "qnorm": "qnorm", "pnorm": "pnorm",
                 "qchi": "qchi", "pchi": "pchi", "qqplot": "qqplot",
                 "symplot": "symplot", "spikeplot": "spikeplot", "dotplot": "dotplot",
                 "grmeanby": "grmeanby", "gladder": "gladder", "qladder": "qladder",
                 # WP-55: the graphs from a fitted model or from margins.
                 "rvfplot": "rvfplot", "rvpplot": "rvpplot", "avplot": "avplot",
                 "avplots": "avplots", "cprplot": "cprplot", "acprplot": "acprplot",
                 "lvr2plot": "lvr2plot", "lroc": "lroc", "lsens": "lsens",
                 "roctab": "roctab", "roccomp": "roccomp", "rocplot": "rocplot",
                 "rocregplot": "rocregplot", "npgraph": "npgraph",
                 "fracplot": "fracplot", "fpplot": "fp plot",
                 "marginsplot": "marginsplot", "estatcoefplot": "estat coefplot",
                 "estatwaldplot": "estat waldplot",
                 # WP-56: the time-series, survival and epidemiology graphs.
                 "ac": "ac", "pac": "pac", "xcorr": "xcorr", "pergram": "pergram",
                 "cumsp": "cumsp", "wntestb": "wntestb", "xtline": "xtline",
                 "fcastgraph": "fcast graph", "irfgraph": "irf graph",
                 "irfcgraph": "irf cgraph", "irfograph": "irf ograph",
                 "estatsbcusum": "estat sbcusum", "estataroots": "estat aroots",
                 "estatacplot": "estat acplot", "varstable": "varstable",
                 "vecstable": "vecstable", "stsgraph": "sts graph",
                 "ltable": "ltable", "stphplot": "stphplot", "stcoxkm": "stcoxkm",
                 "strate": "strate", "stci": "stci", "stcurve": "stcurve",
                 "estatphtest": "estat phtest", "estatgofplot": "estat gofplot",
                 "stintphplot": "stintphplot", "stintcoxnp": "stintcoxnp",
                 "tabodds": "tabodds", "pkexamine": "pkexamine",
                 # WP-57a: the control charts, the multivariate, meta-analysis,
                 # power and lasso plots.
                 "cchart": "cchart", "pchart": "pchart", "rchart": "rchart",
                 "xchart": "xchart", "shewhart": "shewhart",
                 "serrbar": "serrbar", "cusum": "cusum",
                 "screeplot": "screeplot", "loadingplot": "loadingplot",
                 "scoreplot": "scoreplot", "biplot": "biplot",
                 "clusterdendrogram": "cluster dendrogram",
                 "cabiplot": "cabiplot", "caprojection": "caprojection",
                 "mcaplot": "mcaplot", "mcaprojection": "mcaprojection",
                 "mdsconfig": "mdsconfig", "mdsshepard": "mdsshepard",
                 "procoverlay": "procoverlay",
                 "metafunnelplot": "meta funnelplot",
                 "metalabbeplot": "meta labbeplot",
                 "metagalbraithplot": "meta galbraithplot",
                 "estatbubbleplot": "estat bubbleplot", "power": "power",
                 "ciwidth": "ciwidth", "gsdesign": "gsdesign",
                 "gsbounds": "gsbounds", "coefpath": "coefpath",
                 "cvplot": "cvplot", "bicplot": "bicplot",
                 # WP-57b: the treatment-effect, item-response, Bayesian and
                 # model-averaging graphs.
                 "tebalancedensity": "tebalance density",
                 "tebalancebox": "tebalance box",
                 "teffectsoverlap": "teffects overlap",
                 "lateoverlap": "lateoverlap",
                 "latebaldensity": "latebalance density",
                 "estattrendplots": "estat trendplots",
                 "estatgrangerplot": "estat grangerplot",
                 "estatatetplot": "estat atetplot",
                 "estataggregation": "estat aggregation",
                 "estateffectsplot": "estat effectsplot",
                 "categraph": "categraph", "irtgraph": "irtgraph",
                 "bayesgraph": "bayesgraph", "bmagraph": "bmagraph",
                 # WP-58: the forest plot and the maps.
                 "metaforestplot": "meta forestplot", "grmap": "grmap",
                 # WP-59: the graph types Stata does not have (OWN_PAGES).
                 "hexbin": "dash hexbin", "heatmap": "dash heatmap",
                 "ridgeline": "dash ridgeline", "violin": "dash violin",
                 "ellipse": "dash ellipse", "strip": "dash strip",
                 "stackarea": "dash stackarea",
                 "streamgraph": "dash streamgraph", "donut": "dash donut",
                 "radialbar": "dash radialbar", "treemap": "dash treemap",
                 "waterfall": "dash waterfall",
                 "candlestick": "dash candlestick",
                 "parallel": "dash parallel",
                 # WP-60: networks and maps.
                 "network": "dash network", "map": "dash map"}
#: The pages of the graph types Stata does not have: there is no Stata
#: graph to put beside dash's, so a page holds dash's graphs alone.
OWN_PAGES = ("hexbin", "heatmap", "ridgeline", "violin", "ellipse", "strip",
             "stackarea", "streamgraph", "donut", "radialbar", "treemap",
             "waterfall", "candlestick", "parallel", "network", "map")
#: The gallery's families, in the menu's order: (name, title, lead, the plot
#: types on it).  A family's overview page is overview-<name>.html.  The
#: first holds every twoway plot type (each page that is no key of
#: FAMILY_LABELS); every key of FAMILY_LABELS is in exactly one of the rest.
#: The groups are those of Stata's [G-2] graph other, with the maintainer's
#: rulings of 16dec2026: a graph drawn from a fitted model is a
#: postestimation graph unless Stata gives it a subject's group (survival,
#: ROC, multivariate); an estat plot goes with the command it follows; time
#: series, vector autoregressions and panel data are one family; Bayesian
#: graphs and power and precision each have their own.  A family's types
#: are plot types, or (subheading, plot types) pairs where it has parts.
GROUPS = (
    ("twoway", "twoway graphs",
     "Stata's twoway plot types: scatters, lines, areas, bars, ranges, fits "
     "and densities.", None),
    ("graph", "Bar, dot, box, pie and matrix",
     "Stata's graph commands: bar, dot, box and pie charts and the "
     "scatterplot matrix.",
     ("graphbar", "hbar", "graphdot", "box", "hbox", "pie", "matrix")),
    ("distribution", "Distributional diagnostic plots",
     "One variable's distribution, alone, against another's or against a "
     "theoretical one.",
     ("histogramcmd", "symplot", "quantile", "qnorm", "pnorm", "qchi", "pchi",
      "qqplot", "gladder", "qladder", "spikeplot", "dotplot", "grmeanby")),
    ("smoothing", "Smoothing and densities",
     "Kernel density estimates and smooths of one variable on another.",
     ("kdensitycmd", "lowesscmd", "lpolycmd")),
    ("postestimation", "Postestimation graphs",
     "Graphs drawn from the results of a fitted model.",
     (("Regression diagnostics",
       ("rvfplot", "rvpplot", "avplot", "avplots", "cprplot", "acprplot", "lvr2plot")),
      ("Margins and fitted curves", ("marginsplot", "npgraph", "fracplot", "fpplot")),
      ("Quantile regression", ("estatcoefplot", "estatwaldplot")),
      ("Lasso", ("coefpath", "cvplot", "bicplot")),
      ("Treatment effects",
       ("teffectsoverlap", "tebalancedensity", "tebalancebox", "lateoverlap",
        "latebaldensity", "categraph")),
      ("Mediation", ("estateffectsplot",)),
      ("Item response", ("irtgraph",)))),
    ("panel", "Panel/time series",
     "Time series, vector autoregressions, panel data and difference in "
     "differences.",
     (("Time series",
       ("ac", "pac", "xcorr", "pergram", "cumsp", "wntestb", "estatsbcusum",
        "estataroots", "estatacplot")),
      ("Vector autoregressive models",
       ("fcastgraph", "irfgraph", "irfcgraph", "irfograph", "varstable", "vecstable")),
      ("Panel data", ("xtline",)),
      ("Difference in differences",
       ("estattrendplots", "estatgrangerplot", "estatatetplot", "estataggregation")))),
    ("survival", "Survival analysis",
     "Survivor and hazard curves and the checks of proportional hazards.",
     ("stsgraph", "ltable", "strate", "stci", "stphplot", "stcoxkm", "stcurve",
      "stintphplot", "stintcoxnp", "estatphtest", "estatgofplot")),
    ("roc", "ROC analysis",
     "Receiver operating characteristic curves and sensitivity and "
     "specificity plots.",
     ("roctab", "roccomp", "rocplot", "rocregplot", "lroc", "lsens")),
    ("multivariate", "Multivariate analysis",
     "Scree, loading and score plots, biplots, dendrograms, and the plots of "
     "correspondence analysis, scaling and Procrustes.",
     ("screeplot", "loadingplot", "scoreplot", "biplot", "clusterdendrogram",
      "cabiplot", "caprojection", "mcaplot", "mcaprojection", "mdsconfig",
      "mdsshepard", "procoverlay")),
    ("meta", "Meta-analysis",
     "Forest, funnel, L'Abbe, Galbraith and bubble plots.",
     ("metaforestplot", "metafunnelplot", "metalabbeplot", "metagalbraithplot",
      "estatbubbleplot")),
    ("quality", "Quality control",
     "Control charts for counts, fractions, ranges and means, the cusum plot "
     "and the standard-error bar chart.",
     ("cchart", "pchart", "rchart", "xchart", "shewhart", "cusum", "serrbar")),
    ("bayes", "Bayesian model diagnostics",
     "The diagnostics of Bayesian simulation and Bayesian model averaging's "
     "plots.", ("bayesgraph", "bmagraph")),
    ("power", "Power and precision",
     "Power and sample-size curves, confidence-interval widths and group "
     "sequential designs.", ("power", "ciwidth", "gsdesign", "gsbounds")),
    ("epi", "Epidemiology and pharmacokinetics",
     "The odds of failure across categories, and a concentration's curve "
     "over time.", ("tabodds", "pkexamine")),
    ("maps", "Maps", "Stata's grmap, and dash's own map with a background map "
     "to pan and zoom.", ("grmap", "map")),
    ("own", "dash-exclusive graphs",
     "Graph types Stata does not have: each page holds dash's graphs alone.",
     ("hexbin", "heatmap", "ridgeline", "violin", "ellipse", "strip", "stackarea",
      "streamgraph", "donut", "radialbar", "treemap", "waterfall", "candlestick",
      "parallel", "network")),
)


def _parts(types):
    """[(subheading or None, plot types)] of a family's *types* (GROUPS)."""
    if types and not isinstance(types[0], str):
        return [(h, tuple(t)) for h, t in types]
    return [(None, tuple(types or ()))]


def _flat(types):
    return [pt for _h, part in _parts(types) for pt in part]


#: A family overview page's file name, less .html, is this then its name.
OVERVIEW = "overview-"
#: scripts/corpus/gallery.py's README block markers (test_pages_index checks
#: they are the same).
START = "<!-- dash-gallery:start -->"
END = "<!-- dash-gallery:end -->"

CTA_TITLE = "Open the gallery"
CTA_TEXT = ("Stata's twoway graph beside the live dash graph for the same "
            "command, one page for each plot type.")
GUIDE_CTA_TITLE = "Read the user's guide"
GUIDE_CTA_TEXT = ("KPI cards, filters, data tables, linked brushing and more, "
                  "each with a live example.")

_SCHEMES = ("https://", "http://", "mailto:")
_INLINE = re.compile(
    r"(?P<link>\[(?P<lt>[^\]]+)\]\((?P<lu>[^)\s]+)\))"
    r"|(?P<code>`(?P<ct>[^`]+)`)"
    r"|(?P<url><(?P<ut>https?://[^\s<>]+)>)"
    r"|(?P<mail><(?P<mt>[^@\s<>]+@[^@\s<>]+\.[A-Za-z]{2,})>)"
    r"|(?P<bold>\*\*(?P<bt>[^*]+)\*\*)")
_HEADING = re.compile(r"^(#{1,6}) (\S.*)$")
_HTML_START = re.compile(r"^<(?:!--|/?[A-Za-z][A-Za-z0-9-]*(?:[\s>/]|$))")
_EXAMPLE = re.compile(r"^@example ([a-z][a-z0-9-]*) (\d+)$")
_EXAMPLE_NAME = re.compile(r"^[a-z][a-z0-9-]*$")
_EXAMPLE_TITLE = re.compile(r"^\* ([^:\n]+): ")
_REFUSED = (
    (re.compile(r"^\s"), "an indented line starts a block"),
    (re.compile(r"^>"), "a blockquote"),
    (re.compile(r"^\d+[.)]\s"), "a numbered list"),
    (re.compile(r"^[*+]\s"), "a list marked with * or +; use -"),
    (re.compile(r"^\|"), "a table"),
    (re.compile(r"^#"), "a heading needs a space after its #"),
    (re.compile(r"^(?:[-*_]\s*){3,}$"), "a thematic break"),
    (re.compile(r"^@"), "a line starting with @ that is not @example <name> <height>"),
)
_INTERRUPT = (
    (re.compile(r"^(?:=+|-+)\s*$"), "a setext heading"),
    (re.compile(r"^\|"), "a table"),
    (re.compile(r"^(?:[-*+]|\d+[.)])\s"), "a list must follow a blank line"),
    (re.compile(r"^>"), "a blockquote"),
    (re.compile(r"^@"), "an example must follow a blank line"),
)


def site_url(url, up=0):
    """*url* as a page *up* folders below the site's root links it (see the
    module text)."""
    climb = "../" * up
    if url.startswith("docs/gallery/"):
        return climb + "gallery/" + url[len("docs/gallery/"):]
    if url.startswith("docs/guide/examples/"):
        # The guide's examples sit beside the guide (guide/examples/), one
        # folder below the site's root, as the guide's page itself is.
        rest = url[len("docs/guide/examples/"):]
        return ("examples/" if up == 1 else climb + "guide/examples/") + rest
    if url.startswith(PAGES_URL):
        return (climb + url[len(PAGES_URL):]) or "./"
    if url.startswith(_SCHEMES) or url.startswith("#"):
        return url
    if not url or re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", url):
        raise ValueError("a link to %r, which the page does not follow" % url)
    return REPO_URL + "/blob/main/" + url


def _plain(text):
    """Literal text as HTML; a mark the page cannot show is refused."""
    if "`" in text:
        raise ValueError("a backtick that opens no code span")
    if "*" in text:
        raise ValueError("emphasis other than **bold**")
    return html.escape(text, quote=False)


def inline(text, up=0):
    """The HTML of one paragraph's (or item's or heading's) inline Markdown,
    for a page *up* folders below the site's root."""
    out, at = [], 0
    for m in _INLINE.finditer(text):
        before = text[at:m.start()]
        if m.group("link") and before.endswith("!"):
            raise ValueError("an image written in Markdown")
        out.append(_plain(before))
        if m.group("link"):
            out.append('<a href="%s">%s</a>' % (
                html.escape(site_url(m.group("lu"), up), quote=True),
                inline(m.group("lt"), up)))
        elif m.group("code"):
            out.append("<code>%s</code>" % html.escape(
                m.group("ct").replace("\n", " "), quote=False))
        elif m.group("url"):
            u = m.group("ut")
            out.append('<a href="%s">%s</a>' % (
                html.escape(site_url(u, up), quote=True), html.escape(u, quote=False)))
        elif m.group("mail"):
            a = m.group("mt")
            out.append('<a href="mailto:%s">%s</a>' % (
                html.escape(a, quote=True), html.escape(a, quote=False)))
        else:
            out.append("<strong>%s</strong>" % inline(m.group("bt"), up))
        at = m.end()
    out.append(_plain(text[at:]))
    return "".join(out)


def slug(text):
    """The id of a heading: lower case, each run of other characters a -."""
    return re.sub(r"[^a-z0-9_]+", "-", text.lower()).strip("-")


def _html_block(text, up=0):
    """A raw HTML block with its src and href rewritten for the site and
    each image loaded lazily."""
    def url(m):
        new = site_url(html.unescape(m.group(2)), up)
        return '%s="%s"' % (m.group(1), html.escape(new, quote=True))

    text = re.sub(r'\b(src|href)="([^"]*)"', url, text)
    return re.sub(r"<img\b(?![^>]*\bloading=)([^>]*?)\s*>",
                  r'<img\1 loading="lazy" decoding="async">', text)


def example_title(code):
    """An example do-file's title: its first line, "* <title>: ...", up to
    the colon."""
    m = _EXAMPLE_TITLE.match(code)
    if not m:
        raise ValueError('an example\'s first line is "* <title>: <what it shows>"')
    return m.group(1).strip()


def example_html(name, height, code):
    """One guide example: the do-file *code* above the page it built,
    framed *height* pixels tall, with links to the page and the do-file."""
    title = example_title(code)
    return "\n".join([
        '<figure class="example" id="example-%s">' % name,
        "<figcaption>Example: %s</figcaption>" % html.escape(title, quote=False),
        '<pre><code class="language-stata">%s</code></pre>'
        % html.escape(code.rstrip("\n"), quote=False),
        '<iframe src="examples/%s.html" title="Live example: %s" height="%d" '
        'loading="lazy"></iframe>' % (name, html.escape(title, quote=True), height),
        '<p class="example-links"><a href="examples/%s.html">Open this dashboard '
        'on its own</a> &middot; <a href="examples/%s.do" download>Download '
        "%s.do</a></p>" % (name, name, name),
        "</figure>"])


def read_examples(folder):
    """{name: do-file text} of every <name>.do in *folder*; a name that is
    not lower-case letters, digits and hyphens, or a do-file whose first
    line is not its title, is refused."""
    out = {}
    for f in sorted(os.listdir(folder)):
        if not f.endswith(".do"):
            continue
        name = f[:-3]
        with open(os.path.join(folder, f), encoding="utf-8") as fh:
            code = fh.read()
        try:
            if not _EXAMPLE_NAME.match(name):
                raise ValueError("a name of lower-case letters, digits and hyphens")
            example_title(code)
        except ValueError as e:
            raise ValueError("%s: %s" % (f, e)) from None
        out[name] = code
    return out


def render(md, first_line=1, examples=None, source="README.md", up=0):
    """[(kind, html)] of the page's blocks, in order; kind is h1..h6, p, ul,
    pre, html, pairs (the gallery block) or example.  *examples* is
    {name: do-file text} for a page that may draw them (the guide), *source*
    the file named in a refusal, *up* how many folders below the site's root
    the page is."""
    def fail(no, what):
        raise ValueError("%s line %d: %s" % (source, no, what))

    def inline_at(no, text):
        try:
            return inline(text, up)
        except ValueError as e:
            fail(no, str(e))

    lines = md.split("\n")
    blocks, i = [], 0
    while i < len(lines):
        line, no = lines[i], first_line + i
        if not line.strip():
            i += 1
            continue
        if line == START:
            try:
                end = lines.index(END, i + 1)
            except ValueError:
                fail(no, "the gallery block is not closed by " + END)
            inner = render("\n".join(lines[i + 1:end]), no + 1, examples, source, up)
            blocks.append(("pairs", '<div class="pairs">\n%s\n</div>'
                           % "\n".join(h for _, h in inner)))
            i = end + 1
            continue
        if line.startswith("@"):
            m = _EXAMPLE.match(line)
            if m and examples is None:
                fail(no, "an example belongs in the guide")
            if m:
                name, height = m.group(1), int(m.group(2))
                if name not in examples:
                    fail(no, "no example %s in the examples folder" % name)
                if not 100 <= height <= 3000:
                    fail(no, "an example's frame takes a height from 100 to 3000 pixels")
                blocks.append(("example", example_html(name, height, examples[name])))
                i += 1
                continue
        if line.startswith("```"):
            lang = line[3:].strip()
            try:
                end = lines.index("```", i + 1)
            except ValueError:
                fail(no, "a code fence that is not closed")
            body = html.escape("\n".join(lines[i + 1:end]), quote=False)
            cls = ' class="language-%s"' % html.escape(lang, quote=True) if lang else ""
            blocks.append(("pre", "<pre><code%s>%s</code></pre>" % (cls, body)))
            i = end + 1
            continue
        m = _HEADING.match(line)
        if m:
            level, text = len(m.group(1)), m.group(2).strip()
            blocks.append(("h%d" % level, '<h%d id="%s">%s</h%d>'
                           % (level, slug(text), inline_at(no, text), level)))
            i += 1
            continue
        if _HTML_START.match(line) and not re.match(r"^<(?:https?://|[^@\s<>]+@)", line):
            j = i
            while j < len(lines) and lines[j].strip():
                j += 1
            blocks.append(("html", _html_block("\n".join(lines[i:j]), up)))
            i = j
            continue
        if line.startswith("- "):
            items = []
            while i < len(lines) and lines[i].strip():
                cur, no = lines[i], first_line + i
                if cur.startswith("- "):
                    items.append((no, [cur[2:]]))
                elif cur.startswith("  ") and cur[2:3].strip():
                    items[-1][1].append(cur[2:])
                else:
                    fail(no, "a list item's next line is indented by two spaces")
                i += 1
            blocks.append(("ul", "<ul>\n%s\n</ul>" % "\n".join(
                "<li>%s</li>" % inline_at(n, "\n".join(it)) for n, it in items)))
            continue
        for pat, what in _REFUSED:
            if pat.match(line):
                fail(no, what)
        para = [line]
        i += 1
        while i < len(lines) and lines[i].strip():
            for pat, what in _INTERRUPT:
                if pat.match(lines[i]):
                    fail(first_line + i, what)
            if lines[i].startswith(("#", "```")):
                fail(first_line + i, "a heading or a fence must follow a blank line")
            para.append(lines[i])
            i += 1
        blocks.append(("p", "<p>%s</p>" % inline_at(no, "\n".join(para))))
    return blocks


_CSS = """
:root{--bg:#ffffff;--fg:#1f2328;--muted:#59636e;--line:#d1d9e0;--panel:#f6f8fa;
--accent:#0b5cad;--accent-fg:#ffffff;--code:#eff2f5}
@media (prefers-color-scheme: dark){:root{--bg:#0d1117;--fg:#e6edf3;
--muted:#9198a1;--line:#30363d;--panel:#151b23;--accent:#4493f8;
--accent-fg:#0d1117;--code:#1f2630}}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--fg);
font:16px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif}
a{color:var(--accent)}
.bar{position:relative;z-index:1000;background:var(--panel);
border-bottom:1px solid var(--line)}
.bar nav{position:relative;margin:0 auto;padding:12px 24px;display:flex;
flex-wrap:wrap;gap:8px 24px;align-items:center;justify-content:space-between}
.brand{font-weight:700;font-size:18px;color:var(--fg);text-decoration:none}
.links{display:flex;flex-wrap:wrap;gap:4px 20px;align-items:center}
.links a,.menu summary{font-weight:500;text-decoration:none;color:var(--accent)}
.links a:hover,.links a:focus-visible,.links a[aria-current],
.menu summary:hover,.menu summary:focus-visible,.menu summary.current{
text-decoration:underline}
.menu summary{cursor:pointer;list-style:none}
.menu summary::-webkit-details-marker{display:none}
.menu summary::after{content:" \\25BE"}
.menu[open] summary::after{content:" \\25B4"}
.menu-panel{position:absolute;left:16px;right:16px;top:100%;margin-top:2px;
padding:16px 20px;background:var(--bg);color:var(--fg);border:1px solid var(--line);
border-radius:10px;box-shadow:0 8px 24px rgba(0,0,0,.18);max-height:75vh;overflow:auto}
.menu-panel .overview{margin:0 0 10px;font-weight:700}
.menu-panel ul{list-style:none;margin:0;padding:0;columns:3 240px;column-gap:24px}
.menu-panel li{max-width:none;break-inside:avoid;padding:2px 0}
.menu-panel a{font-weight:400}
.menu-panel .overview a{font-weight:700}
main{max-width:960px;margin:0 auto;padding:0 16px 48px}
.wide main{max-width:1100px}
.gallery main{max-width:1440px}
.hero{padding:40px 0 32px;border-bottom:1px solid var(--line)}
h1{font-size:clamp(28px,5vw,40px);line-height:1.2;margin:0 0 16px}
.lead{font-size:18px}
.ctas{display:flex;flex-wrap:wrap;gap:16px;margin:28px 0 0}
.cta{display:block;flex:1 1 300px;max-width:560px;padding:20px 24px;
border-radius:12px;background:var(--accent);color:var(--accent-fg);text-decoration:none}
.cta.secondary{flex:0 1 380px;background:transparent;color:var(--accent);
border:2px solid var(--accent);padding:18px 22px}
.cta:hover{filter:brightness(1.08)}
.cta:focus-visible{outline:3px solid var(--fg);outline-offset:3px}
.cta-title{display:block;font-size:22px;font-weight:700}
.cta.secondary .cta-title{font-size:19px}
.cta-title::after{content:" \\2192"}
.cta-text{display:block;margin-top:4px;font-size:15px}
h2{font-size:24px;line-height:1.3;margin:40px 0 12px;padding-bottom:6px;
border-bottom:1px solid var(--line)}
h3{font-size:19px;line-height:1.3;margin:28px 0 8px}
p,li{max-width:72ch}
code{font:14px/1.5 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
background:var(--code);padding:1px 5px;border-radius:4px;overflow-wrap:anywhere}
pre{background:var(--code);padding:14px 16px;border-radius:8px;overflow-x:auto}
pre code{padding:0;background:none;overflow-wrap:normal}
.pairs p{max-width:none;margin:0 0 32px}
.pairs img{width:49%;height:auto;vertical-align:top;background:#fff;
border:1px solid var(--line);border-radius:6px}
.pairs code{display:inline-block;margin:8px 0 2px;white-space:pre-wrap}
@media (max-width:640px){.pairs img{width:100%;margin-bottom:8px}}
.contents{margin:28px 0 0;padding:16px 20px;border:1px solid var(--line);
border-radius:10px;background:var(--panel)}
.contents p{margin:0 0 8px;font-weight:700}
.contents ol{margin:0;padding-left:22px;columns:2 280px;column-gap:40px}
.contents li{max-width:none;break-inside:avoid}
.example{margin:24px 0 36px}
.example figcaption{font-weight:700;margin:0 0 8px}
.example pre{margin:0 0 12px}
.example iframe{display:block;width:100%;border:1px solid var(--line);
border-radius:8px;background:#fff}
.example-links{margin:8px 0 0;font-size:14px}
@media (max-width:760px){.example iframe{height:85vh}}
.key{display:flex;flex-wrap:wrap;gap:6px 24px;margin:16px 0 0;padding:0;
list-style:none}
.key li{max-width:none}
.swatch{display:inline-block;width:14px;height:14px;margin-right:8px;border:1px solid;
border-radius:3px;vertical-align:-2px}
.swatch.twoway{background:#fdeedf;border-color:#eda25c}
.swatch.dash{background:#e8f1fb;border-color:#7fb0e0}
.parts{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin:16px 0 0}
.parts a{display:inline-block;min-width:36px;padding:2px 12px;text-align:center;
border:1px solid var(--line);border-radius:999px;text-decoration:none}
.parts a[aria-current]{background:var(--accent);color:var(--accent-fg);
border-color:var(--accent)}
.canvas{margin:24px 0 0;padding:12px;background:#fff;color:#1f2328;
border:1px solid var(--line);border-radius:10px}
[hidden]{display:none!important}
.crumb{margin:16px 0 -24px;font-size:14px;color:var(--muted)}
.hero .crumb{margin:0 0 8px}
.search{margin:24px 0 0}
.search label{display:block;font-weight:700;margin:0 0 6px}
.search input{width:100%;max-width:480px;padding:10px 14px;font:inherit;
color:var(--fg);background:var(--bg);border:2px solid var(--accent);border-radius:8px}
.search input:focus-visible{outline:3px solid var(--fg);outline-offset:2px}
.search p{margin:8px 0 0;min-height:1.6em;color:var(--muted)}
.group p{max-width:none}
.sub h3{margin:24px 0 0;color:var(--muted)}
.cards{list-style:none;margin:16px 0 0;padding:0;display:grid;gap:16px;
grid-template-columns:repeat(auto-fill,minmax(200px,1fr))}
.cards li{max-width:none}
.card{display:block;height:100%;border:1px solid var(--line);border-radius:10px;
overflow:hidden;background:var(--panel);color:var(--fg);text-decoration:none}
.card:hover,.card:focus-visible{border-color:var(--accent);
box-shadow:0 0 0 2px var(--accent)}
.card img,.card .nopic{display:block;width:100%;aspect-ratio:11/8;background:#fff;
border-bottom:1px solid var(--line)}
.card img{object-fit:contain}
.card .nopic{display:flex;align-items:center;justify-content:center;
color:#59636e;font-size:14px}
.card .cmd{display:block;padding:10px 12px 0;font-weight:700;color:var(--accent);
font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:15px}
.card .count{display:block;padding:2px 12px 12px;font-size:13px;color:var(--muted)}
footer{border-top:1px solid var(--line);color:var(--muted);font-size:14px}
footer div{margin:0 auto;padding:16px 24px}
"""


def _text_of(fragment):
    """The words of an HTML fragment, its tags dropped and spaces collapsed."""
    return " ".join(html.unescape(re.sub(r"<[^>]+>", "", fragment)).split())


def _title_and_lead(blocks, source):
    """The page's # title and the paragraph after it, as HTML; refused when
    the page does not begin with both."""
    if len(blocks) < 2 or blocks[0][0] != "h1" or blocks[1][0] != "p":
        raise ValueError("%s: the page needs a # title and a paragraph after it" % source)
    return blocks[0][1], blocks[1][1][len("<p>"):-len("</p>")]


_PAGE_NAME = re.compile(r"^([a-z0-9]+)(?:-([2-9]|[1-9][0-9]+))?$")


def gallery_pages(names):
    """[(page, label)] of the gallery's comparison pages *names* (scatter,
    scatter-2, ...) as the Gallery menu lists them: by plot type, each plot
    type's parts in order, labelled "scatter" or, for a plot type built in
    parts, "scatter (part 2 of 3)" as the gallery's front page names them;
    then the pages of Stata's other graph commands (FAMILY_LABELS), each
    labelled by its command, "graph bar".
    ValueError for a name that is not a plot type and part."""
    by_type = {}
    for n in names:
        m = _PAGE_NAME.match(n)
        if not m:
            raise ValueError("the gallery page %r is not <plot type> or <plot type>-<part>" % n)
        by_type.setdefault(m.group(1), []).append((int(m.group(2) or 1), n))
    out = []
    for pt in sorted(t for t in by_type if t not in FAMILY_LABELS) + [
            t for t in FAMILY_LABELS if t in by_type]:
        parts = sorted(by_type[pt])
        label = FAMILY_LABELS.get(pt, pt)
        for k, n in parts:
            out.append((n, label if len(parts) == 1 else
                        "%s (part %d of %d)" % (label, k, len(parts))))
    return out


def read_gallery_pages(folder=GALLERY_DIR):
    """gallery_pages of the pages *folder*'s corpus.json names; [] with no
    corpus.json (no gallery built)."""
    path = os.path.join(folder, "corpus.json")
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as fh:
        meta = json.load(fh).get("_meta") or {}
    return gallery_pages(meta.get("pages") or [])


def group_of(page):
    """The name of the family (GROUPS) the gallery page or plot type *page*
    is in: "twoway" for any that is no key of FAMILY_LABELS."""
    pt = page.split("-")[0]
    for name, _title, _lead, types in GROUPS[1:]:
        if pt in _flat(types):
            return name
    return GROUPS[0][0]


def command_of(pt):
    """(Stata's command, dash's command) of the plot type *pt* as a viewer
    types their first words: ("twoway scatter", "dash scatter"), ("graph
    bar", "dash graph bar"), ("histogram", "dash histogram"); a graph type
    Stata does not have has dash's alone: (None, "dash network")."""
    label = FAMILY_LABELS.get(pt)
    if label is None:
        return "twoway " + pt, "dash " + pt
    if pt in OWN_PAGES:
        return None, label
    m = re.match(r"^the (\S+) command$", label)
    stata = m.group(1) if m else label
    return stata, "dash " + stata


def read_cards(folder=GALLERY_DIR):
    """{plot type: {"n": its examples, "parts": its pages, "svg": the
    picture of one, a path under *folder*, or None}} of the gallery
    *folder*, from its corpus.json: twoway's from the examples shown on a
    page (the first drawn live on the first part gives the picture), the
    other commands' from _meta.families, which scripts/corpus/gallery.py
    writes.  {} with no corpus.json."""
    path = os.path.join(folder, "corpus.json")
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as fh:
        corpus = json.load(fh)
    meta = corpus.get("_meta") or {}
    cards = {}
    for n in meta.get("pages") or []:
        cards.setdefault(n.split("-")[0], {"n": 0, "parts": 0, "svg": None})["parts"] += 1
    for e in corpus.get("examples") or []:
        card = cards.get((e.get("page") or "").split("-")[0])
        if card is None or e.get("shown") is None:
            continue
        card["n"] += 1
        if card["svg"] is None and e.get("shown") == "live" and e.get("twoway_svg") \
                and "-" not in e["page"]:
            card["svg"] = e["twoway_svg"]
    for pt, fam in (meta.get("families") or {}).items():
        if pt in cards:
            cards[pt].update(n=fam.get("n", 0), svg=fam.get("svg"))
    return cards


#: The search box of the gallery's front page and overview pages: hidden
#: until the script (SEARCH_JS) shows it.
_SEARCH_HTML = (
    '<div class="search" hidden><label for="q">Find a graph command</label>'
    '<input id="q" type="search" autocomplete="off" spellcheck="false" '
    'placeholder="scatter, bar, network ...">'
    '<p id="found" role="status" aria-live="polite"></p></div>')
#: The one script of the gallery's front page and overview pages, named by
#: hash in their policy.  As the viewer types, it keeps the cards whose
#: Stata or dash command has a word that starts with the text typed (the
#: text may hold more words: "graph b" keeps graph bar and graph box), so
#: the word after twoway or dash finds its graph type; a family with no
#: card left is hidden, and so is a subheading with none.
SEARCH_JS = """(function(){
var box=document.querySelector(".search");if(!box)return;box.hidden=false;
var q=document.getElementById("q"),out=document.getElementById("found");
var cards=[].slice.call(document.querySelectorAll(".cards li"));
var groups=[].slice.call(document.querySelectorAll(".group,.sub"));
function has(c,name,t){var w=c.getAttribute(name);return !!w&&(" "+w).indexOf(" "+t)>=0;}
function run(){
var t=q.value.toLowerCase().replace(/\\s+/g," ").replace(/^ /,"");var n=0;
cards.forEach(function(c){var ok=!t||has(c,"data-stata",t)||has(c,"data-dash",t);
c.hidden=!ok;if(ok)n++;});
groups.forEach(function(g){g.hidden=!g.querySelector(".cards li:not([hidden])");});
out.textContent=t?(n+" graph command"+(n===1?"":"s")+" found"):"";}
q.addEventListener("input",run);run();})();"""


def card_html(pt, card):
    """The card of the plot type *pt* (read_cards' entry *card*), a list
    item: Stata's picture of one example (dash's own of a graph type Stata
    does not have), the command, and how many
    examples its page holds; the whole card opens the page, <pt>.html."""
    stata, dash = command_of(pt)
    n, parts = card["n"], card["parts"]
    count = "%d %sexample%s" % (n, "paired " if stata else "", "" if n == 1 else "s")
    if parts > 1:
        count += " in %d parts" % parts
    pic = ('<img loading="lazy" src="%s" alt="">' % html.escape(card["svg"], quote=True)
           if card.get("svg") else '<span class="nopic">dash only</span>')
    return ('<li data-stata="%s" data-dash="%s"><a class="card" href="%s.html">%s'
            '<span class="cmd">%s</span><span class="count">%s%s</span></a></li>' % (
                html.escape(stata or "", quote=True), html.escape(dash, quote=True),
                pt, pic, html.escape(stata or dash, quote=False), count,
                " &middot; %s" % html.escape(dash, quote=False) if stata else ""))


def group_cards(cards):
    """[(name, title, lead, [(subheading or None, [plot type, ...]), ...])]
    of GROUPS with the plot types *cards* holds: twoway's in alphabetical
    order, the others in GROUPS' order under their family's subheadings; a
    family or a part with none is left out.  ValueError for a plot type of
    FAMILY_LABELS no family holds."""
    lost = [pt for pt in FAMILY_LABELS if group_of(pt) == GROUPS[0][0]]
    if lost:
        raise ValueError("no family of GROUPS holds %s" % ", ".join(lost))
    out = []
    for name, title, lead, types in GROUPS:
        if types is None:
            types = sorted(pt for pt in cards if pt not in FAMILY_LABELS)
        mine = [(h, [pt for pt in part if pt in cards]) for h, part in _parts(types)]
        mine = [(h, part) for h, part in mine if part]
        if mine:
            out.append((name, title, lead, mine))
    return out


def _cards_section(name, title, lead, parts, cards, link):
    """A family's section: its heading (a link to its overview page with
    *link*), lead and, under each of *parts*' subheadings, its cards."""
    head = (_link(OVERVIEW + name + ".html", title) if link
            else html.escape(title, quote=False))
    out = ['<section class="group">', '<h2 id="%s">%s</h2>' % (name, head),
           "<p>%s</p>" % html.escape(lead, quote=False)]
    for sub, types in parts:
        out += ['<div class="sub">',
                *(["<h3>%s</h3>" % html.escape(sub, quote=False)] if sub else []),
                '<ul class="cards">', *[card_html(pt, cards[pt]) for pt in types],
                "</ul>", "</div>"]
    return out + ["</section>"]


def front_page(cards, pages):
    """The gallery's front page: the search box, then each family's
    heading (a link to its overview page), lead and cards."""
    groups = group_cards(cards)
    total = sum(c["n"] for c in cards.values())
    title = "The dash gallery"
    lead = ("%d examples of %d graph commands in %d families. Each command's page "
            "puts Stata's own graph beside the live graph dash draws from the same "
            "command. Choose a family from the Gallery menu, or type a command's "
            "name: the word after twoway or dash, as in scatter or network."
            % (total, len(cards), len(groups)))
    body = ['<section class="hero">', "<h1>%s</h1>" % title,
            '<p class="lead">%s</p>' % html.escape(lead, quote=False), _SEARCH_HTML,
            "</section>"]
    for name, gtitle, glead, parts in groups:
        body += _cards_section(name, gtitle, glead, parts, cards, True)
    return _shell("<h1>%s</h1>" % title, html.escape(lead, quote=False), 1, "gallery",
                  pages, body, GALLERY_NOTE, cls="wide", script=SEARCH_JS)


def overview_page(name, cards, pages):
    """The overview page of the family *name*: its heading and lead, the
    search box and its cards.  ValueError for a family with no card."""
    for gname, title, lead, parts in group_cards(cards):
        if gname != name:
            continue
        types = [pt for _h, part in parts for pt in part]
        n = sum(cards[pt]["n"] for pt in types)
        text = "%s %d examples of %d graph command%s." % (
            lead, n, len(types), "" if len(types) == 1 else "s")
        body = ['<section class="hero">',
                '<p class="crumb">%s</p>' % _link("./", "Gallery"),
                "<h1>%s</h1>" % html.escape(title, quote=False),
                '<p class="lead">%s</p>' % html.escape(text, quote=False),
                _SEARCH_HTML, "</section>"]
        body += _cards_section(name, "The commands", "Each opens the command's page "
                               "of examples.", parts, cards, False)
        return _shell("<h1>%s: the dash gallery</h1>" % html.escape(title, quote=False),
                      html.escape(text, quote=False), 1, OVERVIEW + name, pages, body,
                      GALLERY_NOTE, cls="wide", script=SEARCH_JS)
    raise ValueError("the gallery holds no page of the family %r" % name)


def write_overviews(folder):
    """Write the gallery *folder*'s front page (index.html) and each
    family's overview page (overview-<name>.html) from its corpus.json,
    removing an overview page no family has now; the files written."""
    cards, pages = read_cards(folder), read_gallery_pages(folder)
    out = {"index.html": front_page(cards, pages)}
    for name, _title, _lead, _types in group_cards(cards):
        out[OVERVIEW + name + ".html"] = overview_page(name, cards, pages)
    for f in os.listdir(folder):
        if f.startswith(OVERVIEW) and f.endswith(".html") and f not in out:
            os.remove(os.path.join(folder, f))
    for f, text in out.items():
        with open(os.path.join(folder, f), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
    return sorted(out)


def _link(href, text, current=False, cls=None):
    return '<a%s href="%s"%s>%s</a>' % (
        ' class="%s"' % cls if cls else "", html.escape(href, quote=True),
        ' aria-current="page"' if current else "", html.escape(text, quote=False))


def nav_html(up, current, pages):
    """The site's bar, the same links on every page: dash (the landing
    page), the Gallery menu (the gallery's front page, then the overview
    page of each family of GROUPS that holds a page of *pages*,
    gallery_pages' list), Guide, Install, Documentation and GitHub.  *up*
    is how many folders below the site's root the page is; *current* names
    the page: "home", "guide", "gallery" (the gallery's front page), a
    family's overview page or a comparison page, whose family is marked
    aria-current in the menu, its Gallery entry underlined."""
    climb = "../" * up
    gal = climb + "gallery/"
    held = {group_of(n) for n, _ in pages}
    at = None
    if current.startswith(OVERVIEW):
        at = current[len(OVERVIEW):]
    elif current in {n for n, _ in pages}:
        at = group_of(current)
    menu = ['<details class="menu">',
            "<summary%s>Gallery</summary>" % (
                ' class="current"' if current == "gallery" or at else ""),
            '<div class="menu-panel">',
            '<p class="overview">%s</p>' % _link(
                gal, "Gallery overview: every graph command, with search",
                current == "gallery"),
            '<ul aria-label="Graph families">']
    menu += ["<li>%s</li>" % _link(gal + OVERVIEW + name + ".html", title, at == name)
             for name, title, _lead, _types in GROUPS if name in held]
    menu += ["</ul>", "</div>", "</details>"]
    links = [_link(climb + "guide/", "Guide", current == "guide"),
             _link(climb + "#installation", "Install"),
             _link(climb + "#documentation", "Documentation"),
             _link(REPO_URL, "GitHub")]
    return "\n".join(['<header class="bar">', '<nav aria-label="Site">',
                      _link(climb or "./", "dash", cls="brand"), '<div class="links">',
                      *menu, *links, "</div>", "</nav>", "</header>"])


def footer_html(up, note):
    """The site's footer: *note* (HTML), then the same links on every page."""
    climb = "../" * up
    return "<footer><div>%s %s</div></footer>" % (note, " &middot; ".join([
        '<a href="%s">Home</a>' % (climb or "./"), '<a href="%sgallery/">Gallery</a>' % climb,
        '<a href="%sguide/">Guide</a>' % climb,
        '<a href="%s">Source and issues on GitHub</a>' % REPO_URL]))


def _sha(text):
    return base64.b64encode(hashlib.sha256(text.encode()).digest()).decode()


def _shell(title, lead, up, current, pages, body, note, cls=None, frames=False,
           script=None):
    """A whole page: its head and policy, the site's bar (nav_html of *up*,
    *current* and *pages*), *body* in <main>, and the footer with *note*;
    *cls* is the body's class (wide: the guide's wider main).  *script* is
    the page's one script, at the end of its body and named by hash in its
    policy; without it the page runs none."""
    csp = ("default-src 'none'; img-src 'self'; %s%sstyle-src 'sha256-%s'; "
           "base-uri 'none'; form-action 'none'"
           % ("frame-src 'self'; " if frames else "",
              "script-src 'sha256-%s'; " % _sha(script) if script else "", _sha(_CSS)))
    head = [
        "<!DOCTYPE html>", '<html lang="en">', "<head>", '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        '<meta name="color-scheme" content="light dark">',
        '<meta http-equiv="Content-Security-Policy" content="%s">' % csp,
        "<title>%s</title>" % html.escape(_text_of(title), quote=False),
        '<meta name="description" content="%s">' % html.escape(_text_of(lead), quote=True),
        "<style>%s</style>" % _CSS, "</head>",
        '<body class="%s">' % cls if cls else "<body>"]
    foot = ["</main>", footer_html(up, note),
            *(["<script>%s</script>" % script] if script else []),
            "</body>", "</html>", ""]
    return "\n".join(head + [nav_html(up, current, pages), "<main>"] + body + foot)


def _cta(href, title, text, secondary=False):
    return ('<a class="cta%s" href="%s"><span class="cta-title">%s</span>'
            '<span class="cta-text">%s</span></a>'
            % (" secondary" if secondary else "", href, html.escape(title, quote=False),
               html.escape(text, quote=False)))


#: The sections of the README the bar's Install and Documentation open.
BAR_SECTIONS = ("installation", "documentation")


def page(md, pages=()):
    """The landing page: the README's title and first paragraph above the
    gallery link and the guide's, then the rest of the README; *pages* is
    the Gallery menu's list (gallery_pages).  A README without the sections
    the bar opens (BAR_SECTIONS) is refused."""
    blocks = render(md)
    title, lead = _title_and_lead(blocks, "README.md")
    ids = {re.search(r' id="([^"]+)"', h).group(1)
           for k, h in blocks[2:] if k == "h2"}
    lost = [i for i in BAR_SECTIONS if i not in ids]
    if lost:
        raise ValueError("README.md: the bar opens the section %s, which it does not have"
                         % ", ".join("#" + i for i in lost))
    hero = ['<section class="hero">', title, '<p class="lead">%s</p>' % lead,
            '<div class="ctas">', _cta("gallery/", CTA_TITLE, CTA_TEXT),
            _cta("guide/", GUIDE_CTA_TITLE, GUIDE_CTA_TEXT, secondary=True),
            "</div>", "</section>"]
    return _shell(title, lead, 0, "home", pages, hero + [h for _, h in blocks[2:]],
                  "This page is the project's README.md.")


def guide_page(md, examples, pages=()):
    """The user's guide: its title and first paragraph, a list of its
    sections, then the guide with each @example drawn from *examples*
    ({name: do-file text}); *pages* is the Gallery menu's list.  The page
    sits at guide/, one folder down."""
    blocks = render(md, examples=examples, source="guide.md", up=1)
    title, lead = _title_and_lead(blocks, "guide.md")
    rows = []
    for k, h in blocks[2:]:
        if k == "h2":
            m = re.match(r'<h2 id="([^"]+)">(.*)</h2>$', h)
            rows.append('<li><a href="#%s">%s</a></li>' % (m.group(1), m.group(2)))
    contents = ['<nav class="contents" aria-label="Contents">', "<p>Contents</p>", "<ol>",
                *rows, "</ol>", "</nav>"]
    hero = ['<section class="hero">', title, '<p class="lead">%s</p>' % lead,
            *contents, "</section>"]
    return _shell(title, lead, 1, "guide", pages, hero + [h for _, h in blocks[2:]],
                  "This guide is docs/guide/guide.md; each example is the do-file "
                  "shown beside it.", cls="wide", frames=True)


# ---- a dash page in the site's chrome ----------------------------------------

#: The site's parts of a dressed dash page sit between these comments.
_MARK = "<!-- dash-site:%s -->"
_END = "<!-- /dash-site:%s -->"
_DASH_BODY = re.compile(r'</head>(\s*)<body>(\s*)(<div id="[^"]+" data-root-id="[^"]+"[^>]*>'
                        r"</div>)")


def _chunk(name, inner):
    return "%s\n%s\n%s" % (_MARK % name, inner, _END % name)


def _between(text, name):
    """The text of *text*'s *name* part, or None."""
    m = re.search(re.escape(_MARK % name) + r"\n(.*?)\n" + re.escape(_END % name), text,
                  re.S)
    return m.group(1) if m else None


def undress(text):
    """*text* without the site's parts dress put on it: dash's own page."""
    for name in ("head", "top", "bottom"):
        text = re.sub(re.escape(_MARK % name) + r"\n.*?\n" + re.escape(_END % name)
                      + r"\n?", "", text, flags=re.S)
    return text.replace('<body class="gallery">', "<body>", 1)


def dress(text, title, lead, hero, current, pages, note=GALLERY_NOTE):
    """A page dash build wrote, one folder below the site's root, in the
    site's chrome: the <title> *title*, the description *lead* (text), the
    stylesheet (the landing page's, which dash's policy allows inline), the
    bar (nav_html with *current* and *pages*), *hero* (HTML, the page's
    heading) above dash's graphs on a white canvas, and the footer with
    *note*.  The parts sit between dash-site comments, so dressing a dressed
    page again replaces them.  ValueError for a page dash did not write."""
    text = undress(text)
    at = text.rfind("</head>")
    m = _DASH_BODY.match(text, at) if at >= 0 else None
    if m is None or not re.search(r"<title>[^<]*</title>", text[:at]):
        raise ValueError("not a page dash build wrote: no <title>, </head>, <body> and "
                         "dash's root")
    head = _chunk("head", "\n".join([
        '<meta name="color-scheme" content="light dark">',
        '<meta name="description" content="%s">' % html.escape(lead, quote=True),
        "<style>%s</style>" % _CSS]))
    crumb = []
    if current != "gallery":
        g = group_of(current)
        crumb = ['<p class="crumb">%s &rsaquo; %s</p>' % (
            _link("./", "Gallery"),
            _link(OVERVIEW + g + ".html", next(t for n, t, _l, _t in GROUPS if n == g)))]
    top = _chunk("top", "\n".join([nav_html(1, current, pages), "<main>", *crumb,
                                   _chunk("hero", hero), '<div class="canvas">']))
    bottom = _chunk("bottom", "\n".join(["</div>", "</main>", footer_html(1, note)]))
    body = "%s\n</head>%s<body class=\"gallery\">%s%s\n%s\n%s" % (
        head, m.group(1), m.group(2), top, m.group(3), bottom)
    before = re.sub(r"<title>[^<]*</title>",
                    lambda _m: "<title>%s</title>" % html.escape(title, quote=False),
                    text[:at], count=1)
    return before + body + text[m.end():]


def redress(text, current, pages):
    """A dressed gallery page dressed again with the current bar,
    stylesheet and footer, keeping its title, description and heading;
    ValueError for a page never dressed."""
    hero, head = _between(text, "hero"), _between(text, "head")
    title = re.search(r"<title>([^<]*)</title>", text)
    lead = re.search(r'<meta name="description" content="([^"]*)">', head or "")
    if hero is None or title is None or lead is None:
        raise ValueError("not a gallery page in the site's chrome: rebuild it with make gallery")
    return dress(text, html.unescape(title.group(1)), html.unescape(lead.group(1)), hero,
                 current, pages)


def redress_gallery(folder):
    """Dress every comparison page (<page>.html) of the gallery *folder*
    again (redress) in place and write its front page and overview pages
    (write_overviews); the number of comparison pages rewritten."""
    pages = read_gallery_pages(folder)
    done = 0
    for f in sorted(os.listdir(folder)):
        if not f.endswith(".html") or f == "index.html" or f.startswith(OVERVIEW):
            continue
        path = os.path.join(folder, f)
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        try:
            new = redress(text, f[:-5], pages)
        except ValueError as e:
            raise ValueError("%s: %s" % (f, e)) from None
        if new != text:
            with open(path, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(new)
            done += 1
    write_overviews(folder)
    return done


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] == "--gallery":
        if len(argv) != 2:
            print("usage: pages_index.py --gallery <docs/gallery>", file=sys.stderr)
            return 2
        try:
            n = redress_gallery(argv[1])
        except ValueError as e:
            print("pages_index: %s" % e, file=sys.stderr)
            return 1
        print("pages_index: %d gallery pages dressed again" % n)
        return 0
    guide = bool(argv) and argv[0] == "--guide"
    args = argv[1:] if guide else argv
    if len(args) != 2:
        print("usage: pages_index.py <README.md> <index.html>\n"
              "       pages_index.py --guide <docs/guide> <guide/index.html>\n"
              "       pages_index.py --gallery <docs/gallery>", file=sys.stderr)
        return 2
    try:
        pages = read_gallery_pages()
        if guide:
            with open(os.path.join(args[0], "guide.md"), encoding="utf-8") as fh:
                md = fh.read()
            text = guide_page(md, read_examples(os.path.join(args[0], "examples")), pages)
        else:
            with open(args[0], encoding="utf-8") as fh:
                md = fh.read()
            text = page(md, pages)
    except ValueError as e:
        print("pages_index: %s" % e, file=sys.stderr)
        return 1
    with open(args[1], "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
