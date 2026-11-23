"""test_pages_index.py -- scripts/pages_index.py, which writes the GitHub
Pages landing page (index.html) from README.md (17nov2026).

The site (.github/workflows/pages.yml) holds the Stata package at its root
and docs/gallery as gallery/.  The page is the README, read as the Markdown
it uses, with its paths rewritten for the site, a link to the gallery
before anything else, and no script.  A README construct the page cannot
show is refused here, before it reaches a deploy.
"""
import base64
import hashlib
import os
import re
import subprocess
import sys

import pytest

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from scripts import pages_index as pi  # noqa: E402
from scripts.corpus import gallery  # noqa: E402

_README = os.path.join(_ROOT, "README.md")
_BLOB = "https://github.com/wbuchanan/dash/blob/main/"


def _readme():
    with open(_README, encoding="utf-8") as fh:
        return fh.read()


def _git_ls(path):
    out = subprocess.run(["git", "ls-files", path], cwd=_ROOT,
                         capture_output=True, text=True, check=True).stdout
    return set(out.split())


# ---- site_url ---------------------------------------------------------------

@pytest.mark.parametrize("url, want", [
    ("docs/gallery/index.html", "gallery/index.html"),
    ("docs/gallery/svg/a-dash.svg", "gallery/svg/a-dash.svg"),
    ("https://wbuchanan.github.io/dash/gallery/", "gallery/"),
    ("https://wbuchanan.github.io/dash/gallery/bar.html", "gallery/bar.html"),
    ("https://wbuchanan.github.io/dash/", "./"),
    ("https://wbuchanan.github.io/dash/dash.pkg", "dash.pkg"),
    ("CHANGELOG.md", _BLOB + "CHANGELOG.md"),
    ("docs/other.md", _BLOB + "docs/other.md"),
    ("https://github.com/wbuchanan/dash", "https://github.com/wbuchanan/dash"),
    ("http://example.org/x", "http://example.org/x"),
    ("mailto:someone@example.org", "mailto:someone@example.org"),
    ("#installation", "#installation"),
])
def test_site_url_rewrites_paths_for_the_site(url, want):
    assert pi.site_url(url) == want


def test_site_url_puts_the_guide_examples_under_guide():
    """WP-51 NB-10: docs/guide/examples/ is guide/examples/ on the site,
    from the root and from two folders down."""
    assert pi.site_url("docs/guide/examples/a.html") == "guide/examples/a.html"
    assert pi.site_url("docs/guide/examples/a.html", up=2) == \
        "../../guide/examples/a.html"


@pytest.mark.parametrize("url, want", [
    ("docs/gallery/svg/a.svg", "../gallery/svg/a.svg"),
    ("https://wbuchanan.github.io/dash/gallery/", "../gallery/"),
    ("https://wbuchanan.github.io/dash/", "../"),
    ("https://wbuchanan.github.io/dash/#installation", "../#installation"),
    ("CHANGELOG.md", _BLOB + "CHANGELOG.md"),
    ("#filters", "#filters"),
    ("https://example.org/", "https://example.org/"),
    # WP-51 NB-10: the guide's examples beside the guide's page.
    ("docs/guide/examples/a.ipynb", "examples/a.ipynb"),
])
def test_site_url_climbs_out_of_a_page_one_folder_down(url, want):
    assert pi.site_url(url, up=1) == want


@pytest.mark.parametrize("url", ["javascript:alert(1)", "data:text/html,x",
                                 "JavaScript:x", "vbscript:x", ""])
def test_site_url_refuses_other_schemes(url):
    with pytest.raises(ValueError):
        pi.site_url(url)


# ---- inline -----------------------------------------------------------------

