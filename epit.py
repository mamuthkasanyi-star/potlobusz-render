# Pótlóbusz – a teljes 4 perces jelenet felépítése (Blender 5.2, -b -P epit.py)
# Determinisztikus: minden GitHub-szelet ugyanazt a jelenetet építi fel, majd a saját képkockáit rendereli.
import bpy, math, random, os
from mathutils import Vector

FPS = 24
HOSSZ = 241.0                      # dal hossza (s)
VEG = int(HOSSZ * FPS)             # 5784
GY = os.path.dirname(os.path.abspath(__file__))
random.seed(848)

def f(t): return max(1, int(round(t * FPS)) + 1)

sc = bpy.context.scene
for o in list(sc.objects): bpy.data.objects.remove(o, do_unlink=True)

# ---------- busz betöltése ----------
with bpy.data.libraries.load(os.path.join(GY, 'eszkoz', 'busz.blend')) as (src, dst):
    dst.collections = [c for c in src.collections if c == 'Busz'] or list(src.collections)
    dst.objects = list(src.objects)
kol = next((c for c in dst.collections if c), None)
if kol:
    sc.collection.children.link(kol)
else:
    for o in dst.objects:
        if o and o.type not in {'CAMERA', 'LIGHT'}: sc.collection.objects.link(o)
gyoker = bpy.data.objects.get('busz_gyoker')
for o in list(sc.objects):
    if o.type in {'CAMERA', 'LIGHT'}: bpy.data.objects.remove(o, do_unlink=True)

def anyag(nev, szin, rough=0.8, emit=None):
    m = bpy.data.materials.new(nev); m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*szin, 1); b.inputs['Roughness'].default_value = rough
    if emit:
        b.inputs['Emission Color'].default_value = (*emit[0], 1); b.inputs['Emission Strength'].default_value = emit[1]
    return m

def doboz(nev, hely, meret, m, szulo=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=hely); o = bpy.context.object
    o.name = nev; o.scale = meret; o.data.materials.append(m)
    if szulo: o.parent = szulo
    return o

# ---------- táj: út az x tengely mentén, mezők, fák, párhuzamos vasút ----------
M_ASZ = anyag('aszfalt', (0.045, 0.045, 0.05), 0.75)
M_FU = anyag('mezo', (0.13, 0.17, 0.06), 0.95)
def foltos(m, c1, c2, meret):
    n = m.node_tree; b = next(q for q in n.nodes if q.type == 'BSDF_PRINCIPLED')
    g = n.nodes.new('ShaderNodeNewGeometry'); z = n.nodes.new('ShaderNodeTexNoise'); r = n.nodes.new('ShaderNodeValToRGB')
    z.inputs['Scale'].default_value = meret; z.inputs['Detail'].default_value = 10
    n.links.new(g.outputs['Position'], z.inputs['Vector']); n.links.new(z.outputs[0], r.inputs[0])
    r.color_ramp.elements[0].position = 0.35; r.color_ramp.elements[1].position = 0.68
    r.color_ramp.elements[0].color = (*c1, 1); r.color_ramp.elements[1].color = (*c2, 1)
    n.links.new(r.outputs[0], b.inputs['Base Color'])
foltos(M_FU, (0.05, 0.085, 0.02), (0.24, 0.22, 0.09), 0.6)
M_FOLD = anyag('szantas', (0.12, 0.08, 0.05), 1.0)
M_FEHER = anyag('felfestes', (0.8, 0.8, 0.78), 0.6)
M_KAVICS = anyag('kavics', (0.18, 0.17, 0.16), 1.0)
M_SIN = anyag('sin', (0.35, 0.33, 0.32), 0.35)
M_TALP = anyag('talpfa', (0.12, 0.09, 0.07), 0.9)
M_FA = anyag('lomb', (0.06, 0.11, 0.04), 0.9)
M_TORZS = anyag('torzs', (0.10, 0.07, 0.05), 0.9)

