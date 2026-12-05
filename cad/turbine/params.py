"""Load the parameter file and compute every dimension that follows from it.

Frame used by all geometry: the dyno shaft is the Z axis through the origin, the mount face is z = 0 and the
engine sits at z > 0. In the geared layout the rotor axis is parallel to Z at (centre_distance, 0).
"""
from __future__ import annotations

import json
import math
import pathlib
from types import SimpleNamespace

CAD_DIR = pathlib.Path(__file__).resolve().parents[1]
DEFAULT_PARAMS = CAD_DIR / "params.json"


def load(config: str | pathlib.Path | None = None):
    """Return (values, meta, config_name). `config` is an optional JSON file of overrides."""
    base = json.loads(DEFAULT_PARAMS.read_text())
    meta = {k: dict(v) for k, v in base["parameters"].items()}
    name = base.get("config_name", "default")
    if config:
        over = json.loads(pathlib.Path(config).read_text())
        name = over.get("config_name", pathlib.Path(config).stem)
        for key, entry in over.get("overrides", {}).items():
            if key not in meta:
                raise KeyError(f"override for unknown parameter '{key}'")
            if isinstance(entry, dict):
                meta[key].update(entry)
            else:
                meta[key]["value"] = entry
                meta[key]["note"] = (meta[key].get("note", "") + f" Overridden by {pathlib.Path(config).name}.").strip()
    values = SimpleNamespace(**{k: v["value"] for k, v in meta.items()})
    return values, meta, name


def derive(p) -> SimpleNamespace:
    """All dependent dimensions. Nothing here is an independent choice."""
    d = SimpleNamespace()
    d.geared = p.layout == "geared"
    if p.layout not in ("geared", "direct"):
        raise ValueError("layout must be 'geared' or 'direct'")

    # ---- gears -----------------------------------------------------------------------------
    m = p.gear_module
    d.z1 = int(p.pinion_teeth)
    d.z2 = max(d.z1, int(round(p.gear_ratio * d.z1)))
    d.ratio = d.z2 / d.z1 if d.geared else 1.0
    d.centre_distance = m * (d.z1 + d.z2) / 2 if d.geared else 0.0
    d.pinion_pitch_r, d.gear_pitch_r = m * d.z1 / 2, m * d.z2 / 2
    d.pinion_tip_r, d.gear_tip_r = d.pinion_pitch_r + m, d.gear_pitch_r + m
    d.pinion_root_r = d.pinion_pitch_r - (1 + p.gear_tip_clearance_factor) * m
    d.gear_root_r = d.gear_pitch_r - (1 + p.gear_tip_clearance_factor) * m
    # contact ratio of a standard (unshifted) pair, textbook formula
    pa = math.radians(p.pressure_angle_deg)
    rb1, rb2 = d.pinion_pitch_r * math.cos(pa), d.gear_pitch_r * math.cos(pa)
    d.contact_ratio = (math.sqrt(d.pinion_tip_r**2 - rb1**2) + math.sqrt(d.gear_tip_r**2 - rb2**2)
                       - (d.pinion_pitch_r + d.gear_pitch_r) * math.sin(pa)) / (math.pi * m * math.cos(pa))

    # ---- wheel, radial ---------------------------------------------------------------------
    d.r_out = p.jet_radius + p.blade_radial_chord / 2      # blade outer edge = wheel outer radius
    d.r_in = p.jet_radius - p.blade_radial_chord / 2       # blade inner edge
    d.r_ring_in = d.r_out + p.tip_clearance                # casing bore
    d.r_ring_out = d.r_ring_in + p.ring_wall
    d.r_eye = d.r_in - p.exhaust_eye_margin                # exhaust opening in the cover
    d.r_lug = d.r_ring_out + p.lug_radius - 1.5            # housing bolt circle radius (lugs overlap the wall by 1.5 mm)
    pitch_target = p.blade_pitch_to_chord * p.blade_radial_chord
    d.blade_count = max(3, int(round(2 * math.pi * p.jet_radius / pitch_target)))
    d.blade_pitch = 2 * math.pi * p.jet_radius / d.blade_count
    d.r_socket_boss = p.socket_major_dia / 2 + p.socket_wall

    # ---- axial stack -----------------------------------------------------------------------
    d.z_sock0 = p.hub_protrusion - p.socket_depth          # socket mouth: 1 mm off the mount face, as in the organisers' STEP
    d.z_sock1 = d.z_sock0 + p.socket_depth                 # socket bottom = hub tip
    if d.geared:
        d.z_g0 = p.base_thickness + p.gear_axial_clearance # gear faces
        d.z_g1 = d.z_g0 + p.gear_face_width
        d.brg_stack = 2 * p.bearing_width + p.bearing_gap
        d.z_boss0 = d.z_g1 + p.shaft_shoulder              # back end of the bearing boss
        d.z_p1 = d.z_boss0 + d.brg_stack                   # partition front face = boss front face
        d.z_p0 = d.z_p1 - p.partition_thickness            # partition back face
        need = d.z_sock1 + p.socket_cap_min + p.gear_axial_float
        if d.z_p0 < need:                                  # make room for the output gear boss by lengthening the shoulder
            shift = need - d.z_p0
            d.z_boss0 += shift
            d.z_p0 += shift
            d.z_p1 += shift
        d.z_gear_boss1 = d.z_p0 - p.gear_axial_float       # end of the output gear boss
        d.socket_cap = d.z_gear_boss1 - d.z_sock1
        d.z_floor = d.z_p1                                 # floor of the turbine chamber
    else:
        d.z_p0 = d.z_p1 = d.z_floor = p.base_thickness     # the base plate is the back wall of the chamber
        d.socket_cap = p.socket_cap_min
        d.z_wheel_boss1 = d.z_sock1 + p.socket_cap_min     # end of the wheel's socket boss
    d.z_w0 = d.z_floor + p.wheel_back_clearance            # disc back face
    d.z_w1 = d.z_w0 + p.disc_thickness                     # blade root
    d.z_b1 = d.z_w1 + p.blade_height                       # blade free end
    d.z_s1 = d.z_b1 + p.shroud_thickness                   # shroud front face
    d.z_c0 = d.z_s1 + p.wheel_front_clearance              # cover inner face
    d.z_c1 = d.z_c0 + p.cover_thickness
    d.z_jet = (d.z_w1 + d.z_b1) / 2                        # nozzle axis height: blade mid-height
    d.z_hub1 = d.z_w0 + p.wheel_hub_length                 # front end of the wheel hub (geared)
    d.engine_depth = max(d.z_c1, getattr(d, "z_wheel_boss1", 0.0), d.z_hub1 if d.geared else 0.0)

    # ---- nozzle (distances s are measured upstream from the point P where the jet axis meets r_out) ----
    al = math.radians(p.jet_angle_deg)
    rho = lambda s: math.sqrt(d.r_out**2 + s**2 + 2 * d.r_out * s * math.sin(al))   # distance of an axis point from the rotor axis
    s_at = lambda radius: -d.r_out * math.sin(al) + math.sqrt((d.r_out * math.sin(al)) ** 2 + radius**2 - d.r_out**2)
    d.nozzle_rho = rho
    d.exit_dia = p.throat_dia * math.sqrt(p.exit_area_ratio)
    d.s_exit = s_at(d.r_ring_in)                           # the bore reaches the casing bore here
    d.l_div = (d.exit_dia - p.throat_dia) / (2 * math.tan(math.radians(p.nozzle_divergence_half_angle_deg))) if p.exit_area_ratio > 1 else 0.0
    d.s_throat0 = d.s_exit + d.l_div
    d.s_throat1 = d.s_throat0 + p.nozzle_throat_land
    d.l_conv = (p.nozzle_inlet_bore_dia - p.throat_dia) / (2 * math.tan(math.radians(p.nozzle_convergence_half_angle_deg)))
    d.s_conv1 = d.s_throat1 + d.l_conv
    s_port_min = s_at(d.r_ring_in + p.npt_tap_drill_dia / 2 + p.nozzle_min_wall)    # keep a wall between port and chamber
    d.s_port0 = max(d.s_conv1 + p.nozzle_inlet_bore_length, s_port_min)
    d.s_port1 = d.s_port0 + p.npt_port_depth               # outer end face of the boss
    d.throat_area = math.pi * p.throat_dia**2 / 4
    d.exit_area = math.pi * d.exit_dia**2 / 4
    return d