@pytest.mark.parametrize("text, want", [
    ("plain -- text", "plain -- text"),
    ("a < b & c > d", "a &lt; b &amp; c &gt; d"),
    ("run `help dash` now", "run <code>help dash</code> now"),
    ("`<b>&`", "<code>&lt;b&gt;&amp;</code>"),
    ("**Close**: margins", "<strong>Close</strong>: margins"),
    ("see [CHANGELOG.md](CHANGELOG.md) here",
     'see <a href="%sCHANGELOG.md">CHANGELOG.md</a> here' % _BLOB),
    ("[`x`](docs/gallery/index.html)",
     '<a href="gallery/index.html"><code>x</code></a>'),
    ("at <https://github.com/wbuchanan/dash> (the Issues tab)",
     'at <a href="https://github.com/wbuchanan/dash">'
     "https://github.com/wbuchanan/dash</a> (the Issues tab)"),
    ("at <someone@example.org>",
     'at <a href="mailto:someone@example.org">someone@example.org</a>'),
    ("dash_setup and bokeh>=3.8,<3.10", "dash_setup and bokeh&gt;=3.8,&lt;3.10"),
])
def test_inline_renders_the_readmes_inline_markdown(text, want):
    assert pi.inline(text) == want


def test_inline_links_from_a_page_one_folder_down():
    assert pi.inline("[the gallery](https://wbuchanan.github.io/dash/gallery/)",
                     up=1) == '<a href="../gallery/">the gallery</a>'


@pytest.mark.parametrize("text", ["an ![image](a.png) here", "one *star* here",
                                  "a lone ` tick"])
def test_inline_refuses_what_it_cannot_show(text):
    with pytest.raises(ValueError):
        pi.inline(text)


# ---- slug -------------------------------------------------------------------

@pytest.mark.parametrize("text, want", [
    ("Installation", "installation"), ("dash_setup", "dash_setup"),
    ("Requirements & more", "requirements-more"), ("  A  b ", "a-b")])
def test_slug_names_a_heading(text, want):
    assert pi.slug(text) == want


# ---- render -----------------------------------------------------------------

def test_render_draws_each_block_the_readme_uses():
    md = "\n".join([
        "# Title here", "", "Lead `x` line", "goes on.", "", "## Two words", "",
        "- one", "  more of one;", "- two", "", "```stata", 'sysuse "a" <b>', "```",
        "", "<p><img src=\"docs/gallery/svg/a.svg\" alt=\"a &amp; b\"></p>", "",
        "Last."])
    blocks = pi.render(md)
    assert blocks == [
        ("h1", '<h1 id="title-here">Title here</h1>'),
        ("p", "<p>Lead <code>x</code> line\ngoes on.</p>"),
        ("h2", '<h2 id="two-words">Two words</h2>'),
        ("ul", "<ul>\n<li>one\nmore of one;</li>\n<li>two</li>\n</ul>"),
        ("pre", '<pre><code class="language-stata">sysuse "a" '
                "&lt;b&gt;</code></pre>"),
        ("html", '<p><img src="gallery/svg/a.svg" alt="a &amp; b" '
                 'loading="lazy" decoding="async"></p>'),
        ("p", "<p>Last.</p>"),
    ]


def test_render_puts_the_gallery_block_in_its_own_division():
    md = "\n".join(["## Gallery", "", gallery.START, "Drawn on a day.", "",
                    '<p><img src="docs/gallery/svg/a.svg" alt="a"></p>', "",
                    "More: [x](https://wbuchanan.github.io/dash/gallery/).",
                    gallery.END, "", "## Next"])
    kinds = [k for k, _ in pi.render(md)]
    assert kinds == ["h2", "pairs", "h2"]
    pairs = dict(pi.render(md))["pairs"]
    assert pairs.startswith('<div class="pairs">\n<p>Drawn on a day.</p>')
    assert '<a href="gallery/">x</a>' in pairs and pairs.endswith("</div>")
    assert "dash-gallery" not in pairs


