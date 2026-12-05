# Turbine geometry generator

Parametric geometry of the impulse turbine: rotor wheel, enclosure, reductor and the interface to the dyno.
One parameter file in, STEP / STL / checks out, and the result is sent to Onshape.

**Status: print candidate for review (2026-12-05).** The default configuration is the team's choice, 3:1 geared at jet radius 100 mm (`geared3_r100`).
84 of 123 parameters are placeholders. Read `BUILD_LIST_geared3_r100.md` (what to print, what to buy, open points), then `ASSUMPTIONS.md`.

Onshape document: <https://cad.onshape.com/documents/df1fdd2fd000cad59680b862> (private; tab `turbine_geared3_r100` is the current design;
`turbine_geared_r80` and `turbine_direct_r140` are earlier layouts and were not updated).

## The parts

3:1 geared layout (`out/geared3_r100`, default):

| Part | What it is |
|---|---|
| `housing` | One piece, open at the back: gear case on the dyno mount (4 × M5), axle pad, chamber floor, casing ring, nozzle, printed 1/4 NPT port, 3 cover tabs with M4 nut slots |
| `rotor_wheel` | Radial-inflow impulse wheel (212 mm, 81 blades, shroud) with the 18-tooth pinion printed in; two 608 seats with crush ribs |
| `output_gear` | 54-tooth gear whose boss carries the 6-slot socket for the dyno hub |
| `cover` | Front plate: exhaust opening, 3 spokes, hub holding the front of the axle |
| `axle_sleeve` | Printed sleeve between the two bearing inner rings |
| `SPARE_*` | Output gears with a looser socket and shorter sleeves, printed in the same job, placed to the side |
| `bearing_rear`, `bearing_front`, `axle_rod` | Bought (shelf): two 608-2RS and an 8 mm stainless rod cut to 64 mm |
| `REF_dyno_hub`, `REF_dyno_mount` | The organisers' side, for context and clash checks. Not to be printed |

Direct layout (`configs/direct_r140.json`): `rotor_wheel` (carries the socket), `turbine_housing`, `cover`, `mount_plate`.
The older 2:1 layout (`out/geared_r80`) can no longer be built by this code; its files are kept for reference.

Pictures: `docs/` (`geared3_r100_*.png` for the current design; older layouts: `geared_*.png`, `direct_exploded.png`).

## Change something

1. Edit a value in `params.json` (or write a small override file like `configs/direct_r140.json`).
2. Build:

   ```
   cad/.venv/bin/python cad/build.py                                   # default configuration (geared3_r100)
   cad/.venv/bin/python cad/build.py --config cad/configs/direct_r140.json
   ```

   About 80 s. The command fails if any body is not a single valid solid, if two bodies clash (intended press fits are
   listed apart), or if the nozzle bore is not closed all round from its exit face to the port.
3. Read `out/<config>/report.md`: volumes, gaps, printer fit, gear numbers, inertia.
4. Send to Onshape (updates the same tab; a new configuration gets a new tab):

   ```
   python3 cad/onshape/push.py                       # default configuration
   python3 cad/onshape/push.py --config direct_r140
   python3 cad/onshape/push.py --list                # tabs in the document
   ```

   About 6 API calls per push. The script compares Onshape's part volumes with the local ones.

The parts in Onshape are imported solids. Change dimensions here, not in Onshape (see `ASSUMPTIONS.md`, section 4).

## What is where

| Path | Content |
|---|---|
| `params.json` | Every parameter, with status, source and note. The only file to edit |
| `PARAMETERS.md` | The same as a table (generated) |
| `ASSUMPTIONS.md` | Assumptions, unknowns, what is not modelled, open questions |
| `WORKLOG.md` | Trace of the work: what was read, built, checked and sent |
| `turbine/params.py` | Loads parameters and computes all derived dimensions |
| `turbine/geometry.py` | Builds every part |
| `turbine/checks.py` | Measurements written to the report |
| `build.py` | Runs the above and writes `out/<config>/` |
| `out/<config>/` | `step/`, `stl/` (printed parts), `assembly.step`, `preview/*.svg`, `report.md`, `report.json` |
| `onshape/api.py`, `push.py` | Onshape client and upload. Keys are read from `.env` and never printed or logged |
| `onshape/state.json` | Ids of the document and tabs this tool created |
| `onshape/api_calls.log` | Every API call made |
| `BUILD_LIST_geared3_r100.md` | Print list, bought parts against the shelf, tools, assembly order, open points |
| `tools/` | Helper scripts: `render.py` (shaded pictures), `jetplane.py`, `strength.py` |

## Set up on another machine

```
uv venv cad/.venv --python 3.12
uv pip install --python cad/.venv/bin/python -r cad/requirements.txt
```

`push.py` needs only the Python standard library and a `.env` at the repo root with `ONSHAPE_API_KEY` and
`ONSHAPE_SECRET_KEY`. `.env` is git-ignored; the repo is public, so keep it that way.

## Conventions

Dyno shaft = Z axis through the origin; mount face at z = 0; engine at z > 0. In the geared layout the rotor axis
is at x = centre distance (72 mm), midway between two mount screws. The wheel turns counter-clockwise seen from the front. Millimetres and degrees.
