"""What Stata draws for graph bar, box, dot, pie and matrix under each
shipped scheme (WP-53 T-53.10, SC-1): the fills, outlines, line widths
and marker sizes read from Stata's own SVG, beside the p# colours of
test/fixtures/scheme_truth.json and the intensity that explains each fill.

    /Users/billy/anaconda3/bin/python scripts/extract_family_scheme_chain.py do <folder>
        writes <folder>/chain.do; run it there with scripts/stata_slot.sh
    /Users/billy/anaconda3/bin/python scripts/extract_family_scheme_chain.py read <folder>
        reads <folder>/<scheme>-<family>.svg and writes
        test/fixtures/family_scheme_chain_truth.json

Run from the repository's root.
"""
import collections, glob, json, os, re, sys
sys.path.insert(0, "scripts")
import svg_truth as st

FAMILIES = (("bar", "graph bar price mpg weight length, over(foreign)"),
            ("box", "graph box price mpg weight length, over(foreign)"),
            ("dot", "graph dot price mpg weight length, over(foreign)"),
            ("pie", "graph pie price mpg weight length,"),
            ("matrix", "graph matrix price mpg,"))
OUT = "test/fixtures/family_scheme_chain_truth.json"


def write_do(folder):
    names = sorted(os.path.basename(p)[5:-7] for p in glob.glob("dash-*.scheme"))
    lines = ["global dash_nobrowser 1", "set graphics off", "sysuse auto, clear"]
    for name in names:
        for fam, cmd in FAMILIES:
            lines.append("capture noisily %s scheme(%s)" % (cmd, name))
            lines.append('display "##CHAIN %s %s " _rc' % (name, fam))
            lines.append('capture graph export "%s/%s-%s.svg", replace'
                         % (folder, name, fam))
    open(os.path.join(folder, "chain.do"), "w").write("\n".join(lines) + "\n")
    print("wrote", os.path.join(folder, "chain.do"), len(names), "schemes")


CIRC = re.compile(r'<circle cx="([-0-9.]+)" cy="([-0-9.]+)" r="([-0-9.]+)" style="([^"]*)"')
PATH = re.compile(r'<path d="M[^"]*A[^"]*" style="([^"]*)"')

def style(s):
    return dict(p.split(":", 1) for p in s.split(";") if ":" in p)

def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))

def implied(base, drawn):
    """The intensity f with drawn = white + f*(base - white), if one fits."""
    b, d = rgb(base), rgb(drawn)
    fs = [(255 - dc) / (255 - bc) for bc, dc in zip(b, d) if bc != 255]
    if not fs:
        return None
    f = sum(fs) / len(fs)
    back = tuple(int(255 - f * (255 - bc) + 0.5) for bc in b)
    return round(f, 3) if max(abs(x - y) for x, y in zip(back, d)) <= 1 else None

def inside(pr, r):
    return (r["x"] >= pr["left"] - 1 and r["x"] + r["w"] <= pr["right"] + 1
            and r["y"] >= pr["top"] - 1 and r["y"] + r["h"] <= pr["bottom"] + 1)

def first_seen(seq):
    out = []
    for v in seq:
        if v not in out:
            out.append(v)
    return out

def read(T):
    truth = json.load(open("test/fixtures/scheme_truth.json"))
    doc = {}
    for name in sorted(set(os.path.basename(p).rsplit("-", 1)[0] for p in glob.glob(T + "/*.svg"))):
        e = truth.get(name, {})
        row = {"p_colors": (e.get("p_colors") or [])[:4],
               "p_bar_colors": (e.get("p_bar_colors") or [])[:4],
               "p_bar_intensity": [i.get("pct") for i in (e.get("p_bar_intensity") or [])[:1]]}
        for fam in ("bar", "box", "dot", "pie", "matrix"):
            p = "%s/%s-%s.svg" % (T, name, fam)
            if not os.path.exists(p):
                row[fam] = None
                continue
            text = open(p, encoding="utf-8").read()
            rects, lines = st.svg_rects(p), st.svg_lines(p)
            pr = st.svg_plotregion(p)
            if fam in ("bar", "box"):
                # a series' rect is written twice: fill, then outline
                fills, outl = [], []
                for a, b in zip(rects, rects[1:]):
                    if (a["fill"] not in (None, "none") and b["fill"] in (None, "none")
                            and b["stroke"] not in (None, "none")
                            and abs(a["x"] - b["x"]) < 12 and 1 < a["w"] < 1000 and a["fill"] != "#ffffff"):
                        fills.append(a["fill"])
                        outl.append((b["stroke"], b["stroke_width"]))
                row[fam] = {"fills": first_seen(fills)[:4], "outline": first_seen(outl)[:4]}
                if fam == "box":
                    ser = lines["h"] + lines["v"]
                    cnt = collections.Counter((l["stroke"], l["width"]) for l in ser)
                    row[fam]["lines"] = [[k[0], k[1], n] for k, n in cnt.most_common(8)]
                    row[fam]["outside"] = first_seen(
                        (style(m.group(4)).get("fill", "").lower(), float(m.group(3)))
                        for m in CIRC.finditer(text) if style(m.group(4)).get("fill", "none") != "none")[:4]
            elif fam == "dot":
                circ = [(style(m.group(4)).get("fill", "").lower(), float(m.group(3)))
                        for m in CIRC.finditer(text) if style(m.group(4)).get("fill", "none") != "none"]
                cnt = collections.Counter(circ)
                row[fam] = {"circles": [[k[0], k[1], n] for k, n in cnt.most_common(6)]}
            elif fam == "pie":
                fills, strokes = [], []
                for m in PATH.finditer(text):
                    s = style(m.group(1))
                    if s.get("fill", "none") != "none":
                        fills.append(s["fill"].lower())
                    elif s.get("stroke", "none") != "none":
                        strokes.append((s["stroke"].lower(), float(s.get("stroke-width", 0))))
                row[fam] = {"fills": first_seen(fills), "line": first_seen(strokes)}
            else:
                circ = [(style(m.group(4)).get("fill", "none").lower(), style(m.group(4)).get("stroke", "none").lower(),
                         float(m.group(3))) for m in CIRC.finditer(text)]
                cnt = collections.Counter(circ)
                texts = st.svg_texts(p)
                cells = [r for r in rects if r["stroke"] not in (None, "none") and r["fill"] not in (None, "none")
                         and r["w"] < 3000]
                row[fam] = {"circles": [[k[0], k[1], k[2], n] for k, n in cnt.most_common(3)],
                            "label_size": sorted(set(t["size"] for t in texts), reverse=True)[:2],
                            "label_fill": first_seen(t["fill"] for t in texts)[:2],
                            "cell": first_seen((r["fill"], r["stroke"], r["stroke_width"]) for r in cells)[:2]}
        # what today's fixture explains
        for fam in ("bar", "box", "pie"):
            if row.get(fam) and row[fam]["fills"]:
                drawn = row[fam]["fills"]
                for base_key in ("p_bar_colors", "p_colors"):
                    base = row[base_key]
                    if len(base) >= len(drawn) and all(b and re.match(r"^#[0-9a-f]{6}$", b) for b in base[:len(drawn)]):
                        f = [implied(b, d) for b, d in zip(base, drawn)]
                        row[fam]["intensity_over_" + base_key] = f
        doc[name] = row
    json.dump(doc, open(OUT, "w"), indent=1, sort_keys=True)
    print("wrote", OUT, len(doc), "schemes")


if __name__ == "__main__":
    folder = os.path.abspath(sys.argv[2])
    write_do(folder) if sys.argv[1] == "do" else read(folder)