@pytest.mark.parametrize("md", [
    "| a | b |\n|---|---|",                # a table
    "> quoted",                           # a blockquote
    "1. first",                           # a numbered list
    "* star item",                        # another list marker
    "    indented code",                  # an indented code block
    "Title\n=====",                       # a setext heading
    "```stata\nnever closed",             # an unterminated fence
    "#No space",                          # not an ATX heading
    gallery.START + "\nno end",           # a gallery block left open
])
def test_render_refuses_a_construct_it_cannot_show(md):
    with pytest.raises(ValueError, match="README.md line"):
        pi.render(md)


# ---- page -------------------------------------------------------------------

_MD = "\n".join(["# dash: a title", "", "The lead.", "", "Body text.", "",
                 "## Installation", "", "```stata", "net install dash", "```",
                 "", "## Documentation", "", "- `help dash`"])


def test_page_leads_with_the_gallery_and_runs_no_script():
    page = pi.page(_MD)
    assert page.startswith("<!DOCTYPE html>\n<html lang=\"en\">")
    assert "<title>dash: a title</title>" in page
    assert '<meta name="description" content="The lead.">' in page
    assert "<script" not in page.lower()
    hero = page.split('<section class="hero">', 1)[1].split("</section>", 1)[0]
    assert "<h1" in hero and '<p class="lead">The lead.</p>' in hero
    # The gallery first and largest, then the guide.
    assert hero.index('<a class="cta" href="gallery/">') < hero.index(
        '<a class="cta secondary" href="guide/">')
    # The gallery link comes before every section of the README.
    assert page.index('class="cta" href="gallery/"') < page.index("<h2")
    nav = page.split('<nav aria-label="Site">', 1)[1].split("</nav>", 1)[0]
    assert re.findall(r'href="([^"]+)"', nav) == [
        "./", "gallery/", "guide/", "#installation", "#documentation",
        "https://github.com/wbuchanan/dash"]
    assert "aria-current" not in nav and "<body>\n" in page and "<main>" in page
    assert "Body text." in page and "The lead." not in page.split("</section>", 1)[1]


def test_page_policy_names_its_one_stylesheet_by_hash():
    page = pi.page(_MD)
    csp = re.search(r'<meta http-equiv="Content-Security-Policy" content="([^"]+)">',
                    page).group(1)
    styles = re.findall(r"<style>(.*?)</style>", page, re.S)
    assert len(styles) == 1
    digest = base64.b64encode(hashlib.sha256(styles[0].encode()).digest()).decode()
    assert csp == ("default-src 'none'; img-src 'self'; style-src 'sha256-%s'; "
                   "base-uri 'none'; form-action 'none'" % digest)
    assert " style=" not in page


def test_page_policy_names_its_one_stylesheet_by_hash_and_frames_nothing():
    assert "frame-src" not in pi.page(_MD)


def test_page_refuses_a_readme_without_a_title_and_lead():
    for md in ("Just text.", "# Title only", "# Title\n\n## Section"):
        with pytest.raises(ValueError):
            pi.page(md)


def test_page_refuses_a_readme_without_the_sections_the_bar_opens():
    """Every page's bar opens the landing page's Install and Documentation
    sections, so a README without them would publish broken links."""
    with pytest.raises(ValueError, match="#documentation"):
        pi.page(_MD.split("## Documentation")[0])


# ---- the site's one bar -----------------------------------------------------

_NAMES = ["scatter-3", "line", "scatter", "area", "scatter-2"]


def test_gallery_pages_orders_by_type_and_names_parts():
    assert pi.gallery_pages(_NAMES) == [
        ("area", "area"), ("line", "line"), ("scatter", "scatter (part 1 of 3)"),
        ("scatter-2", "scatter (part 2 of 3)"), ("scatter-3", "scatter (part 3 of 3)")]
    assert pi.gallery_pages([]) == []
    # Parts sort by number, not as text.
    names = ["bar"] + ["bar-%d" % k for k in range(2, 12)]
    assert [n for n, _ in pi.gallery_pages(names[::-1])] == names


