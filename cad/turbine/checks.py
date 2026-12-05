"""Measurements and checks on the generated solids. Numbers only: no pass/fail is given where the limit is not known."""
from __future__ import annotations

import itertools
import math

import cadquery as cq
import numpy as np

from . import geometry as g


def _solid(part):
    return part["shape"].val()


def _volume(shape) -> float:
    return sum(s.Volume() for s in shape.solids().vals()) if shape.solids().size() else 0.0


def part_table(parts, p):
    rows = []
    for name, part in parts.items():
        shape = part["shape"]
        solids = shape.solids().vals()
        bb = shape.val().BoundingBox()
        vol = sum(s.Volume() for s in solids)
        rows.append({
            "part": name, "kind": part["kind"], "solids": len(solids), "valid": all(s.isValid() for s in solids),
            "volume_cm3": round(vol / 1000, 2),
            "mass_g_at_placeholder_density": round(vol * p.density * 1e-6, 1) if part["kind"] in ("printed", "spare") else None,
            "bbox_mm": [round(bb.xlen, 1), round(bb.ylen, 1), round(bb.zlen, 1)],
        })
    return rows


PRESS_FITS = {("rotor_wheel", "bearing_rear"), ("rotor_wheel", "bearing_front"), ("housing", "axle_rod")}


def interferences(parts, press_fits=False):
    """Common volume of every pair of bodies. Anything above a sliver means two bodies occupy the same space.

    Pairs in PRESS_FITS overlap on purpose (crush ribs); they are returned only when press_fits is True.
    """
    out = []
    for (na, a), (nb, b) in itertools.combinations(parts.items(), 2):
        if ((na, nb) in PRESS_FITS or (nb, na) in PRESS_FITS) != press_fits:
            continue
        ba, bb = a["shape"].val().BoundingBox(), b["shape"].val().BoundingBox()
        if ba.xmax < bb.xmin or bb.xmax < ba.xmin or ba.ymax < bb.ymin or bb.ymax < ba.ymin or ba.zmax < bb.zmin or bb.zmax < ba.zmin:
            continue
        common = _volume(a["shape"].intersect(b["shape"]))
        if common > 1e-3:
            out.append({"a": na, "b": nb, "common_volume_mm3": round(common, 3)})
    return out


def clearances(parts, p, d):
    """Smallest gap between pairs that must not touch, or that touch on purpose (gap 0)."""
    pairs = [("rotor_wheel", "turbine_housing", "wheel to casing (radial tip gap or back gap, whichever is smaller)"),
             ("rotor_wheel", "cover", "wheel to cover")]
    if d.geared:
        pairs = [("rotor_wheel", "housing", "wheel to housing (tip gap, back gap, pinion to pad and pocket, neck in the floor hole)"),
                 ("rotor_wheel", "cover", "wheel to cover"),
                 ("rotor_wheel", "output_gear", "tooth flanks in mesh (backlash)"),
                 ("output_gear", "housing", "output gear to housing (pocket wall, floor)"),
                 ("output_gear", "REF_dyno_mount", "output gear to dyno mount face"),
                 ("rotor_wheel", "axle_sleeve", "wheel bore to sleeve"),
                 ("rotor_wheel", "axle_rod", "wheel bore to rod"),
                 ("housing", "bearing_rear", "pad step on the rear inner ring (0 = seated)"),
                 ("axle_sleeve", "bearing_rear", "sleeve on the rear inner ring (0 = seated)"),
                 ("axle_sleeve", "bearing_front", "sleeve on the front inner ring (0 = seated)"),
                 ("cover", "bearing_front", "cover hub tip on the front inner ring (0 = seated)"),
                 ("cover", "housing", "cover on the casing (0 = seated)"),
                 ("cover", "axle_rod", "rod end to cover hub")]
    else:
        pairs += [("rotor_wheel", "mount_plate", "wheel to mount plate"), ("rotor_wheel", "REF_dyno_mount", "wheel boss to dyno mount face")]
    out = []
    for a, b, what in pairs:
        if a in parts and b in parts:
            out.append({"between": f"{a} / {b}", "what": what, "gap_mm": round(_solid(parts[a]).distance(_solid(parts[b])), 3)})
    # side clearance of the socket on the hub, measured on a hub shortened by 1 mm so the bottom contact does not hide it
    carrier = "output_gear" if d.geared else "rotor_wheel"
    prof = g.spline_profile(p.hub_major_dia, p.hub_minor_dia, p.hub_tooth_width, p.socket_corner_radius, int(p.socket_slots))
    short_hub = cq.Workplane("XY").workplane(offset=d.z_sock0 + 0.5).placeSketch(prof).extrude(p.socket_depth - 1.5)
    out.append({"between": f"{carrier} / dyno hub", "what": "socket side clearance on the hub (spec: 0.25 on every face)",
                "gap_mm": round(_solid(parts[carrier]).distance(short_hub.val()), 3)})
    return out


