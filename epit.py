# Pótlóbusz – a teljes 4 perces jelenet felépítése (Blender 5.2, -b -P epit.py)
# Determinisztikus: minden GitHub-szelet ugyanazt a jelenetet építi fel, majd a saját képkockáit rendereli.
import bpy, math, random, os
from mathutils import Vector

FPS = 24
HOSSZ = 241.0                      # dal hossza (s)
VEG = int(HOSSZ * FPS)             # 5784
GY = os.environ.get('GYOKER') or os.path.dirname(os.path.abspath(__file__))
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

import bmesh, time
_T0 = time.time()
def _naplo(sz): print('EPIT', sz, round(time.time() - _T0, 1), flush=True)
_KOCKA = [(x, y, z) for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)]
_LAPOK = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
def uj_obj(nev, me, hely, szulo=None, m=None):
    if m: me.materials.append(m)
    o = bpy.data.objects.new(nev, me); sc.collection.objects.link(o); o.location = hely
    if szulo: o.parent = szulo
    return o
def doboz(nev, hely, meret, m, szulo=None):       # bpy.ops nélkül: sok tárgynál is gyors
    me = bpy.data.meshes.new(nev)
    me.from_pydata([(x * meret[0], y * meret[1], z * meret[2]) for x, y, z in _KOCKA], [], _LAPOK)
    return uj_obj(nev, me, hely, szulo, m)
def bm_obj(nev, epito, hely, m, szulo=None, rot=(0, 0, 0)):
    bm = bmesh.new(); epito(bm); me = bpy.data.meshes.new(nev); bm.to_mesh(me); bm.free()
    for q in me.polygons: q.use_smooth = True
    o = uj_obj(nev, me, hely, szulo, m); o.rotation_euler = rot; return o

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
foltos(M_FU, (0.085, 0.115, 0.033), (0.18, 0.175, 0.068), 0.16)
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
doboz('fold', (CX, 0, -0.05), (L + 6000, 7000, 0.1), M_FU)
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

# valódi fűszálak az út mentén: ismétlődő, példányosított foltok
def fufolt(nev, mag, n=5200, bx=8.0, by=15.0):
    rr = random.Random(mag); V = []; F = []
    for i in range(n):
        x = rr.uniform(-bx / 2, bx / 2); y = by * rr.random() ** 1.5; a = rr.uniform(0, 6.28); h = rr.uniform(0.07, 0.26); w = rr.uniform(0.006, 0.013)
        dx, dy = math.cos(a) * w, math.sin(a) * w; lx, ly = rr.gauss(0, 0.05), rr.gauss(0, 0.05); k = len(V)
        V += [(x - dx, y - dy, 0), (x + dx, y + dy, 0), (x + lx, y + ly, h)]; F.append((k, k + 1, k + 2))
    me = bpy.data.meshes.new(nev); me.from_pydata(V, [], F); me.materials.append(M_FUSZAL); return me
M_FUSZAL = anyag('fuszal', (0.16, 0.19, 0.055), 0.7); foltos(M_FUSZAL, (0.07, 0.12, 0.025), (0.30, 0.27, 0.10), 0.35)
FF = [fufolt(f'fufolt{i}', 40 + i) for i in range(4)]
xx = UT_X0
while xx < MEG2 + 150:
    for old in (-1, 1):
        if abs(xx - 800.0) > 7:
            o = bpy.data.objects.new('fu', FF[random.randrange(4)]); sc.collection.objects.link(o)
            o.location = (xx, old * 3.75, 0.0); o.rotation_euler = (0, 0, 0 if old > 0 else math.pi)
    xx += 7.6

# fák (linkelt másolatok, kevés memória)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=2.6, location=(0, 0, -50)); korona = bpy.context.object
from mathutils import noise as _zaj
for v in korona.data.vertices:
    v.co *= 1 + 0.35 * _zaj.noise(v.co * 0.9) + 0.22 * _zaj.noise(v.co * 3.1)
    v.co.z *= 1.15
for q in korona.data.polygons: q.use_smooth = True
foltos(M_FA, (0.025, 0.055, 0.012), (0.10, 0.15, 0.04), 2.2)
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

_naplo('taj')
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
    lampa = doboz(f'jelzo{oldal}', (ATJ - 8 * oldal, -4.5 * oldal, 1.32), (0.12, 0.24, 0.24), M_LAMPA)
    sorompok.append(tengely)

# ---------- megálló (busz eleje itt áll meg a dal elején és végén) ----------
M_TABLA = anyag('megallo_tabla', (0.9, 0.75, 0.05), 0.4)
M_FEDES = anyag('fedett_beallo', (0.5, 0.5, 0.52), 0.4)
for nev, x in (('megallo1', 0.0), ('megallo2', MEG2)):
    doboz(f'{nev}_oszlop', (x + 10.5, -4.4, 1.3), (0.08, 0.08, 2.6), M_SIN)
    doboz(f'{nev}_tabla', (x + 10.5, -4.4, 2.6), (0.05, 0.5, 0.5), M_TABLA)
    for ol in (-1, 1):                              # „BUSZ / MEGÁLLÓ” a tábla mindkét oldalán
        cu = bpy.data.curves.new(f'{nev}_felirat', 'FONT'); cu.body = 'BUSZ\nMEGÁLLÓ'; cu.size = 0.115; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.materials.append(M_ASZ)
        o = bpy.data.objects.new(f'{nev}_felirat{ol}', cu); sc.collection.objects.link(o); o.location = (x + 10.5 + ol * 0.027, -4.4, 2.6); o.rotation_euler = (math.pi / 2, 0, ol * math.pi / 2)
    doboz(f'{nev}_teto', (x - 2, -6.2, 2.5), (5, 1.8, 0.08), M_FEDES)
    doboz(f'{nev}_hatfal', (x - 2, -7.1, 1.25), (5, 0.06, 2.5), M_FEDES)

# ---------- gyorsvonat (mozdony + 4 kocsi, márkajelzés nélkül) ----------
M_MOZD = anyag('mozdony', (0.06, 0.16, 0.42), 0.3)
M_KOCSI = anyag('kocsi', (0.05, 0.13, 0.36), 0.35)
M_ABLAK = anyag('vonatablak', (0.015, 0.02, 0.025), 0.06)
M_VTETO = anyag('vonatteto', (0.22, 0.22, 0.23), 0.6)
M_CSIK = anyag('vonatcsik', (0.85, 0.62, 0.04), 0.4)
M_ALV = anyag('alvaz', (0.02, 0.02, 0.022), 0.7)
M_VLAMPA = anyag('vonatlampa', (1, 0.9, 0.7), 0.3, emit=((1, 0.85, 0.6), 18.0))
VHOSSZ = 18 + 2 * 25.0                              # a mozdony orrától az utolsó kocsi faláig
def lekerek(o, r):
    b = o.modifiers.new('b', 'BEVEL'); b.width = r; b.segments = 4
    for p_ in o.data.polygons: p_.use_smooth = True
    o.modifiers.new('n', 'WEIGHTED_NORMAL')