@pytest.mark.parametrize("name", ["Scatter", "scatter-1", "scatter-", "a b", "x.html", ""])
def test_gallery_pages_refuses_a_name_that_is_not_a_page(name):
    with pytest.raises(ValueError, match="gallery page"):
        pi.gallery_pages([name])


def test_read_gallery_pages_reads_corpus_json(tmp_path):
    assert pi.read_gallery_pages(str(tmp_path)) == []
    (tmp_path / "corpus.json").write_text(
        '{"_meta": {"pages": ["line", "area"]}, "examples": []}', encoding="utf-8")
    assert pi.read_gallery_pages(str(tmp_path)) == [("area", "area"), ("line", "line")]


def _site_paths(nav, where):
    """The bar's links as paths from the site's root, read from a page in
    the folder *where* ("" or "gallery/" or "guide/")."""
    out = []
    for href in re.findall(r'href="([^"]+)"', nav):
        if href.startswith("https://"):
            out.append(href)
            continue
        path = where + href
        while "../" in path:
            path = re.sub(r"[^/]+/\.\./", "", path, count=1)
        out.append("/" + (path[2:] if path.startswith("./") else path))
    return out


def test_nav_html_is_the_same_bar_on_every_page():
    """Requirement 1 (23nov2026): every page's bar holds the same links, so
    a reader can move between any two pages."""
    pages = pi.gallery_pages(_NAMES)
    bars = {"home": ("", pi.nav_html(0, "home", pages)),
            "guide": ("guide/", pi.nav_html(1, "guide", pages)),
            "gallery": ("gallery/", pi.nav_html(1, "gallery", pages)),
            "scatter-2": ("gallery/", pi.nav_html(1, "scatter-2", pages))}
    want = ["/", "/gallery/", "/gallery/area.html", "/gallery/line.html",
            "/gallery/scatter.html", "/gallery/scatter-2.html", "/gallery/scatter-3.html",
            "/guide/", "/#installation", "/#documentation",
            "https://github.com/wbuchanan/dash"]
    for current, (where, bar) in bars.items():
        assert _site_paths(bar, where) == want, current
        marked = re.findall(r'<a href="([^"]+)" aria-current="page">', bar)
        assert marked == {"home": [], "guide": ["../guide/"], "gallery": ["../gallery/"],
                          "scatter-2": ["../gallery/scatter-2.html"]}[current], current
        assert ('<summary class="current">' in bar) == (current in ("gallery", "scatter-2"))


def test_nav_html_menu_holds_the_overview_then_every_page():
    """Requirement 2: the Gallery entry opens a menu leading straight to each
    comparison page, with no script (a <details> disclosure)."""
    bar = pi.nav_html(0, "home", pi.gallery_pages(_NAMES))
    menu = bar.split('<details class="menu">', 1)[1].split("</details>", 1)[0]
    assert menu.startswith("\n<summary>Gallery</summary>")
    assert '<p class="overview"><a href="gallery/">Gallery overview: every plot type</a></p>' \
        in menu
    items = re.findall(r'<li><a href="([^"]+)">([^<]+)</a></li>', menu)
    assert items == [("gallery/area.html", "area"), ("gallery/line.html", "line"),
                     ("gallery/scatter.html", "scatter (part 1 of 3)"),
                     ("gallery/scatter-2.html", "scatter (part 2 of 3)"),
                     ("gallery/scatter-3.html", "scatter (part 3 of 3)")]
    assert "<script" not in bar.lower()


def test_footer_html_links_home_gallery_guide_and_github():
    assert pi.footer_html(1, "A note.") == (
        '<footer><div>A note. <a href="../">Home</a> &middot; <a href="../gallery/">'
        'Gallery</a> &middot; <a href="../guide/">Guide</a> &middot; '
        '<a href="https://github.com/wbuchanan/dash">Source and issues on GitHub</a>'
        "</div></footer>")
    assert '<a href="./">Home</a>' in pi.footer_html(0, "")