UT_X0, UT_X1 = -600, 4000
MEG2 = 3200.0
L = UT_X1 - UT_X0; CX = (UT_X0 + UT_X1) / 2
doboz('fold', (CX, 0, -0.05), (L, 900, 0.1), M_FU)
for i in range(18):                                   # szántóföld-csíkok a mezőn
    doboz(f'szantas{i}', (UT_X0 + i * 280 + 140, -120 - (i % 3) * 60, -0.04), (240, 90, 0.1), M_FOLD)
doboz('ut', (CX, 0, 0.0), (L, 7.0, 0.04), M_ASZ)
for i in range(int(L / 12)):                          # szaggatott felezővonal
    doboz(f'felezo{i}', (UT_X0 + i * 12, 0, 0.025), (4.5, 0.14, 0.01), M_FEHER)
for s in (-3.3, 3.3):
    doboz(f'szel{s}', (CX, s, 0.025), (L, 0.14, 0.01), M_FEHER)

VASUT_Y = 26.0                                        # párhuzamos vasútvonal
doboz('toltes', (CX, VASUT_Y, 0.3), (L, 6, 0.6), M_KAVICS)
for s in (-0.72, 0.72):
    doboz(f'sin{s}', (CX, VASUT_Y + s, 0.72), (L, 0.08, 0.15), M_SIN)
talp = doboz('talpfa', (UT_X0, VASUT_Y, 0.62), (0.25, 2.6, 0.12), M_TALP)
arr = talp.modifiers.new('sor', 'ARRAY'); arr.count = int(L / 0.65); arr.relative_offset_displace = (2.6, 0, 0)

# fák (linkelt másolatok, kevés memória)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=2.6, location=(0, 0, -50)); korona = bpy.context.object
from mathutils import noise as _zaj
for v in korona.data.vertices:
    v.co *= 1 + 0.35 * _zaj.noise(v.co * 0.9) + 0.22 * _zaj.noise(v.co * 3.1)
    v.co.z *= 1.15
korona.data.materials.append(M_FA)
bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.25, depth=3, location=(0, 0, -50)); torzs = bpy.context.object
torzs.data.materials.append(M_TORZS)
for i in range(700):
    x = random.uniform(UT_X0, UT_X1)
    y = random.choice([-1, 1]) * random.uniform(18, 260)
    if abs(y - VASUT_Y) < 7 or abs(x - 800.0) < 14: continue
    s = random.uniform(0.7, 1.5)
    for proto, z in ((torzs, 1.5), (korona, 5.5)):
        o = bpy.data.objects.new(f'{proto.name}_{i}', proto.data); sc.collection.objects.link(o)
        o.location = (x, y, z * s); o.scale = (s, s, s)

# ---------- vasúti átjáró (az út keresztezi a mellékvonalat x = ATJ) ----------
ATJ = 800.0
doboz('atjaro_toltes', (ATJ, 0, 0.3), (6, 900, 0.6), M_KAVICS).location.z = -0.25
for s in (-0.72, 0.72):
    doboz(f'atjaro_sin{s}', (ATJ + s, 0, 0.06), (0.08, 900, 0.1), M_SIN)
M_PIROS = anyag('sorompo_piros', (0.6, 0.03, 0.02), 0.5)
M_FEHER2 = anyag('sorompo_feher', (0.85, 0.85, 0.85), 0.5)
M_LAMPA = anyag('jelzo_lampa', (0.3, 0.0, 0.0), 0.3, emit=((1, 0.05, 0.02), 0.0))
sorompok = []
for oldal in (-1, 1):
    oszlop = doboz(f'sorompo_oszlop{oldal}', (ATJ - 8 * oldal, -4.5 * oldal, 0.6), (0.3, 0.3, 1.2), M_FEHER2)
    tengely = bpy.data.objects.new(f'sorompo_tengely{oldal}', None); sc.collection.objects.link(tengely)
    tengely.location = (ATJ - 8 * oldal, -4.5 * oldal, 1.1)
    for k in range(6):
        doboz(f'sorompo_rud{oldal}_{k}', (0, oldal * (0.6 + k * 0.6), 0), (0.08, 0.6, 0.08),
              M_PIROS if k % 2 == 0 else M_FEHER2, tengely)
    lampa = doboz(f'jelzo{oldal}', (ATJ - 8.6 * oldal, -4.5 * oldal, 1.6), (0.15, 0.25, 0.25), M_LAMPA)
    sorompok.append(tengely)

