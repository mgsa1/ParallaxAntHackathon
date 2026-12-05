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


def socket_cut(p, d, extra=None):
    """Volume to remove for the female socket, mouth at d.z_sock0, depth from the spec.

    `extra` (default socket_extra_clearance) is added to every face on top of the spec's own clearance."""
    e = p.socket_extra_clearance if extra is None else extra
    prof = spline_profile(p.socket_major_dia + 2 * e, p.socket_minor_dia + 2 * e, p.socket_slot_width + 2 * e, p.socket_corner_radius, int(p.socket_slots))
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


def output_gear(p, d, extra=None):
    """Big gear. Its boss carries the female socket and rides on the dyno hub. Front face flush with the closed socket end."""
    gear, _ = spur_gear(p, d.z2, d.z_g0, d.z_g1)
    body = gear.union(_cyl(d.r_socket_boss, d.z_sock0, d.z_gear_boss1))
    return body.cut(socket_cut(p, d, extra))


def _crush_ribs(p, seat_r, z0, z1, at=(0.0, 0.0), count=None):
    """Ribs standing crush_rib_height into a round seat of radius seat_r, from z0 to z1 (embedded 0.1 mm in the wall)."""
    n = int(count or p.crush_rib_count)
    length = p.crush_rib_height + 0.1
    rib = cq.Workplane("XY").box(length, p.crush_rib_width, z1 - z0, centered=(False, True, False))
    rib = rib.translate((seat_r - p.crush_rib_height, 0, z0))
    solids = [rib.rotate((0, 0, 0), (0, 0, 1), k * 360.0 / n + 180.0 / n).val() for k in range(n)]
    return cq.Workplane("XY").add(cq.Compound.makeCompound(solids)).translate((at[0], at[1], 0))


def bearings(p, d):
    """The two 608 bearings (bought), as plain rings, for the clash checks."""
    at = (d.centre_distance, 0.0)
    rear = _ring(p.bearing_od / 2, p.bearing_id / 2, d.z_rb0, d.z_rb1, at)
    front = _ring(p.bearing_od / 2, p.bearing_id / 2, d.z_fb0, d.z_fb1, at)
    return rear, front


def axle_rod(p, d):
    """The 8 mm rod (bought, cut to length): pressed into the pad, located at the front by the cover hub."""
    return _cyl(p.axle_dia / 2, d.z_rod0, d.z_rod1, (d.centre_distance, 0.0))


def axle_sleeve(p, d, offset=0.0):
    """Printed sleeve between the two bearing inner rings, clamped with them between the pad step and the cover hub."""
    return _ring(p.axle_step_dia / 2, d.axle_hole_r, d.z_rb1, d.z_fb0 + offset, (d.centre_distance, 0.0))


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
        pinion, _ = spur_gear(p, d.z1, d.z_g0, d.z_g1)
        if d.z1 % 2 == 0:                           # turn half a tooth so a tooth space faces the output gear
            pinion = pinion.rotate((0, 0, 0), (0, 0, 1), 180.0 / d.z1)
        wheel = wheel.union(pinion)
        wheel = wheel.union(_cyl(d.r_neck, d.z_g1 - 0.01, d.z_p1))                 # neck through the floor, clear of the output gear tips
        wheel = wheel.union(_cyl(p.wheel_hub_dia / 2, d.z_p1, d.z_hub1))           # hub carrying the front bearing
        # rear bearing seat inside the pinion (open to the back), shoulder bore, front seat (open to the front)
        wheel = wheel.cut(_cyl(d.seat_r, d.z_g0 - 1, d.z_rb1))
        wheel = wheel.cut(_cyl(p.bearing_shoulder_id / 2, d.z_rb1 - 0.01, d.z_fseat0 + 0.01))
        wheel = wheel.cut(_cyl(d.seat_r, d.z_fseat0, d.z_hub1 + 1))
        # 45 deg cone from the front seat down to the shoulder bore instead of a flat step: the wheel prints front face
        # down, and a flat step there would need support inside the bearing seat. The front bearing never touches it.
        r_sh = p.bearing_shoulder_id / 2
        cone = cq.Solid.makeCone(r_sh, d.seat_r, d.seat_r - r_sh, cq.Vector(0, 0, d.z_fseat0 - (d.seat_r - r_sh)), cq.Vector(0, 0, 1))
        wheel = wheel.cut(cq.Workplane("XY").add(cone))
        wheel = wheel.union(_crush_ribs(p, d.seat_r, d.z_g0 + 1.0, d.z_rb1))        # 1 mm lead-in at each mouth
        wheel = wheel.union(_crush_ribs(p, d.seat_r, d.z_fseat0, d.z_hub1 - 1.0))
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


