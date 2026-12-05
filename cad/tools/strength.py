"""First-order strength figures for the printed parts of one configuration (hand formulas, no FEA).

Usage: cad/.venv/bin/python cad/tools/strength.py [config.json] > cad/docs/strength_<config>.md

Loads come from the simulator studies (simulator/studies/compare.js, partner.js). Material strengths are datasheet
values for a material family; the team's actual powder and filament are not confirmed. Every formula is a textbook
one applied to a simplified shape, so read the results as orders of magnitude.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import cadquery as cq  # noqa: E402
from turbine import geometry, params  # noqa: E402

cfg = sys.argv[1] if len(sys.argv) > 1 else None
p, meta, name = params.load(cfg)
d = params.derive(p)
if d.geared:
    raise SystemExit("This check is written for the direct layout. Pass cad/configs/direct_r140.json.")

# ---- materials (datasheets, see Sources in the output) -------------------------------------------
MATERIALS = {
    "Nylon 12 (SLS)": {"uts": 50.0, "uts_z": 50.0, "rho": 990.0},      # Formlabs Nylon 12 Powder: 50 MPa; density 0.99 g/cm3
    "PLA (FDM)": {"uts": 39.0, "uts_z": 35.0, "rho": 1240.0},          # Bambu PLA Basic: 39 MPa in plane, 35 MPa across layers; density typical, not confirmed
}
SHEAR = 0.5            # shear strength taken as 0.5 x tensile strength (rule of thumb, not a datasheet value)

# ---- loads (simulator, Baldor 1 hp) ------------------------------------------------------------
T_STALL = 3.8          # N m, largest start torque over all direct-drive cases studied (3.4 to 3.74)
RPM_RUN = 2500.0       # generator rating; the load resistor is picked to stay at or below it
RPM_NOLOAD = (26500.0, 31600.0)   # wheel speed the jet could drive with the electrical load disconnected
P_TANK = {"225 psi": 225 * 6894.757e-6, "125 psi": 125 * 6894.757e-6}   # MPa gauge
T_SHORT = 0.318 * (0.0333 * RPM_RUN) / 0.425          # N m, generator braking torque if its terminals are shorted at 2500 rpm

rows = []


def add(part, load, stress, kind="uts", note=""):
    rows.append((part, load, stress, kind, note))


# ---- 1. wheel: spinning -------------------------------------------------------------------------
r_out = d.r_out * 1e-3
w_run = RPM_RUN * 2 * math.pi / 60
spin = {}
for mat, m in MATERIALS.items():
    v = w_run * r_out
    spin[mat] = m["rho"] * v * v * 1e-6                # free ring: sigma = rho v^2 (upper bound for the blade ring and shroud)
add("rotor_wheel", f"spinning at {RPM_RUN:.0f} rpm (rim speed {w_run * r_out:.0f} m/s), rim treated as a free ring", spin, "uts")

# ---- 2. wheel: one blade taking the whole jet ---------------------------------------------------
F_jet = T_STALL / (p.jet_radius * 1e-3)                # N, tangential
sec = geometry.blade_section(p).extrude(1.0)
solid = sec.val()
A = solid.Volume()
I = cq.Shape.matrixOfInertia(solid)
ixx, iyy, ixy = I[0][0] - A / 12, I[1][1] - A / 12, -I[0][1]
i_min = (ixx + iyy) / 2 - math.hypot((ixx - iyy) / 2, ixy)
c = solid.Center()
c_max = max(math.hypot(v.X - c.x, v.Y - c.y) for v in solid.Vertices())
bb = solid.BoundingBox()
c_max = max(c_max, max(abs(bb.xmax - c.x), abs(bb.xmin - c.x), abs(bb.ymax - c.y), abs(bb.ymin - c.y)))
L = p.blade_height
m_fixed, m_cant = F_jet * L / 8, F_jet * L / 2          # N mm: built in at disc and shroud, or cantilever without shroud
add("rotor_wheel", f"one blade takes the whole jet force at stall ({F_jet:.0f} N), blade held by disc and shroud", m_fixed * c_max / i_min, "uts_z",
    f"section area {A:.1f} mm2, smallest second moment {i_min:.1f} mm4")
add("rotor_wheel", "same, if the shroud ring were left out (blade as a cantilever)", m_cant * c_max / i_min, "uts_z")

# ---- 3. wheel: socket on the dyno hub -----------------------------------------------------------
n = int(p.socket_slots)
h = p.hub_major_dia / 2 - p.socket_minor_dia / 2        # radial overlap of hub tooth and socket
r_m = (p.hub_major_dia / 2 + p.socket_minor_dia / 2) / 2
Lc = p.socket_depth - 1.0                                # 1 mm lead-in on the hub
tooth_w = (2 * math.pi * p.socket_major_dia / 2 - n * p.socket_slot_width) / n
ro, ri = d.r_socket_boss, p.socket_major_dia / 2
jp = math.pi / 2 * (ro**4 - ri**4)
for label, T in ((f"start torque {T_STALL} N m", T_STALL), (f"generator shorted at {RPM_RUN:.0f} rpm, upper bound {T_SHORT:.0f} N m", T_SHORT)):
    add("rotor_wheel", f"socket flanks, {label}: contact pressure", T * 1e3 / (n * r_m * h * Lc), "uts")
    add("rotor_wheel", f"socket teeth, {label}: shear at the root", T * 1e3 / (n * r_m) / (tooth_w * p.socket_depth), "shear")
    add("rotor_wheel", f"socket boss wall, {label}: torsion", T * 1e3 * ro / jp, "shear")

# ---- 4. housing: the only volume at tank pressure is the inlet port and nozzle bore -------------
ri_port = p.npt_major_dia / 2
ro_port = min(p.nozzle_boss_dia / 2, d.z_c0 - d.z_jet, d.z_jet - p.base_thickness)
ri_bore, ro_bore = p.nozzle_inlet_bore_dia / 2, p.nozzle_inlet_bore_dia / 2 + p.nozzle_min_wall
engaged = p.npt_port_depth / 2                           # ASSUMED: half the port depth carries thread load
for label, pr in P_TANK.items():
    add("turbine_housing", f"inlet port at {label}: hoop stress, wall {ro_port - ri_port:.2f} mm at the thinnest side", pr * (ro_port**2 + ri_port**2) / (ro_port**2 - ri_port**2), "uts_z")
    add("turbine_housing", f"nozzle bore at {label}: hoop stress, wall {p.nozzle_min_wall:.1f} mm", pr * (ro_bore**2 + ri_bore**2) / (ro_bore**2 - ri_bore**2), "uts_z")
    push = pr * math.pi * ri_port**2
    add("turbine_housing", f"fitting pushed out at {label} ({push:.0f} N): thread shear over {engaged:.0f} mm (engaged length assumed)",
        push / (math.pi * (p.npt_tap_drill_dia + p.npt_major_dia) / 2 * engaged * 0.5), "shear")

# ---- 5. mount ----------------------------------------------------------------------------------
per_bolt = T_SHORT / (p.mount_bolt_count * p.mount_bolt_circle_dia / 2 * 1e-3)
add("mount_plate", f"generator shorted: {per_bolt:.0f} N per mount screw bearing on the {p.base_thickness:.0f} mm plate (friction ignored)", per_bolt / (5.0 * p.base_thickness), "uts")

# ---- output ------------------------------------------------------------------------------------
out = [f"# Strength figures: {name}", "",
       "Hand formulas on simplified shapes, no FEA, nothing tested. Orders of magnitude only.",
       "Strengths: Nylon 12 (SLS) 50 MPa; PLA (FDM) 39 MPa in the layer plane and 35 MPa across layers (datasheets, see `ASSUMPTIONS.md`; the team's actual powder and filament are not confirmed).",
       f"Shear strength taken as {SHEAR} x tensile strength (rule of thumb). 'Margin' = strength / stress.", "",
       "| Part | Load case | Stress Nylon 12 (MPa) | Margin Nylon 12 | Stress PLA (MPa) | Margin PLA |", "|---|---|---|---|---|---|"]
for part, load, stress, kind, note in rows:
    cells = []
    for mat, m in MATERIALS.items():
        s = stress[mat] if isinstance(stress, dict) else stress
        strength = m["uts"] * SHEAR if kind == "shear" else m[kind if kind != "uts" else "uts"]
        cells += [f"{s:.2f}", f"{strength / s:.0f}x"]
    out.append(f"| {part} | {load}{' (' + note + ')' if note else ''} | " + " | ".join(cells) + " |")

out += ["", "## Overspeed", ""]
for mat, m in MATERIALS.items():
    v_b = math.sqrt(m["uts"] * 1e6 / m["rho"])
    rpm_b = v_b / r_out * 60 / (2 * math.pi)
    J = 0.0047809 * m["rho"] / 990.0                     # wheel inertia from the CAD report, scaled by density
    w_b, w_r = rpm_b * 2 * math.pi / 60, RPM_NOLOAD[1] * 2 * math.pi / 60
    t = -(J * w_r / T_STALL) * (math.log(1 - w_b / w_r) - math.log(1 - w_run / w_r))
    out.append(f"- {mat}: rim reaches its tensile strength near {rpm_b:,.0f} rpm (rim speed {v_b:.0f} m/s, free-ring estimate). "
               f"With the load disconnected at full tank pressure the wheel gets there from {RPM_RUN:.0f} rpm in about {t:.1f} s, carrying about {0.5 * J * w_b**2 / 1000:.1f} kJ.")
out += [f"- Speed the jet could drive the unloaded wheel to: {RPM_NOLOAD[0]:,.0f} to {RPM_NOLOAD[1]:,.0f} rpm (simulator). The wheel fails first.",
        "- The casing wall is not sized to contain the fragments.", "",
        "## Not covered", "",
        "- Stress from tightening a tapered (NPT) thread in a printed boss, and side loads from the hose.",
        "- Leakage through printed walls (FDM layers, SLS porosity).",
        "- Cold: the expanding air is below room temperature (throat about -29 C from a 20 C tank; the tank itself cools as it empties).",
        "- Fatigue, creep, stress concentrations, print defects, layer adhesion below the datasheet value on thin features.",
        f"- Vibration: the wheel is centred only by the spline fit; with the full {(p.socket_major_dia - p.hub_major_dia) / 2:.2f} mm clearance as eccentricity the unbalance force is about "
        f"{0.418 * (p.socket_major_dia - p.hub_major_dia) / 2 * 1e-3 * w_run**2:.0f} N at {RPM_RUN:.0f} rpm (Nylon 12 wheel)."]
print("\n".join(out))