# ---------- megálló (busz eleje itt áll meg a dal elején és végén) ----------
M_TABLA = anyag('megallo_tabla', (0.9, 0.75, 0.05), 0.4)
M_FEDES = anyag('fedett_beallo', (0.5, 0.5, 0.52), 0.4)
for nev, x in (('megallo1', 0.0), ('megallo2', MEG2)):
    doboz(f'{nev}_oszlop', (x + 10.5, -4.4, 1.3), (0.08, 0.08, 2.6), M_SIN)
    doboz(f'{nev}_tabla', (x + 10.5, -4.4, 2.6), (0.05, 0.5, 0.5), M_TABLA)
    doboz(f'{nev}_teto', (x - 2, -6.2, 2.5), (5, 1.8, 0.08), M_FEDES)
    doboz(f'{nev}_hatfal', (x - 2, -7.1, 1.25), (5, 0.06, 2.5), M_FEDES)

# ---------- gyorsvonat (mozdony + 4 kocsi, márkajelzés nélkül) ----------
M_MOZD = anyag('mozdony', (0.1, 0.25, 0.55), 0.4)
M_KOCSI = anyag('kocsi', (0.18, 0.33, 0.18), 0.45)
M_ABLAK = anyag('vonatablak', (0.02, 0.03, 0.04), 0.1)
def vonat(nev, irany):
    gy = bpy.data.objects.new(nev, None); sc.collection.objects.link(gy)
    for k in range(5):
        hossz = 18 if k == 0 else 24
        x0 = -k * 25.0 * irany[0]; y0 = -k * 25.0 * irany[1]
        m = M_MOZD if k == 0 else M_KOCSI
        mer = (hossz, 2.9, 3.6) if irany[0] else (2.9, hossz, 3.6)
        doboz(f'{nev}_{k}', (x0, y0, 2.6), mer, m, gy)
        ab = (hossz * 0.85, 2.95, 0.9) if irany[0] else (2.95, hossz * 0.85, 0.9)
        doboz(f'{nev}_{k}_ablak', (x0, y0, 3.2), ab, M_ABLAK, gy)
    return gy
vonat_par = vonat('gyorsvonat_parhuzamos', (1, 0))
vonat_atj = vonat('gyorsvonat_atjaro', (0, 1))

# ---------- busz menetrendje (pozíció az x tengelyen, idő → x) ----------
# 0–28 s: érkezik a megállóba; 28–33 felszállás; 33–76 gyorsul és halad; 76–88 vár az átjárónál;
# 88–154 halad; 154–175 lefullad, áll; 175–181 tolják; 181–193 újra megy; 193–241 halad a 2. megállóig.
utvonal = [(0, -380), (26, 0), (33, 0), (40, 60), (76, ATJ - 14), (88, ATJ - 14), (95, ATJ + 40),
           (154, ATJ + 1250), (157, ATJ + 1262), (175, ATJ + 1262), (181, ATJ + 1270),
           (193, ATJ + 1420), (236, MEG2), (241, MEG2)]
for t, x in utvonal:
    gyoker.location = (x, -1.75, 0); gyoker.keyframe_insert('location', frame=f(t))
for fc in (gyoker.animation_data.action.fcurves if hasattr(gyoker.animation_data.action, 'fcurves') else []):
    for k in fc.keyframe_points: k.interpolation = 'BEZIER'; k.easing = 'AUTO'
# kerékforgás az út alapján
if 'kerek_szog' in gyoker.keys():
    for t, x in utvonal:
        gyoker['kerek_szog'] = (x + 380) / 0.4785; gyoker.keyframe_insert('["kerek_szog"]', frame=f(t))
