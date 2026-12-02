# shelf-stacking

A small, dependency-free Python tool that works out how to fit as many archive (filing) boxes as
possible into a storage shed on steel shelving, while keeping every box reachable and leaving room
for equipment. It produces several candidate floor plans, a box count for each, and the order list
(upright frames, shelves, cross braces) for each one.

Think of it like the parking-layout tools in Civil 3D: try a set of layout patterns, score each,
and let a person pick the one that is most practical, not just the densest.

This is a **first cut**. The geometry and counting work; many real-world details still need
confirming before anyone orders steel. See [Open questions](#open-questions-to-settle-before-ordering).

---

## Contents
1. [Quick start](#quick-start)
2. [The brief](#the-brief)
3. [First-cut results](#first-cut-results)
4. [How it works](#how-it-works)
5. [Repository layout](#repository-layout)
6. [Configuration reference](#configuration-reference)
7. [Outputs](#outputs)
8. [Layout families](#layout-families)
9. [Assumptions](#assumptions)
10. [Open questions to settle before ordering](#open-questions-to-settle-before-ordering)
11. [Extending the tool](#extending-the-tool)
12. [Checking it still works](#checking-it-still-works)
13. [Known limitations and next steps](#known-limitations-and-next-steps)
14. [Notes for AI agents picking this up](#notes-for-ai-agents-picking-this-up)

---

## Quick start

Requirements: Python 3.8 or newer. No packages to install.

```bash
git clone https://github.com/LoganLawson/shelf-stacking
cd shelf-stacking
python3 shed_layout.py            # uses config.json next to the script
python3 shed_layout.py my.json    # or point it at another config
```

It prints a ranked table to the terminal and writes:

- `out/report.html`: open in any browser. It shows the floor plans, a comparison table, the order
  list per layout, a front view of one bay, and the assumptions.
- `out/summary.json`: the same numbers in machine-readable form.

To try a change, edit `config.json` (for example `door_clear_mm` or `min_aisle_mm`), re-run the
script and refresh the report.

---

## The brief

What the owner told us. Anything not listed here is an assumption (see [Assumptions](#assumptions)).

| Item | Value |
|---|---|
| Shed (storage unit) | 7 m long × 3 m wide × 2.5 m high |
| Door | Probably on one of the 3 m end walls; **not confirmed** |
| Boxes | 169 W × 250 D × 381 H mm. Designed to stand upright like a book on a shelf (169 mm spine facing out). Can go in any orientation. |
| Shelving | Boltless-style steel shelving. Upright frames 2400 mm high, in 292 mm or 457 mm depth. Shelves 600, 800, 1000 or 1200 mm wide. |
| Supplier stock | Plenty of 2400 × 292 uprights, and probably most stock in 1000 shelves, so a deal is likely on those |
| Bracing | Cross braces recommended on every second bay |
| Equipment | Some floor must stay free for equipment storage. Amount and shape unknown. |
| Goal | A rough total box count, a few floor plan options (5–10) to choose from, and how many uprights, shelves and braces to order |

---

## First-cut results

From the default `config.json`. Ranked by box count.

| Layout | Boxes | Bays | Upright frames | Shelves | Brace sets | Clear floor | Narrowest aisle |
|---|---|---|---|---|---|---|---|
| Three runs to the door, mixed widths *(upper bound)* | 660 | 28 | 32 | 140 (120 × 1000, 20 × 600) | 16 | 0.4 m² | 871 mm |
| Three runs, full length | 600 | 24 | 28 | 120 × 1000 | 12 | 2.3 m² | 871 mm |
| **Three runs, short island** *(first-cut pick)* | **500** | **20** | **24** | **100 × 1000** | **10** | **3.6 m²** | **871 mm** |
| Wall run, island, open strip | 450 | 18 | 21 | 90 × 1000 | 9 | 4.4 m² | 800 mm |
| Cross rows, side aisle *(comparison only)* | 450 | 18 | 27 | 90 × 1000 | 9 | 2.9 m² | 800 mm |
| Two wall runs, open middle | 300 | 12 | 14 | 60 × 1000 | 6 | 7.1 m² | 800 mm |
| U-shape | 300 | 12 | 15 | 60 × 1000 | 7 | 7.9 m² | 800 mm |

**Key facts behind these numbers**

- Each 1000 mm bay holds **5 shelf levels × 5 boxes = 25 boxes**.
- The shed is 3 m wide, which fits exactly **three rows** of 292 mm shelving: one along each long
  wall and a back-to-back pair down the middle, leaving two aisles of about 870 mm.
- A 7 m run fits **6 bays** of 1000 mm once a 700 mm clear strip is kept inside the door.
- **First-cut pick: "three runs, short island".** It uses only the stock the supplier has most of
  (2400 × 292 uprights and 1000 shelves) and leaves an equipment bay just inside the door, for 500
  boxes. If more equipment space is needed, "wall run, island, open strip" gives 450 boxes and a long
  clear strip down one wall.
- "Clear floor" is floor that is neither shelving nor a required aisle (the door strip plus any
  equipment zone). Aisles themselves are not counted.

---

## How it works

All the logic is in `shed_layout.py` (about 300 lines, standard library only). Coordinates are in
millimetres, with **x running along the shed length** from the door wall (x = 0) to the back wall,
and **y running across the width**.

### 1. Vertical: how many shelf levels fit

```
pitch          = box height + lift clearance + beam depth        = 381 + 40 + 40 = 461 mm
top shelf max  = min(upright height − beam depth,
                     ceiling − ceiling clearance − box height)  = min(2360, 2069) = 2069 mm
levels         = 1 + floor((top shelf max − bottom shelf height) / pitch)
               = 1 + floor((2069 − 75) / 461) = 5
shelf heights  = 75, 536, 997, 1458, 1919 mm
```

The ceiling limits the levels, not the uprights. A 6th level would put box tops above the 2.5 m ceiling.

### 2. Boxes per shelf

Boxes stand upright, 169 mm spine to the aisle, 250 mm deep (fits a 292 deep shelf).

```
boxes per shelf = floor((shelf width − side clearance) / box width)
600 → 3   800 → 4   1000 → 5   1200 → 6
```

Every width works out to about 5 boxes per metre, so the choice of width is mostly about fit and stock.

### 3. Runs and bays

A **run** is a continuous line of shelving bays. A run of *n* bays is

```
run length = sum(shelf widths) + (n + 1) × post width
```

long, and needs *n + 1* upright frames. `fit(available_length, mix)` decides the bays for a run:

- `mix=False`: as many primary-width (1000) bays as fit.
- `mix=True`: brute-forces every combination of the allowed widths that fits. It picks the one with
  the most boxes, then the most primary-width bays, then the fewest bays.

### 4. Layout families

Each `lay_*` function places runs in the shed for one layout pattern (see [Layout families](#layout-families)).
Aisle widths come out of the geometry. For example, three runs across a 3 m shed leave
`(3000 − 2×20 − 4×292 − 50) / 2 = 871 mm` per aisle. Each layout also returns its equipment/clear
zones and aisle rectangles so they can be drawn and measured.

### 5. Metrics and order list

For every layout:

| Output | Rule |
|---|---|
| Boxes | Σ boxes-per-shelf for every bay × levels |
| Upright frames | Σ (bays + 1) over runs (back-to-back runs have separate frames) |
| Shelves | bays × levels, per width |
| Cross-brace sets | Σ ceil(bays / `brace_every_n_bays`) over runs |
| Clear floor m² | area of the clear zones (door strip, equipment bays) |
| Narrowest aisle | smallest aisle width in the layout |

### 6. Report

The script draws each layout as an inline SVG floor plan at true scale, with every box shown in top
view. It draws one bay in front view, and writes everything into a single self-contained HTML file
styled by `report.css`. The only outside resource is Google Fonts, and the page falls back to system
fonts offline.

---

## Repository layout

| Path | What it is |
|---|---|
| `shed_layout.py` | The generator: geometry, layout families, metrics, SVG drawing, report writer |
| `config.json` | Every dimension and rule the script uses. Edit this, not the code, for what-ifs. |
| `report.css` | Styling for the HTML report (light and dark themes) |
| `out/report.html` | Generated report (committed so it can be viewed without running anything) |
| `out/summary.json` | Generated numbers |
| `README.md` | This file |

---

## Configuration reference

All values are in millimetres unless noted. Keys starting with `_` are comments.

### `shed`
| Key | Default | Meaning |
|---|---|---|
| `length_mm` | 7000 | Internal length (x direction, door wall to back wall) |
| `width_mm` | 3000 | Internal width (y direction) |
| `height_mm` | 2500 | Clear internal height to the ceiling or lowest obstruction |
| `door_on` | text | Note only; the door is always modelled on the x = 0 short wall |

### `box`
| Key | Default | Meaning |
|---|---|---|
| `width_mm` | 169 | Spine width, the dimension along the shelf |
| `depth_mm` | 250 | Front-to-back on the shelf. Must be ≤ shelving depth. |
| `height_mm` | 381 | Standing height |
| `orientation` | text | Note only; the script assumes upright, spine out |

### `shelving`
| Key | Default | Meaning |
|---|---|---|
| `upright_height_mm` | 2400 | Height of the upright frames |
| `depth_mm` | 292 | Frame and shelf depth |
| `primary_shelf_width_mm` | 1000 | Width used for normal layouts (best stock/price) |
| `other_shelf_widths_mm` | [600, 800, 1200] | Extra widths the mixed-width layout may use |
| `post_width_mm` | 30 | Width of one upright post along the run (**assumed**) |
| `beam_depth_mm` | 40 | Vertical depth of a shelf beam/edge (**assumed**) |
| `bottom_shelf_mm` | 75 | Height of the lowest shelf surface |
| `lift_clearance_mm` | 40 | Gap above a box needed to tilt and lift it out |
| `box_side_clearance_mm` | 20 | Total spare width left on each shelf so boxes are not jammed |
| `back_to_back_gap_mm` | 50 | Gap between two runs placed back to back |
| `brace_every_n_bays` | 2 | One cross-brace set per this many bays, per run |

### `rules`
| Key | Default | Meaning |
|---|---|---|
| `min_aisle_mm` | 800 | Narrowest acceptable walkway |
| `preferred_aisle_mm` | 900 | Used where a layout has slack (the wall-island-strip layout) |
| `wall_gap_mm` | 20 | Space left between shelving and walls (out-of-square walls, skirting) |
| `door_clear_mm` | 700 | Strip inside the door wall kept free of shelving |
| `ceiling_clear_mm` | 50 | Space kept above the top box |

---

## Outputs

### Terminal
One line per layout, ranked by boxes:
```
  500 boxes   20 bays   24 frames   100 shelves   10 braces    3.6 m2  aisle 871  Three runs, short island
```

### `out/summary.json`
```json
{
  "levels_per_bay": 5,
  "shelf_heights_mm": [75, 536, 997, 1458, 1919],
  "boxes_per_shelf": {"1000": 5, "600": 3, "800": 4, "1200": 6},
  "layouts": [
    {
      "key": "three-short", "name": "Three runs, short island",
      "boxes": 500, "bays": 20, "run_count": 4,
      "order": {"upright_frames": 24, "shelves": {"1000": 100}, "cross_brace_sets": 10},
      "equipment_m2": 3.6, "narrowest_aisle_mm": 871
    }
  ]
}
```
(Excerpt. The real file lists every layout, ranked.)

### `out/report.html`
- **Headline:** the maximum box count, and the best count that still leaves ≥ 3 m² clear.
- **Comparison table** of all layouts.
- **One card per layout:** a to-scale floor plan (door end on the left, kraft-coloured boxes, steel
  shelving, beige clear floor, aisle widths labelled), a short description, and its order list.
- **Front view of one bay**, showing shelf heights, the ceiling and the upright height.
- **Assumptions** list.

---

## Layout families

| Key | Name | Description |
|---|---|---|
| `three` | Three runs, full length | Both long walls plus a back-to-back island down the middle. Densest using only 1000 shelves. |
| `three-short` | Three runs, short island | As above, but the island is 2 bays shorter, leaving an equipment bay inside the door. |
| `wall-island` | Wall run, island, open strip | One wall run, a 900 mm aisle, the island, and a clear strip along the other long wall for equipment. |
| `walls` | Two wall runs, open middle | Shelving on both long walls only. An 800 mm working aisle each side, equipment down the middle. |
| `u` | U-shape | Both long walls plus a run across the back wall. Side runs are shortened so they don't block each other. |
| `rows` | Cross rows, side aisle | Library-style rows across the width, reached from a side aisle. Included to show it is worse. |
| `max` | Three runs to the door, mixed widths | Upper bound. No door strip (assumes a full-width roller door), and leftover length topped up with 600/800/1200 bays. |

---

## Assumptions

These are all in `config.json` or in the layout functions. Each one can change the answer.

1. **Door** is on the x = 0 short wall. A 700 mm strip inside it is kept clear (except in `max`).
2. **Box orientation** is upright, spine out. Lying boxes flat or two-deep is not modelled.
3. **Shelf width = clear opening** between posts, and posts are 30 mm wide. If "1000" is actually the
   centre-to-centre bay size, runs get slightly shorter and counts may drop.
4. **"Upright" = one frame** (two posts plus their bracing, 292 deep). If the supplier sells single
   posts, double the frame count.
5. **Back-to-back runs** have separate frames, 50 mm apart. Row spacers are not counted.
6. **Bracing:** one brace set per 2 bays per run, rounded up. A 6-bay run gets 3.
7. **Aisles:** at least 800 mm. That is tight when carrying a box; 900+ is more comfortable.
8. **Walls** are square, with 20 mm left behind each run. No columns, power boards, vents or lights in the way.
9. **Top shelf at about 1.9 m**: reaching those boxes needs a step stool.
10. **Loads** are not checked. A full shelf of 5 paper boxes is roughly 50–75 kg.
11. **No top tie beam** or shelf is counted, in case the system needs one for rigidity.

---

## Open questions to settle before ordering

Work through these with the owner. Most are a change to `config.json`; a few need code changes.

**Shed**
1. Which wall is the door on, how wide is it, and is it a roller door or hinged? (A full-width roller
   door lets runs reach the front wall: see the `max` layout, about +60 boxes.)
2. Any columns, power boards, light switches, vents or sprinklers that need clearance?
3. Is the 2.5 m height clear all the way along (no beams or lights lower down)?

**Equipment**
4. What equipment, and how much? Long items along a wall, or a floor bay by the door?
5. Does any equipment need to go on shelves (for example a top shelf of light items)?

**Shelving system**
6. Exact post width, beam depth and the adjustable step between shelf positions.
7. Is a "1000 shelf" the clear opening or the bay centre-to-centre size?
8. Is an "upright" a full frame (pair of posts) or a single post?
9. Row spacers for back-to-back runs? Top tie beam needed? Floor or wall anchoring?
10. Safe load per shelf compared with a full box (weigh one).
11. Brace rule: every second bay per run, or per whole installation? Per side or back?

**Access and use**
12. Is a 1.9 m top shelf OK, or should it be capped at 4 levels (−20% boxes)?
13. Minimum comfortable aisle: 800, 900 or 1000 mm?
14. Would 457-deep shelving with boxes two-deep (8 per 1000 shelf instead of 5) be acceptable, given
    the back row is harder to reach? Worth modelling if yes.
15. How many boxes actually need storing now and in five years? This tells you which layout is "enough".

---

## Extending the tool

### Add a new layout
1. Write a function returning `(runs, zones, aisles)`:
   - `runs`: list of `run(x0, y0, along, face, bays)`. `along` is `"x"` (parallel to the long walls)
     or `"y"` (across the shed). `face` is the side boxes are taken from: `"+y"`, `"-y"`, `"+x"` or
     `"-x"`. `bays` is a list of shelf widths, usually from `fit(available_length)`.
   - `zones`: list of `(x, y, w, h)` rectangles of clear/equipment floor.
   - `aisles`: list of `(x, y, w, h)` rectangles; the smaller side is taken as the aisle width.
2. Add a tuple `(key, name, description, your_function())` to `LAYOUTS`.
3. Re-run. It appears in the table, the report and the JSON automatically.

### Model 457-deep / two-deep storage
Add a depth option (or a second config), change `per_shelf()` to allow two rows of boxes turned 90°
(169 deep × 2 = 338 ≤ 457, so `floor(width / 250)` boxes per row × 2 rows), and use the larger depth
in the layout geometry.

### Add prices
Add unit prices to `config.json` and multiply them out in `metrics()`. Add a cost column to the table.

### Search instead of fixed families
The families are hand-written. A next step is a search over run positions and lengths (random or
grid search), keeping every candidate that passes the aisle checks and ranking by boxes, clear floor
and cost. This is closer to how parking-layout tools work.

### Export for CAD
Each run, bay and zone is a simple rectangle, so a DXF export (for example with the `ezdxf` package)
is straightforward if someone wants the plan in AutoCAD or Civil 3D.

---

## Checking it still works

After any change, run the script and check:

1. With the default `config.json` it prints **5 levels**, and **600 boxes** for "Three runs, full length".
2. For every layout: `upright_frames == bays + run_count` (one more frame than bays in each run).
3. `shelves == bays × levels`.
4. No narrowest aisle is below `min_aisle_mm`.
5. Open `out/report.html`: boxes sit on the aisle side of each run, nothing overlaps, and runs stay
   inside the walls.

Quick hand check of the main result: 4 runs × 6 bays × 5 levels × 5 boxes = 600.

---

## Known limitations and next steps

- Rectangular sheds only, with the door modelled on the x = 0 wall.
- Layouts are fixed patterns, not a true optimiser.
- No structural, load or seismic checks. Get the supplier's guidance on anchoring and loads.
- Boxes are counted, not weights. Equipment is a floor area, not real items.
- Shelving component dimensions are assumed until confirmed (see open questions 6–9).

Suggested order for the next pass: answer the open questions → update `config.json` → re-run → add
457/two-deep if wanted → add prices → pick a layout → confirm the order list with the supplier.

---

## Notes for AI agents picking this up

- Start by running `python3 shed_layout.py` and reading `out/summary.json` to see the current state.
- **Put new numbers in `config.json`**, not in the code. Only change `shed_layout.py` for new behaviour
  (new layouts, orientations or costs).
- Work through the [open questions](#open-questions-to-settle-before-ordering) with the person before
  presenting a final order list. Say clearly which numbers rest on assumptions.
- Keep it standard-library Python so anyone can run it. If you add an optional dependency (for
  example for DXF), make it optional.
- Re-run and commit `out/` after changing the logic or config, so the committed report matches the code.
- Keep the [Checking it still works](#checking-it-still-works) invariants true.
