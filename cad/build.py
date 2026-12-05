#!/usr/bin/env python3
"""Generate the turbine geometry from cad/params.json.

    cad/.venv/bin/python cad/build.py                                  # default configuration
    cad/.venv/bin/python cad/build.py --config cad/configs/direct_r150.json

Writes, under cad/out/<config_name>/:
    step/<part>.step      one file per body
    stl/<part>.stl        printed parts only, in the position they have in the assembly
    assembly.step         every body, named and coloured (this is what goes to Onshape)
    preview/*.svg         line drawings: front, back and a section through both shafts
    report.json, report.md   measurements and checks
and, for the default configuration, cad/PARAMETERS.md (the parameter table).
"""
from __future__ import annotations

import argparse
import datetime
import json
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import cadquery as cq  # noqa: E402

from turbine import checks, geometry, params  # noqa: E402

CAD = pathlib.Path(__file__).resolve().parent


def export(parts, out: pathlib.Path, stl: bool):
    (out / "step").mkdir(parents=True, exist_ok=True)
    assembly = cq.Assembly(name="hackallax_turbine")
    for name, part in parts.items():
        cq.exporters.export(part["shape"], str(out / "step" / f"{name}.step"))
        assembly.add(part["shape"], name=name, color=cq.Color(*part["colour"]))
        if stl and part["kind"] in ("printed", "spare"):
            (out / "stl").mkdir(exist_ok=True)
            cq.exporters.export(part["shape"], str(out / "stl" / f"{name}.stl"), tolerance=0.02, angularTolerance=0.15)
    assembly.save(str(out / "assembly.step"))


# FDM print set (Bambu H2S, PLA-CF): plate, and whether the part is turned over (180 deg about X, a rotation, never a
# mirror, so the thread and the blades keep their hand). Chosen so the large flat face is on the plate:
#   housing      as built: the mount face is the flat back; supports under the floor and the boss (build plate only)
#   rotor_wheel  turned over: rests on the shroud ring; supports only under the disc front inside the blade ring
#   cover        turned over: rests on its flat front face; no supports
#   output_gear  turned over: rests on its front face (closed end of the socket); no supports
#   sleeves      as built; no supports
PRINT_PLAN = [("housing", "P1", False), ("rotor_wheel", "P2", True), ("cover", "P3", True), ("output_gear", "P4", True),
              ("SPARE_output_gear_", "P4", True), ("axle_sleeve", "P4", False), ("SPARE_axle_sleeve_", "P4", False)]


def print_plan_for(name):
    for prefix, plate, flip in PRINT_PLAN:
        if name == prefix or (prefix.endswith("_") and name.startswith(prefix)):
            return plate, flip
    return None


def export_print_set(parts, out: pathlib.Path) -> list[dict]:
    """Each printed part in its print orientation, centred on the origin and standing on z = 0: print/<plate>_<name>.stl/.step."""
    folder = out / "print"
    if folder.exists():
        for f in folder.iterdir():
            f.unlink()
    folder.mkdir(exist_ok=True)
    rows = []
    for name, part in parts.items():
        if part["kind"] not in ("printed", "spare"):
            continue
        plan = print_plan_for(name)
        if plan is None:
            raise SystemExit(f"no print plan for {name}: add it to PRINT_PLAN in build.py")
        plate, flip = plan
        shape = part["shape"]
        if flip:
            shape = shape.rotate((0, 0, 0), (1, 0, 0), 180.0)
        bb = shape.val().BoundingBox()
        shape = shape.translate((-(bb.xmin + bb.xmax) / 2, -(bb.ymin + bb.ymax) / 2, -bb.zmin))
        stem = f"{plate}_{name}"
        cq.exporters.export(shape, str(folder / f"{stem}.stl"), tolerance=0.02, angularTolerance=0.15)
        cq.exporters.export(shape, str(folder / f"{stem}.step"))
        bb = shape.val().BoundingBox()
        rows.append({"plate": plate, "part": name, "file": f"{stem}.stl", "turned_over": flip,
                     "size_mm": [round(bb.xlen, 1), round(bb.ylen, 1), round(bb.zlen, 1)],
                     "volume_cm3": round(shape.val().Volume() / 1000, 2)})
    return sorted(rows, key=lambda r: (r["plate"], r["part"]))