def vonat(nev):                                     # orr az x = 0-nál, hátrafelé -x
    gy = bpy.data.objects.new(nev, None); sc.collection.objects.link(gy)
    x = 0.0
    for k in range(3):
        h = 18.0 if k == 0 else 24.4; cx = x - h / 2; m = M_MOZD if k == 0 else M_KOCSI
        lekerek(doboz(f'{nev}_{k}', (cx, 0, 2.65), (h, 2.85, 2.9), m, gy), 0.32)
        lekerek(doboz(f'{nev}_{k}_teto', (cx, 0, 4.0), (h - 0.5, 2.5, 0.42), M_VTETO, gy), 0.18)
        doboz(f'{nev}_{k}_csik', (cx, 0, 1.75), (h - 0.7, 2.87, 0.16), M_CSIK, gy)
        doboz(f'{nev}_{k}_alv', (cx, 0, 1.05), (h - 1.5, 2.3, 0.5), M_ALV, gy)
        for bx in (cx - h * 0.34, cx + h * 0.34):
            for d in (-1.25, 1.25):
                for y_ in (-0.75, 0.75):
                    bm_obj('vkerek', lambda bm: bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=0.46, radius2=0.46, depth=0.14),
                           (bx + d, y_, 0.46), M_SIN, gy, (math.pi / 2, 0, 0))
        n = 3 if k == 0 else 10
        for i in range(n):
            wx = x - h + (i + 0.5) * h / n if k else x - 2.2 - i * 6.5
            lekerek(doboz(f'{nev}_{k}_a{i}', (wx, 0, 3.0), (1.45, 2.88, 0.95), M_ABLAK, gy), 0.06)
        x -= h + 0.6
    lekerek(doboz(f'{nev}_szelvedo', (0.0, 0, 3.1), (0.1, 2.1, 0.9), M_ABLAK, gy), 0.04)
    for y_ in (-0.9, 0.9): doboz(f'{nev}_l{y_}', (0.0, y_, 1.6), (0.08, 0.3, 0.22), M_VLAMPA, gy)
    lekerek(doboz(f'{nev}_hatajto', (-VHOSSZ - 0.01, 0, 2.6), (0.08, 0.9, 2.0), M_CSIK, gy), 0.03)
    return gy
vonat_par = vonat('gyorsvonat_parhuzamos')
vonat_atj = vonat('gyorsvonat_atjaro'); vonat_atj.rotation_euler = (0, 0, math.radians(90))

_naplo('vonat')
# ---------- busz menetrendje (pozíció az x tengelyen, idő → x) ----------
# 0–28 s: érkezik a megállóba; 28–33 felszállás; 33–76 gyorsul és halad; 76–88 vár az átjárónál;
# 88–154 halad; 154–175 lefullad, áll; 175–181 tolják; 181–193 újra megy; 193–241 halad a 2. megállóig.
utvonal = [(0, -260), (26, 0), (33, 0), (40, 60), (76, ATJ - 16.5), (88, ATJ - 16.5), (95, ATJ + 40),
           (154, ATJ + 1250), (157, ATJ + 1262), (174.2, ATJ + 1262), (177, ATJ + 1264), (181, ATJ + 1270),
           (193, ATJ + 1420), (236, MEG2), (241, MEG2)]
for t, x in utvonal:
    gyoker.location = (x, -1.75, 0); gyoker.keyframe_insert('location', frame=f(t))
for fc in (gyoker.animation_data.action.fcurves if hasattr(gyoker.animation_data.action, 'fcurves') else []):
    for k in fc.keyframe_points: k.interpolation = 'BEZIER'; k.easing = 'AUTO'
# kerékforgás az út alapján
if 'kerek_szog' in gyoker.keys():
    for t, x in utvonal:
        gyoker['kerek_szog'] = (x + 380) / 0.53; gyoker.keyframe_insert('["kerek_szog"]', frame=f(t))
for prop, ido in (('ajto_elso', [(26, 0), (27.5, 1), (33, 1), (34.5, 0), (236, 0), (238, 1)]),
                  ('fenyszoro', [(0, 1), (241, 1)]), ('kijelzo', [(0, 1), (241, 1)])):
    if prop in gyoker.keys():
        for t, v in ido:
            gyoker[prop] = float(v); gyoker.keyframe_insert(f'["{prop}"]', frame=f(t))

# vonat a párhuzamos vonalon: a buszhoz mérve előz a három refrénben, máskor rejtve
_ut_fc = gyoker.animation_data.action.layers[0].strips[0].channelbags[0].fcurves.find('location', index=0)
def busz_x(t): return _ut_fc.evaluate(f(t))
def vonat_kulcs(t, x, z):
    vonat_par.location = (x, VASUT_Y, z + 0.78); vonat_par.keyframe_insert('location', frame=f(t))
def monoton(pk, t):                               # monoton köbös interpoláció: nem lassul vissza a kulcsok között
    xs, ys = zip(*pk); d = [(ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]) for i in range(len(xs) - 1)]
    m = [d[0]] + [2 * d[i - 1] * d[i] / (d[i - 1] + d[i]) for i in range(1, len(d))] + [d[-1]]
    i = max([j for j in range(len(d)) if t >= xs[j]] or [0]); h = xs[i + 1] - xs[i]; u = (t - xs[i]) / h
    return (2 * u**3 - 3 * u**2 + 1) * ys[i] + (u**3 - 2 * u**2 + u) * h * m[i] + (3 * u**2 - 2 * u**3) * ys[i + 1] + (u**3 - u**2) * h * m[i + 1]
for a, k_, b in ((64.8, 67.6, 71.7), (135.0, 138.6, 143.4), (203.1, 205.8, 208.6)):
    rel = ((a - 3, -160), (a, 2), (k_, VHOSSZ - 12), (b, VHOSSZ + 5), (b + 4, 330))      # a vonat orra a buszhoz képest
    vonat_kulcs(a - 3.05, busz_x(a - 3) - 160, -60)
    for i in range(int(round((b - a + 7) * 4)) + 1):
        t = min(b + 4, a - 3 + i * 0.25); vonat_kulcs(t, busz_x(t) + monoton(rel, t), 0)
    vonat_kulcs(b + 4.05, busz_x(b + 4) + 330, -60)
# vonat az átjárón: 78–84 s áthalad (a busz vár)
for t, y in [(66, -420), (76.4, -6), (80.2, VHOSSZ - 1), (82.2, VHOSSZ + 27), (92, 500)]:
    vonat_atj.location = (ATJ, y, 0.1); vonat_atj.keyframe_insert('location', frame=f(t))
# sorompók: 74 csukódik, 86 nyílik; jelzőlámpa villog
for tg in sorompok:
    for t, a in [(73, 90), (75, 0), (85.5, 0), (87.5, 90)]:
        tg.rotation_euler = (math.radians(a) * (-1 if tg.location.y > 0 else 1), 0, 0)
        tg.keyframe_insert('rotation_euler', frame=f(t))
lampa_csp = M_LAMPA.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
for t in (0, 71.9): lampa_csp.default_value = 0.0; lampa_csp.keyframe_insert('default_value', frame=f(t))
for i, t in enumerate([x * 0.5 for x in range(144, 176)]):
    lampa_csp.default_value = 9.0 if i % 2 == 0 else 0.0; lampa_csp.keyframe_insert('default_value', frame=f(t))
lampa_csp.default_value = 0.0; lampa_csp.keyframe_insert('default_value', frame=f(88.5))

