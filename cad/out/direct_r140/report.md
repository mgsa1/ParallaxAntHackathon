# Build report: direct_r140

Generated 2026-12-05T12:45:50 by `cad/build.py`. Build time 26.3 s.

Layout: **direct**. 68 of 93 parameters are placeholders, so this geometry is a parametric starting point, not a checked design.

## Bodies

| Body | Kind | Solids | Valid | Volume (cm³) | Mass (g) at placeholder density | Bounding box (mm) |
|---|---|---|---|---|---|---|
| rotor_wheel | printed | 1 | True | 422.03 | 417.8 | 292.0 × 292.0 × 35.0 |
| turbine_housing | printed | 1 | True | 189.43 | 187.5 | 310.2 × 332.9 × 23.5 |
| cover | printed | 1 | True | 91.28 | 90.4 | 310.2 × 329.0 × 4.2 |
| mount_plate | printed | 1 | True | 444.87 | 440.4 | 310.2 × 329.0 × 6.2 |
| REF_dyno_hub | reference | 1 | True | 23.12 |  | 32.0 × 30.3 × 33.0 |
| REF_dyno_mount | reference | 1 | True | 159.81 |  | 150.0 × 150.0 × 10.0 |

## Clashes

No two bodies share volume.

## Gaps

| Between | What | Gap (mm) |
|---|---|---|
| rotor_wheel / turbine_housing | wheel to casing (radial tip gap or back gap, whichever is smaller) | 1.0 |
| rotor_wheel / cover | wheel to cover | 2.0 |
| rotor_wheel / mount_plate | wheel to mount plate | 0.5 |
| rotor_wheel / REF_dyno_mount | wheel boss to dyno mount face | 1.379 |
| rotor_wheel / dyno hub | socket side clearance on the hub (spec: 0.25 on every face) | 0.25 |

## Mount screws

| Screw | Position (mm) | Head | Head clashes with | Free height above the head (mm) |
|---|---|---|---|---|
| 0 | [46.0, 46.0] | countersunk, flush with the plate | nothing | 2.0 |
| 1 | [-46.0, 46.0] | countersunk, flush with the plate | nothing | 2.0 |
| 2 | [-46.0, -46.0] | countersunk, flush with the plate | nothing | 2.0 |
| 3 | [46.0, -46.0] | countersunk, flush with the plate | nothing | 2.0 |

Socket head taken as 8.5 x 5 mm (M5, from memory) for this check only.

## Does each printed part fit the printers?

Part lying flat as modelled (shaft axis vertical) and turned about that axis to its best angle. Size check only: orientation for print quality, packing several parts in the one SLS build and any edge margin the printer needs are not considered.

| Part | Turned by (deg) | Footprint (mm) | Height (mm) | SLS | Spare on SLS bed (mm) | PLA printer | Spare on PLA bed (mm) |
|---|---|---|---|---|---|---|---|
| rotor_wheel | 49.0 | 292.0 x 292.0 | 35.0 | yes | 38.0 | yes | 28.0 |
| turbine_housing | 45.0 | 318.2 x 318.2 | 23.5 | yes | 11.8 | yes | 1.8 |
| cover | 15.0 | 318.2 x 318.2 | 4.2 | yes | 11.8 | yes | 1.8 |
| mount_plate | 15.0 | 318.2 x 318.2 | 6.2 | yes | 11.8 | yes | 1.8 |

## Design numbers

- blade_count: 113
- blade_pitch_at_jet_radius_mm: 7.78
- blade_pitch_to_chord: 0.649
- wheel_outer_dia_mm: 292.0
- casing_outer_dia_mm: 310.0
- engine_depth_from_mount_face_mm: 36.0
- nozzle_throat_area_mm2: 4.909
- nozzle_exit_dia_mm: 2.5
- jet_exit_dia_to_blade_height: 0.208
- nozzle_length_throat_to_port_face_mm: 38.1
- npt_boss_wall_radial_mm: 5.15
- npt_boss_wall_under_cover_mm: 3.15
- socket_mouth_above_mount_face_mm: 1.0
- socket_bottom_thickness_mm: 3.0

## Inertia

- density_kg_m3: 990.0
- note: Density is a placeholder (A-15). Bearings, bolts and the generator rotor are not included.
- wheel_kg_m2: 0.0047809
- referred_to_generator_shaft_kg_m2: 0.0047809
- simulator_rotorMassKg_equivalent: 0.4878502

## What has to be printed and bought

| Item | Quantity | Kind |
|---|---|---|
| cover | 1 | printed |
| turbine_housing | 1 | printed |
| rotor_wheel | 1 | printed |
| mount_plate | 1 | printed |
| cover to housing bolts (holes sized for M4) | 6 | bought (not designed, A-09) |
| mount bolts M5 into the dyno inserts | 4 | bought (length not set, A-01) |
| 1/4 NPT male quick-connect fitting | 1 | provided or bought (A-07) |
