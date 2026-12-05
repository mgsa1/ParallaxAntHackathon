# Build list: 3:1 geared, jet radius 100 mm (`geared3_r100`)

Written 2026-12-05 about 15:20 PT for the team's review before the overnight SLS job.
Generated from `cad/params.json` (default configuration). Every number below comes from `out/geared3_r100/report.md`
unless marked otherwise. **Status: built and checked in CAD, not printed or fitted.** Items marked **UNKNOWN** need a
team answer, a measurement or a test. Nothing was filled in with a guess: open values are placeholders listed in
`params.json` / `ASSUMPTIONS.md`.

Onshape tab `turbine_geared3_r100`:
<https://cad.onshape.com/documents/df1fdd2fd000cad59680b862/w/482498ca103fba67a1c9e326/e/6546025f6fd836549db45083>

Pictures: `docs/geared3_r100_exploded.png`, `docs/geared3_r100_housing_front.png`, `docs/geared3_r100_housing_back.png`,
`docs/geared3_r100_nozzle_section.png`, `docs/geared3_r100_in_onshape.png`.

## 1. What the engine is

- One-piece **housing** bolted to the dyno mount with 4 × M5. The gear pocket is open at the back: the dyno mount face closes it.
- **Output gear** (54 teeth) carries the female spline socket and rides on the dyno hub. No bearing of its own.
- **Wheel** (212 mm, 81 blades, shroud) with the 18-tooth **pinion printed into it**. It turns on two **608 bearings**
  pressed into its hub, on a **fixed 8 mm stainless rod** pressed into a pad of the housing.
- **Cover** with exhaust opening and 3 spokes. Its hub holds the front of the rod and clamps the bearing stack.
- Ratio 3.000, module 2, centre distance 72 mm, contact ratio 1.65. At 2,500 rpm on the generator the wheel turns at
  7,500 rpm and the blade tips move at 83 m/s.
- Nozzle and 1/4 NPT inlet port are part of the housing. The nozzle bore is now **closed all round** from the exit face to
  the port: 100 % at every checked station, with at least 2 mm of wall on the wheel side. This fixes the blocking
  defect in section 2 of `design_review_recommendations.txt`. The jet runs free for the last 13.4 mm (5 jet diameters).
- Engine depth 69 mm from the mount face. Farthest point from the dyno shaft axis: 195.8 mm, on the rotor side only.

## 2. Parts to print (one SLS Nylon 12 job, Fuse X1)

Files: `out/geared3_r100/step/<name>.step` (and `stl/<name>.stl`). Each part is modelled lying with the shaft axis vertical,
in its assembled position. Print from these files, not from an Onshape export: Onshape's import measures the 54-tooth gears
0.3 % larger than the generated file (section 6).

| # | File | Part | Qty | Volume (cm³) | Size (mm) | Why this many |
|---|---|---|---|---|---|---|
| 1 | `housing` | Housing: gear case, floor, casing ring, nozzle, printed 1/4 NPT port, 3 cover tabs with M4 nut slots | 1 | 435.2 | 241 × 242 × 71 (turned 46°) | |
| 2 | `rotor_wheel` | Wheel with pinion; two 608 seats with 8 crush ribs each | 1 | 237.4 | 212 × 212 × 42 | |
| 3 | `output_gear` | 54-tooth gear with spline socket at the spec's size | 1 | 143.3 | 112 × 112 × 35 | |
| 4 | `SPARE_output_gear_plus015` | Same, socket +0.15 mm per face | 1 | 142.8 | 112 × 112 × 35 | Single print: pick on the hub the one that slides on |
| 5 | `SPARE_output_gear_plus030` | Same, socket +0.30 mm per face | 1 | 142.2 | 112 × 112 × 35 | |
| 6 | `cover` | Cover: exhaust opening, 3 spokes with ribs, axle hub, notch round the nozzle boss | 1 | 89.0 | 237 × 237 × 16 | |
| 7 | `axle_sleeve` | Sleeve between the bearing inner rings, 17.5 mm | 1 | 0.85 | Ø11.5 × 17.5 | |
| 8 | `SPARE_axle_sleeve_minus020` / `minus040` | Sleeves 17.3 and 17.1 mm | 1 + 1 | 0.84, 0.83 | Ø11.5 | The stack is drawn with zero gap: fit the longest one that lets the cover sit flat |

Total about **1,192 cm³** (about 1.18 kg at the placeholder density of 0.99 g/cm³). Each part fits the 330 × 330 mm bed
with at least 87 mm to spare. Packing, build height, print and cooling time are set in PreForm: **UNKNOWN** until the SLS
operator loads the files.

