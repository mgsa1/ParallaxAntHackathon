# Build report: geared3_r140

Generated 2026-12-05T13:22:37 by `cad/build.py`. Build time 20.9 s.

Layout: **geared**. 68 of 93 parameters are placeholders, so this geometry is a parametric starting point, not a checked design.

## Bodies

| Body | Kind | Solids | Valid | Volume (cm³) | Mass (g) at placeholder density | Bounding box (mm) |
|---|---|---|---|---|---|---|
| rotor_wheel | printed | 1 | True | 404.06 | 400.0 | 292.0 × 292.0 × 21.0 |
| turbine_housing | printed | 1 | True | 647.13 | 640.7 | 310.0 × 332.9 × 43.0 |
| cover | printed | 1 | True | 91.28 | 90.4 | 310.0 × 329.0 × 4.0 |
| gearcase | printed | 1 | True | 168.6 | 166.9 | 173.0 × 150.0 × 39.0 |
| output_gear | printed | 1 | True | 146.95 | 145.5 | 112.0 × 111.9 × 37.0 |
| pinion_shaft | printed | 1 | True | 23.71 | 23.5 | 39.6 × 40.0 × 52.0 |
| bearing_spacer | printed | 1 | True | 0.57 | 0.6 | 23.0 × 23.0 × 6.0 |
| bearing_rear | bought | 1 | True | 3.43 |  | 32.0 × 32.0 × 7.0 |
| bearing_front | bought | 1 | True | 3.43 |  | 32.0 × 32.0 × 7.0 |
| REF_dyno_hub | reference | 1 | True | 23.12 |  | 32.0 × 30.3 × 33.0 |
| REF_dyno_mount | reference | 1 | True | 159.81 |  | 150.0 × 150.0 × 10.0 |

## Clashes

No two bodies share volume.

## Gaps

| Between | What | Gap (mm) |
|---|---|---|
| rotor_wheel / turbine_housing | wheel to casing (radial tip gap or back gap, whichever is smaller) | 1.0 |
| rotor_wheel / cover | wheel to cover | 2.0 |
| pinion_shaft / gearcase | pinion to gear case | 2.0 |
| output_gear / gearcase | output gear to gear case | 0.5 |
| output_gear / turbine_housing | output gear boss to partition | 1.0 |
| pinion_shaft / output_gear | tooth flanks in mesh (backlash) | 0.141 |
| pinion_shaft / turbine_housing | shaft to bearing boss | 2.0 |
| output_gear / REF_dyno_mount | output gear to dyno mount face | 1.379 |
| rotor_wheel / bearing_front | wheel collar on the bearing inner ring (0 = seated) | 0.0 |
| output_gear / dyno hub | socket side clearance on the hub (spec: 0.25 on every face) | 0.25 |

## Mount screws

| Screw | Position (mm) | Head | Head clashes with | Free height above the head (mm) |
|---|---|---|---|---|
| 0 | [46.0, 46.0] | socket head on the flange | {'gearcase': 101.14} | 28.0 |
| 1 | [-46.0, 46.0] | socket head on the flange | {'gearcase': 25.22} | 28.0 |
| 2 | [-46.0, -46.0] | socket head on the flange | {'gearcase': 25.22} | 28.0 |
| 3 | [46.0, -46.0] | socket head on the flange | {'gearcase': 101.14} | 28.0 |

Socket head taken as 8.5 x 5 mm (M5, from memory) for this check only.

## Does each printed part fit the printers?

Part lying flat as modelled (shaft axis vertical) and turned about that axis to its best angle. Size check only: orientation for print quality, packing several parts in the one SLS build and any edge margin the printer needs are not considered.

| Part | Turned by (deg) | Footprint (mm) | Height (mm) | SLS | Spare on SLS bed (mm) | PLA printer | Spare on PLA bed (mm) |
|---|---|---|---|---|---|---|---|
| rotor_wheel | 12.0 | 292.0 x 292.0 | 21.0 | yes | 38.0 | yes | 28.0 |
| turbine_housing | 45.0 | 318.2 x 318.2 | 43.1 | yes | 11.8 | yes | 1.8 |
| cover | 15.0 | 318.2 x 318.2 | 4.1 | yes | 11.8 | yes | 1.8 |
| gearcase | 45.0 | 160.4 x 160.4 | 39.0 | yes | 169.6 | yes | 159.6 |
| output_gear | 5.0 | 112.0 x 112.0 | 37.0 | yes | 218.0 | yes | 208.0 |
| pinion_shaft | 5.0 | 39.9 x 39.9 | 52.0 | yes | 290.1 | yes | 280.1 |
| bearing_spacer | 5.0 | 23.0 x 23.0 | 6.0 | yes | 307.0 | yes | 297.0 |

## Design numbers

- blade_count: 113
- blade_pitch_at_jet_radius_mm: 7.78
- blade_pitch_to_chord: 0.649
- wheel_outer_dia_mm: 292.0
- casing_outer_dia_mm: 310.0
- engine_depth_from_mount_face_mm: 72.0
- nozzle_throat_area_mm2: 4.909
- nozzle_exit_dia_mm: 2.5
- jet_exit_dia_to_blade_height: 0.208
- nozzle_length_throat_to_port_face_mm: 38.1
- npt_boss_wall_radial_mm: 5.15
- npt_boss_wall_under_cover_mm: 3.15
- socket_mouth_above_mount_face_mm: 1.0
- socket_bottom_thickness_mm: 5.0
- gear_teeth: [18, 54]
- gear_ratio_actual: 3.0
- centre_distance_mm: 72.0
- contact_ratio: 1.649
- course_rule_min_teeth_17: True
- course_rule_contact_ratio_1.2: True
- output_gear_rim_between_root_and_boss_mm: 29.25
- pinion_torque_at_design_point_Nm: 1.1
- tooth_tangential_force_N: 61.1
- tooth_load_per_face_width_and_module_N_mm2: 2.037
- shaft_journal_wall_mm: 7.3
- shaft_journal_torsion_stress_MPa: 0.71
- hex_drive_fits_inside_journal: True
- stress_note: Loads use the Baldor 1 hp at its maximum continuous current (3.30 N m at the generator). No allowable stress is set, so no verdict.

## Inertia

- density_kg_m3: 990.0
- note: Density is a placeholder (A-15). Bearings, bolts and the generator rotor are not included.
- wheel_kg_m2: 0.0047733
- pinion_shaft_kg_m2: 2.8e-06
- output_gear_kg_m2: 0.000201
- referred_to_generator_shaft_kg_m2: 0.0431863
- simulator_rotorMassKg_equivalent: 0.4873614

## What has to be printed and bought

| Item | Quantity | Kind |
|---|---|---|
| cover | 1 | printed |
| turbine_housing | 1 | printed |
| rotor_wheel | 1 | printed |
| gearcase | 1 | printed |
| output_gear | 1 | printed |
| pinion_shaft | 1 | printed |
| bearing_spacer | 1 | printed |
| bearing 20 x 32 x 7 | 2 | bought (size is a placeholder, A-14) |
| tie bolt through the shaft, with nut and washer (hole sized for M5) | 1 | bought (not designed, A-14) |
| gear case to turbine housing bolts (holes sized for M4) | 4 | bought (not designed, A-09) |
| cover to housing bolts (holes sized for M4) | 6 | bought (not designed, A-09) |
| mount bolts M5 into the dyno inserts | 4 | bought (length not set, A-01) |
| 1/4 NPT male quick-connect fitting | 1 | provided or bought (A-07) |
