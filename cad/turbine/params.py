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
    d.r_socket_boss = p.socket_major_dia / 2 + p.socket_extra_clearance + p.socket_wall

    # ---- axial stack -----------------------------------------------------------------------
    d.z_sock0 = p.hub_protrusion - p.socket_depth          # socket mouth: 1 mm off the mount face, as in the organisers' STEP
    d.z_sock1 = d.z_sock0 + p.socket_depth                 # socket bottom = hub tip
    d.socket_cap = p.socket_cap_min
    if d.geared:
        # output gear: its front face is flush with the closed end of the socket boss, so it prints flat without supports
        d.z_g1 = d.z_sock1 + p.socket_cap_min              # front face of both gears
        d.z_g0 = d.z_g1 - p.gear_face_width                # back face of both gears
        d.z_gear_boss1 = d.z_g1
        d.z_pad1 = d.z_g0 - p.gear_axial_clearance         # top of the axle pad
        d.z_rb0 = d.z_g0 + 0.5                             # rear bearing: 0.5 mm inside the pinion
        d.z_rb1 = d.z_rb0 + p.bearing_width                # = rear shoulder in the hub
        d.z_p0 = d.z_g1 + p.gear_axial_float               # chamber floor, back face
        d.z_p1 = d.z_p0 + p.partition_thickness            # chamber floor, front face
        d.z_floor = d.z_p1
    else:
        d.z_p0 = d.z_p1 = d.z_floor = p.base_thickness     # the base plate is the back wall of the chamber
        d.z_wheel_boss1 = d.z_sock1 + p.socket_cap_min     # end of the wheel's socket boss
    d.z_w0 = d.z_floor + p.wheel_back_clearance            # disc back face
    d.z_w1 = d.z_w0 + p.disc_thickness                     # blade root
    d.z_b1 = d.z_w1 + p.blade_height                       # blade free end
    d.z_s1 = d.z_b1 + p.shroud_thickness                   # shroud front face
    d.z_c0 = d.z_s1 + p.wheel_front_clearance              # cover inner face
    d.z_c1 = d.z_c0 + p.cover_thickness
    d.z_jet = (d.z_w1 + d.z_b1) / 2                        # nozzle axis height: blade mid-height
    if d.geared:
        d.z_hub1 = d.z_w1 + p.hub_front_above_disc         # front face of the wheel hub = front face of the front bearing
        d.z_fb1 = d.z_hub1
        d.z_fb0 = d.z_fb1 - p.bearing_width
        d.z_fseat0 = d.z_fb0 - 0.6                         # front seat is cut deeper: the sleeve, not a shoulder, sets this bearing
        d.z_cover_hub0 = d.z_hub1 + 3.0                    # wide part of the cover hub starts here; below it only the tip
        d.sleeve_length = d.z_fb0 - d.z_rb1
        d.axle_hole_r = (p.axle_dia + p.axle_hole_clearance) / 2
        d.seat_r = (p.bearing_od + p.bearing_seat_clearance) / 2
        d.r_pocket_d = d.gear_tip_r + p.gear_radial_clearance      # pocket round the output gear
        d.r_pocket_r = d.pinion_tip_r + p.gear_radial_clearance + 0.5   # pocket round the pinion
        d.r_floor_hole = d.pinion_tip_r + 2.0              # the pinion passes through the floor on assembly
        # wheel neck between the pinion and the floor: stays clear of the output gear tips by the radial clearance
        d.r_neck = min(p.wheel_hub_dia / 2, d.centre_distance - d.gear_tip_r - p.gear_radial_clearance)
        d.r_tab = d.r_ring_out + 5.5                       # cover screw circle: the nut clears the casing wall
        # nut trap in each housing tab: the screw passes the cover, cover_nut_engage of plastic, then the nut
        d.z_nut1 = d.z_c0 - p.cover_nut_engage             # top of the nut slot
        d.z_nut0 = d.z_nut1 - p.cover_nut_height - 0.4     # bottom of the nut slot
        d.z_tab0 = d.z_nut0 - 3.0                          # bottom of the tab
        d.cover_screw_past_nut = p.cover_screw_length - (p.cover_thickness + p.cover_nut_engage + p.cover_nut_height)
        # fixed axle: rod pressed into a blind hole in the pad, its front end in a blind hole in the cover hub
        d.z_rod0 = p.axle_pad_hole_floor
        d.z_cover_hole1 = d.z_c1 - p.cover_axle_cap
        d.z_rod1 = d.z_cover_hole1 - p.axle_end_clearance
        d.rod_length = d.z_rod1 - d.z_rod0
        d.rod_in_pad = d.z_rb0 - d.z_rod0
        if d.z_fseat0 <= d.z_rb1 + 3:
            raise ValueError("no room for the sleeve between the two bearings: raise hub_front_above_disc or the stack")
        if d.r_neck <= p.bearing_shoulder_id / 2 + 2.0:
            raise ValueError("wheel neck too thin: the output gear tips come too close to the rotor axis")
    d.engine_depth = max(d.z_c1, getattr(d, "z_wheel_boss1", 0.0))

    # ---- nozzle -------------------------------------------------------------------------------
    # Distances s are measured upstream along the jet axis from the point P where the axis meets r_out. In the jet
    # plane the axis passes the rotor axis at h = r_out cos(jet angle); a point at s lies t = t_P + s from that foot.
    al = math.radians(p.jet_angle_deg)
    d.h_jet, d.t_P = d.r_out * math.cos(al), d.r_out * math.sin(al)
    rho = lambda s: math.sqrt(d.h_jet**2 + (d.t_P + s) ** 2)                       # distance of an axis point from the rotor axis
    s_at = lambda radius: math.sqrt(max(radius**2 - d.h_jet**2, 0.0)) - d.t_P       # station where the axis reaches `radius`
    d.nozzle_rho = rho

    def s_enclosed(r_bore, wall):
        """Smallest s at which a bore of radius r_bore keeps `wall` of material between itself and the chamber bore.

        The point of the bore nearest the rotor axis lies in the jet plane, r_bore off the axis towards the rotor axis.
        """
        a = d.h_jet - r_bore - wall
        return math.sqrt(max(d.r_ring_in**2 - a * a, 0.0)) - d.t_P

    d.exit_dia = p.throat_dia * math.sqrt(p.exit_area_ratio)
    d.l_div = (d.exit_dia - p.throat_dia) / (2 * math.tan(math.radians(p.nozzle_divergence_half_angle_deg))) if p.exit_area_ratio > 1 else 0.0
    d.l_conv = (p.nozzle_inlet_bore_dia - p.throat_dia) / (2 * math.tan(math.radians(p.nozzle_convergence_half_angle_deg)))
    # bore profile relative to the exit face (u = s - s_exit), from the exit face to the end of the converging cone
    rel = [(0.0, d.exit_dia / 2), (d.l_div, p.throat_dia / 2), (d.l_div + p.nozzle_throat_land, p.throat_dia / 2),
           (d.l_div + p.nozzle_throat_land + d.l_conv, p.nozzle_inlet_bore_dia / 2)]
    need = 0.0
    for (u0, r0), (u1, r1) in zip(rel[:-1], rel[1:]):
        for k in range(41):
            f = k / 40
            u, r = u0 + f * (u1 - u0), r0 + f * (r1 - r0)
            need = max(need, s_enclosed(r, p.nozzle_exit_wall) - u)
    d.s_exit = need                                        # exit face: every bore station upstream of it is fully enclosed
    d.s_throat0 = d.s_exit + d.l_div
    d.s_throat1 = d.s_throat0 + p.nozzle_throat_land
    d.s_conv1 = d.s_throat1 + d.l_conv
    d.s_chamber = s_at(d.r_ring_in)                        # the jet axis enters the chamber here
    d.free_jet_length = d.s_exit                           # from the exit face to P on the wheel rim
    d.jet_pocket_r = p.jet_pocket_dia_ratio * d.exit_dia / 2

    # inlet port: 1/4-18 NPT, printed thread or plain tap-drill hole
    d.npt_pitch = 25.4 / p.npt_tpi
    d.npt_h = p.npt_thread_height_factor * d.npt_pitch
    d.npt_major_face = p.npt_pitch_dia_at_face + d.npt_h   # internal thread major diameter at the port face
    d.npt_minor_face = p.npt_pitch_dia_at_face - d.npt_h
    d.port_r_max = d.npt_major_face / 2 + p.npt_print_allowance / 2 + 0.05 if p.npt_thread == "printed" else p.npt_tap_drill_dia / 2
    if p.npt_thread not in ("printed", "tap_drill"):
        raise ValueError("npt_thread must be 'printed' or 'tap_drill'")
    d.s_port0 = max(d.s_conv1 + p.nozzle_inlet_bore_length, s_enclosed(d.port_r_max, p.nozzle_min_wall))
    d.s_port1 = d.s_port0 + p.npt_port_depth               # outer end face of the boss
    d.throat_area = math.pi * p.throat_dia**2 / 4
    d.exit_area = math.pi * d.exit_dia**2 / 4

    def bore_r(s):
        """Radius of the nozzle bore at station s (exit face to the start of the port)."""
        pts = [(d.s_exit + u, r) for u, r in rel] + [(d.s_port0, p.nozzle_inlet_bore_dia / 2)]
        for (s0, r0), (s1, r1) in zip(pts[:-1], pts[1:]):
            if s0 <= s <= s1:
                return r0 + (r1 - r0) * ((s - s0) / (s1 - s0) if s1 > s0 else 0.0)
        raise ValueError("station outside the bore")
    d.nozzle_bore_r = bore_r
    return d


