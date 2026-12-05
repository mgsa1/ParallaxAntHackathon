"""Shaded pictures of the generated bodies (local check only). Usage: render.py <step dir> <png dir> [view ...]"""
import sys, pathlib
import cadquery as cq
from cadquery.vis import show

step_dir, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
gear = (0.96, 0.45, 0.19)
metal = (0.5, 0.5, 0.55)
col = {'rotor_wheel': (0.15, 0.49, 0.88), 'output_gear': gear, 'pinion_shaft': gear, 'bearing_front': metal, 'bearing_rear': metal,
       'axle_rod': metal, 'REF_dyno_hub': (0.3, 0.3, 0.3), 'REF_dyno_mount': (0.3, 0.3, 0.3)}
shapes = {f.stem: cq.importers.importStep(str(f)) for f in sorted(step_dir.glob('*.step')) if not f.stem.startswith('SPARE')}
engine = [n for n in shapes if not n.startswith('REF')]


def assy(names, explode=None):
    a = cq.Assembly()
    for n in names:
        if n not in shapes:
            continue
        loc = cq.Location(cq.Vector(*(explode or {}).get(n, (0, 0, 0))))
        a.add(shapes[n], name=n, loc=loc, color=cq.Color(*col.get(n, (0.82, 0.82, 0.80))))
    return a


casing = 'housing' if 'housing' in shapes else 'turbine_housing'
views = {
    'assembled_front': (assy(engine), dict(elevation=-55, roll=20)),
    'no_cover': (assy([n for n in engine if n != 'cover']), dict(elevation=-40, roll=10)),
    'wheel_only': (assy(['rotor_wheel']), dict(elevation=-50, roll=15)),
    'wheel_back': (assy(['rotor_wheel', 'bearing_rear']), dict(elevation=-130, roll=15)),
    'housing_only': (assy([casing]), dict(elevation=-40, roll=10)),
    'housing_back': (assy([casing]), dict(elevation=-130, roll=20)),
    'gear_stage': (assy([casing, 'output_gear', 'REF_dyno_hub', 'axle_rod']), dict(elevation=-35, roll=10)),
    'exploded': (assy(engine, explode={'cover': (0, 0, 150), 'bearing_front': (0, 0, 120), 'axle_sleeve': (0, 0, 105), 'rotor_wheel': (0, 0, 80),
                                       'bearing_rear': (0, 0, 60), 'axle_rod': (0, 0, 45), 'turbine_housing': (0, 0, 40), 'output_gear': (0, 0, -40)}),
                 dict(elevation=-70, roll=25)),
    'back': (assy(engine), dict(elevation=-125, roll=20)),
}
only = sys.argv[3:] or list(views)
for name in only:
    a, cam = views[name]
    show(a, screenshot=str(out / f'{name}.png'), interact=False, width=1200, height=900, zoom=1.3, **cam)
    print('wrote', name)
