"""Cut wheel + housing at the jet plane and look along the shaft: shows blade sections against the nozzle bore.
Usage: jetplane.py <png dir> [config.json]"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import cadquery as cq
from cadquery.vis import show
from turbine import params, geometry

cfg = sys.argv[2] if len(sys.argv) > 2 else None
p, meta, name = params.load(cfg)
d = params.derive(p)
keep = cq.Workplane("XY").workplane(offset=-50).rect(4000, 4000).extrude(50 + d.z_jet)
wheel = geometry.rotor_wheel(p, d).intersect(keep)
house = geometry.turbine_housing(p, d).intersect(keep)
a = cq.Assembly()
a.add(house, name="housing", color=cq.Color(0.82, 0.82, 0.80))
a.add(wheel, name="wheel", color=cq.Color(0.15, 0.49, 0.88))
out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
show(a, screenshot=str(out / f"jetplane_{name}.png"), interact=False, width=1400, height=1400, zoom=1.5, elevation=0, roll=0)
# close-up on the nozzle: crop region around P
print("r_out", d.r_out, "centre", d.centre_distance, "z_jet", d.z_jet, "blades", d.blade_count)