for prop, ido in (('ajto_elso', [(26, 0), (27.5, 1), (33, 1), (34.5, 0), (236, 0), (238, 1)]),
                  ('fenyszoro', [(0, 1), (241, 1)]), ('kijelzo', [(0, 1), (241, 1)])):
    if prop in gyoker.keys():
        for t, v in ido:
            gyoker[prop] = float(v); gyoker.keyframe_insert(f'["{prop}"]', frame=f(t))

# vonat a párhuzamos vonalon: a buszhoz mérve előz a három refrénben, máskor rejtve
def busz_x(t):
    sc.frame_set(f(t)); return gyoker.matrix_world.translation.x
def vonat_kulcs(t, x, z):
    vonat_par.location = (x, VASUT_Y, z); vonat_par.keyframe_insert('location', frame=f(t))
for a, b in ((64.8, 68.3), (135.0, 139.2), (203.1, 208.6)):
    helyek = [(a - 3, busz_x(a - 3) - 95), (a, busz_x(a) - 8), (b, busz_x(b) + 95), (b + 4, busz_x(b + 4) + 330)]
    vonat_kulcs(a - 3.05, helyek[0][1], -60)
    for t, x in helyek: vonat_kulcs(t, x, 0)
    vonat_kulcs(b + 4.05, helyek[-1][1], -60)
# vonat az átjárón: 78–84 s áthalad (a busz vár)
for t, y in [(70, -900), (78, -60), (84, 120), (95, 900)]:
    vonat_atj.location = (ATJ, y, 0); vonat_atj.keyframe_insert('location', frame=f(t))
# sorompók: 74 csukódik, 86 nyílik; jelzőlámpa villog
for tg in sorompok:
    for t, a in [(73, 90), (75, 0), (85.5, 0), (87.5, 90)]:
        tg.rotation_euler = (math.radians(a) * (1 if tg.location.y > 0 else -1), 0, 0)
        tg.keyframe_insert('rotation_euler', frame=f(t))
lampa_csp = M_LAMPA.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
for i, t in enumerate([x * 0.5 for x in range(144, 176)]):
    lampa_csp.default_value = 25.0 if i % 2 == 0 else 0.0; lampa_csp.keyframe_insert('default_value', frame=f(t))
lampa_csp.default_value = 0.0; lampa_csp.keyframe_insert('default_value', frame=f(88.5))

# ---------- füst a motorból (154–181 s) ----------
M_FUST = bpy.data.materials.new('fust'); M_FUST.use_nodes = True
nt = M_FUST.node_tree; nt.nodes.clear()
N = nt.nodes.new; Kot = nt.links.new
ki = N('ShaderNodeOutputMaterial'); vol = N('ShaderNodeVolumePrincipled')
vol.inputs['Color'].default_value = (0.45, 0.45, 0.46, 1); Kot(vol.outputs[0], ki.inputs['Volume'])
tc = N('ShaderNodeTexCoord'); oi = N('ShaderNodeObjectInfo'); hossz_n = N('ShaderNodeVectorMath'); hossz_n.operation = 'LENGTH'
zaj = N('ShaderNodeTexNoise'); zaj.noise_dimensions = '4D'; zaj.inputs['Scale'].default_value = 2.2; zaj.inputs['Detail'].default_value = 2
Kot(tc.outputs['Object'], hossz_n.inputs[0]); Kot(tc.outputs['Object'], zaj.inputs['Vector']); Kot(oi.outputs['Random'], zaj.inputs['W'])
def mat(op, a, b):
    m = N('ShaderNodeMath'); m.operation = op
    for i, v in enumerate((a, b)):
        if isinstance(v, (int, float)): m.inputs[i].default_value = v
        else: Kot(v, m.inputs[i])
    return m.outputs[0]
