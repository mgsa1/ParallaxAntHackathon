"""CadQuery builders for every part of the turbine.

Frame: dyno shaft = Z axis through the origin, mount face at z = 0, engine at z > 0.
Geared layout: rotor axis at (centre_distance, 0), parallel to Z. Direct layout: rotor axis = dyno axis.
The wheel turns counter-clockwise seen from the front (+Z looking back at the dyno).

Gear tooth outlines come from freecad.gears (its `pygears` package); everything else is plain solids.
"""
from __future__ import annotations

import math

import cadquery as cq
import numpy as np
from pygears.involute_tooth import InvoluteTooth

BIG = 2000.0


# ---------------------------------------------------------------------------------------------
# small helpers
# ---------------------------------------------------------------------------------------------
def _cyl(r, z0, z1, at=(0.0, 0.0)):
    return cq.Workplane("XY").workplane(offset=z0).center(*at).circle(r).extrude(z1 - z0)


def _ring(r_outer, r_inner, z0, z1, at=(0.0, 0.0)):
    return cq.Workplane("XY").workplane(offset=z0).center(*at).circle(r_outer).circle(r_inner).extrude(z1 - z0)


def _hex(across_flats, z0, z1, at=(0.0, 0.0)):
    return cq.Workplane("XY").workplane(offset=z0).center(*at).polygon(6, across_flats / math.cos(math.radians(30))).extrude(z1 - z0)


def _extrude_sketch(sketch, z0, z1):
    return cq.Workplane("XY").workplane(offset=z0).placeSketch(sketch).extrude(z1 - z0)


def _polar(radius, angle_deg, centre=(0.0, 0.0)):
    a = math.radians(angle_deg)
    return (centre[0] + radius * math.cos(a), centre[1] + radius * math.sin(a))


def _stadium(r_a, r_b, distance):
    """Convex outline around a circle at the origin and a circle at (distance, 0)."""
    if distance <= 1e-9:
        return cq.Sketch().circle(max(r_a, r_b))
    return cq.Sketch().arc((0, 0), r_a, 0.0, 360.0).arc((distance, 0), r_b, 0.0, 360.0).hull()