def test_the_landing_page_and_guide_list_the_gallery_pages():
    pages = pi.gallery_pages(_NAMES)
    assert pi.nav_html(0, "home", pages) in pi.page(_MD, pages)
    assert pi.nav_html(1, "guide", pages) in pi.guide_page(_GUIDE, {"demo": _DEMO}, pages)


def test_the_stylesheet_keys_the_panels_colours():
    """Requirement 3: the key under a gallery page's heading is drawn in
    the panels' own colours, twoway's orange and dash's blue."""
    for side, (bg, edge) in gallery.PANEL_COLOURS.items():
        assert ".swatch.%s{background:%s;border-color:%s}" % (side, bg, edge) in pi._CSS


# ---- a dash page in the site's chrome -----------------------------------------

#: A page as dash build writes it, cut down: a head with dash's policy,
#: style, <title> and a script that quotes "</head>", then the root and its
#: scripts.
_DASH_PAGE = "\n".join([
    "<!DOCTYPE html>", '<html lang="en">', "  <head>",
    '    <meta http-equiv="Content-Security-Policy" content="default-src \'none\'; '
    "style-src 'unsafe-inline'\">",
    "<style>", "  body { background-color: #ffffff; }", "</style>",
    '    <meta charset="utf-8">', "    <title>Bokeh Plot</title>",
    '    <script type="text/javascript">const s = "</head><body>";</script>',
    "  </head>", "  <body>",
    '    <div id="r1" data-root-id="p1" style="display: contents;"></div>', "  ",
    '    <script type="application/json" id="d1">{"a": 1}</script>',
    "  </body>", "</html>", ""])
_HERO = '<section class="hero">\n<h1>twoway area beside dash</h1>\n</section>'


def _dressed(current="area", pages=None):
    pages = pi.gallery_pages(_NAMES) if pages is None else pages
    return pi.dress(_DASH_PAGE, "twoway area beside dash", 'Three "examples".', _HERO,
                    current, pages)


def test_dress_puts_a_dash_page_in_the_sites_chrome():
    page = _dressed()
    assert "<title>twoway area beside dash</title>" in page and "Bokeh Plot" not in page
    head, body = page.rsplit("</head>", 1)
    assert '<meta name="description" content="Three &quot;examples&quot;.">' in head
    assert '<meta name="color-scheme" content="light dark">' in head
    # The landing page's stylesheet, after dash's own, which it overrides.
    assert head.count("<style>%s</style>" % pi._CSS) == 1
    assert head.index("background-color: #ffffff") < head.index(pi._CSS)
    # dash's policy and scripts are untouched.
    assert "style-src 'unsafe-inline'" in head and 'const s = "</head><body>";' in head
    assert body.lstrip().startswith('<body class="gallery">')
    order = [body.index(s) for s in (
        pi.nav_html(1, "area", pi.gallery_pages(_NAMES)), "<main>", _HERO,
        '<div class="canvas">', '<div id="r1" data-root-id="p1"', "</div>\n</main>",
        pi.footer_html(1, pi.GALLERY_NOTE), '<script type="application/json" id="d1">')]
    assert order == sorted(order), order


def test_dress_twice_is_once_and_undress_gives_dashs_page_back():
    page = _dressed()
    assert pi.dress(page, "twoway area beside dash", 'Three "examples".', _HERO, "area",
                    pi.gallery_pages(_NAMES)) == page
    assert pi.undress(page) == _DASH_PAGE.replace("Bokeh Plot", "twoway area beside dash")


@pytest.mark.parametrize("text", ["<html></html>", _DASH_PAGE.replace("<title>", "<x>"),
                                  _DASH_PAGE.replace('data-root-id="p1"', "")])
def test_dress_refuses_a_page_dash_did_not_write(text):
    with pytest.raises(ValueError, match="dash build"):
        pi.dress(text, "t", "l", _HERO, "area", [])


