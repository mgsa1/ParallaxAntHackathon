"""Shaded pictures of the generated bodies (local check only). Usage: render.py <step dir> <png dir>"""
import sys, pathlib
import cadquery as cq
from cadquery.vis import show

step_dir, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
col = {'rotor_wheel': (0.15, 0.49, 0.88), 'output_gear': (0.96, 0.45, 0.19), 'pinion_shaft': (0.96, 0.45, 0.19), 'bearing_front': (0.5, 0.5, 0.55), 'bearing_rear': (0.5, 0.5, 0.55)}
shapes = {f.stem: cq.importers.importStep(str(f)) for f in sorted(step_dir.glob('*.step'))}

def assy(names, explode=None):
    a = cq.Assembly()
    for n in names:
        if n not in shapes: continue
        loc = cq.Location(cq.Vector(*(explode or {}).get(n, (0, 0, 0))))
        a.add(shapes[n], name=n, loc=loc, color=cq.Color(*col.get(n, (0.82, 0.82, 0.80))))
    return a

views = {
    'assembled_front': (assy([n for n in shapes if not n.startswith('REF')]), dict(elevation=-55, roll=20)),
    'no_cover': (assy([n for n in shapes if not n.startswith('REF') and n != 'cover']), dict(elevation=-40, roll=10)),
    'wheel_only': (assy(['rotor_wheel']), dict(elevation=-50, roll=15)),
    'gear_stage': (assy(['gearcase', 'mount_plate', 'output_gear', 'pinion_shaft', 'bearing_rear', 'bearing_front', 'bearing_spacer', 'REF_dyno_hub']), dict(elevation=-45, roll=10)),
    'exploded': (assy([n for n in shapes if not n.startswith('REF')], explode={'cover': (0, 0, 120), 'rotor_wheel': (0, 0, 80), 'turbine_housing': (0, 0, 40), 'bearing_front': (0, 0, 55), 'bearing_spacer': (0, 0, 50), 'bearing_rear': (0, 0, 45), 'pinion_shaft': (0, 0, 15), 'output_gear': (0, 0, 15)}), dict(elevation=-70, roll=25)),
    'back': (assy([n for n in shapes if not n.startswith('REF')]), dict(elevation=-125, roll=20)),
}
only = sys.argv[3:] or list(views)
for name in only:
    a, cam = views[name]
    show(a, screenshot=str(out / f'{name}.png'), interact=False, width=1200, height=900, zoom=1.3, **cam)
    print('wrote', name)