# ---------- füst a motorból (154–181 s) ----------
M_FUST = bpy.data.materials.new('fust'); M_FUST.use_nodes = True
nt = M_FUST.node_tree; nt.nodes.clear()
N = nt.nodes.new; Kot = nt.links.new
ki = N('ShaderNodeOutputMaterial'); vol = N('ShaderNodeVolumePrincipled')
vol.inputs['Color'].default_value = (0.30, 0.30, 0.31, 1); Kot(vol.outputs[0], ki.inputs['Volume'])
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
suru = mat('MULTIPLY', mat('MAXIMUM', gom, 0.0), mat('MULTIPLY', oi.outputs['Alpha'], 10.0))
Kot(suru, vol.inputs['Density'])
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.0, location=(0, 0, -80)); pamacs = bpy.context.object
pamacs.data.materials.append(M_FUST); pamacs.hide_render = True
t0 = 153.4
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
    t0 += 0.5

_naplo('fust')
# ---------- arcjáték, kezek, eltérő külsők ----------
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree
def frissit(): bpy.context.view_layer.update()
def reszek(rig, *nevek): return [o for o in bpy.data.objects if o.parent is rig and o.type == 'MESH' and any(n in o.name for n in nevek)]
def bor_anyagok(rig): return [m for o in reszek(rig, 'vevo_') for m in o.data.materials if m and any(k in m.name for k in ('.body', '.lips', '.ears', '.fingernails'))]
def szinbe(m):                                    # (csomópontfa, színforrás, alapszín-bemenet)
    nt = m.node_tree; be = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color']
    return nt, (be.links[0].from_socket if be.links else None), be
def arnyal(m, szin, telit=0.25, vil=1.0):         # átszínezés a textúra árnyalatainak megtartásával
    nt, ki, be = szinbe(m)
    if ki is None: return
    hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = telit; hs.inputs['Value'].default_value = vil
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0; mx.inputs[7].default_value = (*szin, 1)
    nt.links.new(ki, hs.inputs['Color']); nt.links.new(hs.outputs['Color'], mx.inputs[6]); nt.links.new(mx.outputs[2], be)
def oltoztet(rig, ruha=None, haj=None, bor=None):  # mindegyik: (szín, telítettség, világosság)
    for kulcs_, nevek in ((ruha, ('suit',)), (haj, ('short', 'afro', 'bob', 'long', 'eyebrow'))):
        if kulcs_:
            for o in reszek(rig, *nevek):
                for m in o.data.materials: arnyal(m, *kulcs_)
    if bor:
        for m in bor_anyagok(rig): arnyal(m, *bor)
def csontkulcs(rig, nev, kulcsok, teng=(1, 0, 0)):  # [(s vagy None, fok)]: forgatás a váz tengelye körül, kulcsozva
    b = rig.data.bones[nev]; pb = rig.pose.bones[nev]; alap = pb.matrix_basis.to_quaternion(); pb.rotation_mode = 'QUATERNION'
    t = b.matrix_local.to_3x3().inverted() @ Vector(teng)
    for s, fok in kulcsok:
        pb.rotation_quaternion = Quaternion(t, math.radians(fok)) @ alap
        if s is not None: pb.keyframe_insert('rotation_quaternion', frame=f(s))
def szemhej(rig, kulcsok):                        # 0 = nyitva, 1 = csukva
    for o in ('L', 'R'):
        csontkulcs(rig, f'orbicularis03.{o}', [(s, z * SZ_FEL) for s, z in kulcsok]); csontkulcs(rig, f'orbicularis04.{o}', [(s, -z * SZ_LE) for s, z in kulcsok])
SZ_FEL, SZ_LE = 27, 9
def pislog(rig, *idok):
    k = [(1 / 24, 0)]
    for s in idok: k += [(s, 0), (s + 0.085, 1), (s + 0.13, 1), (s + 0.26, 0)]
    szemhej(rig, k)
def ujjak(rig, jel, fok, huv=None, csavar=0):     # ujjak behajlítása a nyugalmi görbület síkjában
    for u in range(1, 6):
        b = [rig.data.bones[f'finger{u}-{i}.{jel}'] for i in (1, 2, 3)]
        t = (b[0].tail_local - b[0].head_local).cross(b[2].tail_local - b[2].head_local).normalized()
        sz = (fok * 0.45 if huv is None else huv) if u == 1 else fok
        for bb, sul in zip(b, (0.8, 1.15, 0.8)):
            pb = rig.pose.bones[bb.name]; pb.rotation_mode = 'QUATERNION'
            pb.rotation_quaternion = Quaternion(bb.matrix_local.to_3x3().inverted() @ t, math.radians(sz * sul))
    pb = rig.pose.bones[f'wrist.{jel}']; pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = Quaternion((0, 1, 0), math.radians(csavar))
def markolat(rig, jel):                           # a marok közepe és tengelye (világ)
    frissit(); W = rig.matrix_world; P = rig.pose.bones
    pk = [W @ P[f'finger{u}-1.{jel}'].head for u in (2, 3, 4)] + [W @ P[f'finger{u}-3.{jel}'].tail for u in (2, 3, 4)]
    t = (W @ P[f'finger2-1.{jel}'].head - W @ P[f'finger5-1.{jel}'].head).normalized()
    return sum(pk, Vector()) / 6, (t if t.z >= 0 else -t)
def csipes(rig, jel):                             # hüvelykujj és mutató-középső ujjhegyek közti pont
    frissit(); W = rig.matrix_world; P = rig.pose.bones
    return (W @ P[f'finger1-3.{jel}'].tail + (W @ P[f'finger2-3.{jel}'].tail + W @ P[f'finger3-3.{jel}'].tail) / 2) / 2
def csontra(rig, csont, o, M):
    o.parent = rig; o.parent_type = 'BONE'; o.parent_bone = csont; frissit(); o.matrix_world = M; frissit()
def marokba(rig, jel, objs, tolas=0.0, hol=None):  # a tárgyak helyi z tengelye a marok tengelye, x a menetirány
    k, t = markolat(rig, jel); k = hol if hol is not None else k
    x = Vector((1, 0, 0)); x = (x - t * x.dot(t)).normalized(); y = t.cross(x)
    A = Matrix((x, y, t)).transposed().to_4x4(); A.translation = k + t * tolas
    for o in objs: csontra(rig, f'wrist.{jel}', o, A @ Matrix.LocRotScale(o.location, o.rotation_euler, o.scale))
def megfog(rig, jel, c, pont):                    # a kézcélt addig tolja, míg a marok közepe a pontra ér
    for _ in range(8):
        k, _t = markolat(rig, jel); M = c.matrix_world.copy(); M.translation += pont - k; c.matrix_world = M
    return (markolat(rig, jel)[0] - pont).length
def fejre(rig, o):                                # nyugalmi térben megadott tárgy a fejhez rögzítve
    frissit(); D = rig.matrix_world @ rig.pose.bones['head'].matrix @ rig.data.bones['head'].matrix_local.inverted()
    csontra(rig, 'head', o, D @ Matrix.LocRotScale(o.location, o.rotation_euler, o.scale))
def ures_halo(nev, fn, m):
    bm = bmesh.new(); fn(bm); me = bpy.data.meshes.new(nev); bm.to_mesh(me); bm.free(); me.materials.append(m)
    for p_ in me.polygons: p_.use_smooth = True
    o = bpy.data.objects.new(nev, me); bpy.context.scene.collection.objects.link(o); return o
def eszterga(nev, profil, m, n=48, sx=1.0, sy=1.0):  # forgástest (r, z) pontokból
    def fn(bm):
        s = [[bm.verts.new((r_ * math.cos(math.tau * i / n) * sx, r_ * math.sin(math.tau * i / n) * sy, z_)) for i in range(n)] for r_, z_ in profil]
        for a, b in zip(s, s[1:]):
            for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    return ures_halo(nev, fn, m)