def test_redress_keeps_the_heading_and_takes_the_new_bar():
    old = _dressed(pages=pi.gallery_pages(["area"]))
    new = pi.redress(old, "area", pi.gallery_pages(_NAMES))
    assert new == _dressed()
    with pytest.raises(ValueError, match="make gallery"):
        pi.redress(_DASH_PAGE, "area", [])


def test_main_dresses_the_gallery_again_in_place(tmp_path, capsys):
    (tmp_path / "corpus.json").write_text(
        '{"_meta": {"pages": %s}, "examples": []}' % str(_NAMES).replace("'", '"'),
        encoding="utf-8")
    stale = pi.gallery_pages(["area"])
    for name, current in (("area", "area"), ("index", "gallery")):
        (tmp_path / (name + ".html")).write_text(pi.dress(
            _DASH_PAGE, "t", "l", _HERO, current, stale), encoding="utf-8")
    assert pi.main(["--gallery", str(tmp_path)]) == 0
    assert "2 gallery pages dressed again" in capsys.readouterr().out
    pages = pi.gallery_pages(_NAMES)
    assert pi.nav_html(1, "area", pages) in (tmp_path / "area.html").read_text()
    assert pi.nav_html(1, "gallery", pages) in (tmp_path / "index.html").read_text()
    assert pi.main(["--gallery", str(tmp_path)]) == 0
    assert "0 gallery pages" in capsys.readouterr().out
    (tmp_path / "line.html").write_text(_DASH_PAGE, encoding="utf-8")
    assert pi.main(["--gallery", str(tmp_path)]) == 1
    assert "line.html" in capsys.readouterr().err
    assert pi.main(["--gallery"]) == 2


# ---- the guide --------------------------------------------------------------

_DEMO = '* Demo plots: one graph & a "card".\nsysuse auto, clear\ndash scatter mpg weight\n'


def test_example_html_shows_the_code_beside_the_live_page():
    assert pi.example_html("demo", 420, _DEMO).split("\n") == [
        '<figure class="example" id="example-demo">',
        "<figcaption>Example: Demo plots</figcaption>",
        '<pre><code class="language-stata">* Demo plots: one graph &amp; a "card".',
        "sysuse auto, clear",
        "dash scatter mpg weight</code></pre>",
        '<iframe src="examples/demo.html" title="Live example: Demo plots" '
        'height="420" loading="lazy"></iframe>',
        '<p class="example-links"><a href="examples/demo.html">Open this '
        "dashboard on its own</a> &middot; "
        '<a href="examples/demo.do" download>Download demo.do</a></p>',
        "</figure>"]


def test_read_examples_reads_each_do_file(tmp_path):
    (tmp_path / "b-2.do").write_text("* Bee: x\n", encoding="utf-8")
    (tmp_path / "a.do").write_text("* Ay: y\n", encoding="utf-8")
    (tmp_path / "a.html").write_text("<p>page</p>", encoding="utf-8")
    assert pi.read_examples(str(tmp_path)) == {"a": "* Ay: y\n", "b-2": "* Bee: x\n"}
    (tmp_path / "c.do").write_text("sysuse auto\n", encoding="utf-8")
    with pytest.raises(ValueError, match="c.do"):
        pi.read_examples(str(tmp_path))


def test_render_draws_an_example_where_the_guide_asks():
    blocks = pi.render("Intro.\n\n@example demo 420\n\nAfter.", examples={"demo": _DEMO},
                       source="guide.md")
    assert blocks == [("p", "<p>Intro.</p>"),
                      ("example", pi.example_html("demo", 420, _DEMO)),
                      ("p", "<p>After.</p>")]


