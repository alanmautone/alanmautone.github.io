# Película del portfolio: un solo plano continuo por el estudio negro. El scroll de la web la recorre cuadro a cuadro.
# - Cámara: Hermite con tangentes Catmull-Rom sobre (punto mirado, azimut, elevación, distancia, shift, f-stop).
#   Velocidad continua entre claves: no hay cortes ni saltos, ni para adelante ni para atrás.
# - Pantallas: capturas reales de cada app; cambian con un fundido suave.
# - Luces de cada estación: suben al acercarse la cámara (las estaciones "se encienden").
# Uso: blender -b portfolio.blend --python film.py -- <film.json> <carpeta_salida> <pct> <muestras> [paso] [desde-hasta] [lista]
import bpy, sys, os, json, math
from mathutils import Vector, Matrix

a = sys.argv[sys.argv.index('--') + 1:]
CFG_PATH = os.path.abspath(a[0])
CFG = json.load(open(CFG_PATH, encoding='utf-8'))
HERE = os.path.dirname(CFG_PATH)
OUT, PCT, SPP = os.path.abspath(a[1]), int(a[2]), int(a[3])
STEP = int(a[4]) if len(a) > 4 and a[4] != '-' else 1
RANGE = tuple(int(x) for x in a[5].split('-')) if len(a) > 5 and a[5] != '-' else (0, CFG['frames'] - 1)
ONLY = [int(x) for x in a[6].split(',')] if len(a) > 6 else None
os.makedirs(OUT, exist_ok=True)

sc = bpy.context.scene
sc.render.use_motion_blur = False          # el scroll va para los dos lados: cuadros nítidos
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
sc.render.resolution_percentage = PCT
sc.eevee.taa_render_samples = SPP
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGB'
sc.render.image_settings.compression = 15
for k, v in CFG.get('view', {}).items():
    setattr(sc.view_settings, k, v)

cam, aim = sc.camera, bpy.data.objects['Mira']
camd = cam.data
for ob in (cam, aim):
    ob.animation_data_clear()
camd.animation_data_clear()
camd.lens = CFG.get('lens', 50)
camd.dof.use_dof = True
camd.dof.focus_object = aim
camd.clip_start = 0.01

def smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * x * (x * (6 * x - 15) + 10)

def curve(pts, i):
    """Interpolación suave por tramos entre [[i, valor], ...]."""
    if i <= pts[0][0]: return pts[0][1]
    for (i0, v0), (i1, v1) in zip(pts, pts[1:]):
        if i <= i1:
            return v0 + (v1 - v0) * smooth((i - i0) / max(1e-6, i1 - i0))
    return pts[-1][1]

# ---------- estaciones: pantalla con dos imágenes y fundido ----------
IMGS = {}
def img(path):
    if path not in IMGS:
        p = os.path.normpath(os.path.join(HERE, path))
        im = bpy.data.images.load(p, check_existing=True)
        im.colorspace_settings.name = 'sRGB'
        IMGS[path] = im
    return IMGS[path]

ST = {}
sc.frame_set(200); bpy.context.view_layer.update()      # pantallas ya encendidas en la escena original
for sid, s in CFG['stations'].items():
    mat = bpy.data.materials['Pantalla ' + sid]
    nt = mat.node_tree; N, L = nt.nodes, nt.links
    bsdf = N['Principled BSDF']
    texA = next(n for n in N if n.type == 'TEX_IMAGE')
    link = next((l for l in L if l.to_socket == bsdf.inputs['Emission Strength']), None)
    emit = link.from_socket.default_value if link else bsdf.inputs['Emission Strength'].default_value
    if link: L.remove(link)
    emit = emit if emit > 0.05 else 1.0
    for l in [l for l in L if l.from_node == texA and l.from_socket.name == 'Color']:
        L.remove(l)
    texA.image = img(s['screens'][0]['img'])
    texA.image_user.use_auto_refresh = False
    texB = N.new('ShaderNodeTexImage')
    texB.interpolation, texB.extension = texA.interpolation, texA.extension
    if texA.inputs['Vector'].links:
        L.new(texA.inputs['Vector'].links[0].from_socket, texB.inputs['Vector'])
    mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    L.new(texA.outputs['Color'], mix.inputs[6]); L.new(texB.outputs['Color'], mix.inputs[7])
    L.new(mix.outputs[2], bsdf.inputs['Emission Color'])
    bsdf.inputs['Specular IOR Level'].default_value = 0.0   # pantalla mate, sin reflejos encima de la interfaz
    bsdf.inputs['Roughness'].default_value = 0.35
    bsdf.inputs['Coat Weight'].default_value = 0.0
    screen = bpy.data.objects['Pantalla ' + sid]
    lights = [(o, o.data.energy) for o in bpy.data.objects if o.type == 'LIGHT' and o.name.endswith(' ' + sid)]
    ST[sid] = dict(cfg=s, texA=texA, texB=texB, mix=mix, bsdf=bsdf, emit=emit, screen=screen, lights=lights)
bpy.data.materials['Trackpad'].node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.38

def screen_at(s, i):
    cuts = s['screens']
    cur, prev = cuts[0], None
    for c in cuts[1:]:
        if i >= c['i'] - c.get('fade', 0): prev, cur = cur, c
    if prev is None: return cur['img'], cur['img'], 1.0
    fade = cur.get('fade', 0)
    return prev['img'], cur['img'], smooth((i - (cur['i'] - fade)) / fade) if fade else 1.0