perem = mat('SUBTRACT', 1.0, hossz_n.outputs['Value'])                 # középen sűrű, a szélén 0
gom = mat('SUBTRACT', mat('ADD', perem, mat('MULTIPLY', zaj.outputs[0], 1.6)), 1.15)
suru = mat('MULTIPLY', mat('MAXIMUM', gom, 0.0), mat('MULTIPLY', oi.outputs['Alpha'], 5.0))
Kot(suru, vol.inputs['Density'])
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.0, location=(0, 0, -80)); pamacs = bpy.context.object
pamacs.data.materials.append(M_FUST); pamacs.hide_render = True
t0 = 154.7
while t0 < 181:
    o = bpy.data.objects.new('fust_pamacs', pamacs.data); sc.collection.objects.link(o)
    bx = busz_x(t0); el = 3.6; dy = random.uniform(-0.7, 0.7)
    for u, r_, al in ((0, 0.25, 0.0), (0.12, 0.5, 1.0), (0.5, 1.2, 0.55), (1, 2.1, 0.0)):
        fr = f(t0 + u * el)
        o.location = (bx - 6.3 - 2.6 * u, -1.75 + dy * (1 + u), 1.3 + 4.6 * u); o.keyframe_insert('location', frame=fr)
        o.scale = (r_, r_, r_); o.keyframe_insert('scale', frame=fr)
        o.color = (1, 1, 1, al); o.keyframe_insert('color', frame=fr)
    for fr, h in ((1, True), (f(t0), False), (f(t0 + el), True)):
        o.hide_render = h; o.keyframe_insert('hide_render', frame=fr)
    t0 += 0.7

# ---------- emberek (MakeHuman/MPFB, CC0): felszállók + 3 átszállt utas tolja a buszt ----------
def ember(fajl, nev):
    elott = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(GY, 'eszkoz', fajl + '.glb'))
    uj = [o for o in bpy.data.objects if o not in elott]
    rig = next(o for o in uj if o.type == 'ARMATURE'); rig.name = nev
    jo = [rig]
    for o in uj:
        if o is rig: continue
        if o.parent is rig: jo.append(o)
        else: bpy.data.objects.remove(o, do_unlink=True)     # csontjelölő segédgömb
    rig.rotation_mode = 'XYZ'
    m = {'vevo_no_kozepkoru': 1.23, 'vevo_no_idos': 1.17}.get(fajl, 1.0); rig.scale = (m, m, m)      # a GLB-ben túl alacsony
    return rig, jo
def lathato(objs, t0, t1):
    for o in objs:
        for fr, h in ((1, True), (f(t0), False), (f(t1), True)):
            o.hide_render = h; o.keyframe_insert('hide_render', frame=fr)
def jaras(rig, t0, t1, lassitas, eltol):
    ad = rig.animation_data; akc = ad.action; ad.action = None
    st = ad.nla_tracks.new().strips.new('jaras', f(t0) - eltol, akc)
    st.scale = lassitas; st.repeat = (f(t1) - f(t0) + eltol) / (24 * lassitas); st.extrapolation = 'HOLD'
def kulcs(o, t, hely):
    o.location = hely; o.keyframe_insert('location', frame=f(t))

FAR = -6.29                                       # a busz hátfala a gyökérhez képest
for i, (fajl, y) in enumerate((('vevo_ferfi_fiatal', 0.78), ('vevo_ferfi_kozepkoru', 0.0), ('vevo_no_kozepkoru', -0.78))):
    rig, objs = ember(fajl, f'tolo_{i}')
    rig.rotation_euler = (0, 0, 0); rig.rotation_mode = 'QUATERNION'
    from mathutils import Quaternion
    rig.rotation_quaternion = Quaternion((0, 1, 0), math.radians(13)) @ Quaternion((0, 0, 1), math.radians(90))
    jaras(rig, 173.6, 181.0, 1.15, i * 7)
    lathato(objs, 173.6, 186.0)
    celok = []
    for old, jel in ((1, 'L'), (-1, 'R')):
        c = bpy.data.objects.new(f'kez_{i}{jel}', None); sc.collection.objects.link(c); celok.append((c, old))
        ik = rig.pose.bones[f'lowerarm02.{jel}'].constraints.new('IK'); ik.target = c; ik.chain_count = 4
    t = 173.6
    while t <= 181.01:                            # a busszal együtt haladnak, kéz a hátfalon
        bx = busz_x(t)
        kulcs(rig, t, (bx + FAR - 0.86, -1.75 + y, 0.02))
        for c, old in celok: kulcs(c, t, (bx + FAR - 0.10, -1.75 + y + old * 0.2, 1.28))
        t += 0.25
    vx = rig.location.x
    for c, old in celok:                          # elindult! – felemelt karral ünnepelnek
        kulcs(c, 181.9, (vx + 0.35, -1.75 + y + old * 0.33, 1.95)); kulcs(c, 186, (vx + 0.3, -1.75 + y + old * 0.33, 1.98))