@pytest.mark.parametrize("md, examples, why", [
    ("@example demo 420", None, "line 1: an example belongs in the guide"),
    ("@example nope 420", {"demo": _DEMO}, "line 1: no example nope"),
    ("@example demo 40", {"demo": _DEMO},
     "line 1: an example's frame takes a height from 100 to 3000"),
    ("@example demo tall", {"demo": _DEMO}, "line 1: "),
    ("Text\n@example demo 420", {"demo": _DEMO}, "line 2: an example must follow"),
])
def test_render_refuses_an_example_it_cannot_draw(md, examples, why):
    with pytest.raises(ValueError, match="guide.md " + re.escape(why)):
        pi.render(md, examples=examples, source="guide.md")


_GUIDE = "\n".join([
    "# The guide", "", "What it covers.", "", "## First steps", "", "Read [this](#more).",
    "", "@example demo 420", "", "## More", "",
    "See [the gallery](https://wbuchanan.github.io/dash/gallery/)."])


def test_guide_page_lists_its_sections_and_frames_its_examples():
    page = pi.guide_page(_GUIDE, {"demo": _DEMO})
    assert "<title>The guide</title>" in page and "<script" not in page.lower()
    assert '<p class="lead">What it covers.</p>' in page
    contents = page.split('<nav class="contents" aria-label="Contents">', 1)[1].split(
        "</nav>", 1)[0]
    assert re.findall(r'<a href="([^"]+)">([^<]+)</a>', contents) == [
        ("#first-steps", "First steps"), ("#more", "More")]
    assert page.index("Contents") < page.index("<h2")
    nav = page.split('<nav aria-label="Site">', 1)[1].split("</nav>", 1)[0]
    # Flipped (23nov2026, the site's one bar): old -> new: the guide's bar
    # was ../, ../gallery/, ./ and GitHub; it now holds the landing page's
    # links too (Install, Documentation), each climbing to the site's root.
    assert re.findall(r'href="([^"]+)"', nav) == [
        "../", "../gallery/", "../guide/", "../#installation", "../#documentation",
        "https://github.com/wbuchanan/dash"]
    assert '<a href="../guide/" aria-current="page">Guide</a>' in nav
    assert '<a href="../gallery/">the gallery</a>' in page
    assert pi.example_html("demo", 420, _DEMO) in page
    assert '<body class="wide">' in page and "<main>" in page
    csp = re.search(r'Content-Security-Policy" content="([^"]+)"', page).group(1)
    assert "frame-src 'self'; " in csp and "default-src 'none'" in csp


def test_guide_page_refuses_a_guide_without_a_title_and_lead():
    with pytest.raises(ValueError, match="guide.md"):
        pi.guide_page("## No title\n\nText.", {})


# ---- main -------------------------------------------------------------------

def test_main_writes_the_page_and_says_why_it_cannot(tmp_path, capsys):
    src, out = tmp_path / "README.md", tmp_path / "site" / "index.html"
    src.write_text(_MD, encoding="utf-8")
    out.parent.mkdir()
    assert pi.main([str(src), str(out)]) == 0
    # Flipped (23nov2026): main lists the committed gallery's pages in the
    # bar's Gallery menu; old -> new: pi.page(_MD).
    assert out.read_text(encoding="utf-8") == pi.page(_MD, pi.read_gallery_pages())
    src.write_text("# T\n\nLead.\n\n> quoted\n", encoding="utf-8")
    assert pi.main([str(src), str(out)]) == 1
    assert "README.md line 5" in capsys.readouterr().err
    assert pi.main([str(src)]) == 2


def test_main_writes_the_guide_from_its_folder(tmp_path, capsys):
    folder = tmp_path / "guide"
    (folder / "examples").mkdir(parents=True)
    (folder / "guide.md").write_text(_GUIDE, encoding="utf-8")
    (folder / "examples" / "demo.do").write_text(_DEMO, encoding="utf-8")
    out = tmp_path / "site-guide.html"
    assert pi.main(["--guide", str(folder), str(out)]) == 0
    # Flipped (23nov2026): as the landing page, with the gallery's pages.
    assert out.read_text(encoding="utf-8") == pi.guide_page(
        _GUIDE, {"demo": _DEMO}, pi.read_gallery_pages())
    (folder / "guide.md").write_text(_GUIDE + "\n\n> quoted\n", encoding="utf-8")
    assert pi.main(["--guide", str(folder), str(out)]) == 1
    assert "guide.md line 15" in capsys.readouterr().err
    assert pi.main(["--guide", str(folder)]) == 2


