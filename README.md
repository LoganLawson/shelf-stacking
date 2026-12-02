# Shed shelving layout — first cut / handover

## The problem
Fit as many archive boxes as possible into a storage shed on steel shelving, keeping every box
reachable and leaving some floor for equipment. Output: a few candidate floor plans (like Civil 3D
parking layouts), a box count for each, and the parts to order (upright frames, shelves, cross braces).

## Known inputs (from the owner)
- Shed: 7 m long × 3 m wide × 2.5 m high. Door probably on a 3 m end (unconfirmed).
- Boxes: 169 W × 250 D × 381 H mm, best stored upright like books (spine to the aisle). Any orientation possible.
- Shelving: boltless-style, 2400 mm high upright frames in 292 or 457 deep; shelves 600 / 800 / 1000 / 1200 wide.
  Supplier has most stock in 2400 × 292 uprights and 1000 shelves (deal likely).
- Cross braces recommended on every second bay.
- Some floor must stay free for equipment.

## How to run
```
python3 shed_layout.py config.json      # standard library only, Python 3.8+
```
Writes `out/report.html` (plans, bay elevation, comparison, order list per layout) and
`out/summary.json` (same numbers). Prints a ranked table to the terminal.

## How it works
1. **Vertical:** shelf pitch = box height + lift clearance + beam depth. Levels = how many fit under
   both the upright height and the ceiling. Defaults give 5 levels (shelves at 75, 536, 997, 1458, 1919 mm).
2. **Per shelf:** boxes per shelf = floor((shelf width − side clearance) / box width). 1000 → 5 boxes.
3. **Runs:** a run of n bays is n·shelf + (n+1)·post long and needs n+1 frames. `fit()` packs the most
   1000 bays into the available length, or (mix mode) brute-forces the best mix of shelf widths.
4. **Layout families** (`lay_*` functions) place runs: wall runs, back-to-back islands, a back-wall run,
   cross rows. Aisle widths come out of the geometry and are checked against `min_aisle_mm`.
5. **Order list:** frames = Σ(bays+1) per run; shelves = bays × levels; brace sets = Σ ceil(bays/2) per run.

## First-cut results (default config)
| Layout | Boxes | Frames | Shelves | Braces | Clear m² |
|---|---|---|---|---|---|
| Three runs to the door, mixed widths (upper bound) | 660 | 32 | 140 | 16 | 0.4 |
| Three runs, full length | 600 | 28 | 120 | 12 | 2.3 |
| Three runs, short island | 500 | 24 | 100 | 10 | 3.6 |
| Wall run, island, open strip | 450 | 21 | 90 | 9 | 4.4 |
| Cross rows, side aisle | 450 | 27 | 90 | 9 | 2.9 |
| Two wall runs, open middle | 300 | 14 | 60 | 6 | 7.1 |
| U-shape | 300 | 15 | 60 | 7 | 7.9 |

## Assumptions baked in (all in config.json)
- 700 mm clear strip inside the door; 20 mm gap to walls; min aisle 800 mm (three-run layouts get ~870).
- Shelf nominal width = clear opening; posts 30 mm; beams 40 mm; 40 mm lift space above each box.
- "Upright" = one 292-deep frame (two posts). Back-to-back runs have separate frames 50 mm apart.
- Boxes upright only; 457-deep shelving not modelled yet.

## Questions to settle with the owner before ordering
1. Where is the door exactly, how wide, and what type (roller vs hinged)? Roller full-width lets runs reach the front.
2. Any posts, power boards, vents or lights that need clearance?
3. How much equipment, and what shape (long items along a wall vs a floor bay by the door)?
4. Confirm the shelving system's real dimensions: post width, beam depth, adjustable pitch increment,
   whether a 1000 shelf is the clear opening or the centre-to-centre bay size.
5. Is "upright" sold as a frame (pair of posts) or as single posts? Are row spacers needed back-to-back?
6. Does the system need a top tie shelf/beam for stability even if unused? Floor/wall anchoring?
7. Max load per shelf vs full box weight (5 boxes of paper ≈ 50–75 kg).
8. Is a 1.9 m top shelf OK (needs a step), or cap at 4 levels?
9. Would 457-deep shelving with boxes two-deep (8 per 1000 shelf) be acceptable access-wise? Model it if so.
10. Minimum comfortable aisle — 800 mm is tight with a box in hand; 900+ is nicer.

## Ideas for the next pass
- Add a 457-deep / two-deep variant and a mixed-depth layout.
- Optional DXF export of the chosen plan; a cost column once prices are known.
- Random search over run positions instead of hand-written families, ranked by boxes and clear area.
