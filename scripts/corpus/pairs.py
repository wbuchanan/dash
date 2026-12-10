"""Measure a twoway graph against dash's and draw the two images side by side.

    python3 scripts/corpus/pairs.py --spec <spec.jsonl> --out <dir> [--only id,id]
                                    [--stata-only | --chrome-only | --measure-only]

Every BUGS.md difference of a drawn graph is filed with a pair: the image
twoway draws and the image dash draws, at the same size, the measured
object's place and size in each, and the D89 verdict (21nov2026: a
difference of place within 2% of the graph's width or height, of size
within 10% of the object's own, or of 2 px or less, cannot be seen).

A spec row (one JSON object a line):
  id       the pair's file stem ([a-z0-9-]+)
  title    the BUGS.md entry's title
  setup    the Stata lines that load the data (a list)
  twoway   the twoway command
  dash     the dash command (default: the twoway command with dash for twoway)
  kind     "image" (dash's page as Chrome draws it), "png" (dash's toolbar
           PNG) or "text" (the difference is in the notes or the return
           code: the two outputs are drawn side by side)
  keys     for image and png: the measured objects, each {"name", "colour"
           (magenta or cyan: the colour the commands draw that object in),
           "measure" ("box", its ink's box, or "ink", its ink's amount)}

The Stata half runs one do-file through scripts/stata_slot.sh: per row the
setup, the twoway command, its SVG (for the size) and PNG, then the dash
command with saving().  The Chrome half sizes each saved page's graph region
to twoway's size with the corpus's SIZE_JS and takes a screenshot of it (or
its toolbar PNG).  The measuring half finds each key colour's ink in the two
images and writes <out>/<id>.png (twoway, dash and their overlay, the boxes
drawn on each, the numbers beneath), <out>/pairs.json and <out>/pairs.md.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import argparse
import base64
import io
import json
import re
import subprocess
import time

from scripts.corpus import dash_run, extract

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SLOT_CMD = ["sh", os.path.join(REPO, "scripts", "stata_slot.sh")]

KINDS = ("image", "png", "text")
MEASURES = ("box", "ink")
#: The colours a spec may draw a measured object in, as Stata RGB triples.
COLOURS = {"magenta": (255, 0, 255), "cyan": (0, 255, 255),
           # stcolor's first two plot colours (WP-52): a graph family's
           # bars are measured in the colours the scheme gives them.
           "stc1": (26, 133, 255), "stc2": (212, 17, 89),
           # stcolor's third and s2color's first (WP-53): a pie's slices,
           # whose fill is the colour at 90% intensity.
           "stc3": (0, 191, 127), "s2c1": (26, 71, 111)}
#: Width in px of the PNG twoway exports; resized to its SVG's size.
TWOWAY_PNG_W = 2400
#: D89's bounds: place as a share of the graph, size as a share of the object.
PLACE_PCT, SIZE_PCT, PX = 2.0, 10.0, 2.0
_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
#: The overlay's legend and the boxes' colours (twoway's, dash's).
TW_BOX, DA_BOX = (255, 140, 0), (0, 90, 255)


# ---- the spec ---------------------------------------------------------------

def read_spec(path):
    """The spec's rows, checked; raises ValueError naming the first bad row."""
    rows, seen = [], set()
    with open(path, encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            if not line.strip():
                continue
            r = json.loads(line)
            check_row(r, "line %d" % n)
            if r["id"] in seen:
                raise ValueError("line %d: id %s twice" % (n, r["id"]))
            seen.add(r["id"])
            rows.append(r)
    return rows


def check_row(r, where="row"):
    """Raises ValueError when a spec row lacks a field or has a bad value."""
    for k in ("id", "title", "setup", "twoway", "kind"):
        if k not in r:
            raise ValueError("%s: no %s" % (where, k))
    if not _ID_RE.match(r["id"]):
        raise ValueError("%s: id %r is not [a-z0-9-]+" % (where, r["id"]))
    if r["kind"] not in KINDS:
        raise ValueError("%s: kind %r is not one of %s" % (where, r["kind"], ", ".join(KINDS)))
    if not isinstance(r["setup"], list):
        raise ValueError("%s: setup is not a list" % where)
    keys = r.get("keys") or []
    if r["kind"] != "text" and not keys:
        raise ValueError("%s: an %s pair names no key" % (where, r["kind"]))
    for k in keys:
        if k.get("colour") not in COLOURS:
            raise ValueError("%s: key colour %r is not one of %s"
                             % (where, k.get("colour"), ", ".join(COLOURS)))
        if k.get("measure", "box") not in MEASURES:
            raise ValueError("%s: key measure %r" % (where, k.get("measure")))
        if not k.get("name"):
            raise ValueError("%s: a key has no name" % where)


def dash_command(r):
    """The row's dash command: its own, or the twoway command's dash twin."""
    return r.get("dash") or extract.to_dash(r["twoway"])


# ---- the Stata half ---------------------------------------------------------

def do_text(rows, out_dir, repo=REPO):
    """The do-file that draws every row under twoway and dash between ## markers."""
    out = ["version 19"]
    if os.environ.get("DASH_CORPUS_PYTHON_EXEC"):
        out.append('set python_exec "%s"' % os.environ["DASH_CORPUS_PYTHON_EXEC"])
    out += ['adopath ++ "%s/"' % repo.rstrip("/"), "global dash_nobrowser 1",
            "set more off", "set linesize 255"]
    for r in rows:
        i, base = r["id"], "%s/%s" % (out_dir, r["id"])
        for side, cmd in (("twoway", r["twoway"]),
                          ("dash", dash_run.with_saving(dash_command(r), base + ".html"))):
            out += ["clear", "capture graph drop _all", "capture quietly dash clear",
                    "capture noisily {"] + list(r["setup"]) + ["}",
                    'display "##BEGIN %s %s"' % (i, side),
                    "capture noisily %s" % cmd,
                    'display "##RC %s %s " _rc' % (i, side)]
            if side == "twoway":
                out += ['if _rc == 0 capture noisily graph export "%s-twoway.svg", as(svg) replace'
                        % base,
                        'if _rc == 0 capture noisily graph export "%s-twoway-big.png", '
                        'as(png) width(%d) replace' % (base, TWOWAY_PNG_W)]
    return "\n".join(out) + "\n"


def parse_log(text):
    """{(id, side): {"rc", "lines"}}: each command's output and return code,
    its echoed lines left out."""
    out, cur = {}, None
    for line in text.splitlines():
        m = re.match(r"^##BEGIN (\S+) (twoway|dash)\s*$", line)
        if m:
            cur = (m.group(1), m.group(2))
            out[cur] = {"rc": None, "lines": []}
            continue
        m = re.match(r"^##RC (\S+) (twoway|dash) (-?\d+)\s*$", line)
        if m:
            key = (m.group(1), m.group(2))
            if key in out:
                out[key]["rc"] = int(m.group(3))
            cur = None
            continue
        if cur is None or line.startswith((". ", "> ")) or line.strip() in ("", "."):
            continue
        if "dash: dashboard saved to " in line:
            continue
        out[cur]["lines"].append(line.rstrip())
    return out


def run_stata(rows, out_dir, timeout=1800):
    """Run the do-file in one Stata slot; the parsed log."""
    os.makedirs(out_dir, exist_ok=True)
    do = os.path.join(out_dir, "pairs.do")
    with open(do, "w", encoding="utf-8") as fh:
        fh.write(do_text(rows, out_dir))
    p = subprocess.Popen(SLOT_CMD + [out_dir, do], start_new_session=True)
    try:
        p.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        p.kill()
        raise RuntimeError("Stata ran past %d s" % timeout)
    with open(os.path.join(out_dir, "pairs.log"), encoding="utf-8", errors="replace") as fh:
        return parse_log(fh.read())


def twoway_size(out_dir, i):
    """(W, H) in px of twoway's graph from its SVG, or None."""
    from scripts.corpus import twoway_run
    path = os.path.join(out_dir, "%s-twoway.svg" % i)
    if not os.path.exists(path):
        return None
    s = twoway_run.svg_size(path)
    return (int(round(s[0] * dash_run.PX_PER_IN)), int(round(s[1] * dash_run.PX_PER_IN))) if s else None


def twoway_png(out_dir, i):
    """twoway's PNG at its SVG's size (<id>-twoway.png); its path or None."""
    from PIL import Image
    big = os.path.join(out_dir, "%s-twoway-big.png" % i)
    size = twoway_size(out_dir, i)
    if size is None or not os.path.exists(big):
        return None
    path = os.path.join(out_dir, "%s-twoway.png" % i)
    with Image.open(big) as im:
        im.convert("RGB").resize(size, Image.LANCZOS).save(path)
    os.remove(big)
    return path


# ---- the Chrome half --------------------------------------------------------

#: () => the sized target's box on the page {x, y, w, h}.
TARGET_BOX_JS = r"""() => {
  const m = window.__dashCorpusTarget || Bokeh.documents[0].roots()[0];
  const r = Bokeh.index.find_one(m).el.getBoundingClientRect();
  return {x: r.left + window.scrollX, y: r.top + window.scrollY, w: r.width, h: r.height};
}"""
#: () => the sized target's toolbar PNG (export('png')) as a data URL.
TARGET_PNG_JS = r"""() => {
  const m = window.__dashCorpusTarget || Bokeh.documents[0].roots()[0];
  return Bokeh.index.find_one(m).export("png").canvas.toDataURL("image/png");
}"""


def shoot(probe, html, w, h, kind):
    """The PNG bytes of dash's graph at w x h: the page's or its toolbar PNG's."""
    vw, vh = max(1200, w + 200), max(900, h + 300)
    probe.viewport(vw, vh)
    probe.navigate(html)
    probe.eval_async("(%s)()" % dash_run.LAYOUT_CLOCK_JS)
    probe.eval_async("(%s)(%d, %d)" % (dash_run.SIZE_JS, w, h))
    time.sleep(dash_run.SETTLE_S[0])
    probe.eval_async("(%s)(%d, %d)" % (dash_run.QUIET_JS, dash_run.QUIET_MS,
                                      dash_run.QUIET_MAX_S * 1000))
    if kind == "png":
        url = probe.eval_async("(%s)()" % TARGET_PNG_JS)
        return base64.b64decode(url.split(",", 1)[1])
    b = probe.eval_async("(%s)()" % TARGET_BOX_JS)
    # A capture beyond the viewport sizes the window to 1 x 1 px for a
    # moment; the page follows it (the width scale draws a legend's keys
    # 0 px wide) and the picture can be taken before it has drawn itself
    # again (BUGS.md, 10dec2026: a by() legend's key missing on some
    # runs).  The window holds the graph, so it is taken as it stands.
    beyond = b["x"] + b["w"] > vw or b["y"] + b["h"] > vh
    msg = probe._send("Page.captureScreenshot", {
        "format": "png", "captureBeyondViewport": beyond,
        "clip": {"x": b["x"], "y": b["y"], "width": b["w"], "height": b["h"], "scale": 1}})
    return base64.b64decode(msg["result"]["data"])


def run_chrome(rows, out_dir, parsed):
    """dash's image of every drawn row, at twoway's size: {id: path or error}."""
    out, probe = {}, None
    todo = [r for r in rows if r["kind"] != "text"
            and (parsed.get((r["id"], "dash")) or {}).get("rc") == 0
            and os.path.exists(os.path.join(out_dir, r["id"] + ".html"))]
    try:
        for r in todo:
            i = r["id"]
            size = twoway_size(out_dir, i) or (528, 384)
            html = os.path.join(out_dir, i + ".html")
            try:
                if probe is None:
                    probe = dash_run.CorpusProbe(html, timeout=120).__enter__()
                data = shoot(probe, html, size[0], size[1], r["kind"])
            except Exception as exc:  # noqa: BLE001 -- recorded per row
                out[i] = {"error": str(exc) or type(exc).__name__}
                continue
            path = os.path.join(out_dir, i + "-dash.png")
            with open(path, "wb") as fh:
                fh.write(data)
            out[i] = {"path": path}
    finally:
        if probe is not None:
            probe.__exit__(None, None, None)
    return out


# ---- measuring --------------------------------------------------------------

def key_mask(rgb, colour):
    """The pixels of rgb (H x W x 3) drawn in colour, its anti-aliased edge
    on a light ground included, a dark mix of it left out."""
    import numpy
    a = numpy.asarray(rgb, dtype=int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    if colour == "magenta":
        return (r - g > 60) & (b - g > 60) & (abs(r - b) < 70) & (numpy.maximum(r, b) > 150)
    if colour == "cyan":
        return (g - r > 60) & (b - r > 60) & (abs(g - b) < 70) & (numpy.maximum(g, b) > 150)
    if colour in COLOURS:
        # A scheme colour c over white at coverage t is 255 - t (255 - c):
        # the pixels whose channels agree on a t of a half or more.
        c = numpy.array(COLOURS[colour], dtype=float)
        use = [k for k in range(3) if 255 - c[k] > 40]
        t = numpy.stack([(255.0 - a[..., k]) / (255.0 - c[k]) for k in use])
        flat = numpy.ones(a.shape[:2], dtype=bool)
        for k in range(3):
            if k not in use:
                flat &= a[..., k] > 200
        return (t.min(axis=0) > 0.5) & (t.max(axis=0) - t.min(axis=0) < 0.2) \
            & (t.max(axis=0) < 1.15) & flat
    raise ValueError("no colour %r" % colour)


def ink_box(mask, floor=3):
    """[x0, y0, x1, y1] of the mask's pixels (x1, y1 past the last), or None
    under floor pixels."""
    import numpy
    ys, xs = numpy.nonzero(mask)
    if len(xs) < floor:
        return None
    return [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]


def stroke_width(mask):
    """About the mask's mean stroke width in px (4 times its pixels' mean
    distance to the background), or None for no ink."""
    import numpy
    from scipy.ndimage import distance_transform_edt
    if not mask.any():
        return None
    return round(float(4.0 * distance_transform_edt(mask)[mask].mean()), 2)


def measure(tw_mask, da_mask, size, how="box"):
    """One key's numbers: each side's box and ink, the moves in px and as
    shares, and D89's verdict ("seen" true when the difference can be seen)."""
    W, H = size
    bt, bd = ink_box(tw_mask), ink_box(da_mask)
    m = {"twoway_box": bt, "dash_box": bd, "twoway_ink": int(tw_mask.sum()),
         "dash_ink": int(da_mask.sum()), "measure": how}
    if how == "ink":
        m["twoway_width"], m["dash_width"] = stroke_width(tw_mask), stroke_width(da_mask)
    if bt is None or bd is None:
        there = bt or bd
        m["missing"] = "twoway" if bt is None else "dash"
        if there is None:
            m.update(seen=False, why="neither draws it")
        else:
            big = (there[2] - there[0]) > PX and (there[3] - there[1]) > PX
            m.update(seen=big, why="%s draws none; the other's is %d x %d px"
                     % (m["missing"], there[2] - there[0], there[3] - there[1]))
        return m
    edges = [bd[k] - bt[k] for k in range(4)]
    cx = ((bd[0] + bd[2]) - (bt[0] + bt[2])) / 2.0
    cy = ((bd[1] + bd[3]) - (bt[1] + bt[3])) / 2.0
    wt, ht, wd, hd = bt[2] - bt[0], bt[3] - bt[1], bd[2] - bd[0], bd[3] - bd[1]
    m.update(edges_px=edges, move_px=[round(cx, 1), round(cy, 1)],
             move_pct=[round(100.0 * abs(cx) / W, 2), round(100.0 * abs(cy) / H, 2)],
             size_px=[wd - wt, hd - ht],
             size_pct=[round(100.0 * abs(wd - wt) / max(wt, 1), 1),
                       round(100.0 * abs(hd - ht) / max(ht, 1), 1)])
    if how == "ink":
        r = m["dash_ink"] / float(max(m["twoway_ink"], 1))
        m["ink_ratio"] = round(r, 3)
        dw = (m["dash_width"] or 0) - (m["twoway_width"] or 0)
        m["width_px"] = round(dw, 2)
        small = abs(r - 1) * 100 <= SIZE_PCT or abs(dw) <= PX
        m.update(seen=not small, why="dash's ink is %.2f times twoway's, its stroke about %+.1f px"
                 % (r, dw))
        return m
    place = max(m["move_pct"])
    sz = max(m["size_pct"])
    worst = max(abs(e) for e in edges)
    small = worst <= PX or (place <= PLACE_PCT and sz <= SIZE_PCT)
    m.update(seen=not small,
             why="edges move up to %d px; the centre %.1f%% of the graph, the size %.1f%%"
             % (worst, place, sz))
    return m


def verdict(keys):
    """The pair's D89 verdict from its keys' numbers."""
    if not keys:
        return "no drawn difference"
    return "can be seen" if any(k["seen"] for k in keys) else "cannot be seen (D89)"


def text_diff(tw, da):
    """The two outputs' difference: return codes and the lines only one prints."""
    a, b = tw.get("lines") or [], da.get("lines") or []
    only_tw = [ln for ln in a if ln not in b]
    only_da = [ln for ln in b if ln not in a]
    return {"twoway_rc": tw.get("rc"), "dash_rc": da.get("rc"),
            "twoway_lines": len(a), "dash_lines": len(b),
            "only_twoway": only_tw, "only_dash": only_da,
            "same": tw.get("rc") == da.get("rc") and a == b}


# ---- the picture ------------------------------------------------------------

def _font(size=13):
    from PIL import ImageFont
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def text_panel(lines, size, head=None):
    """A white W x H image of the lines, wrapped to fit."""
    from PIL import Image, ImageDraw
    W, H = size
    im = Image.new("RGB", (W, H), "white")
    d, f = ImageDraw.Draw(im), _font(12)
    y = 6
    for ln in ([head] if head else []) + list(lines):
        for part in wrap(ln, max(10, (W - 12) // 7)):
            if y > H - 14:
                return im
            d.text((6, y), part, fill="black", font=f)
            y += 15
    return im


def wrap(line, n):
    """line cut into parts of at most n characters, at spaces where it can be."""
    out, s = [], str(line)
    while len(s) > n:
        k = s.rfind(" ", 0, n + 1)
        k = n if k <= 0 else k
        out.append(s[:k])
        s = s[k:].lstrip()
    out.append(s)
    return out


def overlay(tw, da):
    """twoway red, dash cyan, both black: the two images' luminance laid over."""
    import numpy
    from PIL import Image
    lt = numpy.asarray(tw.convert("L"), dtype=numpy.uint8)
    ld = numpy.asarray(da.convert("L").resize(tw.size), dtype=numpy.uint8)
    return Image.fromarray(numpy.dstack([ld, lt, lt]), "RGB")


def _box(d, b, colour):
    if b:
        d.rectangle([b[0] - 2, b[1] - 2, b[2] + 1, b[3] + 1], outline=colour, width=1)


def compose(row, tw_img, da_img, keys, notes, size):
    """The pair's picture: twoway, dash and (two images) their overlay side by
    side, each key's two boxes on each, the commands and numbers beneath."""
    from PIL import Image, ImageDraw
    W, H = size
    panels = [("Stata twoway", tw_img), ("dash", da_img)]
    if tw_img is not None and da_img is not None and row["kind"] != "text":
        panels.append(("overlay: red twoway only, cyan dash only", overlay(tw_img, da_img)))
    panels = [(t, im if im is not None else text_panel([], size)) for t, im in panels]
    pad, head = 12, 24
    foot = [row["title"], "twoway: " + row["twoway"], "dash:   " + dash_command(row)] + notes
    f = _font(13)
    width = pad + len(panels) * (W + pad)
    lines = [p for ln in foot for p in wrap(ln, max(20, (width - 2 * pad) // 7))]
    out = Image.new("RGB", (width, head + H + pad + 17 * len(lines) + pad), "white")
    d = ImageDraw.Draw(out)
    for n, (t, im) in enumerate(panels):
        x = pad + n * (W + pad)
        d.text((x, 5), t, fill="black", font=f)
        out.paste(im.convert("RGB").resize((W, H)) if im.size != (W, H) else im.convert("RGB"),
                  (x, head))
        sub = ImageDraw.Draw(out)
        for k in keys:
            for b, c in ((k.get("twoway_box"), TW_BOX), (k.get("dash_box"), DA_BOX)):
                if b:
                    _box(sub, [b[0] + x, b[1] + head, b[2] + x, b[3] + head], c)
        d.rectangle([x - 1, head - 1, x + W, head + H], outline=(200, 200, 200))
    y = head + H + pad
    for ln in lines:
        d.text((pad, y), ln, fill="black", font=f)
        y += 17
    return out


def key_notes(keys):
    """The footer's lines for each key's numbers."""
    out = []
    for k in keys:
        if k.get("missing"):
            out.append("%s: %s" % (k["name"], k["why"]))
            continue
        line = "%s (orange twoway %s, blue dash %s): %s" % (
            k["name"], k["twoway_box"], k["dash_box"], k["why"])
        out.append(line + (" -- can be seen" if k["seen"] else " -- cannot be seen (D89)"))
    return out


# ---- one run ----------------------------------------------------------------

def judge(row, out_dir, parsed, shots):
    """One row's result: its numbers, verdict and picture (<out>/<id>.png)."""
    import numpy
    from PIL import Image
    i = row["id"]
    tw = parsed.get((i, "twoway")) or {"rc": None, "lines": []}
    da = parsed.get((i, "dash")) or {"rc": None, "lines": []}
    size = twoway_size(out_dir, i) or (528, 384)
    res = {"id": i, "title": row["title"], "kind": row["kind"], "size": list(size),
           "twoway": {"rc": tw["rc"], "lines": tw["lines"]},
           "dash": {"rc": da["rc"], "lines": da["lines"]}, "keys": []}
    tw_path = os.path.join(out_dir, "%s-twoway.png" % i)
    if not os.path.exists(tw_path):
        tw_path = twoway_png(out_dir, i)
    shot = shots.get(i) or {}
    if shot.get("error"):
        res["dash"]["error"] = shot["error"]
    tw_img = Image.open(tw_path).convert("RGB") if tw_path and row["kind"] != "text" else None
    da_img = Image.open(shot["path"]).convert("RGB") if shot.get("path") else None
    notes = []
    if row["kind"] == "text" or tw_img is None or da_img is None:
        t = text_diff(tw, da)
        res["text"] = t
        if tw_img is None:
            tw_img = text_panel(tw["lines"] + ["r(%s)" % tw["rc"]], size, "twoway prints:")
        if da_img is None:
            da_img = text_panel(da["lines"] + ["r(%s)" % da["rc"]], size, "dash prints:")
        notes.append("return codes: twoway r(%s), dash r(%s); lines printed: twoway %d, dash %d"
                     % (t["twoway_rc"], t["dash_rc"], t["twoway_lines"], t["dash_lines"]))
        for ln in t["only_twoway"]:
            notes.append("only twoway: " + ln)
        for ln in t["only_dash"]:
            notes.append("only dash:   " + ln)
        res["verdict"] = ("no difference" if t["same"] else
                          "refused on one side" if (t["twoway_rc"] == 0) != (t["dash_rc"] == 0)
                          else "no drawn difference")
    else:
        if da_img.size != tw_img.size:
            res["dash"]["size"] = list(da_img.size)
            da_img = da_img.resize(tw_img.size)
        a, b = numpy.asarray(tw_img), numpy.asarray(da_img)
        for k in row["keys"]:
            m = measure(key_mask(a, k["colour"]), key_mask(b, k["colour"]), size,
                        k.get("measure", "box"))
            m["name"] = k["name"]
            res["keys"].append(m)
        notes += key_notes(res["keys"])
        res["verdict"] = verdict(res["keys"])
    notes.append("verdict: " + res["verdict"])
    compose(row, tw_img, da_img, res["keys"], notes, size).save(os.path.join(out_dir, i + ".png"))
    res["picture"] = i + ".png"
    return res


def report_md(results):
    """pairs.md: one line a pair."""
    out = ["# twoway against dash, measured", "",
           "| pair | entry | measured | verdict |", "|---|---|---|---|"]
    for r in results:
        if r.get("keys"):
            what = "; ".join(k["name"] + ": " + k["why"] for k in r["keys"])
        else:
            t = r.get("text") or {}
            what = "r(%s) against r(%s); %d against %d lines" % (
                t.get("twoway_rc"), t.get("dash_rc"), t.get("twoway_lines", 0),
                t.get("dash_lines", 0))
        out.append("| [%s](%s) | %s | %s | %s |" % (r["id"], r["picture"],
                                                   r["title"].replace("|", "/"),
                                                   what.replace("|", "/"), r["verdict"]))
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--spec", default=os.path.join(REPO, "scripts", "corpus", "bug_pairs.jsonl"))
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", default=None)
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--stata-only", action="store_true")
    g.add_argument("--chrome-only", action="store_true")
    g.add_argument("--measure-only", action="store_true")
    a = ap.parse_args(argv)
    out_dir = os.path.abspath(a.out)
    rows = read_spec(a.spec)
    if a.only:
        want = set(a.only.split(","))
        rows = [r for r in rows if r["id"] in want]
    log = os.path.join(out_dir, "pairs.log")
    if not (a.chrome_only or a.measure_only):
        run_stata(rows, out_dir)
        for r in rows:
            twoway_png(out_dir, r["id"])
        if a.stata_only:
            return 0
    with open(log, encoding="utf-8", errors="replace") as fh:
        parsed = parse_log(fh.read())
    shots_path = os.path.join(out_dir, "shots.json")
    if not a.measure_only:
        shots = run_chrome(rows, out_dir, parsed)
        with open(shots_path, "w", encoding="utf-8") as fh:
            json.dump(shots, fh, indent=1)
        if a.chrome_only:
            return 0
    with open(shots_path, encoding="utf-8") as fh:
        shots = json.load(fh)
    results = [judge(r, out_dir, parsed, shots) for r in rows]
    with open(os.path.join(out_dir, "pairs.json"), "w", encoding="utf-8") as fh:
        json.dump(results, fh, indent=1)
    with open(os.path.join(out_dir, "pairs.md"), "w", encoding="utf-8") as fh:
        fh.write(report_md(results))
    for r in results:
        print("%-22s %s" % (r["id"], r["verdict"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
