# Build report: geared3_r100

Generated 2026-12-05T15:29:42 by `cad/build.py`. Build time 78.4 s.

Layout: **geared**. 85 of 124 parameters are placeholders, so this geometry is a parametric starting point, not a checked design.

## Bodies

| Body | Kind | Solids | Valid | Volume (cm³) | Mass (g) at placeholder density | Bounding box (mm) |
|---|---|---|---|---|---|---|
| rotor_wheel | printed | 1 | True | 237.17 | 234.8 | 212.0 × 212.0 × 42.1 |
| housing | printed | 1 | True | 435.26 | 430.9 | 252.8 × 256.6 × 71.2 |
| cover | printed | 1 | True | 89.98 | 89.1 | 234.3 × 239.8 × 16.2 |
| output_gear | printed | 1 | True | 143.3 | 141.9 | 112.0 × 111.9 × 35.0 |
| axle_sleeve | printed | 1 | True | 0.85 | 0.8 | 11.5 × 11.5 × 17.5 |
| bearing_rear | bought | 1 | True | 2.31 |  | 22.0 × 22.0 × 7.0 |
| bearing_front | bought | 1 | True | 2.31 |  | 22.0 × 22.0 × 7.0 |
| axle_rod | bought | 1 | True | 3.22 |  | 8.0 × 8.0 × 64.0 |
| SPARE_output_gear_plus015 | spare | 1 | True | 142.75 | 141.3 | 112.0 × 111.9 × 35.0 |
| SPARE_output_gear_plus030 | spare | 1 | True | 142.19 | 140.8 | 112.0 × 111.9 × 35.0 |
| SPARE_axle_sleeve_minus020 | spare | 1 | True | 0.84 | 0.8 | 11.5 × 11.5 × 17.3 |
| SPARE_axle_sleeve_minus040 | spare | 1 | True | 0.83 | 0.8 | 11.5 × 11.5 × 17.1 |
| REF_dyno_hub | reference | 1 | True | 23.12 |  | 32.0 × 30.3 × 33.0 |
| REF_dyno_mount | reference | 1 | True | 159.81 |  | 150.0 × 150.0 × 10.0 |

## Clashes

No two bodies share volume.

## Press fits (overlap on purpose: crush ribs)

- rotor_wheel and bearing_rear: 6.139 mm³ of rib material to crush
- rotor_wheel and bearing_front: 5.667 mm³ of rib material to crush
- housing and axle_rod: 5.129 mm³ of rib material to crush

## Nozzle enclosure

Exit face 13.43 mm upstream of the point where the jet axis meets the wheel rim; the jet axis enters the chamber 3.64 mm upstream of that point.
28 stations checked from the exit face to the port face. Worst station: s = 13.73 mm, bore radius 1.35 mm, 100.00 % of the required wall present. **Closed all round.**

Farthest point of the engine from the dyno shaft axis: 195.8 mm (housing).

## Gaps

| Between | What | Gap (mm) |
|---|---|---|
| rotor_wheel / housing | wheel to housing (tip gap, back gap, pinion to pad and pocket, neck in the floor hole) | 1.0 |
| rotor_wheel / cover | wheel to cover | 2.0 |
| rotor_wheel / output_gear | tooth flanks in mesh (backlash) | 0.282 |
| output_gear / housing | output gear to housing (pocket wall, floor) | 1.0 |
| output_gear / REF_dyno_mount | output gear to dyno mount face | 1.379 |
| rotor_wheel / axle_sleeve | wheel bore to sleeve | 2.25 |
| rotor_wheel / axle_rod | wheel bore to rod | 4.0 |
| housing / bearing_rear | pad step on the rear inner ring (0 = seated) | 0.0 |
| axle_sleeve / bearing_rear | sleeve on the rear inner ring (0 = seated) | 0.0 |
| axle_sleeve / bearing_front | sleeve on the front inner ring (0 = seated) | 0.0 |
| cover / bearing_front | cover hub tip on the front inner ring (0 = seated) | 0.0 |
| cover / housing | cover on the casing (0 = seated) | 0.0 |
| cover / axle_rod | rod end to cover hub | 0.2 |
| output_gear / dyno hub | socket side clearance on the hub (spec: 0.25 on every face) | 0.25 |