def bill_of_parts(p, d) -> list[dict]:
    """What has to be printed and what has to be bought, for the current layout."""
    if d.geared:
        spares = ", ".join(f"+{c:g}" for c in p.socket_spare_extra_clearances)
        return [
            {"part": "housing", "qty": 1, "kind": "printed"},
            {"part": "rotor_wheel (wheel with pinion)", "qty": 1, "kind": "printed"},
            {"part": "output_gear", "qty": 1, "kind": "printed"},
            {"part": f"output_gear spares, socket {spares} mm per face", "qty": len(p.socket_spare_extra_clearances), "kind": "printed"},
            {"part": "cover", "qty": 1, "kind": "printed"},
            {"part": f"axle_sleeve ({d.sleeve_length:.1f} mm long)", "qty": 1, "kind": "printed"},
            {"part": "axle_sleeve spares, " + ", ".join(f"{d.sleeve_length + o:.1f}" for o in p.sleeve_spare_length_offsets) + " mm long", "qty": len(p.sleeve_spare_length_offsets), "kind": "printed"},
            {"part": f"ball bearing 608-2RS, {p.bearing_id:g} x {p.bearing_od:g} x {p.bearing_width:g}", "qty": 2, "kind": "shelf (20 pcs)"},
            {"part": f"axle: 8 mm stainless rod cut to {d.rod_length:.1f} mm", "qty": 1, "kind": "shelf (8 x 300 mm, 10 pcs)"},
            {"part": "M5 x 16 socket-head screw + M5 flat washer, into the dyno inserts", "qty": int(p.mount_bolt_count), "kind": "shelf kit"},
            {"part": f"M4 x {p.cover_screw_length:g} socket-head screw + M4 nut + M4 washer, cover", "qty": int(p.cover_screw_count), "kind": "shelf kit"},
            {"part": "1/4 NPT male x 1/4 in industrial quick-connect plug", "qty": int(p.nozzle_count), "kind": "NOT on the shelf: ask the organisers or buy"},
        ]
    return [
        {"part": "cover", "qty": 1, "kind": "printed"},
        {"part": "turbine_housing", "qty": 1, "kind": "printed"},
        {"part": "rotor_wheel", "qty": 1, "kind": "printed"},
        {"part": "mount_plate", "qty": 1, "kind": "printed"},
        {"part": "cover to housing bolts (holes sized for M4)", "qty": int(p.housing_bolt_count), "kind": "bought (not designed, A-09)"},
        {"part": "mount bolts M5 into the dyno inserts", "qty": int(p.mount_bolt_count), "kind": "bought (length not set)"},
        {"part": "1/4 NPT male quick-connect fitting", "qty": int(p.nozzle_count), "kind": "provided"},
    ]