# ---------------------------------------------------------------------------------------------
# spline (dyno coupling)
# ---------------------------------------------------------------------------------------------
def spline_profile(major_dia, minor_dia, width, corner_radius, count=6):
    """Straight-sided spline outline: `count` teeth or slots of parallel-sided `width` between two diameters."""
    r_major, r_minor = major_dia / 2, minor_dia / 2
    sk = cq.Sketch()
    for k in range(count // 2):                      # each rectangle makes two opposite slots
        sk = sk.rect(2 * r_major + 2, width, angle=k * 360.0 / count)
    sk = sk.circle(r_major, mode="i").circle(r_minor, mode="a").clean()
    if corner_radius > 0:
        sk = sk.reset().vertices().fillet(corner_radius)
    return sk


def socket_cut(p, d):
    """Volume to remove for the female socket, mouth at d.z_sock0, depth from the spec."""
    prof = spline_profile(p.socket_major_dia, p.socket_minor_dia, p.socket_slot_width, p.socket_corner_radius, int(p.socket_slots))
    return _extrude_sketch(prof, d.z_sock0 - 0.01, d.z_sock1)


def dyno_reference(p, d):
    """The organisers' side of the interface, for context and clash checks only: hub and mount face."""
    prof = spline_profile(p.hub_major_dia, p.hub_minor_dia, p.hub_tooth_width, p.socket_corner_radius, int(p.socket_slots))
    hub = _extrude_sketch(prof, 0.0, p.hub_protrusion)
    mount = _ring(p.mount_face_dia / 2, p.mount_center_opening_dia / 2, -10.0, 0.0)
    return hub, mount


# ---------------------------------------------------------------------------------------------
# gears (tooth outline from freecad.gears / pygears)
# ---------------------------------------------------------------------------------------------
def _rot2(points, angle):
    c, s = math.cos(angle), math.sin(angle)
    return points @ np.array([[c, s], [-s, c]])


def _edge(points):
    pts = [cq.Vector(float(x), float(y), 0.0) for x, y in points]
    clean = [pts[0]]
    for q in pts[1:]:
        if (q - clean[-1]).Length > 1e-7:
            clean.append(q)
    if len(clean) < 2:
        return None
    return cq.Edge.makeLine(clean[0], clean[1]) if len(clean) == 2 else cq.Edge.makeSpline(clean)


def gear_outline(module, teeth, pressure_angle_deg, backlash, clearance_factor):
    """Closed wire of a full external spur gear, one tooth centred on +X."""
    tooth = InvoluteTooth(m=module, num_teeth=teeth, pressure_angle=math.radians(pressure_angle_deg), clearance=clearance_factor,
                          shift=0.0, beta=0.0, undercut=False, backlash=backlash, head=0.0, properties_from_tool=False)
    segments = [np.asarray(seg, dtype=float) for seg in tooth.points(num=12)]
    edges = []
    for k in range(teeth):
        angle = k * tooth.phipart
        this = [_rot2(seg, angle) for seg in segments]
        next_start = _rot2(segments[0], angle + tooth.phipart)[0]
        for seg in this:
            edges.append(_edge(seg))
        edges.append(_edge(np.array([this[-1][-1], next_start])))      # root land to the next tooth
    return cq.Wire.assembleEdges([e for e in edges if e is not None]), tooth


def spur_gear(p, teeth, z0, z1):
    wire, tooth = gear_outline(p.gear_module, teeth, p.pressure_angle_deg, p.gear_backlash, p.gear_tip_clearance_factor)
    solid = cq.Solid.extrudeLinear(wire, [], cq.Vector(0, 0, z1 - z0))
    return cq.Workplane("XY").add(solid).translate((0, 0, z0)), tooth


def output_gear(p, d):
    """Big gear. Its boss carries the female socket and rides on the dyno hub."""
    gear, _ = spur_gear(p, d.z2, d.z_g0, d.z_g1)
    body = gear.union(_cyl(d.r_socket_boss, d.z_sock0, d.z_gear_boss1))
    return body.cut(socket_cut(p, d))


def pinion_shaft(p, d):
    """Pinion, bearing journal and wheel-drive hexagon in one piece, hollow for the tie bolt."""
    pinion, _ = spur_gear(p, d.z1, d.z_g0, d.z_g1)
    if d.z1 % 2 == 0:                               # turn half a tooth so a tooth space faces the output gear
        pinion = pinion.rotate((0, 0, 0), (0, 0, 1), 180.0 / d.z1)
    journal_r = (p.bearing_id - p.shaft_fit_clearance) / 2
    body = pinion.union(_cyl(p.bearing_id / 2 + p.bearing_inner_shoulder, d.z_g1, d.z_boss0))
    body = body.union(_cyl(journal_r, d.z_boss0, d.z_p1))
    body = body.union(_hex(p.wheel_drive_hex_af, d.z_p1, d.z_hub1 - 1.0))
    body = body.cut(_cyl(p.tie_bolt_clear_dia / 2, d.z_g0 - 1, d.z_hub1 + 1))
    body = body.cut(_hex(p.tie_nut_across_flats + p.fit_clearance, d.z_g0 - 0.01, d.z_g0 + p.tie_nut_pocket_depth))
    return body.translate((d.centre_distance, 0, 0))


def bearings_and_spacer(p, d):
    at = (d.centre_distance, 0.0)
    rear = _ring(p.bearing_od / 2, p.bearing_id / 2, d.z_boss0, d.z_boss0 + p.bearing_width, at)
    front = _ring(p.bearing_od / 2, p.bearing_id / 2, d.z_p1 - p.bearing_width, d.z_p1, at)
    spacer = _ring(p.bearing_id / 2 + p.bearing_inner_shoulder, p.bearing_id / 2 + 0.1, d.z_boss0 + p.bearing_width, d.z_p1 - p.bearing_width, at)
    return rear, front, spacer


# ---------------------------------------------------------------------------------------------
# wheel
# ---------------------------------------------------------------------------------------------
def blade_section(p):
    """One impulse blade section in a local frame: +x = direction of travel, +y = radially inward, origin at the outer edge.

    The concave (working) face is one circular arc that meets the tangent direction at blade_inlet_angle at the
    outer edge and at blade_exit_angle at the inner edge. The back is an arc through the same end points, bulged
    forward by the maximum thickness. The outline is then grown by half the edge thickness, which rounds both edges.
    """
    e = p.blade_edge_thickness
    chord = p.blade_radial_chord - e
    b1, b2 = math.radians(p.blade_inlet_angle_deg), math.radians(p.blade_exit_angle_deg)
    rho = chord / (math.cos(b1) + math.cos(b2))
    pos = lambda phi: (rho * (math.sin(phi) - math.sin(b1)), rho * (math.cos(b1) - math.cos(phi)))
    lead, trail, mid = (0.0, 0.0), pos(math.pi - b2), pos((b1 + math.pi - b2) / 2)
    cx, cy = -rho * math.sin(b1), rho * math.cos(b1)             # centre of the concave arc
    nx, ny = mid[0] - cx, mid[1] - cy
    n = math.hypot(nx, ny)
    bulge = max(p.blade_max_thickness - e, 0.05)
    back = (mid[0] + bulge * nx / n, mid[1] + bulge * ny / n)
    wp = cq.Workplane("XY").moveTo(*lead).threePointArc(mid, trail).threePointArc(back, lead).close()
    return wp.offset2D(e / 2) if e > 0 else wp


def _blade_ring(p, d):
    overlap = 0.2                                                 # blades are sunk into disc and shroud so the union is clean
    top = d.z_b1 + (overlap if p.shroud_thickness > 0 else 0.0)
    one = blade_section(p).extrude(top - (d.z_w1 - overlap))
    one = one.rotate((0, 0, 0), (0, 0, 1), 90.0).translate((d.r_out - p.blade_edge_thickness / 2, 0, d.z_w1 - overlap))
    solids = [one.rotate((0, 0, 0), (0, 0, 1), k * 360.0 / d.blade_count).val() for k in range(d.blade_count)]
    return cq.Workplane("XY").add(cq.Compound.makeCompound(solids))


def rotor_wheel(p, d):
    """Radial-inflow impulse wheel: disc, blades standing on it, optional shroud ring, and the drive feature."""
    wheel = _cyl(d.r_out, d.z_w0, d.z_w1)
    wheel = wheel.union(_blade_ring(p, d))
    if p.shroud_thickness > 0:
        wheel = wheel.union(_ring(d.r_out, d.r_in, d.z_b1, d.z_s1))
    if d.geared:
        wheel = wheel.union(_cyl(p.wheel_hub_dia / 2, d.z_w0, d.z_hub1))
        wheel = wheel.union(_cyl(p.bearing_id / 2 + p.bearing_inner_shoulder, d.z_p1, d.z_w0))     # collar that seats on the bearing inner ring
        wheel = wheel.cut(_hex(p.wheel_drive_hex_af + p.fit_clearance, d.z_p1 - 1, d.z_hub1 + 1))
    else:
        wheel = wheel.union(_cyl(d.r_socket_boss, d.z_sock0, d.z_wheel_boss1))
        wheel = wheel.cut(socket_cut(p, d))
    return wheel.translate((d.centre_distance, 0, 0))


# ---------------------------------------------------------------------------------------------
# nozzle
# ---------------------------------------------------------------------------------------------
def _nozzle_frame(p, d, index):
    """Rotation about Z and translation that carry the nozzle's local +X axis onto the upstream direction of jet `index`."""
    theta = p.nozzle_position_deg + index * 360.0 / int(p.nozzle_count)
    px, py = _polar(d.r_out, theta, (d.centre_distance, 0.0))
    return theta + p.jet_angle_deg - 90.0, (px, py, d.z_jet)


def _nozzle_bore(p, d):
    r_t, r_e, r_i, r_tap = p.throat_dia / 2, d.exit_dia / 2, p.nozzle_inlet_bore_dia / 2, p.npt_tap_drill_dia / 2
    s_inner = -d.r_out * math.sin(math.radians(p.jet_angle_deg))  # closest approach of the jet axis to the rotor axis; the bore stops there
    pts = [(s_inner, 0.0), (s_inner, r_e), (d.s_exit, r_e), (d.s_throat0, r_t), (d.s_throat1, r_t), (d.s_conv1, r_i),
           (d.s_port0, r_i), (d.s_port0, r_tap), (d.s_port1 + 1.0, r_tap), (d.s_port1 + 1.0, 0.0)]
    clean = [pts[0]]
    for q in pts[1:]:
        if math.hypot(q[0] - clean[-1][0], q[1] - clean[-1][1]) > 1e-6:
            clean.append(q)
    return cq.Workplane("XY").polyline(clean).close().revolve(360.0, (0, 0, 0), (1, 0, 0))


def _nozzle_boss(p, d):
    boss = cq.Workplane("YZ").circle(p.nozzle_boss_dia / 2).extrude(d.s_port1)
    return boss


def _place(shape, frame):
    angle, offset = frame
    return shape.rotate((0, 0, 0), (0, 0, 1), angle).translate(offset)


# ---------------------------------------------------------------------------------------------
# enclosure
# ---------------------------------------------------------------------------------------------
def case_outline_radii(p, d):
    """Inner radii of the gear-case cavity around the dyno axis and around the rotor axis."""
    r_d = d.gear_tip_r + p.gear_radial_clearance
    r_r = max(d.pinion_tip_r + p.gear_radial_clearance, p.bearing_od / 2 + p.bearing_boss_wall + 1.0)
    return r_d, r_r


def case_lug_positions(p, d):
    r_d, r_r = case_outline_radii(p, d)
    rho_d = r_d + p.gearcase_wall + p.lug_radius - 1.5
    rho_r = r_r + p.gearcase_wall + p.lug_radius - 1.5
    return [_polar(rho_d, 120.0), _polar(rho_d, 240.0), _polar(rho_r, 60.0, (d.centre_distance, 0.0)), _polar(rho_r, -60.0, (d.centre_distance, 0.0))]


def housing_lug_positions(p, d):
    n = int(p.housing_bolt_count)
    return [_polar(d.r_lug, p.housing_bolt_phase_deg + k * 360.0 / n, (d.centre_distance, 0.0)) for k in range(n)]


def mount_bolt_positions(p):
    n = int(p.mount_bolt_count)
    return [_polar(p.mount_bolt_circle_dia / 2, p.mount_bolt_phase_deg + k * 360.0 / n) for k in range(n)]


def gearcase(p, d):
    """Plate bolted to the dyno mount, with the wall around the two gears (geared layout)."""
    r_d, r_r = case_outline_radii(p, d)
    inner = _stadium(r_d, r_r, d.centre_distance)
    outer = _stadium(r_d + p.gearcase_wall, r_r + p.gearcase_wall, d.centre_distance)
    body = _cyl(p.mount_face_dia / 2, 0.0, p.base_thickness).union(_extrude_sketch(outer, 0.0, d.z_p0))
    for xy in case_lug_positions(p, d):
        body = body.union(_cyl(p.lug_radius, 0.0, d.z_p0, xy))
    body = body.cut(_extrude_sketch(inner, p.base_thickness, d.z_p0 + 1))
    body = body.cut(_cyl(d.r_socket_boss + p.gear_boss_guide_clearance, -1, p.base_thickness + 1))
    for xy in mount_bolt_positions(p):
        body = body.cut(_cyl(p.mount_bolt_clear_dia / 2, -1, p.base_thickness + 1, xy))
    for xy in case_lug_positions(p, d):
        body = body.cut(_cyl(p.case_bolt_clear_dia / 2, -1, d.z_p0 + 1, xy))
    return body


def mount_plate(p, d):
    """Plate bolted to the dyno mount; it is also the back wall of the turbine chamber (direct layout)."""
    body = _cyl(max(p.mount_face_dia / 2, d.r_ring_out), 0.0, p.base_thickness)
    for xy in housing_lug_positions(p, d):
        body = body.union(_cyl(p.lug_radius, 0.0, p.base_thickness, xy))
    body = body.cut(_cyl(d.r_socket_boss + p.gear_boss_guide_clearance, -1, p.base_thickness + 1))
    for xy in mount_bolt_positions(p):
        body = body.cut(_cyl(p.mount_bolt_clear_dia / 2, -1, p.base_thickness + 1, xy))
        # countersink: the bolt heads sit under the wheel in this layout, so they have to be flush
        cone = cq.Workplane("XY").workplane(offset=p.base_thickness - p.mount_csk_depth).center(*xy).circle(p.mount_bolt_clear_dia / 2) \
            .workplane(offset=p.mount_csk_depth).circle(p.mount_csk_dia / 2).loft(combine=True)
        body = body.cut(cone)
    for xy in housing_lug_positions(p, d):
        body = body.cut(_cyl(p.housing_bolt_clear_dia / 2, -1, p.base_thickness + 1, xy))
    return body


def turbine_housing(p, d):
    """Casing around the wheel with the nozzle(s). In the geared layout it also carries the partition and the bearing boss."""
    at = (d.centre_distance, 0.0)
    z_bottom = d.z_p0 if d.geared else p.base_thickness
    body = _ring(d.r_ring_out, d.r_ring_in, d.z_floor, d.z_c0, at)
    for xy in housing_lug_positions(p, d):
        body = body.union(_cyl(p.lug_radius, z_bottom, d.z_c0, xy))
    if d.geared:
        r_d, r_r = case_outline_radii(p, d)
        outer = _stadium(r_d + p.gearcase_wall, r_r + p.gearcase_wall, d.centre_distance)
        body = body.union(_cyl(d.r_ring_out, d.z_p0, d.z_p1, at)).union(_extrude_sketch(outer, d.z_p0, d.z_p1))
        for xy in case_lug_positions(p, d):
            body = body.union(_cyl(p.lug_radius, d.z_p0, d.z_p1, xy))
        body = body.union(_cyl(p.bearing_od / 2 + p.bearing_boss_wall, d.z_boss0, d.z_p1, at))
    # nozzle bosses, trimmed between the bottom of the housing and the cover
    slab = cq.Workplane("XY").workplane(offset=z_bottom).rect(BIG, BIG).extrude(d.z_c0 - z_bottom)
    for k in range(int(p.nozzle_count)):
        body = body.union(_place(_nozzle_boss(p, d), _nozzle_frame(p, d, k)).intersect(slab))
    body = body.cut(_cyl(d.r_ring_in, d.z_floor, d.z_c0 + 1, at))                  # re-open the chamber
    for k in range(int(p.nozzle_count)):
        body = body.cut(_place(_nozzle_bore(p, d), _nozzle_frame(p, d, k)))
    for xy in housing_lug_positions(p, d):
        body = body.cut(_cyl(p.housing_bolt_clear_dia / 2, z_bottom - 1, d.z_c0 + 1, xy))
    if d.geared:
        seat_r = (p.bearing_od + p.bearing_seat_clearance) / 2
        body = body.cut(_cyl(seat_r, d.z_boss0 - 1, d.z_boss0 + p.bearing_width, at))          # rear bearing seat
        body = body.cut(_cyl(seat_r, d.z_p1 - p.bearing_width, d.z_p1 + 1, at))                # front bearing seat
        body = body.cut(_cyl(p.bearing_od / 2 - p.bearing_seat_shoulder, d.z_boss0 - 1, d.z_p1 + 1, at))   # passage for shaft and spacer
        for xy in case_lug_positions(p, d):
            body = body.cut(_cyl(p.case_bolt_clear_dia / 2, d.z_p0 - 1, d.z_p1 + 1, xy))
    return body


def cover(p, d):
    """Front plate with the exhaust opening."""
    at = (d.centre_distance, 0.0)
    body = _cyl(d.r_ring_out, d.z_c0, d.z_c1, at)
    for xy in housing_lug_positions(p, d):
        body = body.union(_cyl(p.lug_radius, d.z_c0, d.z_c1, xy))
    body = body.cut(_cyl(d.r_eye, d.z_c0 - 1, d.z_c1 + 1, at))
    for xy in housing_lug_positions(p, d):
        body = body.cut(_cyl(p.housing_bolt_clear_dia / 2, d.z_c0 - 1, d.z_c1 + 1, xy))
    return body


# ---------------------------------------------------------------------------------------------
# everything
# ---------------------------------------------------------------------------------------------
COLOURS = {
    "printed": (0.85, 0.85, 0.82), "rotor": (0.15, 0.49, 0.88), "gear": (0.96, 0.45, 0.19),
    "bought": (0.55, 0.57, 0.60), "reference": (0.35, 0.35, 0.35),
}


def build_all(p, d) -> dict:
    """Return {name: {"shape": Workplane, "kind": 'printed' | 'bought' | 'reference', "colour": rgb}}."""
    parts = {}

    def add(name, shape, kind, colour):
        parts[name] = {"shape": shape, "kind": kind, "colour": COLOURS[colour]}

    add("rotor_wheel", rotor_wheel(p, d), "printed", "rotor")
    add("turbine_housing", turbine_housing(p, d), "printed", "printed")
    add("cover", cover(p, d), "printed", "printed")
    if d.geared:
        add("gearcase", gearcase(p, d), "printed", "printed")
        add("output_gear", output_gear(p, d), "printed", "gear")
        add("pinion_shaft", pinion_shaft(p, d), "printed", "gear")
        rear, front, spacer = bearings_and_spacer(p, d)
        add("bearing_spacer", spacer, "printed", "printed")
        add("bearing_rear", rear, "bought", "bought")
        add("bearing_front", front, "bought", "bought")
    else:
        add("mount_plate", mount_plate(p, d), "printed", "printed")
    hub, mount = dyno_reference(p, d)
    add("REF_dyno_hub", hub, "reference", "reference")
    add("REF_dyno_mount", mount, "reference", "reference")
    return parts