Not generated (options, section 7): a spare wheel, test coupons in PLA, a hose clip, a centring jig.

## 3. Off-the-shelf parts: checked against the shelf photos

Shelf contents from `design_review_recommendations.txt` section 12.1 (six photos, labels read by eye). Quantities include spares.

| Item | Use | Need | On the shelf | Status |
|---|---|---|---|---|
| Ball bearing 608-2RS, 8 × 22 × 7 | Wheel | 2 (+2 spare) | 20 pcs (box f) | **Available.** MEASURE one: bore, OD, width and the inner-ring outer diameter. The pad step, sleeve and cover-hub tip are 11.5 mm and must touch only the inner ring |
| 8 mm × 300 mm 304 stainless rod | Fixed axle, cut to **64.0 mm** (±0.5 is fine: 1 mm free at the cover end) | 1 (+1) | 10 pcs (box a) | **Available.** A rod is not a fastener: the team decides whether it fits the metal rule. MEASURE its diameter |
| M5 × 16 socket-head screw | Housing to dyno inserts | 4 (+2) | 12 pcs (kit c) | **Available.** 10 mm seat + 1 mm washer leaves 5.0 mm of thread in the 6.73 mm blind insert (organisers' STEP) |
| M5 flat washer | Under the M5 heads | 4 | 50 | **Available.** Thickness taken as 1.0 mm (from memory): MEASURE. Any washer up to 1.7 mm keeps the screw off the bottom of the insert |
| M4 × 20 socket-head screw | Cover | 3 (+3) | 20 | **Available.** Ends 2.8 mm past the nut |
| M4 hex nut | Nut slots in the housing tabs | 3 (+3) | 100 | **Available.** Slot is 7.4 mm across flats and 3.6 mm high for a 7 × 3.2 mm nut (from memory): MEASURE |
| M4 flat washer | Under the M4 heads | 3 | 100 | **Available** |
| **1/4 NPT male × 1/4 in industrial quick-connect plug** | Inlet: the organisers' hose plugs into it | 1 | **No** (the push-in kit e is for 1/4 in OD tube, not an industrial coupler) | **MISSING.** Spec: "your engine connects with a 1/4 NPT male to quick connect fitting". Who supplies it is UNKNOWN: ask the organisers now, or buy one |
| PTFE thread tape | NPT port | 1 roll | Not in the photos | **UNKNOWN**: check |

Not used by this design (leave on the shelf): 6 mm flange couplings (b), 6 mm rigid couplings (d), the push-in fittings (e)
unless the organisers' hose turns out to be bare 1/4 in OD tube.

## 4. Tools and consumables

| Tool | For | On the shelf |
|---|---|---|
| Hacksaw or cut-off wheel, file | Cut the rod to 64.0 mm and chamfer both ends | **UNKNOWN** |
| Drill bits 2.8 to 4.6 mm (e.g. 2.8, 3.0, 3.3, 3.5, 3.8, 4.0, 4.2, 4.4, 4.6) and a drill | Open the 2.7 mm throat on the day, from the port side through the 8 mm bore (27 mm deep; a jobber bit reaches) | **UNKNOWN** |
| 4 mm hex key, long arm | M5 screws, reached from the front through the access wells (two of them through the chamber floor) | **UNKNOWN** |
| 3 mm hex key | M4 cover screws | **UNKNOWN** |
| Vise or arbor press, a flat block | Press the 608s into the wheel square; press the rod into the pad | **UNKNOWN** |
| Calipers | Bearings, rod, nuts, washers, the organisers' hose bore, the spline fit | **UNKNOWN** |
| Safety glasses, ear protection | Every air test | **UNKNOWN** |
| 1/4-18 NPT tap | Only to chase the printed thread if it binds | Not on the shelf; not needed with the printed thread |

## 5. Assembly order

1. Press the rod into the pad of the housing from the front, through the floor hole, until it bottoms (19.5 mm in the
   pad). Bench job, before the housing goes on the dyno.
2. Press the rear 608 into the back of the wheel (pinion end) until it stops on the shoulder. Drop the sleeve into the
   hub from the front, then press the front 608 flush with the hub face.
3. Slide the output gear onto the dyno hub until it rests on the hub tip. Try the nominal gear first, then the +0.15 and
   +0.30 spares.
4. Lower the housing over the gear onto the mount face. Choose one of the 4 orientations (90° apart) so the rotor side
   points away from the table (UNKNOWN: stand geometry). Fit the 4 × M5 × 16 with washers through the access wells and tighten.
5. Slide the wheel over the rod, turning it slightly so the pinion meshes. Check that it spins freely and that the mesh
   has play.
6. Slide the M4 nuts into the tab slots. Fit the cover: its hub tip lands on the front inner ring. If the cover rocks
   instead of sitting flat, swap in a shorter sleeve (17.3 or 17.1 mm). Fit 3 × M4 × 20 with washers.
7. Wrap the 1/4 NPT plug with PTFE tape and screw it into the port.
8. Before any air: load resistor wired to the generator, nobody in the plane of the wheel (section 3.6 of the review).

## 6. Checks run on this build

- 14 bodies, each one valid solid. No two bodies share volume, apart from the three intended press fits (crush ribs:
  wheel on each bearing, pad on the rod).
- Gaps: wheel tip to casing 1.0 mm; wheel to floor and to cover 2.0 mm; tooth backlash 0.28 mm (flank to flank);
  output gear to pocket wall and floor 1.0 mm; gear to mount face 1.4 mm; socket on the hub 0.25 mm per face (spec).
  Bearing stack seated (gap 0) at pad step, sleeve, cover hub tip; cover seated on the casing.
- Nozzle enclosure: 28 stations from the exit face to the port face, 100 % enclosed. The build now fails if any station is open.
- Mount screws: no head clashes; the hex-key path from the front is clear for all four (two pass through the chamber
  floor, so they are tightened before the wheel goes in).
- Printer fit: every part fits both the Fuse X1 and the Bambu H2S bed lying flat.
- Onshape read-back: 14 parts. 11 match the local volume within 0.01 cm³. The three 54-tooth gears read 0.45 cm³
  (0.3 %) larger in Onshape. The generated STEP re-imports locally at exactly the built volume, so the difference
  comes from Onshape's translation of the spline teeth. Print from the local files.
- The old direct layout (`configs/direct_r140.json`) still builds, and its nozzle is now closed too (100 %). It was not
  re-sent to Onshape.

## 7. Open points for the review (UNKNOWN unless stated)

Decide or measure before the SLS job:
1. **Inlet plug**: who supplies the 1/4 NPT × industrial quick-connect plug (section 3)?
2. **Thread method**: the port is a **printed** 1/4-18 NPT thread (taper 1:16, pitch diameter 12.487 mm at the face,
   all from memory). The team said "Not sure yet". The alternative (`npt_thread = "tap_drill"`) is a plain 11.1 mm hole,
   which needs a tap that is not on the shelf.
3. **Rod as axle** vs the "no metal except bearings and fasteners" rule.
4. **Measure** a 608 (inner-ring OD above 11.5 mm?), the rod, an M4 nut and an M5 washer.
5. **SLS accuracy**: crush ribs are 0.25 mm high, 0.8 mm wide (bearing seats 0.3 mm interference on diameter, rod hole
   0.1 mm). The socket is at the spec size, with +0.15/+0.30 spares. Blade edges are 1.0 mm thick. Whether the Fuse X1 with
   your powder holds these is UNKNOWN: ask the operator.
6. **Throat**: printed at 2.7 mm, below every best value found. Drill it out once the organisers' hose bore is known
   (2.8-3.0 mm for 1/4 in OD tube; 3.3-4.6 mm for a 6.35 mm bore; review section 10).
7. **Stand**: clear radius of 196 mm on the rotor side, and which of the 4 mount orientations to use.

Known limits of this design (not solved here):
- No allowable stress for printed nylon, so the gear teeth, bearing hub and pad are not sized for strength.
  Tooth force at the generator's maximum continuous current is 61 N (module 2, 15 mm face).
- The casing is not sized to contain a burst wheel. If the load opens with air on, the wheel overspeeds whatever the ratio.
- Placeholder density (0.99 g/cm³), so mass and inertia are indicative only.
- The parts in Onshape are imported solids: they can be measured, section-cut and direct-edited there, but a change only
  comes back to the STEP files through `params.json` and a rebuild (about 80 s), then `push.py`.

Options not done (each a small change if wanted):
- A spare wheel in the SLS job (237 cm³), if build height allows.
- PLA test coupons: socket slice on the real hub, a bearing-seat slice, the NPT port with the plug, a gear-pair slice.
- Gussets under the floor, a lighter gear web, windows in the floor (the 5 mm floor is 207 cm³ of the housing's 435 cm³).
- Hose clip on the casing; centring jig for the housing.
