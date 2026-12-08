# Estudio negro del portfolio: parte de la escena del anuncio de Vértice (laptop + teléfono, mismos modelos y materiales)
# y arma una estación por proyecto a lo largo del eje X. Cada estación tiene su laptop, su juego de luces y su pantalla.
# Las luces pasan a blanco neutro: el estudio no lleva color de acento.
# Uso: blender -b <promo.blend de Vértice> --python build_portfolio.py -- <stations.json> <salida.blend>
import bpy, sys, os, json, math
from mathutils import Vector, Matrix

a = sys.argv[sys.argv.index('--') + 1:]
CFG = json.load(open(os.path.abspath(a[0]), encoding='utf-8'))
OUT = os.path.abspath(a[1])
sc = bpy.context.scene
sc.frame_set(200)                       # tapa abierta y pantalla encendida en la escena original
bpy.context.view_layer.update()

# las luces del anuncio tienen brillo y especular animados al final: se fijan en el valor del cuadro 200
for ld in bpy.data.lights:
    vals = (ld.energy, ld.specular_factor)
    ld.animation_data_clear()
    ld.energy, ld.specular_factor = vals

# ---------------- luces: blanco neutro ----------------
NEUTRAL = (1.0, 0.985, 0.965)
COOL = (0.93, 0.96, 1.0)
for ob in bpy.data.objects:
    if ob.type != 'LIGHT':
        continue
    d = ob.data
    if ob.name == 'Contra cian':
        ob.name = 'Contra derecha'; d.color = COOL; d.energy = 3.2
    elif ob.name == 'Fondo':
        d.color = COOL
    elif ob.name in ('Principal', 'Relleno'):
        d.color = NEUTRAL

# la tarjeta 9:16 del anuncio es la pantalla del teléfono: queda fija donde aterriza (cuadro 820 de la escena)
card = bpy.data.objects.get('Tarjeta 9:16')
if card:
    sc.frame_set(820); bpy.context.view_layer.update()
    mw = card.matrix_world.copy()
    card.animation_data_clear()
    card.matrix_world = mw
    card.hide_render = False; card.hide_viewport = False
    sc.frame_set(200); bpy.context.view_layer.update()

# ---------------- copia de una jerarquía (laptop) ----------------
def tree(root):
    out = [root]
    for ch in root.children:
        out += tree(ch)
    return out

def dup_tree(root, suffix, own_data=()):
    m = {}
    for o in tree(root):
        c = o.copy()
        if o.data is not None and o.name in own_data:
            c.data = o.data.copy()
        for coll in o.users_collection:
            coll.objects.link(c)
        c.name = o.name + suffix
        m[o] = c
    for o, c in m.items():
        c.animation_data_clear()
        if o.parent in m:
            c.parent = m[o.parent]
            c.matrix_parent_inverse = o.matrix_parent_inverse.copy()
    return m

laptop = bpy.data.objects['Laptop']
LIGHTS = ['Principal', 'Relleno', 'Contra izquierda', 'Contra derecha', 'Cenital trasera', 'Fondo']
base_mat = bpy.data.materials['Pantalla laptop']

# congela la tapa abierta en la laptop original (la película no anima la apertura)
piv = bpy.data.objects['Tapa pivote']
rot = piv.rotation_euler.copy()
piv.animation_data_clear(); piv.rotation_euler = rot

stations = CFG['stations']
for n, st in enumerate(stations):
    key = st['id']
    loc = Vector(st['at']); rz = math.radians(st.get('rot', 0))
    xf = Matrix.Translation(loc) @ Matrix.Rotation(rz, 4, 'Z')
    if n == 0:
        lp = laptop
        lp.name = 'Laptop ' + key
        lp.matrix_world = xf
        scr = bpy.data.objects['Pantalla']; scr.name = 'Pantalla ' + key
        base_mat.name = 'Pantalla ' + key
        sup = bpy.data.objects['Soporte']
        if st.get('phone'):
            sup.matrix_world = xf @ sup.matrix_world
            if card: card.matrix_world = xf @ card.matrix_world
        else:
            for o in tree(sup):
                o.hide_render = True; o.hide_viewport = True
        for ln in LIGHTS:
            L = bpy.data.objects[ln]
            L.name = ln + ' ' + key
            L.matrix_world = xf @ L.matrix_world
    else:
        m = dup_tree(bpy.data.objects['Laptop ' + stations[0]['id']], '.' + key, own_data=('Pantalla ' + stations[0]['id'],))
        lp = m[bpy.data.objects['Laptop ' + stations[0]['id']]]
        lp.name = 'Laptop ' + key
        lp.matrix_world = xf
        scr = next(c for o, c in m.items() if o.name == 'Pantalla ' + stations[0]['id'])
        scr.name = 'Pantalla ' + key
        mat = base_mat.copy(); mat.name = 'Pantalla ' + key
        scr.data.materials.clear(); scr.data.materials.append(mat)
        x0 = Matrix.Translation(Vector(stations[0]['at'])) @ Matrix.Rotation(math.radians(stations[0].get('rot', 0)), 4, 'Z')
        for ln in LIGHTS:
            src = bpy.data.objects[ln + ' ' + stations[0]['id']]
            L = src.copy(); L.data = src.data.copy()
            for coll in src.users_collection:
                coll.objects.link(L)
            L.name = ln + ' ' + key
            L.matrix_world = xf @ x0.inverted() @ src.matrix_world