def previews(parts, d, out: pathlib.Path):
    (out / "preview").mkdir(exist_ok=True)
    shown = {n: q for n, q in parts.items() if q["kind"] not in ("reference", "spare")}
    everything = cq.Compound.makeCompound([q["shape"].val() for q in shown.values()])
    opt = {"width": 1400, "height": 1000, "marginLeft": 40, "marginTop": 40, "showAxes": False, "strokeWidth": 0.35, "showHidden": False}
    cq.exporters.export(cq.Workplane("XY").add(everything), str(out / "preview" / "front_iso.svg"), opt={**opt, "projectionDir": (0.6, -0.7, 1.0)})
    cq.exporters.export(cq.Workplane("XY").add(everything), str(out / "preview" / "back_iso.svg"), opt={**opt, "projectionDir": (0.6, -0.7, -1.0)})
    # section through both shaft axes (plane y = 0), seen from -Y
    half = cq.Workplane("XY").box(4000, 2000, 4000, centered=(True, False, True))          # keeps y >= 0
    cut = [q["shape"].intersect(half).val() for q in parts.values() if q["kind"] != "spare"]
    cq.exporters.export(cq.Workplane("XY").add(cq.Compound.makeCompound(cut)), str(out / "preview" / "section.svg"), opt={**opt, "projectionDir": (0.0, -1.0, 0.0)})
    # the wheel alone, seen along the shaft, with the housing: shows blades and nozzle
    casing = "housing" if d.geared else "turbine_housing"
    pair = cq.Compound.makeCompound([parts["rotor_wheel"]["shape"].val(), parts[casing]["shape"].val()])
    cq.exporters.export(cq.Workplane("XY").add(pair), str(out / "preview" / "wheel_and_nozzle_front.svg"), opt={**opt, "projectionDir": (0.0, 0.0, 1.0)})
    if d.geared:
        gears = cq.Compound.makeCompound([parts[n]["shape"].val() for n in ("housing", "output_gear", "rotor_wheel")])
        cq.exporters.export(cq.Workplane("XY").add(gears), str(out / "preview" / "gear_stage_front.svg"), opt={**opt, "projectionDir": (0.0, 0.0, 1.0)})


def parameter_table(meta) -> str:
    lines = ["# Parameters", "",
             "Generated by `cad/build.py` from `cad/params.json`. Do not edit this file; edit `params.json` and rebuild.", "",
             "Status: **spec** = challenge spec, checked against the organisers' STEP files; **team** = stated by the team; "
             "**standard** = standard value quoted from memory, not checked against the standard; "
             "**placeholder** = chosen only so geometry can be generated, not confirmed (see `ASSUMPTIONS.md`).", "",
             "| Parameter | Value | Unit | Status | Source | Note |", "|---|---|---|---|---|---|"]
    for key, e in meta.items():
        value = e["value"] if not isinstance(e["value"], list) else " × ".join(f"{v:g}" for v in e["value"])
        lines.append(f"| `{key}` | {value} | {e.get('unit', '')} | {e['status']} | {e.get('source', '')} | {e.get('note', '')} |")
    return "\n".join(lines) + "\n"


