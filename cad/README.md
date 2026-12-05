# Turbine geometry generator

Parametric geometry of the impulse turbine: rotor wheel, enclosure, reductor and the interface to the dyno.
One parameter file in, STEP / STL / checks out, and the result is sent to Onshape.

**Status: first version for review.** 68 of 93 parameters are placeholders. Read `ASSUMPTIONS.md` first.

Onshape document: <https://cad.onshape.com/documents/df1fdd2fd000cad59680b862> (private; tabs `turbine_geared_r80` and `turbine_direct_r140`).

## The parts

Geared layout (`out/geared_r80`, default):

| Part | What it is |
|---|---|
| `rotor_wheel` | Radial-inflow impulse wheel: disc, 64 blades, shroud ring, hub with hexagon socket |
| `turbine_housing` | Casing round the wheel, with the nozzle and inlet port, the partition and the bearing boss |
| `cover` | Front plate with the exhaust opening |
| `gearcase` | Plate bolted to the dyno (4 × M5) with the wall round the gears |
| `output_gear` | 36-tooth gear whose boss carries the 6-slot socket for the dyno hub |
| `pinion_shaft` | 18-tooth pinion, bearing journal and wheel-drive hexagon in one hollow part |
| `bearing_spacer` | Ring between the two bearings |
| `bearing_rear`, `bearing_front` | Bought. Placeholder size 20 × 32 × 7 |
| `REF_dyno_hub`, `REF_dyno_mount` | The organisers' side, for context and clash checks. Not to be printed |

Direct layout (`out/direct_r140`): `rotor_wheel` (carries the socket), `turbine_housing`, `cover`, `mount_plate`.

Pictures: `docs/` (`geared_exploded.png`, `geared_gear_stage.png`, `geared_nozzle_and_blades.png`, `geared_back.png`,
`direct_exploded.png`, and the two views rendered by Onshape).

## Change something

1. Edit a value in `params.json` (or write a small override file like `configs/direct_r140.json`).
2. Build:

   ```
   cad/.venv/bin/python cad/build.py                                   # default configuration
   cad/.venv/bin/python cad/build.py --config cad/configs/direct_r140.json
   ```

   About 25 s. The command fails if any body is not a single valid solid or if two bodies clash.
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
| `tools/` | Two helper scripts used to make the pictures in `docs/` |

## Set up on another machine

```
uv venv cad/.venv --python 3.12
uv pip install --python cad/.venv/bin/python -r cad/requirements.txt
```

`push.py` needs only the Python standard library and a `.env` at the repo root with `ONSHAPE_API_KEY` and
`ONSHAPE_SECRET_KEY`. `.env` is git-ignored; the repo is public, so keep it that way.

## Conventions

Dyno shaft = Z axis through the origin; mount face at z = 0; engine at z > 0. In the geared layout the rotor axis
is at x = centre distance. The wheel turns counter-clockwise seen from the front. Millimetres and degrees.