def test_halo(rig): return next(o for o in reszek(rig, 'vevo_') if any(m and '.body' in m.name for m in o.data.materials))
def kalap(rig, m, msz):
    vs = [v.co for v in test_halo(rig).data.vertices]; teto = max(v.z for v in vs); kor = [v for v in vs if teto - 0.09 < v.z < teto - 0.05]
    yk = (min(v.y for v in kor) + max(v.y for v in kor)) / 2
    for o in (eszterga('kalap', [(0.150, 0.012), (0.149, 0.004), (0.125, 0.0), (0.099, 0.002), (0.097, 0.03), (0.093, 0.075), (0.084, 0.103), (0.066, 0.114), (0.035, 0.104), (0.0005, 0.099)], m, sx=0.94, sy=1.14),
              eszterga('kalapszalag', [(0.0995, 0.003), (0.0985, 0.030)], msz, sx=0.94, sy=1.14)):
        o.location = (0, yk + 0.004, teto - 0.088); o.rotation_euler = (math.radians(-5), 0, 0); fejre(rig, o)
def bajusz(rig, m, db=520, hossz=0.013, sz=0.031, mag=0.0105, mag_no=7):
    t = test_halo(rig); me = t.data; li = next(i for i, x in enumerate(me.materials) if '.lips' in x.name); rnd = random.Random(mag_no)
    aj = [me.vertices[i].co for p_ in me.polygons if p_.material_index == li for i in p_.vertices]; fel = max(v.z for v in aj if abs(v.x) < 0.014)
    bvh = BVHTree.FromPolygons([v.co for v in me.vertices], [tuple(p_.vertices) for p_ in me.polygons])
    cu = bpy.data.curves.new('bajusz', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.00042; cu.bevel_resolution = 0
    while len(cu.splines) < db:
        x = rnd.uniform(-sz, sz); a = abs(x) / sz; j = 1 if x > 0 else -1
        if abs(x) < 0.0012: continue
        z = fel + 0.0005 + rnd.random() * mag * (1 - a ** 2.2) - a * a * 0.004; tal = bvh.ray_cast(Vector((x, -1, z)), Vector((0, 1, 0)))
        if tal[0] is None: continue
        d = Vector((j * (0.18 + 0.75 * a), -0.22, -0.72 + 0.25 * a)).normalized(); h = hossz * rnd.uniform(0.7, 1.1)
        sp = cu.splines.new('POLY'); sp.points.add(3)
        for i, q in enumerate(sp.points):
            s = i / 3; v = tal[0] + d * h * s + tal[1] * 0.0028 * math.sin(math.pi * min(1, s * 0.9 + 0.1)); q.co = (*v, 1); q.radius = 1 - 0.75 * s
    cu.materials.append(m); o = bpy.data.objects.new('bajusz', cu); bpy.context.scene.collection.objects.link(o); fejre(rig, o); return o
def sapad(rig, t0, t1, mennyi=0.85):              # „a sofőr arcáról eltűnik a vér”
    for m in bor_anyagok(rig):
        nt, ki, be = szinbe(m); hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = 0.22; hs.inputs['Value'].default_value = 1.12
        hid = nt.nodes.new('ShaderNodeMix'); hid.data_type = 'RGBA'; hid.blend_type = 'MULTIPLY'; hid.inputs[0].default_value = 1; hid.inputs[7].default_value = (0.93, 1.0, 0.95, 1)
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
        nt.links.new(ki, hs.inputs['Color']); nt.links.new(hs.outputs['Color'], hid.inputs[6]); nt.links.new(ki, mx.inputs[6]); nt.links.new(hid.outputs[2], mx.inputs[7]); nt.links.new(mx.outputs[2], be)
        for s, v in ((0.05, 0.0), (t0, 0.0), (t1, mennyi)): mx.inputs[0].default_value = v; mx.inputs[0].keyframe_insert('default_value', frame=f(s))
def polo(rig, szin):                              # a póló egyszínű: nincs rajta felirat vagy embléma
    for o in reszek(rig, 'casualsuit06'):
        for m in o.data.materials:
            nt, ki, be = szinbe(m); uv = nt.nodes.new('ShaderNodeTexCoord'); sz = nt.nodes.new('ShaderNodeSeparateXYZ')
            gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.58
            mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[7].default_value = (*szin, 1)
            nt.links.new(uv.outputs['UV'], sz.inputs[0]); nt.links.new(sz.outputs[1], gt.inputs[0]); nt.links.new(gt.outputs[0], mx.inputs[0]); nt.links.new(ki, mx.inputs[6]); nt.links.new(mx.outputs[2], be)
def folt_le(rig, u0, u1, v0, v1, szin):           # embléma lefedése a ruha textúráján
    for o in reszek(rig, 'casualsuit01'):
        for m in o.data.materials:
            nt, ki, be = szinbe(m); uv = nt.nodes.new('ShaderNodeTexCoord'); sz = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(uv.outputs['UV'], sz.inputs[0]); fak = None
            for tg, op, h in ((0, 'GREATER_THAN', u0), (0, 'LESS_THAN', u1), (1, 'GREATER_THAN', v0), (1, 'LESS_THAN', v1)):
                q = nt.nodes.new('ShaderNodeMath'); q.operation = op; q.inputs[1].default_value = h; nt.links.new(sz.outputs[tg], q.inputs[0])
                if fak is not None: sq = nt.nodes.new('ShaderNodeMath'); sq.operation = 'MULTIPLY'; nt.links.new(fak, sq.inputs[0]); nt.links.new(q.outputs[0], sq.inputs[1]); fak = sq.outputs[0]
                else: fak = q.outputs[0]
            mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[7].default_value = (*szin, 1)
            nt.links.new(fak, mx.inputs[0]); nt.links.new(ki, mx.inputs[6]); nt.links.new(mx.outputs[2], be)
def csavarj(rig, jel, irany=(0, 0, 1)):           # csuklóforgatás, hogy a marok hüvelykujj felőli vége az irányba nézzen
    pb = rig.pose.bones[f'wrist.{jel}']; irany = Vector(irany).normalized(); legj = (-9, 0)
    for fok in range(-75, 76, 15):
        pb.rotation_quaternion = Quaternion((0, 1, 0), math.radians(fok)); frissit(); W = rig.matrix_world
        t = (W @ rig.pose.bones[f'finger2-1.{jel}'].head - W @ rig.pose.bones[f'finger5-1.{jel}'].head).normalized(); legj = max(legj, (t.dot(irany) - abs(fok) * 0.0012, fok))
    pb.rotation_quaternion = Quaternion((0, 1, 0), math.radians(legj[1])); frissit(); return legj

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
    m = {'vevo_no_kozepkoru': 1.23, 'vevo_no_idos': 1.17, 'vevo_no_fiatal': 1.09}.get(fajl, 1.0); rig.scale = (m, m, m)      # a GLB-ben túl alacsony
    if fajl == 'vevo_ferfi_fiatal': polo(rig, (0.62, 0.36, 0.05) if nev == 'allo_utas' else (0.06, 0.17, 0.11))
    if fajl == 'vevo_no_fiatal': folt_le(rig, 0.69, 0.88, 0.66, 0.86, (0.025, 0.105, 0.33))
    if fajl == 'vevo_no_kozepkoru' and 'tolo' in nev: oltoztet(rig, ((0.62, 0.20, 0.13), 0.1, 2.0))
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
    ad = rig.animation_data; akc = ad.action; ad.action = None; dolt = rig.rotation_quaternion.copy()
    st = ad.nla_tracks.new().strips.new('tolas', f(173.6), akc); st.repeat = 9; st.extrapolation = 'HOLD'; st.use_animated_time = True; st.use_animated_time_cyclic = True
    for k in range(31): st.strip_time = ((busz_x(173.6 + k * 0.25) - busz_x(173.6)) / 1.3 * 24 + i * 7) % 2400; st.keyframe_insert('strip_time', frame=f(173.6 + k * 0.25))
    for t, q in ((173.6, dolt), (181.0, dolt), (181.8, Quaternion((0, 0, 1), math.radians(90)))): rig.rotation_quaternion = q; rig.keyframe_insert('rotation_quaternion', frame=f(t))
    rig.rotation_quaternion = dolt
    lathato(objs, 173.6, 186.0)
    celok = []
    for old, jel in ((1, 'L'), (-1, 'R')):
        c = bpy.data.objects.new(f'kez_{i}{jel}', None); sc.collection.objects.link(c); celok.append((c, old))
        ik = rig.pose.bones[f'lowerarm02.{jel}'].constraints.new('IK'); ik.target = c; ik.chain_count = 4
    t = 173.6
    while t <= 181.11:                            # a busszal együtt haladnak, kéz a hátfalon
        bx = busz_x(t)
        kulcs(rig, t, (bx + FAR - 0.86, -1.75 + y, 0.02))
        for c, old in celok: kulcs(c, t, (bx + FAR - 0.10, -1.75 + y + old * 0.2, 1.28))
        t += 0.25
    vx = rig.location.x
    for c, old in celok:                          # elindult! – felemelt karral ünnepelnek
        kulcs(c, 181.4, (vx + 0.35, -1.75 + y + old * 0.33, 1.95)); kulcs(c, 186, (vx + 0.3, -1.75 + y + old * 0.33, 1.98))
def vonattolok(gy, jel, t0, t1):                  # „megelőz a gyorsvonat, pedig tolják hárman”
    for i, (fajl, y) in enumerate((('vevo_ferfi_fiatal', 0.85), ('vevo_ferfi_kozepkoru', 0.0), ('vevo_no_kozepkoru', -0.85))):
        rig, objs = ember(fajl, f'vtolo_{jel}{i}'); rig.parent = gy
        rig.rotation_mode = 'QUATERNION'
        rig.rotation_quaternion = Quaternion((0, 1, 0), math.radians(15)) @ Quaternion((0, 0, 1), math.radians(90))
        rig.location = (-VHOSSZ - 0.9, y, -0.12 if jel == 'p' else 0.0)
        jaras(rig, t0, t1, 0.62, i * 5)
        for old, o in ((1, 'L'), (-1, 'R')):
            c = bpy.data.objects.new(f'vkez_{jel}{i}{o}', None); sc.collection.objects.link(c); c.parent = gy
            c.location = (-VHOSSZ - 0.12, y + old * 0.2, 1.42)
            ik = rig.pose.bones[f'lowerarm02.{o}'].constraints.new('IK'); ik.target = c; ik.chain_count = 4
vonattolok(vonat_par, 'p', 60.0, 213.0); vonattolok(vonat_atj, 'a', 65.0, 93.0)
for i, (fajl, dx) in enumerate((('vevo_no_kozepkoru', 0.0), ('vevo_ferfi_kozepkoru', -1.3))):
    rig, objs = ember(fajl, f'felszallo_{i}')     # a megállóban az első ajtóhoz sétálnak
    rig.rotation_euler = (0, 0, math.radians(90))
    jaras(rig, 26.0, 30.0, 1.0, i * 9); lathato(objs, 26.0, 30.0)
    kulcs(rig, 26.0, (0.2 + dx, -3.9, 0.02)); kulcs(rig, 30.0, (4.9 + dx, -3.6, 0.02))

_naplo('tolok')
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
p = helyi(su); ulo('vevo_ferfi_kozepkoru', 'sofor', p.x + 0.05, p.y, p.z + 0.56, (0.52, 0.2, 0.24))
ulesek = {o.name: helyi(o) for o in bpy.data.objects if o.name.startswith(('busz_ules_B', 'busz_ules_J'))}
bal = sorted((v for n, v in ulesek.items() if '_B' in n), key=lambda v: -v.x)
jobb = sorted((v for n, v in ulesek.items() if '_J' in n), key=lambda v: -v.x)
print('ULESEK bal', [round(v.x, 1) for v in bal], 'jobb', [round(v.x, 1) for v in jobb])
M_BOR = anyag('zsakvaszon', (0.42, 0.29, 0.15), 0.95); M_KRUMPLI = anyag('krumpli', (0.45, 0.30, 0.13), 0.8)
M_KOLB = anyag('kolbasz', (0.20, 0.035, 0.018), 0.45); M_TOJ = anyag('fott_tojas', (0.93, 0.92, 0.88), 0.3)
M_UVEG = anyag('uveg', (0.75, 0.85, 0.8), 0.05); M_FEKETE = anyag('mikrofon', (0.02, 0.02, 0.02), 0.5)
next(n for n in M_UVEG.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Transmission Weight'].default_value = 0.85
def gomb(nev, hely, r, m, sk=(1, 1, 1), szulo=gyoker):
    o = bm_obj(nev, lambda bm: bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=14, radius=r), hely, m, szulo); o.scale = sk; return o
def henger(nev, r, h, m, szulo, hely=(0, 0, 0), rot=(0, 0, 0)):
    return bm_obj(nev, lambda bm: bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=r, radius2=r, depth=h), hely, m, szulo, rot)
