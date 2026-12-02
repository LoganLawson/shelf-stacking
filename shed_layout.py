#!/usr/bin/env python3
"""Shed shelving layout generator (first cut).

Reads config.json, generates several candidate shelving layouts for a
rectangular shed, counts boxes and the parts to order, and writes:
  out/report.html   - floor plans, bay elevation, comparison + order lists
  out/summary.json  - the same numbers, machine-readable

Pure standard library. Run:  python3 shed_layout.py [config.json]
Coordinates: x along the shed length from the door wall (x=0), y across.
"""
import itertools, json, math, os, sys, html

HERE = os.path.dirname(os.path.abspath(__file__))
cfg = json.load(open(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "config.json")))
S, B, SH, R = cfg["shed"], cfg["box"], cfg["shelving"], cfg["rules"]
L, W, H = S["length_mm"], S["width_mm"], S["height_mm"]
D, POST, GAP = SH["depth_mm"], SH["post_width_mm"], R["wall_gap_mm"]
B2B, DC, AMIN, APREF = SH["back_to_back_gap_mm"], R["door_clear_mm"], R["min_aisle_mm"], R["preferred_aisle_mm"]
PRIMARY = SH["primary_shelf_width_mm"]
WIDTHS = [PRIMARY] + [w for w in SH["other_shelf_widths_mm"] if w != PRIMARY]

# ---------- vertical: how many shelf levels fit in one bay ----------
PITCH = B["height_mm"] + SH["lift_clearance_mm"] + SH["beam_depth_mm"]
top_shelf_max = min(SH["upright_height_mm"] - SH["beam_depth_mm"],
                    H - R["ceiling_clear_mm"] - B["height_mm"])