for i, (fajl, dx) in enumerate((('vevo_no_kozepkoru', 0.0), ('vevo_ferfi_kozepkoru', -1.3))):
    rig, objs = ember(fajl, f'felszallo_{i}')     # a megállóban az első ajtóhoz sétálnak
    rig.rotation_euler = (0, 0, math.radians(90))
    jaras(rig, 25.0, 30.0, 1.0, i * 9); lathato(objs, 25.0, 30.0)
    kulcs(rig, 25.0, (-2.6 + dx, -3.9, 0.02)); kulcs(rig, 30.0, (3.4 + dx, -3.7, 0.02))

# ---------- sofőr és ülő utasok ----------
from mathutils import Matrix
def csont_x(rig, nev, fok):                       # csont forgatása a váz X tengelye körül
    pb = rig.pose.bones[nev]; h = pb.head.copy()
    pb.matrix = Matrix.Translation(h) @ Matrix.Rotation(math.radians(fok), 4, 'X') @ Matrix.Translation(-h) @ pb.matrix
    bpy.context.view_layer.update()
def ulo(fajl, nev, x, y, csipo_z, kez, fej=0):
    rig, objs = ember(fajl, nev); rig.animation_data_clear()
    for pb in rig.pose.bones: pb.matrix_basis = Matrix.Identity(4)
    m = rig.scale[0]; rig.parent = gyoker
    rig.location = (x, y, csipo_z - rig.data.bones['upperleg01.L'].head_local.z * m); rig.rotation_euler = (0, 0, math.radians(90))
    bpy.context.view_layer.update()
    for o in ('L', 'R'):
        csont_x(rig, f'upperleg01.{o}', -82); csont_x(rig, f'lowerleg01.{o}', 78)
    if fej: csont_x(rig, 'neck01', fej)
    for jel, old in (('L', 1), ('R', -1)):
        c = bpy.data.objects.new(f'{nev}_kez{jel}', None); sc.collection.objects.link(c); c.parent = gyoker
        c.location = (x + kez[0], y + old * kez[1], csipo_z + kez[2])
        ik = rig.pose.bones[f'lowerarm02.{jel}'].constraints.new('IK'); ik.target = c; ik.chain_count = 4
sc.frame_set(1)
def helyi(o): return gyoker.matrix_world.inverted() @ o.matrix_world.translation
su = bpy.data.objects['busz_sofor_ules']
p = helyi(su); ulo('vevo_ferfi_kozepkoru', 'sofor', p.x - 0.02, p.y, p.z + 0.56, (0.52, 0.2, 0.24))
ulesek = {o.name: helyi(o) for o in bpy.data.objects if o.name.startswith(('busz_ules_B', 'busz_ules_J'))}
bal = sorted((v for n, v in ulesek.items() if '_B' in n), key=lambda v: -v.x)
jobb = sorted((v for n, v in ulesek.items() if '_J' in n), key=lambda v: -v.x)
print('ULESEK bal', [round(v.x, 1) for v in bal], 'jobb', [round(v.x, 1) for v in jobb])
for i, (fajl, sor, k, dy, fej) in enumerate((('vevo_ferfi_idos', bal, 1, -0.21, -32), ('vevo_no_idos', jobb, 1, 0.21, 0),
        ('vevo_ferfi_fiatal', bal, 3, -0.2, 0), ('vevo_no_kozepkoru', jobb, 3, 0.2, 8), ('vevo_ferfi_kozepkoru', bal, 5, -0.2, 0))):
    v = sor[min(k, len(sor) - 1)]
    ulo(fajl, f'utas_{i}', v.x - 0.08, v.y + dy, v.z + 0.55, (0.36, 0.13, 0.08), fej)