def _revolve_x(points):
    clean = [points[0]]
    for q in points[1:]:
        if math.hypot(q[0] - clean[-1][0], q[1] - clean[-1][1]) > 1e-6:
            clean.append(q)
    return cq.Workplane("XY").polyline(clean).close().revolve(360.0, (0, 0, 0), (1, 0, 0))


def _nozzle_bore(p, d):
    """Bore from the exit face (square to the jet) through throat and cone to the start of the port. Local +X = upstream."""
    r_t, r_e, r_i = p.throat_dia / 2, d.exit_dia / 2, p.nozzle_inlet_bore_dia / 2
    return _revolve_x([(d.s_exit, 0.0), (d.s_exit, r_e), (d.s_throat0, r_t), (d.s_throat1, r_t), (d.s_conv1, r_i),
                       (d.s_port0 + 0.5, r_i), (d.s_port0 + 0.5, 0.0)])


def _jet_pocket(p, d):
    """Free-jet passage cut in the casing, from the exit face down to P on the wheel rim."""
    return cq.Workplane("YZ").circle(d.jet_pocket_r).extrude(d.s_exit + 0.5).translate((-0.5, 0, 0))


def _npt_along_z(p, d):
    """(cut, ridge) for the 1/4 NPT internal thread along +Z, deep end at z = 0, port face at z = npt_port_depth.

    The cut is a cone at the thread major diameter; the ridge is the internal thread, a 60 deg tooth swept along a
    right-hand conical helix (taper 1 in 16 on diameter). The crest is truncated to a 0.1 mm flat.
    """
    L, pitch, taper = p.npt_port_depth, d.npt_pitch, p.npt_taper_on_dia
    r_face = d.npt_major_face / 2 + p.npt_print_allowance / 2         # print allowance opens the whole thread
    r_deep = r_face - L * taper / 2
    cut = cq.Solid.makeCone(r_deep - 0.3 * taper, r_face + 0.7 * taper, L + 1.0, cq.Vector(0, 0, -0.3), cq.Vector(0, 0, 1))
    emb, wb, wc = 0.05, 0.47 * pitch, 0.05
    tooth = (wb - wc) / math.tan(math.radians(30))
    helix = cq.Wire.makeHelix(pitch, L + 2 * pitch, r_deep + emb - pitch * taper / 2, center=cq.Vector(0, 0, -pitch),
                              dir=cq.Vector(0, 0, 1), angle=math.degrees(math.atan(taper / 2)), lefthand=False)
    x0, z0 = helix.startPoint().x, helix.startPoint().z
    prof = cq.Wire.makePolygon([cq.Vector(x0, 0, z0 - wb), cq.Vector(x0, 0, z0 + wb), cq.Vector(x0 - tooth, 0, z0 + wc),
                                cq.Vector(x0 - tooth, 0, z0 - wc)], close=True)
    ridge = cq.Workplane("XY").add(cq.Solid.sweep(prof, [], helix, makeSolid=True, isFrenet=True))
    ridge = ridge.intersect(cq.Workplane("XY").circle(r_face + 2).extrude(L))
    return cq.Workplane("XY").add(cut), ridge