LEVELS = 1 + int((top_shelf_max - SH["bottom_shelf_mm"]) // PITCH)
SHELF_HEIGHTS = [SH["bottom_shelf_mm"] + i * PITCH for i in range(LEVELS)]
assert B["depth_mm"] <= D, "box deeper than shelf: change orientation logic"

def per_shelf(w):  # boxes standing upright, spines to the aisle
    return int((w - SH["box_side_clearance_mm"]) // B["width_mm"])

def run_len(bays):
    return sum(bays) + (len(bays) + 1) * POST if bays else 0

def fit(avail, mix=False):
    """Bays for a run of length `avail`. Primary width only, or best mix."""
    if not mix:
        n = max(0, int((avail - POST) // (PRIMARY + POST)))
        return [PRIMARY] * n
    best, best_key = [], None
    caps = [int(avail // (w + POST)) for w in WIDTHS]
    for counts in itertools.product(*[range(c + 1) for c in caps]):
        bays = [w for w, c in zip(WIDTHS, counts) for _ in range(c)]
        if run_len(bays) > avail:
            continue
        key = (sum(map(per_shelf, bays)), counts[0], -len(bays))
        if best_key is None or key > best_key:
            best, best_key = bays, key
    return best

# ---------- runs ----------
def run(x0, y0, along, face, bays):
    """along: 'x' or 'y'. face: side the boxes are taken from ('+y','-y','+x','-x')."""
    return dict(x0=x0, y0=y0, along=along, face=face, bays=bays)

def rect(r):
    ln = run_len(r["bays"])
    return (r["x0"], r["y0"], ln, D) if r["along"] == "x" else (r["x0"], r["y0"], D, ln)

# ---------- layout families ----------
def lay_three_runs(island_short=0, door_clear=DC, mix=False):
    avail = L - GAP - door_clear
    bays = fit(avail, mix)
    isl = bays[:max(1, len(bays) - island_short)] if island_short else bays
    x_wall, x_isl = L - GAP - run_len(bays), L - GAP - run_len(isl)
    aisle = (W - 2 * GAP - 4 * D - B2B) / 2
    yi = GAP + D + aisle
    runs = [run(x_wall, GAP, "x", "+y", bays),
            run(x_isl, yi, "x", "-y", isl), run(x_isl, yi + D + B2B, "x", "+y", isl),
            run(x_wall, W - GAP - D, "x", "-y", bays)]
    zones = [(0, 0, x_wall, W)]
    if island_short:
        zones.append((x_wall, yi, x_isl - x_wall, 2 * D + B2B))
    aisles = [(x_wall, GAP + D, L - GAP - x_wall, aisle), (x_wall, yi + 2 * D + B2B, L - GAP - x_wall, aisle)]
    return runs, zones, aisles

def lay_walls(back_run=False):
    end = L - GAP - (D if back_run else 0)
    bays = fit(end - DC)
    x0 = end - run_len(bays)
    runs = [run(x0, GAP, "x", "+y", bays), run(x0, W - GAP - D, "x", "-y", bays)]
    mid = W - 2 * GAP - 2 * D
    eq_w = max(0, mid - 2 * AMIN)
    if back_run:
        bb = fit(mid)
        span = run_len(bb)
        runs.append(run(L - GAP - D, GAP + D + (mid - span) / 2, "y", "-x", bb))
    zones = [(0, 0, x0, W), (x0, GAP + D + AMIN, end - x0 - (AMIN if back_run else 0), eq_w)]
    aisles = [(x0, GAP + D, end - x0, AMIN), (x0, W - GAP - D - AMIN, end - x0, AMIN)]
    return runs, zones, aisles

def lay_wall_island_strip():
    bays = fit(L - GAP - DC)
    x0 = L - GAP - run_len(bays)
    yi = GAP + D + APREF
    runs = [run(x0, GAP, "x", "+y", bays), run(x0, yi, "x", "-y", bays), run(x0, yi + D + B2B, "x", "+y", bays)]
    right = W - GAP - (yi + 2 * D + B2B)
    zones = [(0, 0, x0, W), (x0, yi + 2 * D + B2B + AMIN, L - GAP - x0, right - AMIN)]
    aisles = [(x0, GAP + D, L - GAP - x0, APREF), (x0, yi + 2 * D + B2B, L - GAP - x0, AMIN)]
    return runs, zones, aisles

def lay_cross_rows():
    bays = fit(W - 2 * GAP - AMIN)
    span, y0 = run_len(bays), W - GAP - run_len(bays)
    runs, aisles, x = [run(L - GAP - D, y0, "y", "-x", bays)], [], L - GAP - D
    while x - AMIN - (2 * D + B2B) >= DC:
        aisles.append((x - AMIN, y0, AMIN, span))
        x -= AMIN + 2 * D + B2B
        runs += [run(x + D + B2B, y0, "y", "+x", bays), run(x, y0, "y", "-x", bays)]
    zones = [(0, 0, x, W)]
    aisles.append((x, GAP, L - GAP - x, y0 - GAP))
    return runs, zones, aisles

LAYOUTS = [
    ("three", "Three runs, full length", "Shelving on both long walls plus a back-to-back island down the middle. Most boxes using only 1000 shelves. Equipment only fits in the strip by the door.", lay_three_runs()),
    ("three-short", "Three runs, short island", "Same as the three-run layout, but the island stops two bays early to leave a parking bay for equipment by the door.", lay_three_runs(island_short=2)),
    ("wall-island", "Wall run, island, open strip", "One wall run and the island, with a clear strip along the other long wall for tall or bulky equipment.", lay_wall_island_strip()),
    ("walls", "Two wall runs, open middle", "Shelving on both long walls only. Wide middle for equipment, and the easiest to work in.", lay_walls()),
    ("u", "U-shape", "Both long walls plus a short run across the back wall. Middle stays open for equipment.", lay_walls(back_run=True)),
    ("rows", "Cross rows, side aisle", "Library-style rows across the width, reached from an aisle down one side. Included for comparison: it wastes floor on aisles.", lay_cross_rows()),
    ("max", "Three runs to the door, mixed widths", "Upper bound: assumes a full-width roller door so runs can go right to the front, with offcut widths topping up each run. No equipment room.", lay_three_runs(door_clear=0, mix=True)),
]

# ---------- metrics + order list ----------
def metrics(runs, zones, aisles):
    allbays = [w for r in runs for w in r["bays"]]
    order = {"upright_frames": sum(len(r["bays"]) + 1 for r in runs if r["bays"]),
             "shelves": {str(w): allbays.count(w) * LEVELS for w in WIDTHS if allbays.count(w)},
             "cross_brace_sets": sum(math.ceil(len(r["bays"]) / SH["brace_every_n_bays"]) for r in runs if r["bays"])}
    return dict(boxes=sum(per_shelf(w) for w in allbays) * LEVELS, bays=len(allbays), run_count=len(runs),
                order=order, equipment_m2=round(sum(z[2] * z[3] for z in zones) / 1e6, 1),
                narrowest_aisle_mm=int(min(min(a[2], a[3]) for a in aisles)) if aisles else None)

results = []
for key, name, blurb, (runs, zones, aisles) in LAYOUTS:
    results.append(dict(key=key, name=name, blurb=blurb, runs=runs, zones=zones, aisles=aisles, **metrics(runs, zones, aisles)))

# ---------- drawing ----------
def plan_svg(res):
    m = 160
    out = [f'<svg viewBox="{-m} {-m} {L + 2 * m} {W + 2 * m}" role="img" aria-label="Floor plan: {html.escape(res["name"])}">',
           f'<rect class="floor" x="0" y="0" width="{L}" height="{W}"/>']
    for x, y, w, h in res["zones"]:
        if w > 50 and h > 50:
            out.append(f'<rect class="zone" x="{x}" y="{y}" width="{w}" height="{h}"/>')
    for x, y, w, h in res["aisles"]:
        cx, cy, val = x + w / 2, y + h / 2, int(min(w, h))
        rot = f' transform="rotate(-90 {cx} {cy})"' if h > w else ""
        out.append(f'<text class="dim" x="{cx}" y="{cy}"{rot} dy="0.35em">{val} aisle</text>')
    for r in res["runs"]:
        x, y, w, h = rect(r)
        out.append(f'<rect class="run" x="{x}" y="{y}" width="{w}" height="{h}"/>')
        pos = 0
        for i in range(len(r["bays"]) + 1):
            px, py = (x + pos, y) if r["along"] == "x" else (x, y + pos)
            pw, ph = (POST, D) if r["along"] == "x" else (D, POST)
            out.append(f'<rect class="post" x="{px}" y="{py}" width="{pw}" height="{ph}"/>')
            if i < len(r["bays"]):
                bw, n = r["bays"][i], per_shelf(r["bays"][i])
                start = pos + POST + (bw - n * B["width_mm"]) / 2
                for k in range(n):
                    o = start + k * B["width_mm"]
                    if r["along"] == "x":
                        by = y + (D - B["depth_mm"] if r["face"] == "+y" else 0)
                        out.append(f'<rect class="box" x="{x + o + 6}" y="{by}" width="{B["width_mm"] - 12}" height="{B["depth_mm"]}"/>')
                    else:
                        bx = x + (D - B["depth_mm"] if r["face"] == "+x" else 0)
                        out.append(f'<rect class="box" x="{bx}" y="{y + o + 6}" width="{B["depth_mm"]}" height="{B["width_mm"] - 12}"/>')
                pos += POST + bw
    out.append(f'<rect class="wall" x="0" y="0" width="{L}" height="{W}"/>')
    out.append(f'<line class="door" x1="-40" y1="80" x2="-40" y2="{W - 80}"/>')
    out.append(f'<text class="lbl" x="{-95}" y="{W / 2}" transform="rotate(-90 -95 {W / 2})">Door end</text>')
    out.append('</svg>')
    return "".join(out)

def elevation_svg():
    bw = PRIMARY + 2 * POST
    m, top = 260, max(H, SH["upright_height_mm"])
    o = [f'<svg viewBox="{-m} {-120} {bw + m + 1000} {top + 260}" role="img" aria-label="One bay, front view">']
    fy = lambda z: top - z
    o.append(f'<line class="ceil" x1="{-m + 20}" y1="{fy(H)}" x2="{bw + 900}" y2="{fy(H)}"/><text class="lbl" x="{bw + 60}" y="{fy(H) - 30}">Ceiling {H}</text>')
    o.append(f'<line class="wallln" x1="{-m + 20}" y1="{fy(0)}" x2="{bw + 900}" y2="{fy(0)}"/>')
    for px in (0, bw - POST):
        o.append(f'<rect class="post" x="{px}" y="{fy(SH["upright_height_mm"])}" width="{POST}" height="{SH["upright_height_mm"]}"/>')
    n = per_shelf(PRIMARY)
    for z in SHELF_HEIGHTS:
        o.append(f'<rect class="beam" x="{POST}" y="{fy(z)}" width="{PRIMARY}" height="{SH["beam_depth_mm"]}"/>')
        start = POST + (PRIMARY - n * B["width_mm"]) / 2
        for k in range(n):
            o.append(f'<rect class="box" x="{start + k * B["width_mm"] + 5}" y="{fy(z) - B["height_mm"]}" width="{B["width_mm"] - 10}" height="{B["height_mm"]}"/>')
        o.append(f'<text class="lbl" x="{-30}" y="{fy(z) - 120}" text-anchor="end">{z}</text>')
    o.append(f'<text class="lbl" x="{bw + 60}" y="{fy(SH["upright_height_mm"]) + 110}">Upright {SH["upright_height_mm"]}</text>')
    o.append(f'<text class="lbl" x="{bw + 60}" y="{fy(SHELF_HEIGHTS[-1]) - 160}">{LEVELS} levels × {n} boxes</text>')
    o.append(f'<text class="lbl" x="{bw + 60}" y="{fy(SHELF_HEIGHTS[-1]) - 40}">= {LEVELS * n} per {PRIMARY} bay</text>')
    o.append('</svg>')
    return "".join(o)

# ---------- report ----------
def order_rows(o):
    rows = [f'<tr><td>Upright frames {SH["upright_height_mm"]} × {D}</td><td>{o["upright_frames"]}</td></tr>']
    rows += [f'<tr><td>Shelves {w} × {D}</td><td>{c}</td></tr>' for w, c in o["shelves"].items()]
    rows.append(f'<tr><td>Cross-brace sets</td><td>{o["cross_brace_sets"]}</td></tr>')
    return "".join(rows)

ranked = sorted(results, key=lambda r: -r["boxes"])
best = ranked[0]
practical = max((r for r in results if r["equipment_m2"] >= 3), key=lambda r: r["boxes"], default=best)
cards = []
for r in ranked:
    tags = []
    if r is best: tags.append("Most boxes")
    if r is practical and r is not best: tags.append("Most boxes with equipment room")
    tag = "".join(f'<span class="tag">{t}</span>' for t in tags)
    cards.append(f'''<article class="card"><header><h3>{html.escape(r["name"])}</h3>{tag}</header>
<div class="big"><b>{r["boxes"]}</b> boxes <span>{r["bays"]} bays · {r["equipment_m2"]} m² clear · aisle {r["narrowest_aisle_mm"]}</span></div>
<div class="plan">{plan_svg(r)}</div><p>{html.escape(r["blurb"])}</p>
<table class="order"><tbody>{order_rows(r["order"])}</tbody></table></article>''')

table = "".join(f'<tr><td>{html.escape(r["name"])}</td><td>{r["boxes"]}</td><td>{r["order"]["upright_frames"]}</td><td>{sum(r["order"]["shelves"].values())}</td><td>{r["order"]["cross_brace_sets"]}</td><td>{r["equipment_m2"]}</td></tr>' for r in ranked)

css = open(os.path.join(HERE, "report.css")).read()
page = f'''<title>Shed Shelving Layouts</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Source+Serif+4:opsz,wght@8..60,600&family=Inter:wght@400;600&display=swap" rel="stylesheet">
<style>{css}</style>
<header class="band top"><div class="wrap">
<p class="kicker">First cut · {L / 1000:g} × {W / 1000:g} m shed · {B["width_mm"]}×{B["depth_mm"]}×{B["height_mm"]} boxes</p>
<h1>{best["boxes"]} boxes at most; about {practical["boxes"]} if you keep room for equipment</h1>
<p class="lede">{len(results)} layouts of {D}-deep shelving on {SH["upright_height_mm"]} uprights, mostly {PRIMARY} shelves. Each bay holds {LEVELS} shelf levels of {per_shelf(PRIMARY)} boxes. Every number below comes from <code>shed_layout.py</code> and <code>config.json</code>; the assumptions are listed at the bottom.</p>
</div></header>
<section class="band"><div class="wrap">
<h2>Compare</h2>
<div class="scroll"><table class="cmp"><thead><tr><th>Layout</th><th>Boxes</th><th>Uprights</th><th>Shelves</th><th>Braces</th><th>Clear m²</th></tr></thead><tbody>{table}</tbody></table></div>
<div class="legend"><span><i class="k box"></i>Box (top view)</span><span><i class="k run"></i>Shelving</span><span><i class="k zone"></i>Clear floor / equipment</span><span><i class="k door"></i>Door end</span></div>
<div class="grid">{"".join(cards)}</div>
</div></section>
<section class="band alt"><div class="wrap two">
<div><h2>One {PRIMARY} bay, front view</h2><div class="elev">{elevation_svg()}</div></div>
<div><h2>Assumptions to check</h2><ul>
<li>Door is on a {W / 1000:g} m end wall. A {DC} mm strip inside it is kept clear, except in the last layout.</li>
<li>Boxes stand upright like books, {per_shelf(PRIMARY)} per {PRIMARY} shelf, with {SH["lift_clearance_mm"]} mm above each box to lift it out.</li>
<li>The shelf width is the clear opening between posts; posts are {POST} mm wide. Shelf beams are {SH["beam_depth_mm"]} mm deep.</li>
<li>"Upright" means one {D}-deep frame (two posts). A run of n bays needs n + 1 frames. Back-to-back runs each have their own frames, {B2B} mm apart.</li>
<li>One cross-brace set per {SH["brace_every_n_bays"]} bays in each run, rounded up.</li>
<li>Aisles are at least {AMIN} mm. Walls are taken as square, with {GAP} mm left behind each run.</li>
<li>The top shelf sits at {SHELF_HEIGHTS[-1]} mm, so pulling those boxes needs a step stool. A 6th level would hit the ceiling.</li>
</ul></div></div></section>
<footer class="band"><div class="wrap"><p>Regenerate: <code>python3 shed_layout.py config.json</code> writes <code>out/report.html</code> and <code>out/summary.json</code>. See README.md for the handover.</p></div></footer>
'''
os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
open(os.path.join(HERE, "out", "report.html"), "w").write(page)
summary = dict(levels_per_bay=LEVELS, shelf_heights_mm=SHELF_HEIGHTS, boxes_per_shelf={w: per_shelf(w) for w in WIDTHS},
               layouts=[{k: r[k] for k in ("key", "name", "boxes", "bays", "run_count", "order", "equipment_m2", "narrowest_aisle_mm")} for r in ranked])
json.dump(summary, open(os.path.join(HERE, "out", "summary.json"), "w"), indent=2)
for r in ranked:
    print(f'{r["boxes"]:5d} boxes  {r["bays"]:3d} bays  {r["order"]["upright_frames"]:3d} frames  '
          f'{sum(r["order"]["shelves"].values()):4d} shelves  {r["order"]["cross_brace_sets"]:3d} braces  '
          f'{r["equipment_m2"]:5.1f} m2  aisle {r["narrowest_aisle_mm"]}  {r["name"]}')