# ---- the README itself ------------------------------------------------------

def test_the_readme_builds_a_page_for_the_site():
    """The README on this commit is the page the next deploy publishes: it
    builds, keeps every section, and points only at what the site holds
    or at absolute addresses."""
    readme = _readme()
    page = pi.page(readme)
    for h2 in re.findall(r"^## (.+)$", readme, re.M):
        assert '<h2 id="%s">' % pi.slug(h2) in page, h2
    assert "docs/gallery/" not in page
    tracked = _git_ls("docs/gallery")
    images = re.findall(r'<img src="([^"]+)"', page)
    assert images
    for src in images:
        assert src.startswith("gallery/svg/"), src
        assert "docs/" + src in tracked, src
    for href in re.findall(r'href="([^"]+)"', page):
        if href.startswith("gallery/") and href != "gallery/":
            assert "docs/" + href in tracked, href
        elif href.startswith("#"):
            assert 'id="%s"' % href[1:] in page, href
        elif href == "guide/":
            assert os.path.exists(os.path.join(_ROOT, "docs", "guide", "guide.md"))
        else:
            assert (href in ("./", "gallery/")
                    or href.startswith(("https://", "mailto:"))), href


def test_every_page_of_the_site_has_the_same_bar_and_stylesheet():
    """Requirements 1-3 (23nov2026) on this commit's site: the landing page,
    the guide and every committed gallery page carry the one bar, whose
    Gallery menu leads to every gallery page, and the one stylesheet; every
    gallery page is dressed as pages_index dresses it now (else run
    pages_index.py --gallery docs/gallery), and each comparison page keeps
    its orange twoway and blue dash panels."""
    folder = os.path.join(_ROOT, "docs", "gallery")
    pages = pi.read_gallery_pages(folder)
    assert pages, "docs/gallery/corpus.json names no pages"
    want = _site_paths(pi.nav_html(0, "home", pages), "")
    assert want[1:2 + len(pages)] == ["/gallery/"] + ["/gallery/%s.html" % n
                                                     for n, _ in pages]
    with open(os.path.join(_ROOT, "docs", "guide", "guide.md"), encoding="utf-8") as fh:
        guide = pi.guide_page(fh.read(), pi.read_examples(
            os.path.join(_ROOT, "docs", "guide", "examples")), pages)
    site = [("index.html", "", "home", pi.page(_readme(), pages)),
            ("guide/index.html", "guide/", "guide", guide)]
    html_files = sorted(os.path.relpath(p, "docs/gallery") for p in _git_ls("docs/gallery")
                        if p.endswith(".html"))
    assert html_files == sorted(["index.html"] + ["%s.html" % n for n, _ in pages])
    for f in html_files:
        with open(os.path.join(folder, f), encoding="utf-8") as fh:
            text = fh.read()
        current = "gallery" if f == "index.html" else f[:-5]
        assert pi.redress(text, current, pages) == text, f
        if f != "index.html":
            for bg, edge in gallery.PANEL_COLOURS.values():
                assert '["background-color","%s"]' % bg in text, f
                assert '["border","1px solid %s"]' % edge in text, f
        site.append(("gallery/" + f, "gallery/", current, text))
    for name, where, current, text in site:
        bar = text.split('<header class="bar">', 1)[1].split("</header>", 1)[0]
        assert _site_paths(bar, where) == want, name
        assert text.count("<style>%s</style>" % pi._CSS) == 1, name


def test_the_markers_are_gallery_pys():
    assert (pi.START, pi.END) == (gallery.START, gallery.END)
