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
            "mass_g_at_placeholder_density": round(vol * p.density * 1e-6, 1) if part["kind"] == "printed" else None,
            "bbox_mm": [round(bb.xlen, 1), round(bb.ylen, 1), round(bb.zlen, 1)],
        })
    return rows


def interferences(parts):
    """Common volume of every pair of bodies. Anything above a sliver means two bodies occupy the same space."""
    out = []
    for (na, a), (nb, b) in itertools.combinations(parts.items(), 2):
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
        pairs += [("pinion_shaft", "gearcase", "pinion to gear case"), ("output_gear", "gearcase", "output gear to gear case"),
                  ("output_gear", "turbine_housing", "output gear boss to partition"), ("pinion_shaft", "output_gear", "tooth flanks in mesh (backlash)"),
                  ("pinion_shaft", "turbine_housing", "shaft to bearing boss"), ("output_gear", "REF_dyno_mount", "output gear to dyno mount face"),
                  ("rotor_wheel", "bearing_front", "wheel collar on the bearing inner ring (0 = seated)")]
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
    head_r, head_h = 4.25, 5.0
    for k, xy in enumerate(g.mount_bolt_positions(p)):
        head = cq.Workplane("XY").workplane(offset=p.base_thickness + 0.01).center(*xy).circle(head_r).extrude(head_h)
        clash = {name: round(_volume(head.intersect(part["shape"])), 2) for name, part in parts.items() if part["kind"] != "reference"}
        clash = {k2: v for k2, v in clash.items() if v > 1e-3}
        column = cq.Workplane("XY").workplane(offset=p.base_thickness + head_h).center(*xy).circle(head_r).extrude(d.z_c1)
        hit = column.intersect(parts["turbine_housing"]["shape"])
        above = round(hit.val().BoundingBox().zmin - (p.base_thickness + head_h), 1) if hit.solids().size() else None
        rows.append({"bolt": k, "xy": [round(xy[0], 1), round(xy[1], 1)], "plate": "gearcase", "head": "socket head on the flange",
                     "socket_head_clashes_with": clash, "free_height_above_head_mm": above})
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
        if part["kind"] != "printed":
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
        out["pinion_shaft_kg_m2"] = izz("pinion_shaft")
        out["output_gear_kg_m2"] = izz("output_gear")
        rotor += out["pinion_shaft_kg_m2"]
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
        "npt_boss_wall_radial_mm": round((p.nozzle_boss_dia - p.npt_major_dia) / 2, 2),
        "npt_boss_wall_under_cover_mm": round(min(p.nozzle_boss_dia / 2, d.z_c0 - d.z_jet) - p.npt_major_dia / 2, 2),
        "socket_mouth_above_mount_face_mm": round(d.z_sock0, 2),
        "socket_bottom_thickness_mm": round(d.socket_cap, 2),
    }
    if d.geared:
        torque_pinion = p.design_torque_generator / d.ratio              # N m, gear loss ignored
        f_t = 2 * torque_pinion / (2 * d.pinion_pitch_r * 1e-3)           # N
        D, bore = p.bearing_id - p.shaft_fit_clearance, p.tie_bolt_clear_dia
        tau = 16 * torque_pinion * 1e3 * D / (math.pi * (D**4 - bore**4))  # MPa
        out.update({
            "gear_teeth": [d.z1, d.z2],
            "gear_ratio_actual": round(d.ratio, 4),
            "centre_distance_mm": round(d.centre_distance, 3),
            "contact_ratio": round(d.contact_ratio, 3),
            "course_rule_min_teeth_17": d.z1 >= 17,
            "course_rule_contact_ratio_1.2": d.contact_ratio >= 1.2,
            "output_gear_rim_between_root_and_boss_mm": round(d.gear_root_r - d.r_socket_boss, 2),
            "pinion_torque_at_design_point_Nm": round(torque_pinion, 3),
            "tooth_tangential_force_N": round(f_t, 1),
            "tooth_load_per_face_width_and_module_N_mm2": round(f_t / (p.gear_face_width * p.gear_module), 3),
            "shaft_journal_wall_mm": round((D - bore) / 2, 2),
            "shaft_journal_torsion_stress_MPa": round(tau, 2),
            "hex_drive_fits_inside_journal": p.wheel_drive_hex_af / math.cos(math.radians(30)) <= D,
            "stress_note": "Loads use the Baldor 1 hp at its maximum continuous current (3.30 N m at the generator). No allowable stress is set, so no verdict.",
        })
    return out