def mount_bolt_access(parts, p, d):
    """Room for the mount screws.

    Geared layout: M5 socket-head screws (head 8.5 x 5 mm, from memory) stand on the gear-case flange; does the head
    clash with anything, and how much height is free above it under the turbine housing?
    Direct layout: the holes are countersunk so flat-head screws sit flush under the wheel; the figure that matters
    is the gap between the plate and the back of the wheel disc.
    """
    rows = []
    if not d.geared:
        for k, xy in enumerate(g.mount_bolt_positions(p)):
            rows.append({"bolt": k, "xy": [round(xy[0], 1), round(xy[1], 1)], "plate": "mount_plate", "head": "countersunk, flush with the plate",
                         "socket_head_clashes_with": {}, "free_height_above_head_mm": round(d.z_w0 - p.base_thickness, 1)})
        return rows
    head_r, head_h = 5.0, 5.0                                    # M5 socket head 8.5 mm with a 10 mm washer, from memory
    fitted_later = {"rotor_wheel", "cover", "axle_rod", "axle_sleeve", "bearing_rear", "bearing_front"}
    for k, xy in enumerate(g.mount_bolt_positions(p)):
        z0 = p.mount_seat_thickness + 0.01
        head = cq.Workplane("XY").workplane(offset=z0).center(*xy).circle(head_r).extrude(head_h)
        clash = {name: round(_volume(head.intersect(part["shape"])), 2) for name, part in parts.items() if part["kind"] not in ("reference", "spare")}
        clash = {k2: v for k2, v in clash.items() if v > 1e-3}
        key = cq.Workplane("XY").workplane(offset=z0 + head_h).center(*xy).circle(2.5).extrude(400.0)
        blocked = sorted(name for name, part in parts.items() if part["kind"] not in ("reference", "spare") and name not in fitted_later
                         and _volume(key.intersect(part["shape"])) > 1e-3)
        under = [name for name in sorted(fitted_later & set(parts)) if _volume(key.intersect(parts[name]["shape"])) > 1e-3]
        rows.append({"bolt": k, "xy": [round(xy[0], 1), round(xy[1], 1)], "plate": "housing", "head": f"socket head on a {p.mount_seat_thickness:g} mm seat",
                     "socket_head_clashes_with": clash, "free_height_above_head_mm": None if not blocked else 0.0,
                     "hex_key_path_blocked_by": blocked, "covered_later_by": under})
    return rows


def _footprint(shape, step_deg=1.0):
    """Smallest axis-aligned footprint of the part when it is turned about Z: (angle, x size, y size). Uses a fine mesh."""
    verts, _ = shape.tessellate(0.1, 0.1)
    pts = np.array([(v.x, v.y) for v in verts])
    best = None
    for angle in np.arange(0.0, 180.0, step_deg):
        a = math.radians(angle)
        x = pts[:, 0] * math.cos(a) - pts[:, 1] * math.sin(a)
        y = pts[:, 0] * math.sin(a) + pts[:, 1] * math.cos(a)
        size = (float(x.max() - x.min()), float(y.max() - y.min()))
        if best is None or max(size) < max(best[1:]) - 1e-6:
            best = (float(angle), *size)
    return best


def build_volume_fit(parts, p):
    """Does each printed part fit the two printers lying flat as modelled (Z up), turned about Z to its best angle?

    Only a size check against the stated build volumes. Print orientation, packing of several parts in one SLS
    build, and any margin the printer needs at the bed edge are not considered.
    """
    rows = []
    for name, part in parts.items():
        if part["kind"] not in ("printed", "spare"):
            continue
        solid = part["shape"].val()
        angle, sx, sy = _footprint(solid)
        sz = solid.BoundingBox().zlen
        row = {"part": name, "turn_about_z_deg": round(angle, 1), "footprint_mm": [round(sx, 1), round(sy, 1)], "height_mm": round(sz, 1)}
        for label, vol in (("sls", p.sls_build_volume), ("fdm", p.fdm_build_volume)):
            flat = (sx <= vol[0] and sy <= vol[1] or sx <= vol[1] and sy <= vol[0]) and sz <= vol[2]
            row[f"fits_{label}_flat"] = bool(flat)
            row[f"margin_{label}_mm"] = round(min(max(vol[0], vol[1]) - max(sx, sy), min(vol[0], vol[1]) - min(sx, sy)), 1)
        rows.append(row)
    return rows