## Mount screws

| Screw | Position (mm) | Head | Head clashes with | Hex key path from the front blocked by | Covered later by |
|---|---|---|---|---|---|
| 0 | [46.0, 46.0] | socket head on a 10 mm seat | nothing | nothing | rotor_wheel |
| 1 | [-46.0, 46.0] | socket head on a 10 mm seat | nothing | nothing | nothing |
| 2 | [-46.0, -46.0] | socket head on a 10 mm seat | nothing | nothing | nothing |
| 3 | [46.0, -46.0] | socket head on a 10 mm seat | nothing | nothing | rotor_wheel |

Head taken as a 10 mm washer, 5 mm tall (M5, from memory). The hex key path is a 5 mm column above the head.

## Does each printed part fit the printers?

Part lying flat as modelled (shaft axis vertical) and turned about that axis to its best angle. Size check only: orientation for print quality, packing several parts in the one SLS build and any edge margin the printer needs are not considered.

| Part | Turned by (deg) | Footprint (mm) | Height (mm) | SLS | Spare on SLS bed (mm) | PLA printer | Spare on PLA bed (mm) |
|---|---|---|---|---|---|---|---|
| rotor_wheel | 15.0 | 212.0 x 212.0 | 42.1 | yes | 118.0 | yes | 108.0 |
| housing | 46.0 | 240.8 x 242.6 | 71.2 | yes | 87.4 | yes | 79.2 |
| cover | 55.0 | 237.3 x 237.3 | 16.2 | yes | 92.7 | yes | 82.7 |
| output_gear | 5.0 | 112.0 x 112.0 | 35.0 | yes | 218.0 | yes | 208.0 |
| axle_sleeve | 15.0 | 11.5 x 11.5 | 17.5 | yes | 318.5 | yes | 308.5 |
| SPARE_output_gear_plus015 | 5.0 | 112.0 x 112.0 | 35.0 | yes | 218.0 | yes | 208.0 |
| SPARE_output_gear_plus030 | 5.0 | 112.0 x 112.0 | 35.0 | yes | 218.0 | yes | 208.0 |
| SPARE_axle_sleeve_minus020 | 15.0 | 11.5 x 11.5 | 17.3 | yes | 318.5 | yes | 308.5 |
| SPARE_axle_sleeve_minus040 | 15.0 | 11.5 x 11.5 | 17.1 | yes | 318.5 | yes | 308.5 |

## Design numbers