HELY = {}
def utas(nev, fajl, sor, k, bent, fej=0):         # bent: True = folyosó melletti ülés
    v = sor[k]; old = 1 if v.y > 0 else -1; y = v.y - old * 0.22 if bent else v.y + old * 0.22
    ulo(fajl, nev, v.x - 0.08, y, v.z + 0.55, (0.36, 0.13, 0.08), fej); HELY[nev] = (v.x - 0.08, y, v.z + 0.55 + 0.70)
utas('pista', 'vevo_ferfi_idos', bal, 2, True, -34)
utas('marika', 'vevo_no_idos', jobb, 3, True)
utas('tojasos', 'vevo_ferfi_kozepkoru', bal, 5, True)
utas('palinkas', 'vevo_ferfi_kozepkoru', jobb, 5, True)
utas('u1', 'vevo_no_fiatal', bal, 3, False); utas('u2', 'vevo_no_kozepkoru', jobb, 2, True)
utas('u3', 'vevo_no_fiatal', jobb, 4, False); utas('u4', 'vevo_no_kozepkoru', bal, 4, True)
def kezbe(nev, dx=0.26, dy=0.05, dz=-0.17):       # jobb kéz az arc elé; visszaadja a kéz célpontját
    x, y, z = HELY[nev]; c = bpy.data.objects[f'{nev}_kezR']; c.location = (x + dx, y - dy, z + dz); return c