def report_markdown(rep) -> str:
    L = [f"# Build report: {rep['config']}", "", f"Generated {rep['generated']} by `cad/build.py`. Build time {rep['build_seconds']} s.", "",
         f"Layout: **{rep['layout']}**. {rep['counts']['placeholder']} of {rep['counts']['total']} parameters are placeholders, so this geometry is a parametric starting point, not a checked design.", ""]
    L += ["## Bodies", "", "| Body | Kind | Solids | Valid | Volume (cm³) | Mass (g) at placeholder density | Bounding box (mm) |", "|---|---|---|---|---|---|---|"]
    for r in rep["parts"]:
        L.append(f"| {r['part']} | {r['kind']} | {r['solids']} | {r['valid']} | {r['volume_cm3']} | {r['mass_g_at_placeholder_density'] if r['mass_g_at_placeholder_density'] is not None else ''} | {' × '.join(str(v) for v in r['bbox_mm'])} |")
    L += ["", "## Clashes", ""]
    L += ([f"- {c['a']} and {c['b']} share {c['common_volume_mm3']} mm³" for c in rep["interferences"]] or ["No two bodies share volume."])
    L += ["", "## Press fits (overlap on purpose: crush ribs)", ""]
    L += ([f"- {c['a']} and {c['b']}: {c['common_volume_mm3']} mm³ of rib material to crush" for c in rep.get("press_fits", [])] or ["None."])
    nz = rep.get("nozzle_enclosure")
    if nz:
        L += ["", "## Nozzle enclosure", "",
              f"Exit face {nz['exit_face_s_mm']} mm upstream of the point where the jet axis meets the wheel rim; the jet axis enters the chamber {nz['jet_enters_chamber_s_mm']} mm upstream of that point.",
              f"{nz['stations']} stations checked from the exit face to the port face. Worst station: s = {nz['worst']['s_mm']} mm, bore radius {nz['worst']['bore_r_mm']} mm, "
              f"{100 * nz['worst']['enclosed']:.2f} % of the required wall present. **{'Closed all round' if nz['all_closed'] else 'OPEN: the bore breaks into the chamber'}.**"]
    if rep.get("envelope"):
        L += ["", f"Farthest point of the engine from the dyno shaft axis: {rep['envelope']['radius_mm']} mm ({rep['envelope']['body']})."]
    L += ["", "## Gaps", "", "| Between | What | Gap (mm) |", "|---|---|---|"]
    L += [f"| {c['between']} | {c['what']} | {c['gap_mm']} |" for c in rep["clearances"]]
    L += ["", "## Mount screws", "", "| Screw | Position (mm) | Head | Head clashes with | Hex key path from the front blocked by | Covered later by |", "|---|---|---|---|---|---|"]
    L += [f"| {b['bolt']} | {b['xy']} | {b['head']} | {b['socket_head_clashes_with'] or 'nothing'} | {', '.join(b.get('hex_key_path_blocked_by', [])) or 'nothing'} | {', '.join(b.get('covered_later_by', [])) or 'nothing'} |" for b in rep["mount_bolts"]]
    L += ["", "Head taken as a 10 mm washer, 5 mm tall (M5, from memory). The hex key path is a 5 mm column above the head.", "",
          "## Does each printed part fit the printers?", "",
          "Part lying flat as modelled (shaft axis vertical) and turned about that axis to its best angle. Size check only: "
          "orientation for print quality, packing several parts in the one SLS build and any edge margin the printer needs are not considered.", "",
          "| Part | Turned by (deg) | Footprint (mm) | Height (mm) | SLS | Spare on SLS bed (mm) | PLA printer | Spare on PLA bed (mm) |", "|---|---|---|---|---|---|---|---|"]
    L += [f"| {r['part']} | {r['turn_about_z_deg']} | {' x '.join(str(v) for v in r['footprint_mm'])} | {r['height_mm']} | {'yes' if r['fits_sls_flat'] else 'NO'} | {r['margin_sls_mm']} | {'yes' if r['fits_fdm_flat'] else 'NO'} | {r['margin_fdm_mm']} |" for r in rep["build_volume"]]
    L += ["", "## Design numbers", ""]
    L += [f"- {k}: {v}" for k, v in rep["design_numbers"].items()]
    L += ["", "## Inertia", ""]
    L += [f"- {k}: {v}" for k, v in rep["inertia"].items()]
    if rep.get("print_set"):
        L += ["", "## Print set (out/<config>/print): FDM, print orientation", "",
              "| Plate | File | Turned over | Size on the plate (mm) | Volume (cm³) |", "|---|---|---|---|---|"]
        L += [f"| {r['plate']} | {r['file']} | {'yes' if r['turned_over'] else 'no'} | {' x '.join(str(v) for v in r['size_mm'])} | {r['volume_cm3']} |" for r in rep["print_set"]]
    L += ["", "## What has to be printed and bought", "", "| Item | Quantity | Kind |", "|---|---|---|"]
    L += [f"| {r['part']} | {r['qty']} | {r['kind']} |" for r in rep["bill_of_parts"]]
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", help="JSON file with overrides for params.json")
    ap.add_argument("--no-stl", action="store_true")
    ap.add_argument("--no-preview", action="store_true")
    args = ap.parse_args()

    t0 = time.time()
    p, meta, name = params.load(args.config)
    d = params.derive(p)
    parts = geometry.build_all(p, d)
    out = CAD / "out" / name
    out.mkdir(parents=True, exist_ok=True)
    export(parts, out, stl=not args.no_stl)
    print_set = export_print_set(parts, out) if not args.no_stl else []
    if not args.no_preview:
        previews(parts, d, out)

    statuses = [e["status"] for e in meta.values()]
    rep = {
        "config": name, "layout": p.layout, "generated": datetime.datetime.now().isoformat(timespec="seconds"),
        "counts": {"total": len(statuses), **{s: statuses.count(s) for s in ("spec", "team", "standard", "placeholder")}},
        "parameters": {k: e["value"] for k, e in meta.items()},
        "parts": checks.part_table(parts, p),
        "interferences": checks.interferences(parts),
        "press_fits": checks.interferences(parts, press_fits=True),
        "nozzle_enclosure": checks.nozzle_enclosure(parts, p, d),
        "envelope": checks.farthest_from_dyno_axis(parts),
        "clearances": checks.clearances(parts, p, d),
        "mount_bolts": checks.mount_bolt_access(parts, p, d),
        "build_volume": checks.build_volume_fit(parts, p),
        "design_numbers": checks.design_numbers(p, d),
        "inertia": checks.inertia(parts, p, d),
        "bill_of_parts": params.bill_of_parts(p, d),
        "print_set": print_set,
    }
    rep["build_seconds"] = round(time.time() - t0, 1)
    (out / "report.json").write_text(json.dumps(rep, indent=1))
    (out / "report.md").write_text(report_markdown(rep))
    if not args.config:
        (CAD / "PARAMETERS.md").write_text(parameter_table(meta))

    bad = [r["part"] for r in rep["parts"] if r["solids"] != 1 or not r["valid"]]
    nozzle_ok = rep["nozzle_enclosure"]["all_closed"]
    print(f"{name}: {len(parts)} bodies written to {out.relative_to(CAD.parent)} in {rep['build_seconds']} s")
    print(f"  clashes: {len(rep['interferences'])} | bodies that are not one valid solid: {bad or 'none'}")
    for c in rep["interferences"]:
        print(f"    CLASH {c['a']} / {c['b']}: {c['common_volume_mm3']} mm3")
    for c in rep["press_fits"]:
        print(f"    press fit {c['a']} / {c['b']}: {c['common_volume_mm3']} mm3 of crush rib")
    w = rep["nozzle_enclosure"]["worst"]
    print(f"  nozzle: exit face at s = {rep['nozzle_enclosure']['exit_face_s_mm']} mm; worst station s = {w['s_mm']} mm {100 * w['enclosed']:.2f} % enclosed -> {'closed' if nozzle_ok else 'OPEN'}")
    for c in rep["clearances"]:
        print(f"    gap {c['gap_mm']:7.3f} mm  {c['what']}")
    return 1 if bad or rep["interferences"] or not nozzle_ok else 0


if __name__ == "__main__":
    raise SystemExit(main())
