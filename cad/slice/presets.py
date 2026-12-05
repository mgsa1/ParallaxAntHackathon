"""Flatten Bambu Studio system presets (machine / process / filament) and write per-plate process overrides.

The base presets are the ones the team used for its PLA-CF test on the H2S (read from the .gcode.3mf on the USB stick,
2026-12-05): 'Bambu Lab H2S 0.4 nozzle', '0.20mm Standard @BBL H2S', 'Bambu PLA-CF @BBL H2S'.
"""
import json, pathlib, sys

PROFILES = pathlib.Path("/Applications/BambuStudio.app/Contents/Resources/profiles/BBL")
HERE = pathlib.Path(__file__).resolve().parent
BASE = {"machine": "Bambu Lab H2S 0.4 nozzle", "process": "0.20mm Standard @BBL H2S", "filament": "Bambu PLA-CF @BBL H2S"}

# Per-plate changes from the team's base profile, and why
PLATES = {
    "P1": {"why": "Housing: 6 walls make the nozzle bore, the 2 mm wall to the chamber and the port solid plastic "
                  "(no air path through infill). Supports only from the build plate: none inside the thread, nozzle bore or nut slots.",
           "set": {"wall_loops": "6", "sparse_infill_density": "25%", "sparse_infill_pattern": "gyroid",
                   "enable_support": "1", "support_type": "tree(auto)", "support_on_build_plate_only": "1"}},
    "P2": {"why": "Wheel at 7,500 rpm: solid (100 % infill) for strength and balance; 4 walls so blades are solid perimeters. "
                  "Supports from the plate under the disc inside the blade ring only.",
           "set": {"wall_loops": "4", "sparse_infill_density": "100%", "enable_support": "1", "support_type": "tree(auto)",
                   "support_on_build_plate_only": "1"}},
    "P3": {"why": "Cover: flat face on the plate, no supports needed.",
           "set": {"wall_loops": "4", "sparse_infill_density": "25%", "sparse_infill_pattern": "gyroid", "enable_support": "0"}},
    "P4": {"why": "Gears and sleeves: front face on the plate, no supports. 4 walls carry the teeth and the spline; 50 % infill.",
           "set": {"wall_loops": "4", "sparse_infill_density": "50%", "sparse_infill_pattern": "gyroid", "enable_support": "0"}},
}


def flatten(kind, name):
    path = PROFILES / kind / f"{name}.json"
    d = json.loads(path.read_text())
    parent = d.get("inherits")
    base = flatten(kind, parent) if parent else {}
    base.update({k: v for k, v in d.items() if k != "inherits"})
    return base


def write(outdir):
    outdir = pathlib.Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    for kind in ("machine", "filament"):
        d = flatten(kind, BASE[kind])
        d.update({"from": "system", "name": BASE[kind]})
        if kind == "machine":
            d["nozzle_type"] = ["hardened_steel"]   # as in the team's own H2S PLA-CF job on the stick
        (outdir / f"{kind}.json").write_text(json.dumps(d, indent=1))
    proc = flatten("process", BASE["process"])
    for plate, spec in PLATES.items():
        d = dict(proc)
        d.update(spec["set"])
        d.update({"from": "system", "name": BASE["process"]})
        (outdir / f"process_{plate}.json").write_text(json.dumps(d, indent=1))


if __name__ == "__main__":
    write(sys.argv[1] if len(sys.argv) > 1 else HERE / "presets")
    print("written")