# ---------- világ és nap: hajnal, a nap lassan kel ----------
w = bpy.data.worlds.new('hajnal'); sc.world = w; w.use_nodes = True; wn = w.node_tree
env = wn.nodes.new('ShaderNodeTexEnvironment')
env.image = bpy.data.images.load(os.path.join(GY, 'eszkoz', 'eg.hdr'))
bg = next(n for n in wn.nodes if n.type == 'BACKGROUND')
hajn = wn.nodes.new('ShaderNodeMix'); hajn.data_type = 'RGBA'; hajn.blend_type = 'MULTIPLY'
wn.links.new(env.outputs['Color'], hajn.inputs[6]); wn.links.new(hajn.outputs[2], bg.inputs['Color'])
for t, fac, col in [(0, 1.0, (1.0, 0.42, 0.28)), (120, 0.8, (1.0, 0.6, 0.45)), (241, 0.55, (1.0, 0.8, 0.7))]:
    hajn.inputs[0].default_value = fac; hajn.inputs[0].keyframe_insert('default_value', frame=f(t))
    hajn.inputs[7].default_value = (*col, 1); hajn.inputs[7].keyframe_insert('default_value', frame=f(t))
for t, s in [(0, 0.22), (120, 0.38), (241, 0.6)]:
    bg.inputs['Strength'].default_value = s; bg.inputs['Strength'].keyframe_insert('default_value', frame=f(t))
nap_d = bpy.data.lights.new('nap', 'SUN'); nap_d.angle = math.radians(1.2)
nap = bpy.data.objects.new('nap', nap_d); sc.collection.objects.link(nap)
for t, elev, en, col in [(0, 1.5, 0.6, (1.0, 0.45, 0.25)), (90, 5, 1.8, (1.0, 0.58, 0.35)),
                          (241, 12, 3.0, (1.0, 0.75, 0.55))]:
    nap.rotation_euler = (math.radians(90 - elev), 0, math.radians(-75)); nap.keyframe_insert('rotation_euler', frame=f(t))
    nap_d.energy = en; nap_d.keyframe_insert('energy', frame=f(t))
    nap_d.color = col; nap_d.keyframe_insert('color', frame=f(t))

# ---------- kamerák és vágások (ütemre / szövegeseményre) ----------
def kamera(nev, lens, hely, cel=None, szulo=None):
    cd = bpy.data.cameras.new(nev); cd.lens = lens; cd.clip_end = 3000
    c = bpy.data.objects.new(nev, cd); sc.collection.objects.link(c); c.location = hely
    if szulo: c.parent = szulo
    if cel is not None:
        k = c.constraints.new('TRACK_TO'); k.target = cel; k.track_axis = 'TRACK_NEGATIVE_Z'; k.up_axis = 'UP_Y'
    return c
def cel_ures(nev, hely, szulo=None):
    e = bpy.data.objects.new(nev, None); sc.collection.objects.link(e); e.location = hely
    if szulo: e.parent = szulo
    return e
busz_kozep = cel_ures('cel_busz', (0, 0, 1.6), gyoker)
busz_eleje = cel_ures('cel_eleje', (5.0, 0, 1.4), gyoker)
busz_hatul = cel_ures('cel_hatul', (-6.2, 0, 1.8), gyoker)
vonat_cel = cel_ures('cel_vonat', (0, 0, 2.5), vonat_par)