def inertia(parts, p, d):
    """Polar moment of inertia of the turning parts, at the placeholder density."""
    rho = p.density * 1e-9                                   # kg per mm^3

    def izz(name):
        m = cq.Shape.matrixOfInertia(_solid(parts[name]))    # about the body's own centre of mass, unit density, mm^5
        return m[2][2] * rho * 1e-6                          # kg m^2

    out = {"density_kg_m3": p.density, "note": "Density is a placeholder (A-15). Bearings, bolts and the generator rotor are not included."}
    out["wheel_kg_m2"] = izz("rotor_wheel")
    rotor = out["wheel_kg_m2"]
    if d.geared:
        out["note"] += " The wheel figure includes the pinion printed into it."
        out["output_gear_kg_m2"] = izz("output_gear")
        out["referred_to_generator_shaft_kg_m2"] = out["output_gear_kg_m2"] + d.ratio**2 * rotor
    else:
        out["referred_to_generator_shaft_kg_m2"] = rotor
    # the simulator models the wheel as a uniform disc of the jet radius: mass that gives the same inertia at the wheel shaft
    out["simulator_rotorMassKg_equivalent"] = 2 * rotor / (p.jet_radius * 1e-3) ** 2
    return {k: (round(v, 7) if isinstance(v, float) else v) for k, v in out.items()}


def design_numbers(p, d):
    """Derived figures a reviewer will want to see. Stress figures are given without a verdict: no allowable is set."""
    out = {
        "blade_count": d.blade_count,
        "blade_pitch_at_jet_radius_mm": round(d.blade_pitch, 2),
        "blade_pitch_to_chord": round(d.blade_pitch / p.blade_radial_chord, 3),
        "wheel_outer_dia_mm": round(2 * d.r_out, 1),
        "casing_outer_dia_mm": round(2 * d.r_ring_out, 1),
        "engine_depth_from_mount_face_mm": round(d.engine_depth, 1),
        "nozzle_throat_area_mm2": round(d.throat_area, 3),
        "nozzle_exit_dia_mm": round(d.exit_dia, 3),
        "jet_exit_dia_to_blade_height": round(d.exit_dia / p.blade_height, 3),
        "nozzle_length_throat_to_port_face_mm": round(d.s_port1 - d.s_throat0, 1),
        "npt_boss_wall_radial_mm": round(p.nozzle_boss_dia / 2 - d.port_r_max, 2),
        "npt_boss_wall_towards_cover_mm": round((p.nozzle_boss_dia / 2 if d.geared else min(p.nozzle_boss_dia / 2, d.z_c0 - d.z_jet)) - d.port_r_max, 2),
        "socket_mouth_above_mount_face_mm": round(d.z_sock0, 2),
        "socket_bottom_thickness_mm": round(d.socket_cap, 2),
    }
    out["nozzle_exit_face_upstream_of_rim_mm"] = round(d.s_exit, 2)
    out["free_jet_length_in_exit_diameters"] = round(d.s_exit / d.exit_dia, 2)
    out["nozzle_port_thread"] = p.npt_thread
    out["npt_internal_major_dia_at_face_mm"] = round(d.npt_major_face, 3)
    out["npt_internal_minor_dia_at_face_mm"] = round(d.npt_minor_face, 3)
    if d.geared:
        torque_pinion = p.design_torque_generator / d.ratio              # N m, gear loss ignored
        f_t = 2 * torque_pinion / (2 * d.pinion_pitch_r * 1e-3)           # N
        out.update({
            "gear_teeth": [d.z1, d.z2],
            "gear_ratio_actual": round(d.ratio, 4),
            "centre_distance_mm": round(d.centre_distance, 3),
            "contact_ratio": round(d.contact_ratio, 3),
            "course_rule_min_teeth_17": d.z1 >= 17,
            "course_rule_contact_ratio_1.2": d.contact_ratio >= 1.2,
            "output_gear_tip_dia_mm": round(2 * d.gear_tip_r, 2),
            "output_gear_rim_between_root_and_boss_mm": round(d.gear_root_r - d.r_socket_boss, 2),
            "pinion_root_wall_over_bearing_seat_mm": round(d.pinion_root_r - d.seat_r, 2),
            "bearing_centres_apart_mm": round((d.z_fb0 + d.z_fb1) / 2 - (d.z_rb0 + d.z_rb1) / 2, 2),
            "axle_rod_length_mm": round(d.rod_length, 2),
            "axle_rod_pressed_into_pad_mm": round(d.rod_in_pad, 2),
            "axle_sleeve_length_mm": round(d.sleeve_length, 2),
            "cover_screw_past_nut_mm": round(d.cover_screw_past_nut, 2),
            "mount_screw_thread_in_insert_mm_M5x16_with_1mm_washer": round(16.0 - p.mount_seat_thickness - 1.0, 2),
            "pinion_torque_at_design_point_Nm": round(torque_pinion, 3),
            "tooth_tangential_force_N": round(f_t, 1),
            "tooth_load_per_face_width_and_module_N_mm2": round(f_t / (p.gear_face_width * p.gear_module), 3),
            "pitch_line_speed_at_2500_rpm_generator_m_s": round(2500 * 2 * math.pi / 60 * d.gear_pitch_r * 1e-3, 2),
            "wheel_rpm_at_2500_rpm_generator": round(2500 * d.ratio),
            "rim_speed_at_2500_rpm_generator_m_s": round(2500 * d.ratio * 2 * math.pi / 60 * d.r_out * 1e-3, 1),
            "stress_note": "Loads use the Baldor 1 hp at its maximum continuous current (3.30 N m at the generator). No allowable stress is set, so no verdict.",
        })
    return out