def _nozzle_port(p, d):
    """(cut, add) for the inlet port in the nozzle's local frame (+X upstream)."""
    if p.npt_thread == "printed":
        cut, ridge = _npt_along_z(p, d)
        move = lambda w: w.rotate((0, 0, 0), (0, 1, 0), 90.0).translate((d.s_port0, 0, 0))
        return move(cut), move(ridge)
    cut = cq.Workplane("YZ").circle(p.npt_tap_drill_dia / 2).extrude(p.npt_port_depth + 1.0).translate((d.s_port0, 0, 0))
    return cut, None


def _nozzle_boss(p, d):
    return cq.Workplane("YZ").circle(p.nozzle_boss_dia / 2).extrude(d.s_port1)


def _place(shape, frame):
    angle, offset = frame
    return shape.rotate((0, 0, 0), (0, 0, 1), angle).translate(offset)


# ---------------------------------------------------------------------------------------------
# enclosure
# ---------------------------------------------------------------------------------------------
def housing_lug_positions(p, d):
    n = int(p.housing_bolt_count)
    return [_polar(d.r_lug, p.housing_bolt_phase_deg + k * 360.0 / n, (d.centre_distance, 0.0)) for k in range(n)]


def mount_bolt_positions(p):
    n = int(p.mount_bolt_count)
    return [_polar(p.mount_bolt_circle_dia / 2, p.mount_bolt_phase_deg + k * 360.0 / n) for k in range(n)]


def cover_tab_positions(p, d):
    n = int(p.cover_screw_count)
    return [_polar(d.r_tab, p.cover_screw_phase_deg + k * 360.0 / n, (d.centre_distance, 0.0)) for k in range(n)]


def housing(p, d):
    """One-piece housing of the geared layout.

    From the back: the gear case (open at the back, the dyno mount face closes it) with the mount-screw seats, the axle
    pad and its ribs; the floor of the turbine chamber; the casing ring round the wheel with the nozzle, the 1/4 NPT
    port and three tabs with M4 nut traps for the cover.
    """
    at = (d.centre_distance, 0.0)
    wall = p.gearcase_wall
    case_outer = _cyl(d.r_pocket_d + wall, 0.0, d.z_p0).union(_cyl(d.r_pocket_r + wall, 0.0, d.z_p0, at))
    body = case_outer
    for xy in mount_bolt_positions(p):
        body = body.union(_cyl(p.mount_seat_boss_dia / 2, 0.0, p.mount_seat_thickness, xy))
    # floor over the gear case and the casing disc, then the casing ring and the tabs
    body = body.union(_cyl(d.r_pocket_d + wall, d.z_p0, d.z_p1)).union(_cyl(d.r_ring_out, d.z_p0, d.z_c0, at))
    for xy in cover_tab_positions(p, d):
        body = body.union(_cyl(p.cover_tab_radius, d.z_tab0, d.z_c0, xy))
    for k in range(int(p.nozzle_count)):
        body = body.union(_place(_nozzle_boss(p, d), _nozzle_frame(p, d, k)))
    # pockets for the two gears (open at the back), the floor hole for the pinion, and the turbine chamber
    body = body.cut(_cyl(d.r_pocket_d, -1.0, d.z_p0))
    body = body.cut(_cyl(d.r_pocket_r, -1.0, d.z_p0, at))
    body = body.cut(_cyl(d.r_floor_hole, d.z_p0 - 1.0, d.z_p1 + 1.0, at))
    body = body.cut(_cyl(d.r_ring_in, d.z_p1, d.z_c1 + 20.0, at))
    # axle pad with three ribs to the pocket wall, and the step that touches the rear bearing inner ring
    pad = _cyl(p.axle_pad_dia / 2, 0.0, d.z_pad1, at)
    for k in range(3):
        rib = cq.Workplane("XY").box(d.r_pocket_r + wall / 2, p.pad_rib_thickness, d.z_pad1, centered=(False, True, False))
        pad = pad.union(rib.rotate((0, 0, 0), (0, 0, 1), k * 120.0).translate((at[0], at[1], 0)))
    pad = pad.union(_cyl(p.axle_step_dia / 2, d.z_pad1 - 0.01, d.z_rb0, at))
    body = body.union(pad)
    hole_r = d.axle_hole_r
    body = body.cut(_cyl(hole_r, d.z_rod0, d.z_rb0 + 1.0, at)).union(_crush_ribs(p, hole_r, d.z_rod0, d.z_rb0 - 1.0, at))
    # mount screws: clearance hole through the seat, access well from the seat to the front
    for xy in mount_bolt_positions(p):
        body = body.cut(_cyl(p.mount_bolt_clear_dia / 2, -1.0, p.mount_seat_thickness + 0.01, xy))
        body = body.cut(_cyl(p.mount_well_dia / 2, p.mount_seat_thickness, d.z_c1 + 20.0, xy))
    # nozzle: bore, port and thread, free-jet pocket
    for k in range(int(p.nozzle_count)):
        frame = _nozzle_frame(p, d, k)
        body = body.cut(_place(_nozzle_bore(p, d), frame))
        cut, add = _nozzle_port(p, d)
        body = body.cut(_place(cut, frame))
        if add is not None:
            body = body.union(_place(add, frame))
        body = body.cut(_place(_jet_pocket(p, d), frame))
    # cover tabs: screw hole and a nut trap that opens away from the rotor axis
    for k, xy in enumerate(cover_tab_positions(p, d)):
        ang = p.cover_screw_phase_deg + k * 360.0 / int(p.cover_screw_count)
        body = body.cut(_cyl(p.cover_screw_clear_dia / 2, d.z_tab0 - 1.0, d.z_c0 + 1.0, xy))
        slot = cq.Workplane("XY").box(20.0, p.cover_nut_af + p.fit_clearance, d.z_nut1 - d.z_nut0, centered=(False, True, False))
        slot = slot.union(_hex(p.cover_nut_af + p.fit_clearance, 0.0, d.z_nut1 - d.z_nut0))
        body = body.cut(slot.rotate((0, 0, 0), (0, 0, 1), ang).translate((xy[0], xy[1], d.z_nut0)))
    return body