K = {
 'nyito':   kamera('K_nyito', 24, (30, -22, 3.0), busz_kozep),                 # út széléről, közeledik
 'nyito2':  kamera('K_nyito2', 32, (24, -8, 1.6), busz_kozep),
 'erkezes': kamera('K_erkezes', 38, (MEG2 + 24, -8, 1.6), busz_kozep),
 'megallo': kamera('K_megallo', 35, (14, -9, 1.7), busz_eleje),                # megálló, ajtó
 'kiseri':  kamera('K_kiseri', 28, (13, -10, 2.4), busz_kozep, gyoker),        # mellette halad
 'elol':    kamera('K_elol', 30, (18, -3.5, 2.0), busz_eleje, gyoker),          # elölről, menet közben
 'sofor':   kamera('K_sofor', 22, (3.6, -0.2, 2.25), cel_ures('cel_ut', (40, -0.5, 1.6), gyoker), gyoker),
 'utaster': kamera('K_utaster', 20, (3.75, -0.1, 2.3), cel_ures('cel_utasok', (-2.5, 0, 1.7), gyoker), gyoker),
 'magas':   kamera('K_magas', 35, (-40, -60, 30), busz_kozep, gyoker),          # drón-szerű
 'vonat':   kamera('K_vonat', 24, (-17, -12, 5.5), cel_ures('cel_vonat2', (5, 8, 1.6), gyoker), gyoker),
 'atjaro':  kamera('K_atjaro', 28, (ATJ - 30, -14, 2.0), cel_ures('cel_atj', (ATJ, 0, 2.5))),
 'hatul':   kamera('K_hatul', 30, (-22, -4, 2.2), busz_hatul, gyoker),
 'fust':    kamera('K_fust', 26, (-14, -9, 1.6), busz_hatul, gyoker),
 'vege':    kamera('K_vege', 32, (MEG2 + 16, -12, 2.4), cel_ures('cel_vege', (MEG2 + 1, -1.75, 1.6))),
}
vagas = [  # (kezdés s, kamera) – vágás az ütemre / sor elejére
 (0, 'nyito'), (12, 'magas'), (20, 'nyito2'), (26, 'megallo'), (30, 'sofor'), (34, 'utaster'),
 (37.5, 'kiseri'), (44.4, 'sofor'), (48.3, 'utaster'), (51.8, 'sofor'), (54.9, 'elol'),
 (58.6, 'kiseri'), (64.8, 'vonat'), (68.3, 'magas'), (71.7, 'elol'), (74.0, 'atjaro'), (82.0, 'sofor'),
 (84.5, 'atjaro'), (88, 'hatul'), (95, 'magas'), (101.9, 'utaster'), (108.3, 'kiseri'),
 (114.9, 'utaster'), (120.0, 'sofor'), (126.4, 'magas'), (129.9, 'kiseri'), (135.0, 'vonat'),
 (139.2, 'elol'), (143.4, 'kiseri'), (148.6, 'magas'), (154.7, 'fust'), (157.9, 'sofor'),
 (161.7, 'utaster'), (167.5, 'sofor'), (174.3, 'fust'), (178.6, 'hatul'), (182.8, 'utaster'),
 (186.2, 'magas'), (193.6, 'elol'), (195.8, 'kiseri'), (203.1, 'vonat'), (208.6, 'elol'),
 (214.4, 'magas'), (220.3, 'kiseri'), (225.3, 'hatul'), (231.0, 'erkezes'), (236.0, 'vege'),
]
sc.timeline_markers.clear()
for t, k in vagas:
    m = sc.timeline_markers.new(f'v{t}', frame=f(t)); m.camera = K[k]
sc.camera = K['nyito']
K['nyito'].location = (busz_x(12) + 6, -9, 1.5); K['nyito'].data.lens = 55
sc.frame_set(1)

# ---------- render ----------
r = sc.render
sc.frame_start, sc.frame_end = 1, VEG; r.fps = FPS
r.resolution_x, r.resolution_y, r.resolution_percentage = 720, 1280, 100
try: r.engine = 'CYCLES'
except TypeError: pass
sc.cycles.device = 'CPU'; sc.cycles.samples = 96; sc.cycles.time_limit = 42; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.02; sc.cycles.use_denoising = True
sc.cycles.max_bounces = 6; sc.cycles.volume_bounces = 0
sc.cycles.volume_biased = True; sc.cycles.volume_step_rate = 4.0; sc.cycles.volume_max_steps = 48
r.use_motion_blur = True; r.motion_blur_shutter = 0.5
r.use_persistent_data = True
try: sc.view_settings.view_transform = 'AgX'
except TypeError: pass
r.image_settings.file_format = 'PNG'
print('JELENET KESZ', VEG, 'kocka')
