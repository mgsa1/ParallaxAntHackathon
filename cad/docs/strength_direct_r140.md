# Strength figures: direct_r140

Hand formulas on simplified shapes, no FEA, nothing tested. Orders of magnitude only.
Strengths: Nylon 12 (SLS) 50 MPa; PLA (FDM) 39 MPa in the layer plane and 35 MPa across layers (datasheets, see `ASSUMPTIONS.md`; the team's actual powder and filament are not confirmed).
Shear strength taken as 0.5 x tensile strength (rule of thumb). 'Margin' = strength / stress.

| Part | Load case | Stress Nylon 12 (MPa) | Margin Nylon 12 | Stress PLA (MPa) | Margin PLA |
|---|---|---|---|---|---|
| rotor_wheel | spinning at 2500 rpm (rim speed 38 m/s), rim treated as a free ring | 1.45 | 35x | 1.81 | 22x |
| rotor_wheel | one blade takes the whole jet force at stall (27 N), blade held by disc and shroud (section area 31.5 mm2, smallest second moment 74.3 mm4) | 3.84 | 13x | 3.84 | 9x |
| rotor_wheel | same, if the shroud ring were left out (blade as a cantilever) | 15.35 | 3x | 15.35 | 2x |
| rotor_wheel | socket flanks, start torque 3.8 N m: contact pressure | 0.77 | 65x | 0.77 | 51x |
| rotor_wheel | socket teeth, start torque 3.8 N m: shear at the root | 0.14 | 182x | 0.14 | 142x |
| rotor_wheel | socket boss wall, start torque 3.8 N m: torsion | 0.31 | 81x | 0.31 | 64x |
| rotor_wheel | socket flanks, generator shorted at 2500 rpm, upper bound 62 N m: contact pressure | 12.65 | 4x | 12.65 | 3x |
| rotor_wheel | socket teeth, generator shorted at 2500 rpm, upper bound 62 N m: shear at the root | 2.25 | 11x | 2.25 | 9x |
| rotor_wheel | socket boss wall, generator shorted at 2500 rpm, upper bound 62 N m: torsion | 5.03 | 5x | 5.03 | 4x |
| turbine_housing | inlet port at 225 psi: hoop stress, wall 3.15 mm at the thinnest side | 4.29 | 12x | 4.29 | 8x |
| turbine_housing | nozzle bore at 225 psi: hoop stress, wall 3.0 mm | 3.06 | 16x | 3.06 | 11x |
| turbine_housing | fitting pushed out at 225 psi (229 N): thread shear over 7 mm (engaged length assumed) | 1.68 | 15x | 1.68 | 12x |
| turbine_housing | inlet port at 125 psi: hoop stress, wall 3.15 mm at the thinnest side | 2.39 | 21x | 2.39 | 15x |
| turbine_housing | nozzle bore at 125 psi: hoop stress, wall 3.0 mm | 1.70 | 29x | 1.70 | 21x |
| turbine_housing | fitting pushed out at 125 psi (127 N): thread shear over 7 mm (engaged length assumed) | 0.93 | 27x | 0.93 | 21x |
| mount_plate | generator shorted: 240 N per mount screw bearing on the 6 mm plate (friction ignored) | 7.99 | 6x | 7.99 | 5x |

## Overspeed

- Nylon 12 (SLS): rim reaches its tensile strength near 14,699 rpm (rim speed 225 m/s, free-ring estimate). With the load disconnected at full tank pressure the wheel gets there from 2500 rpm in about 2.3 s, carrying about 5.7 kJ.
- PLA (FDM): rim reaches its tensile strength near 11,600 rpm (rim speed 177 m/s, free-ring estimate). With the load disconnected at full tank pressure the wheel gets there from 2500 rpm in about 2.0 s, carrying about 4.4 kJ.
- Speed the jet could drive the unloaded wheel to: 26,500 to 31,600 rpm (simulator). The wheel fails first.
- The casing wall is not sized to contain the fragments.

## Not covered

- Stress from tightening a tapered (NPT) thread in a printed boss, and side loads from the hose.
- Leakage through printed walls (FDM layers, SLS porosity).
- Cold: the expanding air is below room temperature (throat about -29 C from a 20 C tank; the tank itself cools as it empties).
- Fatigue, creep, stress concentrations, print defects, layer adhesion below the datasheet value on thin features.
- Vibration: the wheel is centred only by the spline fit; with the full 0.25 mm clearance as eccentricity the unbalance force is about 7 N at 2500 rpm (Nylon 12 wheel).