# ---------------- línea de luz del horizonte (hilo conductor de todo el recorrido) ----------------
H = CFG.get('horizon')
if H:
    me = bpy.data.meshes.new('Horizonte')
    x0, x1 = H['x']; y, z, t = H['y'], H['z'], H['thick']
    me.from_pydata([(x0, y, z - t / 2), (x1, y, z - t / 2), (x1, y, z + t / 2), (x0, y, z + t / 2)], [], [(0, 1, 2, 3)])
    ob = bpy.data.objects.new('Horizonte', me)
    sc.collection.objects.link(ob)
    mt = bpy.data.materials.new('Horizonte'); mt.use_nodes = True
    nt = mt.node_tree; nt.nodes.clear()
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (1, 0.99, 0.97, 1); em.inputs['Strength'].default_value = H['strength']
    out = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(em.outputs[0], out.inputs[0])
    me.materials.append(mt)
    ob.visible_shadow = False

# ---------------- piso: negro satinado, el mismo de la escena pero más ancho para el recorrido ----------------
floor = bpy.data.objects['Piso']

# la principal, la cenital y las de contra iluminan los equipos pero no el piso (light linking: renderizar con Blender 5.x;
# Eevee de 4.2 lo ignora): sin manchas grises de reflejo en los planos abiertos
nofloor = bpy.data.collections.new('Luz sin piso')
nofloor.objects.link(floor)
for ob in bpy.data.objects:
    if ob.type == 'LIGHT' and ob.name.split(' ')[0] in ('Principal', 'Cenital', 'Contra'):
        ob.light_linking.receiver_collection = nofloor
for co in nofloor.collection_objects:
    co.light_linking.link_state = "EXCLUDE"

# en su lugar, una luz cenital grande y suave por estación, sin brillo especular: un charco de luz que asienta los equipos
PO = CFG.get('pool', {})
for st in stations:
    ld = bpy.data.lights.new('Charco ' + st['id'], 'AREA')
    ld.shape = 'DISK'; ld.size = PO.get('size', 1.3); ld.energy = PO.get('energy', 18)
    ld.color = NEUTRAL; ld.specular_factor = 0.0
    ob = bpy.data.objects.new('Charco ' + st['id'], ld)
    sc.collection.objects.link(ob)
    ob.location = Vector(st['at']) + Vector((0, -0.05, PO.get('z', 1.15)))
xs = [s['at'][0] for s in stations]
cx = (min(xs) + max(xs)) / 2
floor.location.x = cx
floor.scale.x = max(1.0, (max(xs) - min(xs) + 8.0) / 8.0)

# el piso del anuncio es brillante cerca de la laptop y mate lejos (distancia a un punto en coordenadas del objeto).
# Acá la distancia se mide en el mundo y es la mínima a cualquiera de las estaciones: cada una tiene su zona brillante.
fnt = bpy.data.materials['Piso estudio'].node_tree
dnode = next(n for n in fnt.nodes if n.type == 'VECT_MATH' and n.operation == 'DISTANCE')
geo = fnt.nodes.new('ShaderNodeNewGeometry')
prev = None
for st in stations:
    c = Matrix.Translation(Vector(st['at'])) @ Matrix.Rotation(math.radians(st.get('rot', 0)), 4, 'Z') @ Vector((0.08, 0.0, 0.0))
    dn = fnt.nodes.new('ShaderNodeVectorMath'); dn.operation = 'DISTANCE'
    fnt.links.new(geo.outputs['Position'], dn.inputs[0]); dn.inputs[1].default_value = c
    if prev is None:
        prev = dn.outputs['Value']
    else:
        mn = fnt.nodes.new('ShaderNodeMath'); mn.operation = 'MINIMUM'
        fnt.links.new(prev, mn.inputs[0]); fnt.links.new(dn.outputs['Value'], mn.inputs[1])
        prev = mn.outputs[0]
for l in list(dnode.outputs['Value'].links):
    fnt.links.new(prev, l.to_socket)
FL = CFG.get('floor', {})
for n in fnt.nodes:
    if n.type == 'MAP_RANGE' and n.outputs['Result'].links:
        to = n.outputs['Result'].links[0].to_socket.name
        if to == 'Roughness' and 'rough' in FL:
            n.inputs['To Min'].default_value, n.inputs['To Max'].default_value = FL['rough']
        if to == 'Specular IOR Level' and 'spec' in FL:
            n.inputs['To Min'].default_value, n.inputs['To Max'].default_value = FL['spec']
for ob in bpy.data.objects:
    if ob.type == 'LIGHT' and ob.name.startswith('Fondo'):
        ob.data.energy *= CFG.get('fondo', 1.0)

# reflejos: sin sondas, Eevee refleja en el piso el cielo HDRI (gris). Una sonda plana sobre el piso da el reflejo exacto
# de los equipos y una esférica por estación captura el estudio negro para todo lo demás.
for p in [o for o in bpy.data.objects if o.type == 'LIGHT_PROBE']:
    bpy.data.objects.remove(p)
if CFG.get('probes', True):
    pl = bpy.data.lightprobes.new('Reflejo piso', 'PLANE')
    ob = bpy.data.objects.new('Reflejo piso', pl); sc.collection.objects.link(ob)
    ob.location = (cx, 0.2, 0.0005)
    ob.scale = ((max(xs) - min(xs)) / 2 + 2.0, 1.8, 1)
    for st in stations:
        sp = bpy.data.lightprobes.new('Reflejo ' + st['id'], 'SPHERE')
        sp.influence_distance = 1.6
        ob = bpy.data.objects.new('Reflejo ' + st['id'], sp); sc.collection.objects.link(ob)
        ob.location = Vector(st['at']) + Vector((0, 0, 0.25))

# perfil del ciclorama (para ubicar el horizonte): z por y en x mínima
prof = sorted({(round(v.co.y, 3), round(v.co.z, 3)) for v in floor.data.vertices if abs(v.co.x - min(vv.co.x for vv in floor.data.vertices)) < 1e-4})
print('PERFIL', prof)

sc.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True, relative_remap=True)
print('GUARDADO', OUT)