c = kezbe('tojasos'); gomb('tojas', (0.02, 0.05, 0.07), 0.028, M_TOJ, (1, 1, 1.3), c)
c = kezbe('marika', 0.27, 0.07, -0.11)
cu = bpy.data.curves.new('kolbasz', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.019; cu.bevel_resolution = 6; cu.use_fill_caps = True
sp = cu.splines.new('POLY'); sp.points.add(24)      # egy szál ívelt kolbász a kézben
for i, q in enumerate(sp.points):
    a_ = -1.0 + i / 12; q.co = (0.03, 0.05 + 0.15 * math.sin(a_), 0.20 - 0.15 * math.cos(a_), 1)
    q.radius = min(1.0, 0.35 + 0.35 * min(i, 24 - i))
cu.materials.append(M_KOLB); ko = bpy.data.objects.new('kolbasz', cu); sc.collection.objects.link(ko); ko.parent = c
c = kezbe('palinkas', 0.30, 0.03, -0.16)
henger('uveg_test', 0.036, 0.17, M_UVEG, c, (0.02, 0.06, 0.07)); henger('uveg_nyak', 0.013, 0.09, M_UVEG, c, (0.02, 0.06, 0.19)); henger('dugo', 0.015, 0.025, M_BOR, c, (0.02, 0.06, 0.24))
# krumpliszsák az ablaknál
v = jobb[1]; ZS = (v.x - 0.02, v.y - 0.20, v.z + 0.86)
z_ = gomb('krumpliszsak', ZS, 0.25, M_BOR, (0.85, 0.9, 1.35))
for q in z_.data.vertices: q.co *= 1 + 0.16 * _zaj.noise(q.co * 9)
for i in range(11):
    a_ = i * 2.4; r_ = 0.045 * math.sqrt(i)
    gomb(f'krumpli{i}', (ZS[0] + r_ * math.cos(a_), ZS[1] + r_ * math.sin(a_), ZS[2] + 0.35 - 0.010 * i), 0.045, M_KRUMPLI, (1.25, 0.95, 0.85))
# álló utas („csak én állok”): gázadásra hátraszáll, fékezésre előre
rig, objs = ember('vevo_ferfi_fiatal', 'allo_utas'); rig.animation_data_clear()
for pb in rig.pose.bones: pb.matrix_basis = Matrix.Identity(4)
rig.parent = gyoker
M_SARGA = anyag('kapaszkodo_sarga', (0.72, 0.42, 0.02), 0.35)
henger('kapaszkodo', 0.017, 4.8, M_SARGA, gyoker, (0.2, -0.30, 2.70), (0, math.pi / 2, 0))
for x_ in (-2.1, -0.4, 1.1, 2.5): henger('kapaszkodo_tarto', 0.011, 0.34, M_SARGA, gyoker, (x_, -0.30, 2.87))
c = bpy.data.objects.new('allo_kez', None); sc.collection.objects.link(c); c.parent = gyoker; c.location = (1.42, -0.30, 2.62)
ik = rig.pose.bones['lowerarm02.R'].constraints.new('IK'); ik.target = c; ik.chain_count = 4
c = bpy.data.objects.new('allo_kez2', None); sc.collection.objects.link(c); c.parent = rig; c.location = (0.24, -0.02, 0.86)
ik = rig.pose.bones['lowerarm02.L'].constraints.new('IK'); ik.target = c; ik.chain_count = 4
ujjak(rig, 'R', 60, 36); ujjak(rig, 'L', 22, 10); kc = bpy.data.objects['allo_kez']; allo_k = []
for t, x, dol in ((0, 1.35, 0), (44.6, 1.35, 0), (45.4, 0.35, -22), (46.4, 0.15, -7), (48.4, 0.15, 0), (49.2, 1.75, 22), (50.4, 1.65, 5), (52, 1.35, 0), (241, 1.35, 0)):
    rig.location = (x, 0.0, 0.875); rig.rotation_euler = (math.radians(-dol) * -1, 0, math.radians(90)); kc.location = (x + 0.07, -0.30, 2.62)
    h_ = megfog(rig, 'R', kc, gyoker.matrix_world @ Vector((x + 0.07, -0.30, 2.70))); allo_k.append((t, tuple(rig.location), tuple(rig.rotation_euler), tuple(kc.location), round(h_, 3)))
print('KAPASZKODAS', [k[4] for k in allo_k])
for t, h_, r_, k_, _e in allo_k:
    rig.location = h_; rig.rotation_euler = r_; kc.location = k_
    for o_, ut_ in ((rig, 'location'), (rig, 'rotation_euler'), (kc, 'location')): o_.keyframe_insert(ut_, frame=f(t))
for o in objs:                                     # a közeliknél ne takarjon
    for t, h in ((0, False), (108.2, True), (111.75, False), (114.85, True), (126.35, False)): o.hide_render = h; o.keyframe_insert('hide_render', frame=f(t))
HELY['allo'] = (1.35, 0.0, 0.875 + 1.62)
# ---------- szereplők: eltérő külső, markoló kéz, arcjáték ----------
R_ = bpy.data.objects.get; fejz = p.z + 0.56 + 0.70
M_BAJ = anyag('szor_sotet', (0.035, 0.024, 0.017), 0.6); M_OSZ = anyag('szor_osz', (0.42, 0.40, 0.38), 0.6)
M_FILC = anyag('kalapfilc', (0.045, 0.050, 0.028), 0.95); M_SZALAG = anyag('kalapszalag', (0.012, 0.012, 0.010), 0.7)
def beszel(t0, t1): return [(t0, 0)] + [(t0 + 0.12 + i * 0.15, (8, 3, 11, 5, 9, 2)[i % 6]) for i in range(int((t1 - t0 - 0.3) / 0.15))] + [(t1, 0)]
def kezut(nev, *kk_):                             # a jobb kéz útja az alaphelyhez képest
    c = R_(f'{nev}_kezR'); a_ = Vector(c.location)
    for t, d in kk_: kulcs(c, t, a_ + Vector(d))
    c.location = a_
def mocorog(rig, mag, mert=1.3):                  # apró fejmozgás a belső jelenetekben
    rnd = random.Random(mag); pb = rig.pose.bones['neck02']; pb.rotation_mode = 'QUATERNION'; b = rig.data.bones['neck02'].matrix_local.to_3x3().inverted()
    for t0, t1 in ((30, 58.6), (82, 84.5), (101.9, 129.9), (157.9, 186.2)):
        t = t0 - 0.6
        while t < t1 + 1.6:
            pb.rotation_quaternion = Quaternion(b @ Vector((1, 0, 0)), math.radians(rnd.gauss(0, mert))) @ Quaternion(b @ Vector((0, 0, 1)), math.radians(rnd.gauss(0, mert * 1.7)))
            pb.keyframe_insert('rotation_quaternion', frame=f(t)); t += rnd.uniform(0.8, 1.6)
# sofőr: sötétkék ruha, bajusz, két keze a kormányon; elsápad, mikrofonba beszél, hátranéz
s_ = R_('sofor'); oltoztet(s_, ((0.16, 0.24, 0.50), 0.10, 1.7)); bajusz(s_, M_BAJ); kk = R_('busz_kormanykerek').matrix_world.copy()
for jel, old in (('L', 1), ('R', -1)):
    ujjak(s_, jel, 52, 30); h_ = megfog(s_, jel, R_(f'sofor_kez{jel}'), kk @ Vector((0.248 * math.cos(math.radians(105)), old * 0.248 * math.sin(math.radians(105)), 0))); print('KORMANYFOGAS', jel, round(h_, 4))
c = R_('sofor_kezR'); alap = tuple(c.location); elol_ = (p.x + 0.27, p.y - 0.06, fejz - 0.21); ford_ = (p.x + 0.05 + 0.17, p.y - 0.19, fejz - 0.21)
c.location = elol_; csavarj(s_, 'R'); mk = [gomb('mikrofej', (0, 0, 0.115), 0.027, M_FEKETE), henger('mikronyel', 0.013, 0.17, M_FEKETE, gyoker, (0, 0, 0.01))]
marokba(s_, 'R', mk); lathato(mk, 161.0, 174.3)
for t, h in ((0, alap), (161.0, alap), (162.3, elol_), (163.2, elol_), (164.2, ford_), (173.0, ford_), (174.2, alap)): kulcs(c, t, h)
csontkulcs(s_, 'neck01', [(0, 0), (163.2, 0), (164.2, -40), (173.1, -40), (174.2, 0)], (0, 0, 1))
csontkulcs(s_, 'jaw', [(0, 0)] + beszel(52.0, 54.6) + beszel(82.0, 84.3) + [(158.5, 0), (159.5, 8), (161.4, 5), (162.4, 0)] + beszel(164.4, 167.4) + beszel(170.0, 173.1))
pislog(s_, 31.3, 33.1, 53.2, 83.4, 105.5, 107.2, 163.0, 166.2, 171.6); sapad(s_, 158.4, 160.9, 0.55)
# tojásos: kopasz, barna zakó; ujjai közt a tojás, beleharap
t_ = R_('tojasos'); oltoztet(t_, ((0.80, 0.62, 0.42), 0.15, 2.0))
for o in reszek(t_, 'short'): bpy.data.objects.remove(o, do_unlink=True)
t_.pose.bones['head'].scale = (1.07, 1.0, 1.03); kezbe('tojasos', 0.27, 0.08, -0.12)
ujjak(t_, 'R', 30, 14); o = R_('tojas'); o.location = (0, 0, 0); marokba(t_, 'R', [o], hol=csipes(t_, 'R') + Vector((0.012, 0, 0.026)))
kezut('tojasos', (0, (0, 0, 0)), (109.3, (0, 0, 0)), (110.1, (-0.08, 0.04, 0.03)), (110.6, (-0.08, 0.04, 0.03)), (111.3, (0, 0, 0)))
csontkulcs(t_, 'jaw', [(0, 0), (109.4, 0), (110.0, 14), (110.5, 2), (110.8, 8), (111.1, 2), (111.4, 7), (111.7, 1), (112.5, 0)]); pislog(t_, 108.9, 111.5)
# Marika néni: előveszi a kolbászt
m_ = R_('marika'); kezbe('marika', 0.30, 0.15, -0.14); ujjak(m_, 'R', 62, 34); csavarj(m_, 'R', (0.1, -0.15, 1)); ko = R_('kolbasz')
for i, q in enumerate(ko.data.splines[0].points):
    h_ = -0.06 + 0.29 * i / 24; q.co = (1.3 * (h_ - 0.08) ** 2 - 0.02, 0, h_, 1)
ko.location = (0, 0, 0); marokba(m_, 'R', [ko]); kezut('marika', (0, (0, 0.05, -0.32)), (115.3, (0, 0.05, -0.32)), (116.6, (0, 0, 0)), (241, (0, 0, 0))); pislog(m_, 115.8, 118.6)
# Pista bácsi: csukott szemmel, nyitott szájjal horkol
pb_ = R_('pista'); szemhej(pb_, [(None, 1)]); csontkulcs(pb_, 'jaw', [(0, 6), (118.6, 5), (119.9, 13), (121.0, 5), (121.9, 14), (122.9, 5), (123.8, 13), (125, 6)])
# pálinkás: kalap, ősz bajusz, zöld zakó, címkés üveg a marokban
b_ = R_('palinkas'); oltoztet(b_, ((0.36, 0.46, 0.26), 0.12, 1.8), ((0.9, 0.9, 0.9), 0.0, 5.0), ((1.0, 0.87, 0.82), 1.12, 1.0)); kalap(b_, M_FILC, M_SZALAG); bajusz(b_, M_OSZ, mag_no=11)
kezbe('palinkas', 0.30, 0.17, -0.18); ujjak(b_, 'R', 42, 28); csavarj(b_, 'R', (0.1, 0, 1))
M_PAPIR = anyag('cimkepapir', (0.80, 0.76, 0.64), 0.8); ci = eszterga('cimke', [(0.0365, 0.040), (0.0365, 0.108)], M_PAPIR)
cu = bpy.data.curves.new('cimkefelirat', 'FONT'); cu.body = 'PÁLINKA'; cu.size = 0.0135; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; o = bpy.data.objects.new('cimkefelirat_', cu); sc.collection.objects.link(o); frissit()
me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
for q in me.vertices: q.co = (0.0371 * math.cos(q.co.x / 0.0371), 0.0371 * math.sin(q.co.x / 0.0371), q.co.y + 0.074)
me.materials.clear(); me.materials.append(M_FEKETE); fe = bpy.data.objects.new('cimkefelirat', me); sc.collection.objects.link(fe)
for n_, z_ in (('uveg_test', 0.045), ('uveg_nyak', 0.17), ('dugo', 0.222)): R_(n_).location = (0, 0, z_)
marokba(b_, 'R', [R_('uveg_test'), R_('uveg_nyak'), R_('dugo'), ci, fe])
kezut('palinkas', (0, (0, 0.04, -0.34)), (123.4, (0, 0.04, -0.34)), (124.4, (0, 0, 0)), (241, (0, 0, 0))); pislog(b_, 124.1, 125.7)
# a többi utas is különböző
oltoztet(R_('u1'), ((0.75, 0.22, 0.20), 0.1, 2.2), ((0.85, 0.62, 0.34), 0.25, 4.5)); oltoztet(R_('u4'), ((0.50, 0.34, 0.58), 0.1, 2.0), ((0.50, 0.22, 0.12), 0.3, 3.0))
for i, n_ in enumerate(('sofor', 'pista', 'marika', 'tojasos', 'palinkas', 'u1', 'u2', 'u3', 'u4')): mocorog(R_(n_), 100 + i)
# az úticél-kijelző hátulja belülről fekete lap (ne látsszon tükörírás)
doboz('kijelzo_hatlap', (5.495, 0, 2.92), (0.008, 1.80, 0.22), M_FEKETE, gyoker)
HELY['sofor'] = (p.x + 0.05, p.y, fejz)
# utastér-fény
ld = bpy.data.lights.new('utasfeny', 'AREA'); ld.shape = 'RECTANGLE'; ld.size = 8; ld.size_y = 0.9; ld.energy = 55; ld.color = (1, 0.93, 0.82)
lo = bpy.data.objects.new('utasfeny', ld); sc.collection.objects.link(lo); lo.parent = gyoker; lo.location = (-0.4, 0, 2.95)
lo.visible_camera = False
ld2 = bpy.data.lights.new('soforfeny', 'AREA'); ld2.size = 0.5; ld2.energy = 9; ld2.color = (1, 0.93, 0.84)
lo2 = bpy.data.objects.new('soforfeny', ld2); sc.collection.objects.link(lo2); lo2.parent = gyoker; lo2.location = (5.2, 0.35, 2.75); lo2.rotation_euler = (0, math.radians(38), 0)
lo2.visible_camera = False

_naplo('utasok')
# ---------- világ és nap: hajnal, a nap lassan kel ----------
w = bpy.data.worlds.new('hajnal'); sc.world = w; w.use_nodes = True; wn = w.node_tree
env = wn.nodes.new('ShaderNodeTexEnvironment')
env.image = bpy.data.images.load(os.path.join(GY, 'eszkoz', 'eg.hdr'))
bg = next(n for n in wn.nodes if n.type == 'BACKGROUND')
hajn = wn.nodes.new('ShaderNodeMix'); hajn.data_type = 'RGBA'; hajn.blend_type = 'MULTIPLY'
wn.links.new(env.outputs['Color'], hajn.inputs[6]); wn.links.new(hajn.outputs[2], bg.inputs['Color'])
for t, fac, col in [(0, 0.9, (1.0, 0.66, 0.55)), (120, 0.7, (1.0, 0.76, 0.64)), (241, 0.55, (1.0, 0.8, 0.7))]:
    hajn.inputs[0].default_value = fac; hajn.inputs[0].keyframe_insert('default_value', frame=f(t))
    hajn.inputs[7].default_value = (*col, 1); hajn.inputs[7].keyframe_insert('default_value', frame=f(t))
for t, s in [(0, 0.46), (120, 0.52), (241, 0.62)]:
    bg.inputs['Strength'].default_value = s; bg.inputs['Strength'].keyframe_insert('default_value', frame=f(t))
nap_d = bpy.data.lights.new('nap', 'SUN'); nap_d.angle = math.radians(1.2)
nap = bpy.data.objects.new('nap', nap_d); sc.collection.objects.link(nap)
for t, elev, en, col in [(0, 2.5, 1.0, (1.0, 0.48, 0.28)), (90, 5, 1.8, (1.0, 0.58, 0.35)),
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
 'erkezes': kamera('K_erkezes', 38, (MEG2 + 24, -3.2, 1.6), busz_kozep),
 'megallo': kamera('K_megallo', 30, (14, -9, 1.7), cel_ures('cel_megallo', (3.2, -1.75, 1.4))),                # megálló, ajtó
 'kiseri':  kamera('K_kiseri', 28, (13, -10, 2.4), busz_kozep, gyoker),        # mellette halad
 'elol':    kamera('K_elol', 30, (18, -3.5, 2.0), busz_eleje, gyoker),          # elölről, menet közben
 'sofor':   kamera('K_sofor', 22, (3.6, -0.2, 2.25), cel_ures('cel_ut', (40, -0.5, 1.6), gyoker), gyoker),
 'utaster': kamera('K_utaster', 20, (3.75, -0.1, 2.3), cel_ures('cel_utasok', (-2.5, 0, 1.7), gyoker), gyoker),
 'magas':   kamera('K_magas', 35, (-24, -34, 17), busz_kozep, gyoker),          # drón-szerű
 'vonat':   kamera('K_vonat', 24, (-17, -12, 5.5), cel_ures('cel_vonat2', (5, 8, 1.6), gyoker), gyoker),
 'atjaro':  kamera('K_atjaro', 28, (ATJ - 30, -14, 2.0), cel_ures('cel_atj', (ATJ - 13, -1.5, 2.0))),
 'hatul':   kamera('K_hatul', 30, (-22, -4, 2.2), busz_hatul, gyoker),
 'fust':    kamera('K_fust', 26, (-14, -9, 1.6), busz_hatul, gyoker),
 'tolas':   kamera('K_tolas', 30, (-12.5, -6.5, 1.5), cel_ures('cel_tolas', (-6.8, 0, 1.2), gyoker), gyoker),   # a buszt tolják
 'vtolok':  kamera('K_vtolok', 26, (-VHOSSZ - 6.5, 5.0, 1.9), cel_ures('cel_vtolok', (-VHOSSZ + 1.0, -1.6, 1.5), vonat_par), vonat_par),
 'atjaro2': kamera('K_atjaro2', 24, (ATJ - 8.5, -8.5, 1.7), cel_ures('cel_atj2', (ATJ, 1.5, 1.7))),
 'krumpli': kamera('K_krumpli', 26, (ZS[0] + 0.62, -0.18, 2.78), cel_ures('cel_krumpli', (ZS[0], ZS[1], ZS[2] + 0.12), gyoker), gyoker),
 'soforarc': kamera('K_soforarc', 30, (HELY['sofor'][0] + 0.95, HELY['sofor'][1] - 0.62, HELY['sofor'][2] + 0.05), cel_ures('cel_sofor', (HELY['sofor'][0], HELY['sofor'][1], HELY['sofor'][2] - 0.10), gyoker), gyoker),
 'allo':    kamera('K_allo', 24, (3.6, -0.12, 2.2), cel_ures('cel_allo', (0.6, 0.0, 1.95), gyoker), gyoker),
 **{n: kamera('K_' + n, 30, (HELY[n][0] + 1.0, HELY[n][1] * 0.25, HELY[n][2] + 0.16), cel_ures('cel_' + n, (HELY[n][0] + 0.05, HELY[n][1], HELY[n][2] - 0.10), gyoker), gyoker)
    for n in ('pista', 'marika', 'tojasos', 'palinkas')},
 'vege':    kamera('K_vege', 35, (MEG2 + 15, -10.5, 1.9), cel_ures('cel_vege', (MEG2 + 3.5, -1.75, 1.6))),
}
vagas = [  # (kezdés s, kamera) – vágás a dalszöveg soraira
 (0, 'nyito'), (12, 'magas'), (20, 'nyito2'), (26, 'megallo'), (30, 'soforarc'), (34, 'allo'),
 (37.5, 'krumpli'), (44.4, 'allo'), (51.8, 'soforarc'), (54.9, 'sofor'),
 (58.6, 'kiseri'), (64.8, 'vonat'), (67.6, 'vtolok'), (71.7, 'kiseri'), (74.0, 'atjaro'), (78.6, 'atjaro2'), (82.0, 'soforarc'),
 (84.5, 'atjaro'), (88, 'hatul'), (95, 'magas'), (101.9, 'utaster'), (104.7, 'allo'), (108.3, 'tojasos'),
 (111.8, 'utaster'), (114.9, 'marika'), (120.0, 'pista'), (123.5, 'palinkas'), (126.4, 'utaster'), (129.9, 'kiseri'), (135.0, 'vonat'),
 (138.6, 'vtolok'), (143.4, 'elol'), (148.6, 'hatul'), (154.7, 'fust'), (157.9, 'soforarc'),
 (167.5, 'utaster'), (170.4, 'soforarc'), (174.3, 'tolas'), (181.0, 'hatul'), (182.8, 'allo'),
 (186.2, 'magas'), (193.6, 'elol'), (195.8, 'kiseri'), (203.1, 'vonat'), (205.8, 'vtolok'), (208.6, 'elol'),
 (214.4, 'magas'), (220.3, 'kiseri'), (225.3, 'hatul'), (231.0, 'erkezes'), (236.0, 'vege'),
]
sc.timeline_markers.clear()
for t, k in vagas:
    m = sc.timeline_markers.new(f'v{t}', frame=f(t)); m.camera = K[k]
sc.camera = K['nyito']
K['nyito'].location = (busz_x(9.5) + 6, -12, 1.6); K['nyito'].data.lens = 42
sc.frame_set(1)

_naplo('kamerak')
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