# ---------- puntos de interés: u,v de la pantalla de una estación ----------
SW, SH = 0.300, 0.1875
def point(p):
    if 'mix' in p: return point(p['mix'][0]).lerp(point(p['mix'][1]), p['mix'][2])
    if 's' in p:
        M = ST[p['st']]['screen'].matrix_world
        u, v = p['s']
        return M @ Vector(((u - 0.5) * SW, (0.5 - v) * SH, 0))
    if 'phone' in p:
        M = bpy.data.objects['Teléfono'].matrix_world
        u, v = p['phone']
        return M @ Vector(((u - 0.5) * 0.0705, (0.5 - v) * 0.1545, 0))
    return Vector(p['at'])

sc.frame_set(CFG.get('scene_frame', 200)); bpy.context.view_layer.update()
KEYS = CFG['keys']
for k in KEYS:
    k['_v'] = list(point(k['aim'])) + [k['az'], k['el'], k['dist'], k.get('shift_x', 0), k.get('shift_y', 0), k.get('fstop', 8)]

def cam_at(i):
    ks = KEYS
    if i <= ks[0]['i']: return ks[0]['_v']
    if i >= ks[-1]['i']: return ks[-1]['_v']
    j = max(n for n in range(len(ks) - 1) if ks[n]['i'] <= i)
    k0, k1 = ks[j], ks[j + 1]
    t0, t1 = k0['i'], k1['i']; h = t1 - t0; t = (i - t0) / h
    def tan(n):
        if n == 0 or n == len(ks) - 1 or ks[n].get('hold'): return [0.0] * len(ks[n]['_v'])
        a, b = ks[n - 1], ks[n + 1]
        return [(b['_v'][c] - a['_v'][c]) / (b['i'] - a['i']) for c in range(len(a['_v']))]
    m0, m1 = tan(j), tan(j + 1)
    h00 = 2*t**3 - 3*t**2 + 1; h10 = t**3 - 2*t**2 + t; h01 = -2*t**3 + 3*t**2; h11 = t**3 - t**2
    return [h00*k0['_v'][c] + h10*h*m0[c] + h01*k1['_v'][c] + h11*h*m1[c] for c in range(len(k0['_v']))]

def scene_frame(i):
    m = CFG.get('scene_map', [[0, CFG.get('scene_frame', 200)]])
    if i <= m[0][0]: return m[0][1]
    for (i0, f0), (i1, f1) in zip(m, m[1:]):
        if i0 <= i <= i1:
            return f0 if i1 == i0 else round(f0 + (f1 - f0) * (i - i0) / (i1 - i0))
    return m[-1][1]

HZ = bpy.data.objects.get('Horizonte')
frames = ONLY if ONLY else range(RANGE[0], RANGE[1] + 1, STEP)

# ---------- revisión sin render (DRY=1): la cámara nunca entra en un equipo ni baja al piso ----------
if os.environ.get('DRY'):
    boxes = []
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.name not in ('Piso', 'Horizonte') and not o.hide_render:
            ws = [o.matrix_world @ Vector(c) for c in o.bound_box]
            boxes.append((o.name, Vector([min(w[k] for w in ws) for k in range(3)]), Vector([max(w[k] for w in ws) for k in range(3)])))
    worst = (9, None, None)
    for i in range(0, CFG['frames']):
        v = cam_at(i)
        target = Vector(v[0:3]); az, el, dist = math.radians(v[3]), math.radians(v[4]), v[5]
        d = Vector((-math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
        c = target + d * dist
        for name, lo, hi in boxes:
            gap = max(max(lo[k] - c[k], c[k] - hi[k]) for k in range(3))
            if gap < worst[0]: worst = (gap, i, name)
        if c.z < 0.04: print('BAJA', i, round(c.z, 3))
        if i % 10 == 0: print('CAM', i, 'z=%.2f el=%.1f dist=%.2f az=%.1f' % (c.z, v[4], v[5], v[3]))
    print('MINIMA DISTANCIA A UN EQUIPO %.3f m en el cuadro %s (%s)' % worst)
    sys.exit(0)

for i in frames:
    sc.frame_set(scene_frame(i))
    for sid, s in ST.items():
        A, B, f = screen_at(s['cfg'], i)
        s['texA'].image, s['texB'].image = img(A), img(B)
        s['mix'].inputs[0].default_value = f
        pw = curve(s['cfg'].get('power', [[0, 1]]), i)
        lit = curve(s['cfg'].get('lights', [[0, 1]]), i)
        s['bsdf'].inputs['Emission Strength'].default_value = s['emit'] * pw
        for L, e in s['lights']:
            L.data.energy = e * lit
    if HZ and 'horizon' in CFG:
        HZ.active_material.node_tree.nodes['Emission'].inputs['Strength'].default_value = curve(CFG['horizon'], i)
    v = cam_at(i)
    target = Vector(v[0:3]); az, el, dist = math.radians(v[3]), math.radians(v[4]), v[5]
    d = Vector((-math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
    cam.location = target + d * dist
    aim.location = target
    cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
    camd.shift_x, camd.shift_y = v[6], v[7]
    camd.dof.aperture_fstop = v[8]
    bpy.context.view_layer.update()
    sc.render.filepath = os.path.join(OUT, 'f_%04d.png' % i)
    bpy.ops.render.render(write_still=True)
    print('FILM', i, sc.frame_current, round(v[3], 1), round(v[5], 2), flush=True)