def cover_geared(p, d):
    """Front plate: exhaust opening with a stiffening lip, spokes with ribs, and the hub that holds the front of the axle."""
    at = (d.centre_distance, 0.0)
    body = _ring(d.r_ring_out, d.r_eye, d.z_c0, d.z_c1, at)
    body = body.union(_ring(d.r_eye + p.cover_lip_thickness, d.r_eye, d.z_c0 - p.cover_lip_height, d.z_c0 + 0.01, at))
    for xy in cover_tab_positions(p, d):
        body = body.union(_cyl(p.cover_tab_radius, d.z_c0, d.z_c1, xy))
    for k in range(int(p.cover_spoke_count)):
        ang = p.cover_spoke_phase_deg + k * 360.0 / int(p.cover_spoke_count)
        spoke = cq.Workplane("XY").box(d.r_eye + 1.0, p.cover_spoke_width, d.z_c1 - d.z_c0, centered=(False, True, False)).translate((0, 0, d.z_c0))
        rib = cq.Workplane("XY").box(d.r_eye + 0.5, p.cover_rib_width, p.cover_rib_height + 0.01, centered=(False, True, False)).translate((0, 0, d.z_c0 - p.cover_rib_height))
        body = body.union(spoke.union(rib).rotate((0, 0, 0), (0, 0, 1), ang).translate((at[0], at[1], 0)))
    body = body.union(_cyl(p.cover_hub_dia / 2, d.z_cover_hub0, d.z_c1, at))
    body = body.union(_cyl(p.axle_step_dia / 2, d.z_hub1, d.z_cover_hub0 + 0.01, at))
    body = body.cut(_cyl(d.axle_hole_r, d.z_hub1 - 1.0, d.z_cover_hole1, at))
    for xy in cover_tab_positions(p, d):
        body = body.cut(_cyl(p.cover_screw_clear_dia / 2, d.z_c0 - 1.0, d.z_c1 + 1.0, xy))
    # notch round the full-height nozzle boss. The housing's chamber cut trims the boss at the casing bore, so the
    # notch is trimmed the same way (0.5 mm short of the bore): the cover stays closed in front of the wheel.
    for k in range(int(p.nozzle_count)):
        clear = cq.Workplane("YZ").circle(p.nozzle_boss_dia / 2 + 0.5).extrude(d.s_port1 + 5.0).translate((-5.0, 0, 0))
        clear = _place(clear, _nozzle_frame(p, d, k)).cut(_cyl(d.r_ring_in - 0.5, d.z_c0 - 20.0, d.z_c1 + 20.0, at))
        body = body.cut(clear)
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
    """Direct layout: casing around the wheel with the nozzle(s)."""
    at = (d.centre_distance, 0.0)
    z_bottom = p.base_thickness
    body = _ring(d.r_ring_out, d.r_ring_in, d.z_floor, d.z_c0, at)
    for xy in housing_lug_positions(p, d):
        body = body.union(_cyl(p.lug_radius, z_bottom, d.z_c0, xy))
    # nozzle bosses, trimmed between the bottom of the housing and the cover
    slab = cq.Workplane("XY").workplane(offset=z_bottom).rect(BIG, BIG).extrude(d.z_c0 - z_bottom)
    for k in range(int(p.nozzle_count)):
        body = body.union(_place(_nozzle_boss(p, d), _nozzle_frame(p, d, k)).intersect(slab))
    body = body.cut(_cyl(d.r_ring_in, d.z_floor, d.z_c0 + 1, at))                  # re-open the chamber
    for k in range(int(p.nozzle_count)):
        frame = _nozzle_frame(p, d, k)
        body = body.cut(_place(_nozzle_bore(p, d), frame))
        cut, add = _nozzle_port(p, d)
        body = body.cut(_place(cut, frame))
        if add is not None:
            body = body.union(_place(add, frame))
        body = body.cut(_place(_jet_pocket(p, d), frame))
    for xy in housing_lug_positions(p, d):
        body = body.cut(_cyl(p.housing_bolt_clear_dia / 2, z_bottom - 1, d.z_c0 + 1, xy))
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
    """Return {name: {"shape": Workplane, "kind": 'printed' | 'spare' | 'bought' | 'reference', "colour": rgb}}.

    'spare' parts are printed too but sit to the side of the assembly (they are alternatives, not extra parts).
    """
    parts = {}

    def add(name, shape, kind, colour):
        parts[name] = {"shape": shape, "kind": kind, "colour": COLOURS[colour]}

    add("rotor_wheel", rotor_wheel(p, d), "printed", "rotor")
    if d.geared:
        add("housing", housing(p, d), "printed", "printed")
        add("cover", cover_geared(p, d), "printed", "printed")
        add("output_gear", output_gear(p, d), "printed", "gear")
        add("axle_sleeve", axle_sleeve(p, d), "printed", "printed")
        rear, front = bearings(p, d)
        add("bearing_rear", rear, "bought", "bought")
        add("bearing_front", front, "bought", "bought")
        add("axle_rod", axle_rod(p, d), "bought", "bought")
        for k, extra in enumerate(p.socket_spare_extra_clearances):
            spare = output_gear(p, d, extra).translate((-(d.r_pocket_d + 20.0) - k * (2 * d.gear_tip_r + 10.0), -(d.r_ring_out + 80.0), 0))
            add(f"SPARE_output_gear_plus{round(extra * 100):03d}", spare, "spare", "gear")
        for k, off in enumerate(p.sleeve_spare_length_offsets):
            spare = axle_sleeve(p, d, off).translate((-d.centre_distance - (d.r_pocket_d + 20.0) - k * 20.0, -(d.r_ring_out + 80.0) + 2 * d.gear_tip_r, 0))
            add(f"SPARE_axle_sleeve_minus{round(-off * 100):03d}", spare, "spare", "printed")
    else:
        add("turbine_housing", turbine_housing(p, d), "printed", "printed")
        add("cover", cover(p, d), "printed", "printed")
        add("mount_plate", mount_plate(p, d), "printed", "printed")
    hub, mount = dyno_reference(p, d)
    add("REF_dyno_hub", hub, "reference", "reference")
    add("REF_dyno_mount", mount, "reference", "reference")
    return parts