def bill_of_parts(p, d) -> list[dict]:
    """What has to be printed and what has to be bought, for the current layout."""
    rows = [
        {"part": "cover", "qty": 1, "kind": "printed"},
        {"part": "turbine_housing", "qty": 1, "kind": "printed"},
        {"part": "rotor_wheel", "qty": 1, "kind": "printed"},
        {"part": "gearcase" if d.geared else "mount_plate", "qty": 1, "kind": "printed"},
    ]
    if d.geared:
        rows += [
            {"part": "output_gear", "qty": 1, "kind": "printed"},
            {"part": "pinion_shaft", "qty": 1, "kind": "printed"},
            {"part": "bearing_spacer", "qty": 1, "kind": "printed"},
            {"part": f"bearing {p.bearing_id:g} x {p.bearing_od:g} x {p.bearing_width:g}", "qty": 2, "kind": "bought (size is a placeholder, A-14)"},
            {"part": "tie bolt through the shaft, with nut and washer (hole sized for M5)", "qty": 1, "kind": "bought (not designed, A-14)"},
            {"part": "gear case to turbine housing bolts (holes sized for M4)", "qty": 4, "kind": "bought (not designed, A-09)"},
        ]
    rows += [
        {"part": "cover to housing bolts (holes sized for M4)", "qty": int(p.housing_bolt_count), "kind": "bought (not designed, A-09)"},
        {"part": "mount bolts M5 into the dyno inserts", "qty": int(p.mount_bolt_count), "kind": "bought (length not set, A-01)"},
        {"part": "1/4 NPT male quick-connect fitting", "qty": int(p.nozzle_count), "kind": "provided or bought (A-07)"},
    ]
    return rows