- blade_count: 81
- blade_pitch_at_jet_radius_mm: 7.76
- blade_pitch_to_chord: 0.646
- wheel_outer_dia_mm: 212.0
- casing_outer_dia_mm: 230.0
- engine_depth_from_mount_face_mm: 69.0
- nozzle_throat_area_mm2: 5.726
- nozzle_exit_dia_mm: 2.7
- jet_exit_dia_to_blade_height: 0.225
- nozzle_length_throat_to_port_face_mm: 27.0
- npt_boss_wall_radial_mm: 9.04
- npt_boss_wall_towards_cover_mm: 9.04
- socket_mouth_above_mount_face_mm: 1.0
- socket_bottom_thickness_mm: 3.0
- nozzle_exit_face_upstream_of_rim_mm: 13.43
- free_jet_length_in_exit_diameters: 4.98
- nozzle_port_thread: printed
- npt_internal_major_dia_at_face_mm: 13.616
- npt_internal_minor_dia_at_face_mm: 11.358
- gear_teeth: [18, 54]
- gear_ratio_actual: 3.0
- centre_distance_mm: 72.0
- contact_ratio: 1.649
- course_rule_min_teeth_17: True
- course_rule_contact_ratio_1.2: True
- output_gear_tip_dia_mm: 112.0
- output_gear_rim_between_root_and_boss_mm: 29.25
- pinion_root_wall_over_bearing_seat_mm: 4.4
- bearing_centres_apart_mm: 24.5
- axle_rod_length_mm: 64.0
- axle_rod_pressed_into_pad_mm: 19.5
- axle_sleeve_length_mm: 17.5
- cover_screw_past_nut_mm: 2.8
- mount_screw_thread_in_insert_mm_M5x16_with_1mm_washer: 5.0
- pinion_torque_at_design_point_Nm: 1.1
- tooth_tangential_force_N: 61.1
- tooth_load_per_face_width_and_module_N_mm2: 2.037
- pitch_line_speed_at_2500_rpm_generator_m_s: 14.14
- wheel_rpm_at_2500_rpm_generator: 7500
- rim_speed_at_2500_rpm_generator_m_s: 83.3
- stress_note: Loads use the Baldor 1 hp at its maximum continuous current (3.30 N m at the generator). No allowable stress is set, so no verdict.

## Inertia

- density_kg_m3: 990.0
- note: Density is a placeholder (A-15). Bearings, bolts and the generator rotor are not included. The wheel figure includes the pinion printed into it.
- wheel_kg_m2: 0.0014434
- output_gear_kg_m2: 0.0001987
- referred_to_generator_shaft_kg_m2: 0.0131889
- simulator_rotorMassKg_equivalent: 0.2886706

## Print set (out/<config>/print): FDM, print orientation

| Plate | File | Turned over | Size on the plate (mm) | Volume (cm³) |
|---|---|---|---|---|
| P1 | P1_housing.stl | no | 252.8 x 256.6 x 71.2 | 435.26 |
| P2 | P2_rotor_wheel.stl | yes | 212.0 x 212.0 x 42.1 | 237.17 |
| P3 | P3_cover.stl | yes | 234.3 x 239.8 x 16.2 | 89.98 |
| P4 | P4_SPARE_axle_sleeve_minus020.stl | no | 11.5 x 11.5 x 17.3 | 0.84 |
| P4 | P4_SPARE_axle_sleeve_minus040.stl | no | 11.5 x 11.5 x 17.1 | 0.83 |
| P4 | P4_SPARE_output_gear_plus015.stl | yes | 112.0 x 111.9 x 35.0 | 142.75 |
| P4 | P4_SPARE_output_gear_plus030.stl | yes | 112.0 x 111.9 x 35.0 | 142.19 |
| P4 | P4_axle_sleeve.stl | no | 11.5 x 11.5 x 17.5 | 0.85 |
| P4 | P4_output_gear.stl | yes | 112.0 x 111.9 x 35.0 | 143.3 |

## What has to be printed and bought

| Item | Quantity | Kind |
|---|---|---|
| housing | 1 | printed |
| rotor_wheel (wheel with pinion) | 1 | printed |
| output_gear | 1 | printed |
| output_gear spares, socket +0.15, +0.3 mm per face | 2 | printed |
| cover | 1 | printed |
| axle_sleeve (17.5 mm long) | 1 | printed |
| axle_sleeve spares, 17.3, 17.1 mm long | 2 | printed |
| ball bearing 608-2RS, 8 x 22 x 7 | 2 | shelf (20 pcs) |
| axle: 8 mm stainless rod cut to 64.0 mm | 1 | shelf (8 x 300 mm, 10 pcs) |
| M5 x 16 socket-head screw + M5 flat washer, into the dyno inserts | 4 | shelf kit |
| M4 x 20 socket-head screw + M4 nut + M4 washer, cover | 3 | shelf kit |
| 1/4 NPT male x 1/4 in industrial quick-connect plug | 1 | NOT on the shelf: ask the organisers or buy |