def farthest_from_dyno_axis(parts):
    """Largest distance from the dyno shaft axis of any engine body (fine mesh), and which body it is."""
    best = (0.0, "")
    for name, part in parts.items():
        if part["kind"] not in ("printed", "bought"):
            continue
        verts, _ = part["shape"].val().tessellate(0.2, 0.2)
        r = max(math.hypot(v.x, v.y) for v in verts)
        best = max(best, (r, name))
    return {"radius_mm": round(best[0], 1), "body": best[1]}


def nozzle_enclosure(parts, p, d, step=0.5):
    """Fraction of a ring of material round the nozzle bore that is really inside the housing, station by station.

    For every station from the exit face to the start of the port, a ring from the bore radius out to the required
    wall (nozzle_exit_wall) is placed round the jet axis. 1.0 means the bore is closed all round with at least that
    wall. The port is checked the same way against nozzle_min_wall.
    """
    name = "housing" if d.geared else "turbine_housing"
    body = parts[name]["shape"]
    frame = g._nozzle_frame(p, d, 0)
    rows = []

    def ring_fraction(s, r_in, wall, length=0.1):
        # short ring, 0.06 mm off the bore so that the cone (slope up to tan 30 deg) does not reach into it
        ring = cq.Workplane("YZ").circle(r_in + wall - 0.02).circle(r_in + 0.06).extrude(length).translate((s - length / 2, 0, 0))
        placed = g._place(ring, frame)
        return _volume(placed.intersect(body)) / _volume(placed)

    s = d.s_exit + 0.3
    while s < d.s_port0 - 0.3:
        rows.append({"s_mm": round(s, 2), "bore_r_mm": round(d.nozzle_bore_r(s), 3), "enclosed": round(ring_fraction(s, d.nozzle_bore_r(s), p.nozzle_exit_wall), 4)})
        s += step
    for s in (d.s_port0 + 0.5, (d.s_port0 + d.s_port1) / 2, d.s_port1 - 0.5):
        rows.append({"s_mm": round(s, 2), "bore_r_mm": round(d.port_r_max, 3), "enclosed": round(ring_fraction(s, d.port_r_max, p.nozzle_min_wall), 4), "port": True})
    worst = min(rows, key=lambda r: r["enclosed"])
    return {"stations": len(rows), "worst": worst, "all_closed": worst["enclosed"] >= 0.999,
            "exit_face_s_mm": round(d.s_exit, 2), "jet_enters_chamber_s_mm": round(d.s_chamber, 2), "rows": rows}
