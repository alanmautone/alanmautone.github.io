# Diagnóstico: renderiza un plano con cada grupo de luces solo, para ver quién ilumina el piso.
# Uso: blender -b portfolio.blend --python diag_lights.py -- <salida>
import bpy, sys, os, math
from mathutils import Vector
OUT = os.path.abspath(sys.argv[sys.argv.index('--') + 1])
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
sc.frame_set(820)
sc.render.resolution_percentage = 25
sc.eevee.taa_render_samples = 8
cam, aim = sc.camera, bpy.data.objects['Mira']
for ob in (cam, aim): ob.animation_data_clear()
cam.data.animation_data_clear()
target = Vector((0.52, 0.16, 0.08)); az, el, dist = math.radians(0), math.radians(30), 2.3
d = Vector((-math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
cam.location = target + d * dist; aim.location = target
lights = [o for o in bpy.data.objects if o.type == 'LIGHT']
groups = {'ninguna': []}
for o in lights:
    groups.setdefault(o.name.split(' ')[0], []).append(o)
w = sc.world
for name, on in groups.items():
    for o in lights:
        o.hide_render = o not in on
    sc.render.filepath = os.path.join(OUT, name + '.png')
    bpy.ops.render.render(write_still=True)
    print('DIAG', name, [o.name for o in on])
