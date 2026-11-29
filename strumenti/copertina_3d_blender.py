# Copertina 3D – parte che gira dentro Blender (la lancia copertina_3d.py):
#   Blender -b --factory-startup --python copertina_3d_blender.py -- lavoro.json
# Libro alle misure vere (brossura o rigida), lettore ebook, superficie, luce da finestra con ombre (veneziane o
# foglie), inquadrature da fotografo. Una PNG per scena nella cartella d'uscita. Unità: metri (1 mm = 0.001).
import bpy, bmesh, json, math, os, sys, glob, re
from mathutils import Vector

job = json.load(open(sys.argv[sys.argv.index('--') + 1]))
MM = 0.001
W = job['piatto_mm'] * MM                    # piatto (larghezza della pagina rifilata)
H = job['altezza_mm'] * MM
T = max(job['dorso_mm'], 2.0) * MM            # spessore del blocco
WT = 2 * W + T                                 # avvolgimento quarta|dorso|fronte (proporzioni dell'immagine)
RIS = job.get('risorse') or ''                 # cartella con Luci/, Superfici/, Oggetti/


def log(*a):
    print('[copertina3d]', *a, flush=True)


def risorsa(sotto, nome):
    for ext in ('jpg', 'png', 'exr'):
        c = glob.glob(os.path.join(RIS, sotto, '**', nome + '*.' + ext), recursive=True)
        if c:
            return sorted(c)[0]
    return None


# ---------------------------------------------------------------- motore
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    for dev in ('METAL', 'OPTIX', 'CUDA', 'HIP'):
        try:
            prefs.compute_device_type = dev
            prefs.get_devices()
            if any(d.type == dev for d in prefs.devices):
                for d in prefs.devices:
                    d.use = True
                sc.cycles.device = 'GPU'
                log('GPU', dev)
                break
        except Exception:
            continue
except Exception as e:
    log('niente GPU:', e)
# livelli di qualità: campioni, soglia adattiva, % della risoluzione
LIVELLI = {'lampo': (16, 0.06, 40), 'bozza': (48, 0.03, 60), 'buona': (64, 0.02, 80), 'finale': (128, 0.01, 100)}
CAMPIONI, SOGLIA, PERC = LIVELLI.get(job.get('qualita'), LIVELLI['finale'])
bozza = job.get('qualita') in ('lampo', 'bozza')
sc.cycles.samples = CAMPIONI
try:
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = SOGLIA
    sc.cycles.max_bounces = 8
    sc.cycles.transparent_max_bounces = 16
    sc.cycles.caustics_reflective = False
    sc.cycles.caustics_refractive = False
    sc.cycles.blur_glossy = 1.0
except Exception:
    pass
sc.cycles.use_denoising = True
try:   # il denoiser guarda anche colore puro e normali: i testi piccoli non si impastano
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    sc.cycles.denoising_prefilter = 'ACCURATE'
    sc.cycles.denoising_quality = 'HIGH'
except Exception:
    pass
rx, ry = job['risoluzione']
sc.render.resolution_x, sc.render.resolution_y = rx, ry
sc.render.resolution_percentage = PERC
TRASP = job['sfondo'] is None
sc.render.film_transparent = TRASP
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGBA' if TRASP else 'RGB'
sc.render.image_settings.color_depth = '8'
# colori della copertina fedeli: Khronos PBR Neutral lascia i colori com'erano stampati e comprime solo le luci
# più forti (con Standard bruciavano, AgX desatura tutto)
for vt in ('Khronos PBR Neutral', 'Standard'):
    try:
        sc.view_settings.view_transform = vt
        sc.view_settings.look = 'None'
        break
    except Exception:
        continue


# ---------------------------------------------------------------- materiali
def nodi(mat):
    try:
        mat.use_nodes = True
    except Exception:
        pass
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    return nt.nodes, nt.links


def inp(p, *names):
    for n in names:
        if n in p.inputs:
            return p.inputs[n]
    return None


def base(nome):
    m = bpy.data.materials.new(nome)
    N, L = nodi(m)
    p = N.new('ShaderNodeBsdfPrincipled')
    o = N.new('ShaderNodeOutputMaterial')
    L.new(p.outputs[0], o.inputs[0])
    return m, N, L, p


def immagine(path, dati=False):
    im = bpy.data.images.load(path, check_existing=True)
    if dati:
        try:
            im.colorspace_settings.name = 'Non-Color'
        except Exception:
            pass
    return im


def grana(N, L, p, scala, forza):
    """rilievo finissimo (carta, cartoncino)"""
    n = N.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = scala
    n.inputs['Detail'].default_value = 8.0
    b = N.new('ShaderNodeBump')
    b.inputs['Strength'].default_value = forza
    b.inputs['Distance'].default_value = 0.0002
    L.new(n.outputs['Fac'], b.inputs['Height'])
    L.new(b.outputs['Normal'], p.inputs['Normal'])
    return b


def mat_stampa(nome, tex, lucida, uv='UVMap'):
    """carta stampata: immagine, laminazione opaca o lucida, grana del cartoncino"""
    m, N, L, p = base(nome)
    t = N.new('ShaderNodeTexImage')
    t.image = immagine(tex)
    t.interpolation = 'Linear'
    t.extension = 'EXTEND'
    u = N.new('ShaderNodeUVMap')
    u.uv_map = uv
    L.new(u.outputs[0], t.inputs[0])
    L.new(t.outputs['Color'], p.inputs['Base Color'])
    # la laminazione non è uniforme: rugosità che varia appena (segni, polvere)
    rn = N.new('ShaderNodeTexNoise')
    rn.inputs['Scale'].default_value = 40.0
    mr = N.new('ShaderNodeMapRange')
    mr.inputs['To Min'].default_value = 0.14 if lucida else 0.42
    mr.inputs['To Max'].default_value = 0.24 if lucida else 0.58
    L.new(rn.outputs['Fac'], mr.inputs['Value'])
    L.new(mr.outputs['Result'], p.inputs['Roughness'])
    s = inp(p, 'Specular IOR Level', 'Specular')
    if s:
        s.default_value = 0.5 if lucida else 0.32
    if lucida:
        c = inp(p, 'Coat Weight', 'Clearcoat')
        if c:
            c.default_value = 0.3
    grana(N, L, p, 1400.0, 0.025 if lucida else 0.05)
    return m


def mat_tinta(nome, rgb, rough=0.85, bump=0.08):
    m, N, L, p = base(nome)
    p.inputs['Base Color'].default_value = (*rgb, 1)
    p.inputs['Roughness'].default_value = rough
    s = inp(p, 'Specular IOR Level', 'Specular')
    if s:
        s.default_value = 0.25
    if bump:
        grana(N, L, p, 1200.0, bump)
    return m


def mat_pagine():
    m, N, L, p = base('Pagine')
    tc = N.new('ShaderNodeTexCoord')
    mp = N.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (3.0, 3000.0, 3.0)      # righine dei fogli lungo lo spessore (y)
    L.new(tc.outputs['Object'], mp.inputs['Vector'])
    n = N.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = 2.5
    n.inputs['Detail'].default_value = 3.0
    L.new(mp.outputs['Vector'], n.inputs['Vector'])
    r = N.new('ShaderNodeValToRGB')
    carta = (0.92, 0.90, 0.85) if job.get('carta') != 'bianca' else (0.94, 0.94, 0.92)
    r.color_ramp.elements[0].position = 0.3
    r.color_ramp.elements[0].color = (carta[0] * 0.86, carta[1] * 0.86, carta[2] * 0.84, 1)
    r.color_ramp.elements[1].position = 0.72
    r.color_ramp.elements[1].color = (*carta, 1)
    L.new(n.outputs['Fac'], r.inputs['Fac'])
    L.new(r.outputs['Color'], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.88
    ss = inp(p, 'Subsurface Weight', 'Subsurface')
    if ss:
        ss.default_value = 0.05
    b = N.new('ShaderNodeBump')
    b.inputs['Strength'].default_value = 0.3
    b.inputs['Distance'].default_value = 0.0003
    L.new(n.outputs['Fac'], b.inputs['Height'])
    L.new(b.outputs['Normal'], p.inputs['Normal'])
    return m


ALIAS = {'lino': 'rough_linen', 'intonaco': 'rough_concrete', 'legno': 'plywood', 'rovere': 'oak_veneer_02',
         'marmo': 'marble_01', 'boucle': 'wool_boucle'}
DA_TINGERE = ('linen', 'boucle', 'fleece', 'jersey', 'velvet', 'terlenka', 'poplin', 'plaster', 'stucco', 'beige_wall',
              'concrete', 'herringbone')


def scala_di(slug):
    """lato reale (m) di una ripetizione della texture"""
    for k, v in (('fleece', 0.25), ('jersey', 0.25), ('boucle', 0.3), ('velvet', 0.35), ('linen', 0.35),
                 ('terlenka', 0.3), ('herringbone', 0.4), ('leather', 0.6), ('plaster', 1.2), ('stucco', 1.2),
                 ('wall', 1.5), ('concrete', 0.6), ('veneer', 1.0), ('planks', 1.6), ('wood', 1.2), ('plywood', 1.2),
                 ('marble', 1.2), ('cartago', 1.2), ('terrazzo', 1.0), ('slate', 1.2)):
        if k in slug:
            return v
    return 1.0


def mat_superficie(nome, rgb, tipo, tingi=None):
    """superficie con la trama di una texture di Poly Haven (per slug, o con i nomi di prima: lino, legno…).
    Tessuti, intonaci e pareti prendono il colore scelto (si usa solo la trama); legni, pietre e pelle restano
    naturali. Senza file: tinta unita con grana leggera."""
    slug = ALIAS.get(tipo, tipo)
    diff = None
    if slug and slug != 'liscia':   # il colore si chiama diff, albedo o col a seconda della texture
        for k in ('_diff', '_albedo', '_col', '_color'):
            diff = risorsa('Superfici', slug + k)
            if diff:
                break
    if not diff:
        return mat_tinta(nome, rgb, 0.9, 0.05)
    if tingi is None:
        tingi = any(k in slug for k in DA_TINGERE)
    m, N, L, p = base(nome)
    tc = N.new('ShaderNodeTexCoord')
    mp = N.new('ShaderNodeMapping')
    k = 1 / scala_di(slug)
    mp.inputs['Scale'].default_value = (k, k, k)
    L.new(tc.outputs['Object'], mp.inputs['Vector'])

    def tex(path, dati):
        t = N.new('ShaderNodeTexImage')
        t.image = immagine(path, dati)
        L.new(mp.outputs['Vector'], t.inputs[0])
        return t
    d = tex(diff, False)
    if tingi:        # solo la trama: luminosità della texture × colore scelto
        bw = N.new('ShaderNodeRGBToBW')
        L.new(d.outputs['Color'], bw.inputs[0])
        mr = N.new('ShaderNodeMapRange')
        mr.inputs['From Min'].default_value = 0.1
        mr.inputs['From Max'].default_value = 0.8
        mr.inputs['To Min'].default_value = 0.8
        mr.inputs['To Max'].default_value = 1.1
        L.new(bw.outputs[0], mr.inputs['Value'])
        mix = N.new('ShaderNodeVectorMath')
        mix.operation = 'SCALE'
        mix.inputs[0].default_value = tuple(rgb)
        L.new(mr.outputs['Result'], mix.inputs['Scale'])
        L.new(mix.outputs['Vector'], p.inputs['Base Color'])
    else:
        L.new(d.outputs['Color'], p.inputs['Base Color'])
    rp = risorsa('Superfici', slug + '_rough')
    if rp:
        L.new(tex(rp, True).outputs['Color'], p.inputs['Roughness'])
    else:
        p.inputs['Roughness'].default_value = 0.8
    npth = risorsa('Superfici', slug + '_nor_gl')
    if npth:
        nm = N.new('ShaderNodeNormalMap')
        nm.inputs['Strength'].default_value = 0.4 if any(k in slug for k in ('plaster', 'stucco', 'wall', 'concrete')) else 0.8
        L.new(tex(npth, True).outputs['Color'], nm.inputs['Color'])
        L.new(nm.outputs['Normal'], p.inputs['Normal'])
    if any(k in slug for k in ('velvet', 'fleece', 'boucle', 'jersey')):   # tessuti morbidi: lucentezza del pelo
        sh = inp(p, 'Sheen Weight', 'Sheen')
        if sh:
            sh.default_value = 0.6
    return m


FINITURA_LUCIDA = job.get('finitura') == 'lucida'
MAT_COP = mat_stampa('Copertina', job['texture'], FINITURA_LUCIDA)
MAT_ANIMA = mat_tinta('Anima del cartoncino', (0.86, 0.84, 0.79), 0.9, 0.06)   # taglio e interno della copertina
MAT_GUARDIA = mat_tinta('Risguardi', (0.90, 0.88, 0.83), 0.85, 0.04)
MAT_PAG = mat_pagine()


def spigoli(me, gradi=35):
    """ombreggiatura morbida sulle curve e netta sugli spigoli (Blender 4.1+: set_sharp_from_angle)"""
    for p in me.polygons:
        p.use_smooth = True
    try:
        me.set_sharp_from_angle(angle=math.radians(gradi))
    except Exception:
        try:
            me.use_auto_smooth = True
            me.auto_smooth_angle = math.radians(gradi)
        except Exception:
            pass


# ---------------------------------------------------------------- forme semplici (senza operatori)
def piano(nome, lato):
    me = bpy.data.meshes.new(nome)
    h = lato / 2
    me.from_pydata([(-h, -h, 0), (h, -h, 0), (h, h, 0), (-h, h, 0)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name='UVMap')
    for li, c in zip(range(4), [(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[li].uv = c
    ob = bpy.data.objects.new(nome, me)
    bpy.context.collection.objects.link(ob)
    return ob


def cubo(nome, sx, sy, sz):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz))
    me = bpy.data.meshes.new(nome)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(nome, me)
    bpy.context.collection.objects.link(ob)
    return ob


# ---------------------------------------------------------------- il libro
def profilo(rigida):
    """profilo della copertina nel piano xy, dal taglio della quarta al taglio del fronte.
    → lista di (x, y, spessore, tratto, coordinata nel tratto) con tratto 'q' (quarta), 'd' (dorso), 'f' (fronte)"""
    pts = []
    if not rigida:
        sp, r = 0.32 * MM, 0.9 * MM                    # cartoncino e raggio degli spigoli del dorso
        yb = T / 2 + sp
        curl, cx, cd = 0.3 * MM, 6.5 * MM, 0.08 * MM   # imbarcamento, cordonatura (distanza, profondità)

        def off(x):   # quanto si stacca il piatto dal blocco: imbarcamento verso il taglio + cordonatura
            return curl * (x / W) ** 2.4 - cd * math.exp(-((x - cx) / (1.1 * MM)) ** 2)
        xs = [W * (1 - (i / 60) ** 1.0) for i in range(60)] + [r]
        xs = sorted(set(xs + [cx + d * MM for d in (-1.5, -1, -0.6, -0.3, 0, 0.3, 0.6, 1, 1.5)]), reverse=True)
        for x in xs:
            if x >= r:
                pts.append((x, yb + off(x), sp, 'q', x))
        for k in range(1, 8):                         # spigolo arrotondato quarta → dorso
            a = math.pi / 2 * k / 8
            pts.append((r - r * math.sin(a), yb - r + r * math.cos(a), sp, 'q', r - r * math.sin(a)))
        for k in range(0, 21):
            y = (yb - r) - (2 * (yb - r)) * k / 20
            pts.append((0.0, y, sp, 'd', yb - y))
        for k in range(1, 8):
            a = math.pi / 2 * k / 8
            pts.append((r - r * math.cos(a), -(yb - r) - r * math.sin(a), sp, 'f', r - r * math.cos(a)))
        for x in sorted(xs):
            if x >= r:
                pts.append((x, -yb - off(x), sp, 'f', x))
        return pts, yb
    # copertina rigida «case laminate» come quella dei servizi di self publishing (KDP, Ingram, Lulu): cartoni da
    # 2,5 mm che arrivano fin quasi al dorso, cerniera stretta e ben pressata a 6 mm, dorso rigido e compatto
    # con spigoli a raggio piccolo e appena bombato. (Prima il dorso era un mezzo tubo sottile da 0,9 mm con una
    # cerniera larga e assottigliata: sembrava staccato dal libro e floscio.)
    tb, ts, sq = 2.5 * MM, 2.0 * MM, 3.0 * MM
    yb = T / 2 + tb
    rc = min(1.3 * MM, yb * 0.45)                 # raggio degli spigoli del dorso
    bul = min(1.2 * MM, T * 0.06)                 # bombatura del dorso
    gx, gd, gw = 6.0 * MM, 0.85 * MM, 0.95 * MM   # cerniera: distanza dal dorso, profondità, mezza larghezza

    def off(x):
        return -gd * math.exp(-((x - gx) / gw) ** 2)

    def spess(x):                                 # nella cerniera l'interno segue appena il solco
        return tb + 0.7 * off(x)
    ri = 0.35 * MM                                # spigolo interno (contro il blocco)

    def dentro(x, lato):                          # interno dei piatti: mai oltre lo spigolo interno
        return (max(x, ts + ri), lato * (yb + off(x) - spess(x)))
    xs = sorted(set([W + sq - (W + sq - rc) * (i / 60) ** 1.0 for i in range(61)] +
                    [gx + d * gw for d in (-3, -2.2, -1.6, -1.1, -0.7, -0.35, 0, 0.35, 0.7, 1.1, 1.6, 2.2, 3)] +
                    [rc + (gx - 3 * gw - rc) * k / 4 for k in range(5)]), reverse=True)
    xs = [x for x in xs if x >= rc]
    for x in xs:
        pts.append((x, yb + off(x), spess(x), 'q', x, dentro(x, 1)))
    for k in range(1, 10):                        # spigolo quarta → dorso (interno con raggio suo)
        a = math.pi / 2 * k / 10
        pts.append((rc - rc * math.sin(a), yb - rc + rc * math.cos(a), 0, 'q', rc - rc * math.sin(a),
                    (ts + ri - ri * math.sin(a), T / 2 - ri + ri * math.cos(a))))
    h = yb - rc
    hi = T / 2 - ri
    for k in range(0, 25):                        # dorso appena bombato
        y = h - 2 * h * k / 24
        yi = hi - 2 * hi * k / 24
        pts.append((-bul * math.cos(math.pi / 2 * y / h), y, ts, 'd', yb - y,
                    (ts - bul * math.cos(math.pi / 2 * yi / hi), yi)))
    for k in range(1, 10):                        # spigolo dorso → fronte
        a = math.pi / 2 * k / 10
        pts.append((rc - rc * math.cos(a), -h - rc * math.sin(a), 0, 'f', rc - rc * math.cos(a),
                    (ts + ri - ri * math.cos(a), -hi - ri * math.sin(a))))
    for x in sorted(xs):
        pts.append((x, -yb - off(x), spess(x), 'f', x, dentro(x, -1)))
    return pts, yb


def u_di(tratto, c, rigida):
    if tratto == 'f':
        return (W + T + c) / WT
    if tratto == 'q':
        return (W - c) / WT
    tot = 2 * (T / 2 + (2.5 * MM if rigida else 0.32 * MM))
    return (W + T * min(1, max(0, c / tot))) / WT


def copertina(nome, rigida):
    pts, yb = profilo(rigida)
    sq = 3.0 * MM if rigida else 0.0
    z0, z1 = -sq, H + sq
    n = len(pts)
    # normali del profilo (verso l'interno del libro) per lo spessore
    inn = []
    for i in range(n):
        a = pts[max(0, i - 1)]
        b = pts[min(n - 1, i + 1)]
        tx, ty = b[0] - a[0], b[1] - a[1]
        l = math.hypot(tx, ty) or 1
        # il profilo va dalla quarta al fronte passando dal dorso: l'interno del libro è sempre a sinistra.
        # (prima la scelta del verso guardava il centro del libro, e nella cerniera della rigida lo spessore
        # finiva fuori: le «righe bianche» accanto al dorso erano il risguardo che bucava la copertina)
        inn.append((-ty / l, tx / l))
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    O0, O1, I0, I1 = [], [], [], []
    for p, (nx, ny) in zip(pts, inn):
        x, y, t = p[:3]
        xi, yi = p[5] if len(p) > 5 else (x + nx * t, y + ny * t)   # rigida: interno dato a parte
        O0.append(bm.verts.new((x, y, z0)))
        O1.append(bm.verts.new((x, y, z1)))
        I0.append(bm.verts.new((xi, yi, z0)))
        I1.append(bm.verts.new((xi, yi, z1)))
    U = [u_di(p[3], p[4], rigida) for p in pts]

    def faccia(vs, uvs, mat):
        try:
            f = bm.faces.new(vs)
        except ValueError:
            return
        f.material_index = mat
        for lp, uv in zip(f.loops, uvs):
            lp[uvl].uv = uv
    V0, V1 = z0 / H, z1 / H
    for i in range(n - 1):
        faccia((O0[i], O0[i + 1], O1[i + 1], O1[i]), [(U[i], V0), (U[i + 1], V0), (U[i + 1], V1), (U[i], V1)], 0)
        faccia((I0[i], I1[i], I1[i + 1], I0[i + 1]), [(0, 0)] * 4, 2 if rigida else 1)
        bordo = 0 if rigida else 1             # rigida: la carta stampata avvolge i cartoni; brossura: taglio bianco
        faccia((O1[i], O1[i + 1], I1[i + 1], I1[i]), [(U[i], V1), (U[i + 1], V1), (U[i + 1], V1), (U[i], V1)], bordo)
        faccia((O0[i], I0[i], I0[i + 1], O0[i + 1]), [(U[i], V0), (U[i], V0), (U[i + 1], V0), (U[i + 1], V0)], bordo)
    for k in (0, n - 1):
        bordo = 0 if rigida else 1
        vs = (O0[k], O1[k], I1[k], I0[k]) if k == 0 else (O0[k], I0[k], I1[k], O1[k])
        faccia(vs, [(U[k], V0), (U[k], V1), (U[k], V1), (U[k], V0)], bordo)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    me = bpy.data.meshes.new(nome)
    bm.to_mesh(me)
    bm.free()
    for m in (MAT_COP, MAT_ANIMA, MAT_GUARDIA):
        me.materials.append(m)
    spigoli(me, 40)
    ob = bpy.data.objects.new(nome, me)
    ws = ob.modifiers.new('Spigoli', 'BEVEL')
    ws.width = 0.12 * MM
    ws.segments = 2
    ws.limit_method = 'ANGLE'
    ws.angle_limit = math.radians(50)
    ws.harden_normals = False
    return ob


def blocco(nome, rigida):
    sp = 0.32 * MM
    if rigida:
        x0, x1, y = 2.4 * MM, W, T / 2 - 0.35 * MM     # blocco aderente ai cartoni: libro compatto
        z0, z1 = 0.0, H
    else:
        x0, x1, y = 1.05 * MM, W - 0.2 * MM, T / 2 - 0.3 * MM
        z0, z1 = 0.35 * MM, H - 0.35 * MM
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((x0 + (v.co.x + 0.5) * (x1 - x0), v.co.y * 2 * y, z0 + (v.co.z + 0.5) * (z1 - z0)))
    # taglio davanti appena incavato nei libri rilegati, appena ondulato nelle brossure
    bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if abs(e.verts[0].co.y - e.verts[1].co.y) > 1e-6],
                              cuts=12, use_grid_fill=True)
    for v in bm.verts:
        if v.co.x > x1 - 1e-6:
            t = v.co.y / y
            v.co.x -= (0.8 * MM if rigida else 0.15 * MM) * (1 - t * t)
    me = bpy.data.meshes.new(nome)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(MAT_PAG)
    spigoli(me, 40)
    ob = bpy.data.objects.new(nome, me)
    bv = ob.modifiers.new('Spigoli', 'BEVEL')
    bv.width = 0.4 * MM
    bv.segments = 2
    bv.limit_method = 'ANGLE'
    return ob


def libro(nome='Libro', rigida=None):
    """libro in piedi: dorso sul piano x=0, fronte verso -y, base a z=0 (rigida: unghiatura sotto i piatti)"""
    rigida = (job.get('legatura') == 'rigida') if rigida is None else rigida
    root = bpy.data.objects.new(nome, None)
    bpy.context.collection.objects.link(root)
    for p in (copertina(nome + ' copertina', rigida), blocco(nome + ' pagine', rigida)):
        bpy.context.collection.objects.link(p)
        p.parent = root
        if rigida:
            p.location.z = 3.0 * MM            # i piatti poggiano sul piano, il blocco resta sollevato
    return root


def piazza(ob, x=0, y=0, z=0, rz=0, rx=0, ry=0):
    ob.location = (x, y, z)
    ob.rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz))


def spessore_libro():
    return T + 2 * (2.5 * MM if job.get('legatura') == 'rigida' else 0.32 * MM)


# ---------------------------------------------------------------- libro aperto
def mat_pagina(path):
    """pagina stampata: l'immagine della pagina × la carta, opaca, con le fibre"""
    m, N, L, p = base('Pagina')
    t = N.new('ShaderNodeTexImage')
    t.image = immagine(path)
    t.interpolation = 'Linear'
    t.extension = 'EXTEND'
    mix = N.new('ShaderNodeVectorMath')
    mix.operation = 'MULTIPLY'
    carta = (0.92, 0.89, 0.82) if job.get('carta') != 'bianca' else (0.95, 0.95, 0.93)
    mix.inputs[1].default_value = carta
    L.new(t.outputs['Color'], mix.inputs[0])
    L.new(mix.outputs['Vector'], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.88
    ss = inp(p, 'Subsurface Weight', 'Subsurface')
    if ss:
        ss.default_value = 0.08
    grana(N, L, p, 2200.0, 0.06)
    return m


def meta_aperta(nome, lato, spessore, img, rigida):
    """metà del blocco aperto: dalla piega (x=0) verso il taglio. La pagina scende ripida nella piega, poi si
    distende e si inarca appena a metà, come un libro vero che non sta piatto. La carta non si allunga: misurata
    lungo la curva è sempre larga W, quindi l'immagine della pagina non si deforma."""
    c = (2.5 if rigida else 0.35) * MM
    sale = (0.09 if rigida else 0.14) * W              # tratto in cui la pagina scende nella piega
    arco = (0.010 if rigida else 0.022) * W            # quanto si solleva a metà pagina

    def z(s_):
        t = min(1.0, s_ / sale)
        piega = 1 - (1 - t) ** 2.4
        return c + spessore * (0.18 + 0.82 * piega) + arco * math.sin(math.pi * min(1.0, s_ / W)) ** 1.3 * piega
    nu = 96
    ss = [W * (k / nu) ** 1.5 for k in range(nu + 1)]   # più fitto vicino alla piega
    xs = [0.0]
    for k in range(1, len(ss)):
        ds, dz = ss[k] - ss[k - 1], z(ss[k]) - z(ss[k - 1])
        xs.append(xs[-1] + math.sqrt(max(ds * ds - dz * dz, ds * ds * 0.05)))
    sg = -1 if lato == 'sx' else 1
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    y0, y1 = -H / 2, H / 2
    top0 = [bm.verts.new((sg * x, y0, z(s_))) for x, s_ in zip(xs, ss)]
    top1 = [bm.verts.new((sg * x, y1, z(s_))) for x, s_ in zip(xs, ss)]
    bot0 = [bm.verts.new((sg * x, y0, c)) for x in xs]
    bot1 = [bm.verts.new((sg * x, y1, c)) for x in xs]
    U = [(s_ / W) if lato == 'dx' else (1 - s_ / W) for s_ in ss]

    def f(vs, uvs, mi):
        fa = bm.faces.new(vs)
        fa.material_index = mi
        for lp, uv in zip(fa.loops, uvs):
            lp[uvl].uv = uv
    for i in range(nu):
        f((top0[i], top0[i + 1], top1[i + 1], top1[i]), [(U[i], 0), (U[i + 1], 0), (U[i + 1], 1), (U[i], 1)], 0)
        f((bot0[i], bot1[i], bot1[i + 1], bot0[i + 1]), [(0, 0)] * 4, 1)
        f((top0[i], bot0[i], bot0[i + 1], top0[i + 1]), [(0, 0)] * 4, 1)     # testa e piede: righine dei fogli
        f((top1[i], top1[i + 1], bot1[i + 1], bot1[i]), [(0, 0)] * 4, 1)
    f((top0[-1], top1[-1], bot1[-1], bot0[-1]), [(0, 0)] * 4, 1)           # taglio davanti
    f((top0[0], bot0[0], bot1[0], top1[0]), [(0, 0)] * 4, 1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(nome)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat_pagina(img))
    me.materials.append(MAT_PAG)
    spigoli(me, 40)
    ob = bpy.data.objects.new(nome, me)
    bpy.context.collection.objects.link(ob)
    return ob


def libro_aperto(nome='Aperto', rigida=None):
    """libro aperto disteso sul piano: la piega lungo y, pagine a sinistra e a destra, copertina sotto"""
    rigida = (job.get('legatura') == 'rigida') if rigida is None else rigida
    root = bpy.data.objects.new(nome, None)
    bpy.context.collection.objects.link(root)
    fr = min(0.85, max(0.15, job.get('frazione_aperta', 0.5)))
    sx_img, dx_img = job['pagine_aperte']
    for lato, sp, img in (('sx', T * fr, sx_img), ('dx', T * (1 - fr), dx_img)):
        if img:
            o = meta_aperta(nome + ' ' + lato, lato, max(sp, 1.0 * MM), img, rigida)
            o.parent = root
    # copertina aperta sotto il blocco: si vedono i bordi (e i 3 mm dei cartoni nella rigida)
    sq = 3 * MM if rigida else 0.0
    th = (2.5 if rigida else 0.35) * MM
    larg = W + sq
    for sg, u_a, u_b in ((-1, 0.0, W / WT), (1, (W + T) / WT, 1.0)):
        bm = bmesh.new()
        uvl = bm.loops.layers.uv.new('UVMap')
        xs = (0, sg * larg) if sg > 0 else (sg * larg, 0)
        vs = [bm.verts.new((x, y, z)) for z in (0, th) for y in (-H / 2 - sq, H / 2 + sq) for x in xs]
        bmesh.ops.convex_hull(bm, input=vs)
        for fa in bm.faces:
            for lp in fa.loops:
                x = lp.vert.co.x
                tt = abs(x) / larg
                lp[uvl].uv = ((u_b - (u_b - u_a) * tt) if sg < 0 else (u_a + (u_b - u_a) * tt),
                              (lp.vert.co.y + H / 2) / H)
        bm.normal_update()
        for fa in bm.faces:            # sopra si vede l'interno della copertina (risguardi), non la stampa
            fa.material_index = 1 if fa.normal.z > 0.9 else 0
        me = bpy.data.meshes.new(nome + ' copertina')
        bm.to_mesh(me)
        bm.free()
        me.materials.append(MAT_COP)
        me.materials.append(MAT_GUARDIA)
        spigoli(me, 40)
        o = bpy.data.objects.new(nome + ' copertina', me)
        bpy.context.collection.objects.link(o)
        bv = o.modifiers.new('Spigoli', 'BEVEL')
        bv.width = 0.3 * MM
        bv.segments = 2
        o.parent = root
    return root


# ---------------------------------------------------------------- lettore ebook
def rettangolo_tondo(w, h, r, seg=10):
    cs = []
    for cx_, cy_, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180),
                         (w / 2 - r, -h / 2 + r, 270)):
        for k in range(seg + 1):
            a = math.radians(a0 + 90 * k / seg)
            cs.append((cx_ + r * math.cos(a), cy_ + r * math.sin(a)))
    return cs


def lastra(nome, contorno, z0, z1, mat, smusso=0.0):
    """prisma dal contorno (lista di punti xy) tra z0 e z1"""
    bm = bmesh.new()
    bot = [bm.verts.new((x, y, z0)) for x, y in contorno]
    top = [bm.verts.new((x, y, z1)) for x, y in contorno]
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
    n = len(contorno)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(nome)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    spigoli(me, 40)
    ob = bpy.data.objects.new(nome, me)
    bpy.context.collection.objects.link(ob)
    if smusso:
        bv = ob.modifiers.new('Spigoli', 'BEVEL')
        bv.width = smusso
        bv.segments = 4
        bv.limit_method = 'ANGLE'
    return ob


def anello(nome, fuori, dentro, z0, z1, mat, smusso=0.0):
    """cornice: tra due contorni con lo stesso numero di punti"""
    bm = bmesh.new()
    n = len(fuori)
    fb = [bm.verts.new((x, y, z0)) for x, y in fuori]
    ft = [bm.verts.new((x, y, z1)) for x, y in fuori]
    db = [bm.verts.new((x, y, z0)) for x, y in dentro]
    dt = [bm.verts.new((x, y, z1)) for x, y in dentro]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((ft[i], ft[j], dt[j], dt[i]))      # sopra
        bm.faces.new((fb[i], db[i], db[j], fb[j]))      # sotto
        bm.faces.new((fb[i], fb[j], ft[j], ft[i]))      # fuori
        bm.faces.new((db[i], dt[i], dt[j], db[j]))      # dentro
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(nome)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    spigoli(me, 40)
    ob = bpy.data.objects.new(nome, me)
    bpy.context.collection.objects.link(ob)
    if smusso:
        bv = ob.modifiers.new('Spigoli', 'BEVEL')
        bv.width = smusso
        bv.segments = 3
        bv.limit_method = 'ANGLE'
    return ob


def lettore(nome='Lettore'):
    """lettore generico, senza marchi, ispirato ai modelli «classici» da 6–7": cornice in plastica opaca appena
    rialzata, schermo incavato, tasto d'accensione e porta USB-C sul bordo basso. Disteso, schermo in su (+z)."""
    asp = job['altezza_mm'] / job['piatto_mm']
    sw = 108 * MM
    sh = sw * min(max(asp, 1.33), 1.6)
    bx, bt, bb = 8.0 * MM, 9.5 * MM, 12.5 * MM
    w, h, th, r = sw + 2 * bx, sh + bt + bb, 8.2 * MM, 6.5 * MM
    dy = (bb - bt) / 2                               # lo schermo è un po' più in alto (cornice sotto più larga)
    plast = mat_tinta('Plastica', (0.022, 0.022, 0.024), 0.62, 0.0)
    inc = 0.8 * MM                                   # lo schermo sta 0,8 mm sotto la cornice
    corpo = lastra(nome, rettangolo_tondo(w, h, r), 0, th - inc, plast, 1.2 * MM)
    cornice = anello(nome + ' cornice', rettangolo_tondo(w, h, r),
                     [(x, y + dy) for x, y in rettangolo_tondo(sw + 1.0 * MM, sh + 1.0 * MM, 1.2 * MM)],
                     th - inc - 0.05 * MM, th, plast, 0.45 * MM)
    cornice.parent = corpo
    s = piano(nome + ' schermo', 1.0)
    for v in s.data.vertices:
        v.co = Vector((v.co.x * sw, v.co.y * sh + dy, th - inc + 0.06 * MM))
    m, N, Lk, p = base('Schermo')
    t = N.new('ShaderNodeTexImage')
    t.image = immagine(job['fronte'])
    t.interpolation = 'Cubic'
    Lk.new(t.outputs['Color'], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.42       # vetro antiriflesso
    e = inp(p, 'Emission Color', 'Emission')
    if e:
        Lk.new(t.outputs['Color'], e)
        st = inp(p, 'Emission Strength')
        if st:
            st.default_value = 0.1
    s.data.materials.append(m)
    s.parent = corpo
    # tasto d'accensione e porta USB-C sul bordo basso
    tasto = cubo(nome + ' tasto', 9 * MM, 1.2 * MM, 2.2 * MM)
    tasto.location = (-w * 0.22, -h / 2 - 0.25 * MM, th / 2)
    tasto.data.materials.append(plast)
    tasto.parent = corpo
    porta = cubo(nome + ' porta', 8.5 * MM, 0.6 * MM, 2.6 * MM)
    porta.location = (0, -h / 2 + 0.1 * MM, th / 2)
    porta.data.materials.append(mat_tinta('Porta', (0.005, 0.005, 0.005), 0.3, 0.0))
    porta.parent = corpo
    if job.get('lettore') == 'tasti':                 # due tasti voltapagina sulla cornice destra, più larga
        for k, yy in enumerate((0.06, -0.06)):
            tb_ = lastra(nome + ' voltapagina %d' % k, rettangolo_tondo(3.2 * MM, 18 * MM, 1.4 * MM, 4),
                         th - 0.1 * MM, th + 0.35 * MM, plast, 0.3 * MM)
            tb_.location = (w / 2 - bx / 2, yy * h / 0.5 * 0.5 + dy, 0)
            tb_.parent = corpo
    return corpo, w, h, th



# ---------------------------------------------------------------- luce, ombre, fondale, camera
def mondo(forza):
    w = bpy.data.worlds.new('Mondo')
    sc.world = w
    try:
        w.use_nodes = True
    except Exception:
        pass
    N, L = w.node_tree.nodes, w.node_tree.links
    for n in list(N):
        N.remove(n)
    out = N.new('ShaderNodeOutputWorld')
    bg = N.new('ShaderNodeBackground')
    L.new(bg.outputs[0], out.inputs[0])
    if job.get('luce') and os.path.exists(job['luce']):
        env = N.new('ShaderNodeTexEnvironment')
        env.image = bpy.data.images.load(job['luce'])
        tc = N.new('ShaderNodeTexCoord')
        mp = N.new('ShaderNodeMapping')
        L.new(tc.outputs['Generated'], mp.inputs['Vector'])
        L.new(mp.outputs['Vector'], env.inputs['Vector'])
        L.new(env.outputs['Color'], bg.inputs['Color'])
        bg.inputs['Strength'].default_value = forza
        return mp
    bg.inputs['Color'].default_value = (0.7, 0.7, 0.7, 1)
    bg.inputs['Strength'].default_value = forza * 0.6
    return None


ESPOSIZIONE = float(job.get('esposizione', 1.0))
MAP_HDRI = mondo(0.4 * ESPOSIZIONE * (job.get('mood') or {}).get('ambiente', 1.0))
OMBRE = job.get('ombre', 'nessuna')


MOOD = job.get('mood') or {}


def kelvin(k):
    """colore di una luce dalla temperatura (approssimazione di Tanner Helland), in RGB lineare"""
    t = k / 100.0
    r = 255 if t <= 66 else 329.698727446 * ((t - 60) ** -0.1332047592)
    g = 99.4708025861 * math.log(t) - 161.1195681661 if t <= 66 else 288.1221695283 * ((t - 60) ** -0.0755148492)
    b = 255 if t >= 66 else (0 if t <= 19 else 138.5177312231 * math.log(t - 10) - 305.0447927307)
    c = [min(255, max(0, x)) / 255 for x in (r, g, b)]
    return tuple(x ** 2.2 for x in c)


def kelvin_libro(k):
    """sul libro la temperatura dell'atmosfera arriva attenuata: i colori della copertina restano quelli stampati,
    il caldo o il freddo li porta l'ambiente (fondo, parete, oggetti)"""
    return kelvin(6500 + (k - 6500) * 0.4)


def libri_e_resto():
    """oggetti del prodotto (libri e lettore) e oggetti del set"""
    libri = []
    for ob in sc.objects:
        if ob.type != 'MESH' or 'scena' in ob or 'schermo' in ob or ob.name in ('Fondale', 'Parete'):
            continue
        libri.append(ob)
    return libri


def raccolta(nome, obs, stato):
    """raccolta (non nella scena) per il light linking: gli oggetti con stato INCLUDE o EXCLUDE"""
    c = bpy.data.collections.new(nome)
    for o in obs:
        c.objects.link(o)
    for co in c.collection_objects:
        co.light_linking.link_state = stato
    return c


def finestra(target, az_luce, el_luce, dist):
    """la luce principale (temperatura, durezza e forza dall'atmosfera), un pannello di riempimento e, per alcune
    atmosfere, luci di taglio colorate dietro il libro.
    Come in uno studio vero, la luce che arriva sul libro è separata da quella del set (light linking): sul set
    la temperatura piena dell'atmosfera e le ombre piene di veneziane e foglie, sul libro una temperatura vicina
    al neutro e quelle ombre solo accennate, così la copertina resta leggibile e coi suoi colori."""
    az_luce += MOOD.get('luce_az', 0)
    el_luce = MOOD.get('luce_el', el_luce)
    d = Vector((math.sin(math.radians(az_luce)) * math.cos(math.radians(el_luce)),
                -math.cos(math.radians(az_luce)) * math.cos(math.radians(el_luce)),
                math.sin(math.radians(el_luce))))
    ld = bpy.data.lights.new('Finestra', 'AREA')
    ld.shape = 'RECTANGLE'
    dura = MOOD.get('durezza', 'morbida')
    piccola = OMBRE in ('finestra', 'foglie') or dura == 'dura'
    if piccola:
        dist = 2.5                      # sorgente lontana e piccola: ombre con il bordo morbido ma leggibile
    ld.size, ld.size_y = (0.08, 0.1) if dura == 'dura' else ((0.12, 0.16) if piccola else (1.1, 1.4))
    energia = (2.8 * math.pi * dist * dist) * ESPOSIZIONE * MOOD.get('chiave', 1.0)
    ld.energy = energia
    k = MOOD.get('kelvin', 5200)
    ld.color = kelvin(6500 + (k - 6500) * 0.75)      # sul set: l'atmosfera c'è, ma senza tingere tutto
    lo = bpy.data.objects.new('Finestra', ld)
    bpy.context.collection.objects.link(lo)
    lo.location = Vector(target) + d * dist
    lo.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    rf = MOOD.get('riempimento', 1.0)
    if rf > 0:
        fd = bpy.data.lights.new('Pannello', 'AREA')
        fd.size = 1.2
        fd.energy = 1.2 * math.pi * 1.4 * 1.4 * ESPOSIZIONE * rf
        fd.color = kelvin_libro(MOOD.get('kelvin_riempimento', k + 600))
        fo = bpy.data.objects.new('Pannello', fd)
        bpy.context.collection.objects.link(fo)
        d2 = Vector((-d.x, d.y, 0.6)).normalized()
        fo.location = Vector(target) + d2 * 1.4
        fo.rotation_euler = (-d2).to_track_quat('-Z', 'Y').to_euler()
    taglio = []
    for i, (hx, az_r, el_r, forza) in enumerate(MOOD.get('controluce', [])):   # luci di taglio colorate
        h = hx.lstrip('#')
        col = tuple((int(h[k_:k_ + 2], 16) / 255) ** 2.2 for k_ in (0, 2, 4))
        rd = bpy.data.lights.new('Taglio %d' % i, 'AREA')
        rd.shape = 'RECTANGLE'
        rd.size, rd.size_y = 0.08, 0.9
        rd.energy = forza * ESPOSIZIONE
        rd.color = col
        ro = bpy.data.objects.new('Taglio %d' % i, rd)
        bpy.context.collection.objects.link(ro)
        dd = Vector((math.sin(math.radians(az_r)) * math.cos(math.radians(el_r)),
                     -math.cos(math.radians(az_r)) * math.cos(math.radians(el_r)), math.sin(math.radians(el_r))))
        ro.location = Vector(target) + dd * 0.9
        ro.rotation_euler = (-dd).to_track_quat('-Z', 'Y').to_euler()
        taglio.append(ro)
    schermi = []
    if OMBRE == 'finestra':
        schermi = veneziane(Vector(target), d, dist)
    elif OMBRE == 'foglie':
        schermi = rametti(Vector(target), d, dist)
    # la luce sul libro
    libri = libri_e_resto()
    try:
        solo_libri = raccolta('Luce: solo i libri', libri, 'INCLUDE')
        senza_libri = raccolta('Luce: tutto tranne i libri', libri, 'EXCLUDE')
        lo.light_linking.receiver_collection = senza_libri
        g = MOOD.get('ombre_sul_libro', 0.35) if schermi else 0.0
        parti = [('con le ombre', g, None), ('pulita', 1 - g, raccolta('Ombre: senza schermi', schermi, 'EXCLUDE')
                                                  if schermi else None)]
        for nome, quota, blocchi in parti:
            if quota <= 0:
                continue
            o2 = lo.copy()
            o2.data = ld.copy()
            o2.name = o2.data.name = 'Finestra sul libro ' + nome
            o2.data.energy = energia * quota
            o2.data.color = kelvin_libro(k)
            bpy.context.collection.objects.link(o2)
            o2.light_linking.receiver_collection = solo_libri
            if blocchi:
                o2.light_linking.blocker_collection = blocchi
        for ro in taglio:              # le luci colorate disegnano il bordo del libro, ma non lo tingono
            r2 = ro.copy()
            r2.data = ro.data.copy()
            r2.data.energy *= 0.35
            bpy.context.collection.objects.link(r2)
            r2.light_linking.receiver_collection = solo_libri
            ro.light_linking.receiver_collection = senza_libri
        log('luce sul libro separata dal set (ombre sul libro al %d%%)' % round(g * 100))
    except Exception as e:     # Blender senza light linking: una luce sola, un po' meno calda
        ld.color = kelvin(6500 + (k - 6500) * 0.7)
        log('light linking non disponibile:', e)


def invisibile(ob):
    for a in ('visible_camera', 'visible_glossy', 'visible_transmission'):
        try:
            setattr(ob, a, False)
        except Exception:
            pass


def veneziane(target, d, dist):
    """listelli tra la luce e il libro: ombre a righe morbide sul piano e sul libro"""
    c = target + d * 0.38
    rot = (-d).to_track_quat('-Z', 'Y').to_euler()
    listelli = []
    for i in range(-10, 11):
        s = cubo('Listello', 1.2, 0.036, 0.002)
        s.rotation_euler = rot
        s.location = c + rot.to_matrix() @ Vector((0, i * 0.068, 0))
        s.rotation_euler.rotate_axis('X', math.radians(25))
        invisibile(s)
        s['schermo'] = 1
        listelli.append(s)
    return listelli


def foglia_mesh(nome, lung, larg):
    """una foglia lanceolata piatta (serve solo la sua ombra)"""
    bm = bmesh.new()
    n = 14
    dx = [bm.verts.new((lung * k / n, larg / 2 * math.sin(math.pi * k / n) ** 0.85, 0)) for k in range(n + 1)]
    sx = [bm.verts.new((lung * k / n, -larg / 2 * math.sin(math.pi * k / n) ** 0.85, 0)) for k in range(1, n)]
    bm.faces.new(dx + list(reversed(sx)))
    me = bpy.data.meshes.new(nome)
    bm.to_mesh(me)
    bm.free()
    return me


def rametti(target, d, dist):
    """tre rametti con foglie tra la luce e il libro, invisibili alla camera: solo la loro ombra (rametti fatti
    qui: con la pianta di Poly Haven alcune foglie restavano visibili in basso nell'inquadratura)"""
    import random
    rnd = random.Random(11)
    rot = (-d).to_track_quat('-Z', 'Y').to_matrix()        # piano perpendicolare alla luce
    ax, ay = rot @ Vector((1, 0, 0)), rot @ Vector((0, 1, 0))
    centro = target + d * 0.42 + Vector((0, 0, H * 0.25))
    pezzi = []
    for r in range(3):
        a0 = math.radians(-60 + r * 55 + rnd.uniform(-10, 10))
        base = centro + ax * (r - 1) * 0.09 + ay * rnd.uniform(-0.05, 0.05)
        lung = rnd.uniform(0.28, 0.38)
        passi = 10
        p = base.copy()
        ang = a0
        for k in range(passi):
            ang += math.radians(rnd.uniform(-6, 9))
            dirz = ax * math.cos(ang) + ay * math.sin(ang)
            q = p + dirz * (lung / passi)
            st = cubo('Ramo', lung / passi, 0.003, 0.003)
            st.location = (p + q) / 2
            st.rotation_euler = dirz.to_track_quat('X', 'Z').to_euler()
            pezzi.append(st)
            for lato in (-1, 1):
                if k < 2:
                    continue
                f = bpy.data.objects.new('Foglia', foglia_mesh('Foglia', rnd.uniform(0.045, 0.075),
                                                                rnd.uniform(0.016, 0.026)))
                bpy.context.collection.objects.link(f)
                fa = ang + lato * math.radians(rnd.uniform(35, 60))
                fd = ax * math.cos(fa) + ay * math.sin(fa)
                from mathutils import Matrix
                zz = d.normalized()            # la foglia guarda la luce: ombra piena
                yy = zz.cross(fd).normalized()
                f.matrix_world = Matrix.Translation(q) @ Matrix((fd, yy, zz)).transposed().to_4x4()
                f.rotation_euler.rotate_axis('X', math.radians(rnd.uniform(-35, 35)))
                pezzi.append(f)
            p = q
    for o in pezzi:
        invisibile(o)
        o['schermo'] = 1
    return pezzi


def fondale(azimut, superficie, rgb, muro=0.35):
    """piano d'appoggio e parete: cartoncino curvo (liscio) oppure tavolo con texture e parete sfocata"""
    if TRASP:
        pv = piano('Fondale', 8)
        pv.is_shadow_catcher = True
        return
    if superficie == 'liscia':
        bm = bmesh.new()
        R = 0.18 if muro < 0.3 else 0.5             # vicino al muro: raccordo stretto, come una mensola
        prof = [(-4.0, 0.0), (muro, 0.0)]
        for k in range(1, 17):
            a = k / 16 * math.pi / 2
            prof.append((muro + R * math.sin(a), R * (1 - math.cos(a))))
        prof.append((muro + R, 4.0))
        a = [bm.verts.new((-4.0, y, z)) for y, z in prof]
        b = [bm.verts.new((4.0, y, z)) for y, z in prof]
        for i in range(len(prof) - 1):
            bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
        me = bpy.data.meshes.new('Fondale')
        bm.to_mesh(me)
        bm.free()
        for p in me.polygons:
            p.use_smooth = True
        me.materials.append(mat_superficie('Fondale', rgb, 'liscia'))
        ob = bpy.data.objects.new('Fondale', me)
        bpy.context.collection.objects.link(ob)
        ob.rotation_euler = (0, 0, math.radians(azimut))
        return
    tav = piano('Fondale', 3)
    tav.rotation_euler = (0, 0, math.radians(azimut + 7))
    tav.data.materials.append(mat_superficie('Tavolo', rgb, superficie))
    par = piano('Parete', 6)
    par.rotation_euler = (math.radians(90), 0, math.radians(azimut))
    dm = max(muro + 0.25, 0.3)
    par.location = Vector((math.sin(math.radians(azimut)) * -dm, math.cos(math.radians(azimut)) * dm, 1.0))
    naturale = not any(k in ALIAS.get(superficie, superficie) for k in DA_TINGERE)
    tinta = tuple(min(1, c * 1.08) for c in rgb) if naturale else tuple(c * 0.9 for c in rgb)
    pslug = MOOD.get('parete')
    if pslug and any(risorsa('Superfici', pslug + k) for k in ('_diff', '_albedo', '_col')):
        par.data.materials.append(mat_superficie('Parete', tuple(c * 0.92 for c in rgb), pslug, True))
    else:
        par.data.materials.append(mat_tinta('Parete', tinta, 0.95, 0.03))


def camera(target, azimut, elevazione, dimensione, lente=100, riempi=0.78, fstop=4.0):
    cd = bpy.data.cameras.new('Camera')
    cd.lens = lente
    cd.sensor_width = 36
    ob = bpy.data.objects.new('Camera', cd)
    bpy.context.collection.objects.link(ob)
    asp = rx / ry
    fov = 2 * math.atan(18 / lente)
    fov_v = 2 * math.atan(math.tan(fov / 2) / asp)
    dist = (dimensione / 2) / math.tan(min(fov, fov_v) / 2) / riempi
    az, el = math.radians(azimut), math.radians(elevazione)
    d = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
    ob.location = Vector(target) + d * dist
    ob.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    sc.camera = ob
    cd.clip_start = 0.01
    try:
        cd.dof.use_dof = True
        cd.dof.focus_distance = dist
        cd.dof.aperture_fstop = fstop
    except Exception:
        pass
    return ob


# ---------------------------------------------------------------- oggetti di scena
# Regole da set fotografico: il libro è il soggetto. Al massimo due oggetti, piccoli, sempre DIETRO o di lato al
# libro (mai davanti alla copertina), spesso tagliati dal bordo e sfocati dalla distanza; per atmosfera.
ALTEZZA_MAX = {'dietro': 1.0, 'lato': 0.6}   # rispetto all'altezza del libro: dietro può essere più alto


def mat_ceramica(rgb):
    m, N, L, p = base('Ceramica')
    p.inputs['Base Color'].default_value = (*rgb, 1)
    p.inputs['Roughness'].default_value = 0.22
    c = inp(p, 'Coat Weight', 'Clearcoat')
    if c:
        c.default_value = 0.4
    grana(N, L, p, 600.0, 0.02)
    return m


def tornio(nome, profilo_rz, mat, seg=64):
    """solido di rotazione da un profilo (r, z) chiuso, attorno all'asse z"""
    bm = bmesh.new()
    anelli = []
    for r, z in profilo_rz:
        anelli.append([bm.verts.new((r * math.cos(2 * math.pi * k / seg), r * math.sin(2 * math.pi * k / seg), z))
                       for k in range(seg)])
    for i in range(len(anelli) - 1):
        for k in range(seg):
            q = (anelli[i][k], anelli[i][(k + 1) % seg], anelli[i + 1][(k + 1) % seg], anelli[i + 1][k])
            if len(set(q)) == 4:
                bm.faces.new(q)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(nome)
    bm.to_mesh(me)
    bm.free()
    if mat:
        me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(nome, me)
    bpy.context.collection.objects.link(ob)
    return ob


def tazza():
    """tazza in ceramica fatta a mano (forma semplice, colore che si accorda allo sfondo), con un fondo di caffè"""
    R, Hh, sp = 41 * MM, 88 * MM, 3.5 * MM
    prof = [(0.0001, 0.0), (R - 4 * MM, 0.0), (R - 1.5 * MM, 1.2 * MM), (R, 5 * MM), (R + 1 * MM, Hh * 0.6),
            (R + 0.6 * MM, Hh - 1 * MM), (R - 0.6 * MM, Hh), (R - sp + 0.4 * MM, Hh - 0.6 * MM),
            (R - sp, Hh * 0.6), (R - sp - 1 * MM, 9 * MM), (0.0001, 7.5 * MM)]
    col = [min(1, c * 0.55 + 0.42) for c in [x ** 2.2 for x in (job['sfondo'] or [0.9, 0.88, 0.84])]]
    m = mat_ceramica(col)
    t = tornio('Tazza', prof, m)
    # manico: un arco a sezione ovale, attaccato al fianco
    bm = bmesh.new()
    cx_, cz_, ra = R - 2 * MM, Hh * 0.52, 21 * MM
    anelli = []
    for i in range(25):
        a = math.radians(-78 + 156 * i / 24)
        px, pz = cx_ + ra * 0.62 * math.cos(a), cz_ + ra * math.sin(a)
        tx, tz = -math.sin(a) * 0.62, math.cos(a)
        l = math.hypot(tx, tz)
        nx, nz = tz / l, -tx / l
        anelli.append([bm.verts.new((px + nx * 3.4 * MM * math.cos(2 * math.pi * k / 12),
                                     5.0 * MM * math.sin(2 * math.pi * k / 12),
                                     pz + nz * 3.4 * MM * math.cos(2 * math.pi * k / 12))) for k in range(12)])
    for i in range(24):
        for k in range(12):
            bm.faces.new((anelli[i][k], anelli[i][(k + 1) % 12], anelli[i + 1][(k + 1) % 12], anelli[i + 1][k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me_m = bpy.data.meshes.new('Manico')
    bm.to_mesh(me_m)
    bm.free()
    me_m.materials.append(m)
    for p in me_m.polygons:
        p.use_smooth = True
    man = bpy.data.objects.new('Manico', me_m)
    bpy.context.collection.objects.link(man)
    man.parent = t
    # caffè
    caf = tornio('Caffè', [(0.0001, Hh * 0.72), (R - sp - 0.3 * MM, Hh * 0.72)], mat_tinta('Caffè', (0.03, 0.015, 0.008), 0.05, 0.0))
    caf.parent = t
    return t


def candela(accesa=True):
    """candela a colonna in cera avorio, con stoppino e (accesa) fiamma e luce calda"""
    R, Hc = 28 * MM, 86 * MM
    prof = [(0.0001, 0), (R - 1 * MM, 0), (R, 1.2 * MM), (R, Hc - 2.5 * MM), (R - 1.5 * MM, Hc - 0.6 * MM),
            (R - 5 * MM, Hc - 1.6 * MM), (6 * MM, Hc - 3.2 * MM), (0.0001, Hc - 3.6 * MM)]
    m, N, L, p = base('Cera')
    p.inputs['Base Color'].default_value = (0.86, 0.80, 0.68, 1)
    p.inputs['Roughness'].default_value = 0.45
    ss = inp(p, 'Subsurface Weight', 'Subsurface')
    if ss:
        ss.default_value = 0.6
    sr = inp(p, 'Subsurface Radius')
    if sr:
        sr.default_value = (0.012, 0.006, 0.003)
    c = tornio('Candela', prof, m)
    st = tornio('Stoppino', [(0.0001, Hc - 3.6 * MM), (0.5 * MM, Hc - 3.6 * MM), (0.45 * MM, Hc + 5 * MM),
                             (0.0001, Hc + 5.5 * MM)], mat_tinta('Stoppino', (0.02, 0.018, 0.015), 0.8, 0.0), 12)
    st.parent = c
    if accesa:
        fl = tornio('Fiamma', [(0.0001, Hc + 3 * MM), (2.6 * MM, Hc + 7 * MM), (2.2 * MM, Hc + 13 * MM),
                               (0.0001, Hc + 24 * MM)], None, 24)
        mf = bpy.data.materials.new('Fiamma')
        N2, L2 = nodi(mf)
        em = N2.new('ShaderNodeEmission')
        em.inputs['Color'].default_value = (*kelvin(1700), 1)
        em.inputs['Strength'].default_value = 60.0
        out = N2.new('ShaderNodeOutputMaterial')
        L2.new(em.outputs[0], out.inputs[0])
        fl.data.materials.clear()
        fl.data.materials.append(mf)
        fl.parent = c
        ld = bpy.data.lights.new('Luce candela', 'POINT')
        ld.energy = 2.5 * ESPOSIZIONE
        ld.shadow_soft_size = 0.006
        ld.color = kelvin(1800)
        lo = bpy.data.objects.new('Luce candela', ld)
        bpy.context.collection.objects.link(lo)
        lo.location = (0, 0, Hc + 12 * MM)
        lo.parent = c
    return c


def matita():
    """matita esagonale in legno grezzo con la punta temperata, distesa"""
    lun, d = 175 * MM, 7.2 * MM
    bm = bmesh.new()
    seg = 6
    r = d / 2
    ring = lambda x, rr: [bm.verts.new((x, rr * math.cos(2 * math.pi * k / seg + math.pi / 6),
                                        rr * math.sin(2 * math.pi * k / seg + math.pi / 6))) for k in range(seg)]
    a0, a1 = ring(0, r), ring(lun - 22 * MM, r)
    for i in range(seg):
        j = (i + 1) % seg
        bm.faces.new((a0[i], a0[j], a1[j], a1[i]))
    bm.faces.new(list(reversed(a0)))
    pt = bm.verts.new((lun, 0, 0))
    for i in range(seg):
        bm.faces.new((a1[i], a1[(i + 1) % seg], pt))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('Matita')
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat_tinta('Vernice matita', (0.04, 0.09, 0.06), 0.35, 0.0))
    me.materials.append(mat_tinta('Legno matita', (0.62, 0.45, 0.30), 0.7, 0.05))
    for p in me.polygons:
        c = sum((me.vertices[v].co.x for v in p.vertices)) / len(p.vertices)
        p.material_index = 1 if c > lun - 22 * MM else 0
    ob = bpy.data.objects.new('Matita', me)
    bpy.context.collection.objects.link(ob)
    ob.location.z = r * 0.87
    root = bpy.data.objects.new('matita', None)
    bpy.context.collection.objects.link(root)
    ob.parent = root
    ob.location.x = -lun / 2
    return root


# come si appoggia un oggetto vero: 'piatto' = sul lato più piatto, con il davanti in alto (orologio da taschino,
# lente); 'lungo' = coricato (torcia); 'solo_in_piedi' = solo nelle scene in piedi (una pianta vista dall'alto
# è un ciuffo di foglie tagliato)
# Elementi naturali (sassi, legni, foglie secche, muschio, conchiglie): niente oggetti fatti dall'uomo, che
# rubano l'attenzione al libro. In natura non c'è una misura "giusta", quindi ogni elemento si scala a una misura
# che tiene il libro protagonista: lato più lungo in frazioni della larghezza del libro.
#   pezzo: il .blend contiene più varianti (o un mucchio di sassi): se ne prende una sola
#   isole: le varianti sono pezzi staccati dentro un'unica mesh (sassolini, scaglie di corteccia)
#   posa: 'lungo' = coricato (rami, foglie secche); 'solo_in_piedi' = non nelle scene viste dall'alto
# Misure e varianti verificate leggendo i file (sassi 7–32 cm, rocce fino a 1,8 m, rami di 0,4–1,3 m, varianti
# in fila con suffisso _a, _b…, livelli di dettaglio _LOD0…3 sovrapposti: si tiene solo LOD0).
#   misura: lato più lungo in frazioni della larghezza del libro (None = misura vera)
#   varianti: suffissi preferiti, in ordine (la seconda volta che lo stesso elemento serve, si usa la seconda)
#   posa: 'lungo' = coricato; 'solo_in_piedi' = non nelle scene viste dall'alto
NATURA = {
    'stone_01': dict(misura=0.36), 'rock_09': dict(misura=0.5), 'rock_07': dict(misura=0.5),
    'namaqualand_boulder_05': dict(misura=0.5), 'boulder_01': dict(misura=0.5),
    'moon_rock_01': dict(misura=0.48), 'moon_rock_03': dict(misura=0.34), 'moon_rock_04': dict(misura=0.48),
    'moon_rock_05': dict(misura=0.3), 'moon_rock_06': dict(misura=0.32), 'moon_rock_07': dict(misura=0.32),
    'namaqualand_stones_01': dict(misura=0.34, varianti=['d', 'c', 'e', 'a']),
    'lambis_shell': dict(misura=0.55),
    'dry_quiver_leaf': dict(misura=0.7, posa='lungo', varianti=['a', 'b']),
    'dead_quiver_branch_01': dict(misura=0.8, posa='lungo'), 'dead_quiver_branch_02': dict(misura=0.8, posa='lungo'),
    'dry_branches_medium_01': dict(misura=0.95, posa='lungo', varianti=['c', 'b']),
    'bark_debris_01': dict(misura=0.75, varianti=['b', 'a']),
    'shrub_sorrel_01': dict(misura=None, varianti=['d', 'a', 'b']),
    'fern_02': dict(misura=0.9, posa='solo_in_piedi', varianti=['b', 'c']),
}
OGGETTI_IN_SCENA = []
USATE = {}
# i tipi che le atmosfere chiedono: ogni volta se ne pesca uno a caso tra quelli presenti
GRUPPI = {
    'sasso': ['stone_01', 'rock_09', 'rock_07', 'namaqualand_boulder_05', 'boulder_01', 'namaqualand_stones_01',
              'moon_rock_01', 'moon_rock_03'],
    'legno': ['bark_debris_01', 'dry_branches_medium_01'],
    'lunare': ['moon_rock_01', 'moon_rock_03', 'moon_rock_04', 'moon_rock_06', 'moon_rock_07'],
}


def _seme(slug):
    return sum(ord(ch) for ch in slug) + int(job.get('seme', 0))


def _un_pezzo(o, k):
    """tiene una sola isola (un sasso del mucchio, una scaglia): le più grandi, una scelta a seconda di k"""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.verts.ensure_lookup_table()
    visti = [False] * len(bm.verts)
    isole = []
    for v in bm.verts:
        if visti[v.index]:
            continue
        pila, isola = [v], []
        visti[v.index] = True
        while pila:
            x = pila.pop()
            isola.append(x.index)
            for e in x.link_edges:
                y = e.other_vert(x)
                if not visti[y.index]:
                    visti[y.index] = True
                    pila.append(y)
        isole.append(isola)
    if len(isole) > 1:
        isole.sort(key=len, reverse=True)
        grandi = [i for i in isole if len(i) > len(isole[0]) * 0.35][:6]
        tieni = set(grandi[k % len(grandi)])
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.index not in tieni], context='VERTS')
        bm.to_mesh(o.data)
        o.data.update()
    bm.free()
    return len(isole)


def _vicini(mesh):
    """raggruppa i pezzi che si toccano o quasi (1 cm): ogni gruppo è una variante"""
    bb = []
    for o in mesh:
        pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
        bb.append((Vector([min(p[k] for p in pts) for k in range(3)]), Vector([max(p[k] for p in pts) for k in range(3)])))
    capo = list(range(len(mesh)))

    def cerca(i):
        while capo[i] != i:
            capo[i] = capo[capo[i]]
            i = capo[i]
        return i
    for i in range(len(mesh)):
        for j in range(i + 1, len(mesh)):
            a, b = bb[i], bb[j]
            if all(a[0][k] - 0.01 < b[1][k] and b[0][k] - 0.01 < a[1][k] for k in range(3)):
                capo[cerca(i)] = cerca(j)
    g = {}
    for i, o in enumerate(mesh):
        g.setdefault(cerca(i), []).append(o)
    return sorted(g.values(), key=lambda l: min(o.name for o in l))


def oggetto(slug, sdraia=False):
    """→ (oggetto padre con la base a z=0, misure) per un .blend di Poly Haven nella cartella Oggetti
    (o un oggetto fatto qui)"""
    from mathutils import Matrix
    info = NATURA.get(slug, {})
    if slug in ('tazza', 'matita', 'candela', 'candela_spenta'):
        root = {'tazza': tazza, 'matita': matita, 'candela': candela,
                'candela_spenta': lambda: candela(False)}[slug]()
        ogg = [root] + list(root.children_recursive)
    else:
        c = [x for x in glob.glob(os.path.join(RIS, 'Oggetti', '**', slug + '*.blend'), recursive=True)
             if os.path.isfile(x)]
        if not c:
            return None
        with bpy.data.libraries.load(c[0], link=False) as (src, dst):
            dst.objects = list(src.objects)
        obs = [o for o in dst.objects if o is not None]
        mesh = [o for o in obs if o.type == 'MESH']
        # livelli di dettaglio sovrapposti (_LOD1, _LOD2…): si tiene solo il più dettagliato
        mesh = [o for o in mesh if not re.search(r'_LOD[1-9]', o.name)]
        # pezzi estranei nel file (piani di prova, sorgenti di sparpagliamento): solo quelli col nome dell'elemento
        propri = [o for o in mesh if o.name.lower().startswith(slug.lower())]
        if propri:
            mesh = propri
        nomi_ = {o.name for o in mesh}
        via = [o for o in obs if o.type == 'MESH' and o.name not in nomi_]
        obs = [o for o in obs if o.type != 'MESH' or o.name in nomi_]
        for o in via:                  # via anche dal file in memoria (altrimenti contano come «prodotto»)
            bpy.data.objects.remove(o, do_unlink=True)
        if not mesh:
            return None
        for o in mesh:                 # serve nella scena per avere le posizioni vere
            bpy.context.collection.objects.link(o)
        for o in obs:
            if o.type != 'MESH':
                bpy.context.collection.objects.link(o) if o.name not in bpy.context.collection.objects else None
        bpy.context.view_layer.update()
        mondo_ = {o.name: o.matrix_world.copy() for o in mesh}
        for o in obs:
            if o.type != 'MESH':
                bpy.data.objects.remove(o, do_unlink=True)
        for o in mesh:
            o.parent = None
            o.matrix_world = mondo_[o.name]
        # varianti (_a, _b, _large…): se ne tiene una sola
        varianti = {}
        for o in mesh:
            resto = re.sub(r'_LOD\d+', '', o.name[len(slug):]).split('.')[0].strip('_')
            varianti.setdefault(resto.split('_')[0] if resto else '', []).append(o)
        if len(varianti) > 1:
            pref = [v for v in info.get('varianti', []) if v in varianti] or sorted(varianti)
            pref = pref[_seme(slug + SCENA_ATTUALE[0]) % len(pref):] + pref[:_seme(slug + SCENA_ATTUALE[0]) % len(pref)]
            usate = USATE.get(slug, 0)
            scelta = pref[usate % len(pref)]
            USATE[slug] = usate + 1
            tieni = {o.name for o in varianti[scelta]}
            for o in [o for o in mesh if o.name not in tieni]:
                bpy.data.objects.remove(o, do_unlink=True)
            mesh = varianti[scelta]
            log('elemento', slug, ': variante', scelta or '-', 'di', len(varianti))
        posa = info.get('posa') or ('lungo' if sdraia else None)
        giro = Matrix.Identity(4)
        bpy.context.view_layer.update()
        pp = [o.matrix_world @ Vector(c_) for o in mesh for c_ in o.bound_box]
        dx, dy, dz = [max(p[k] for p in pp) - min(p[k] for p in pp) for k in range(3)]
        if posa == 'lungo' and dz > max(dx, dy):       # un ramo modellato in piedi: si corica
            giro = Matrix.Rotation(math.radians(-90), 4, 'X' if dy <= dx else 'Y')
        for o in mesh:
            o.matrix_world = giro @ o.matrix_world
        root = bpy.data.objects.new(slug, None)
        bpy.context.collection.objects.link(root)
        bpy.context.view_layer.update()
        pts = [o.matrix_world @ Vector(c_) for o in mesh for c_ in o.bound_box]
        lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        root.location = ((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z)
        bpy.context.view_layer.update()
        for o in mesh:
            mw = o.matrix_world.copy()
            o.parent = root
            o.matrix_world = mw
        root.location = (0, 0, 0)
        if info.get('misura'):         # alla misura che tiene il libro protagonista
            k = info['misura'] * W / max(hi.x - lo.x, hi.y - lo.y, hi.z - lo.z, 1e-6)
            root.scale = (k, k, k)
        ogg = [root] + mesh
    for o in ogg:
        o['scena'] = 1
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c_) for o in ogg if o.type == 'MESH' for c_ in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return root, hi - lo


def _inviluppo(p2):
    """inviluppo convesso (catena monotona) di punti 2D"""
    p2 = sorted(set((round(a, 6), round(b, 6)) for a, b in p2))
    if len(p2) < 3:
        return p2

    def cr(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo_, hi_ = [], []
    for q in p2:
        while len(lo_) >= 2 and cr(lo_[-2], lo_[-1], q) <= 0:
            lo_.pop()
        lo_.append(q)
    for q in reversed(p2):
        while len(hi_) >= 2 and cr(hi_[-2], hi_[-1], q) <= 0:
            hi_.pop()
        hi_.append(q)
    return lo_[:-1] + hi_[:-1]


def _fascia(poly, asse, v0, v1):
    """(min, max) dell'altra coordinata del poligono dentro la fascia v0..v1 sull'asse dato (0 = r, 1 = b)"""
    alt = 1 - asse
    vals = []
    n = len(poly)
    for k in range(5):
        v = v0 + (v1 - v0) * k / 4
        for i in range(n):
            a, b_ = poly[i], poly[(i + 1) % n]
            if (a[asse] - v) * (b_[asse] - v) <= 0 and a[asse] != b_[asse]:
                t = (v - a[asse]) / (b_[asse] - a[asse])
                vals.append(a[alt] + t * (b_[alt] - a[alt]))
    vals += [q[alt] for q in poly if v0 <= q[asse] <= v1]
    if not vals:
        return None
    return min(vals), max(vals)


def togli(root):
    for o in [root] + list(root.children_recursive):
        bpy.data.objects.remove(o, do_unlink=True)


def oggetti_di_scena(az, piatta):
    """al massimo due elementi naturali, piccoli e di lato: il libro resta il soggetto. Ogni posto ha una lista di
    candidati: si usa il primo che c'è nella cartella Oggetti e che va bene per la scena."""
    OGGETTI_IN_SCENA.clear()
    USATE.clear()
    if job.get('oggetti', 'atmosfera') == 'nessuno':
        return
    lista = MOOD.get('oggetti') or []
    if not lista:
        return
    bpy.context.view_layer.update()
    r = Vector((math.cos(math.radians(az)), math.sin(math.radians(az)), 0))      # destra della camera
    b = Vector((-math.sin(math.radians(az)), math.cos(math.radians(az)), 0))     # verso il fondo
    pts = punti_prodotto()
    pr = [p.dot(r) for p in pts]
    pb = [p.dot(b) for p in pts]
    r0, r1, b0, b1 = min(pr), max(pr), min(pb), max(pb)
    poly = _inviluppo(list(zip(pr, pb)))
    import random
    rnd = random.Random('%s-%s' % (job.get('seme', 0), SCENA_ATTUALE[0]))
    gia = set()
    for n, voce in enumerate(lista):
        if isinstance(voce[0], str) and voce[0] in GRUPPI:      # un tipo: candidati a caso, mai lo stesso due volte
            cand = list(GRUPPI[voce[0]])
            rnd.shuffle(cand)
            cand = [c for c in cand if c not in gia] + [c for c in cand if c in gia]
        else:
            cand = voce[0] if isinstance(voce[0], (list, tuple)) else [voce[0]]
        posto = voce[1]
        rot = voce[2] if len(voce) > 2 else (_seme(posto) * 37 + n * 61) % 360
        got = None
        for slug in cand:
            if piatta and NATURA.get(slug, {}).get('posa') == 'solo_in_piedi':
                continue
            got = oggetto(slug)
            if got:
                break
        if not got:
            log('elemento naturale non trovato nella cartella Oggetti:', ', '.join(cand))
            continue
        gia.add(slug)
        root, dims = got
        root.rotation_euler = (0, 0, math.radians(az + rot))
        bpy.context.view_layer.update()
        # in piedi: dietro al massimo metà del libro, davanti al massimo un terzo
        hmax = (0.55 if posto.startswith('dietro') else 0.32) * H
        if not piatta and dims.z > hmax:
            k = hmax / dims.z
            root.scale = tuple(v * k for v in root.scale)
            dims = dims * k
        if piatta and dims.z > 0.3 * H:
            togli(root)
            log('elemento troppo alto per la scena dall\'alto, lo tolgo:', slug)
            continue
        hw = max(dims.x, dims.y) / 2
        gap = 0.01 + 0.05 * W
        dx_ = posto.endswith('dx')
        # il contorno vero del libro in pianta (un libro ruotato non è il suo rettangolo d'ingombro): l'elemento
        # si accosta al bordo del libro alla sua altezza, non all'angolo più sporgente
        if piatta or posto.startswith('lato'):
            if piatta:     # dall'alto: ai lati del libro, uno in basso e uno in alto, mai sopra
                pb_ = {'dietro_dx': b1 - (b1 - b0) * 0.22, 'dietro_sx': b1 - (b1 - b0) * 0.22,
                       'lato_dx': b0 + (b1 - b0) * 0.25, 'lato_sx': b0 + (b1 - b0) * 0.3}[posto]
            else:          # in piedi: davanti, di lato
                pb_ = b0 + hw * (1.1 if dx_ else 1.2)
            fr = _fascia(poly, 1, pb_ - hw, pb_ + hw) or (r0, r1)
            pr_ = fr[1] + gap + hw if dx_ else fr[0] - gap - hw
        else:              # in piedi, dietro: di lato e coperto al massimo per un quinto
            pr_ = r1 + hw * 0.6 if dx_ else r0 - hw * 0.6
            fb = _fascia(poly, 0, pr_ - hw, pr_ + hw) or (b0, b1)
            pb_ = fb[1] + hw + 0.012
        pos = r * pr_ + b * pb_
        root.location = (pos.x, pos.y, 0.0)
        root['posto'] = posto
        OGGETTI_IN_SCENA.append(root)


def punti_prodotto():
    """gli spigoli dei libri (e del lettore): quello che l'immagine deve mostrare"""
    bpy.context.view_layer.update()
    return [ob.matrix_world @ Vector(c) for ob in sc.objects
            if ob.type == 'MESH' and ob.name not in ('Fondale', 'Parete') and 'scena' not in ob
            and 'schermo' not in ob for c in ob.bound_box]


def _tan_fov(cd):
    t = cd.sensor_width / 2 / cd.lens
    return (t, t * ry / rx) if rx >= ry else (t * rx / ry, t)


def inquadra(cam, riempi, riempi_x=0.86, fuoco_prof=None, fstop_min=5.6):
    """inquadra il prodotto: lo centra e lo porta a occupare la quota giusta dell'immagine (in altezza o in
    larghezza, quella che arriva prima), poi mette a fuoco tutto il prodotto (o la sua parte davanti, per i dorsi)
    scegliendo il diaframma che basta: il prodotto nitido, lo sfondo si stacca da solo con la distanza"""
    from bpy_extras.object_utils import world_to_camera_view as w2c
    pts = punti_prodotto()
    # 9:16 (storie, reel): l'app copre in alto il nome e in basso la risposta, circa un sesto per parte;
    # il prodotto sta più piccolo e nel mezzo, con aria intorno
    if sc.render.resolution_y / sc.render.resolution_x > 1.6:
        riempi = min(riempi, 0.56)
        riempi_x = min(riempi_x, 0.66)
    cd = cam.data
    tx, ty = _tan_fov(cd)
    for _ in range(8):
        bpy.context.view_layer.update()
        co = [w2c(sc, cam, p) for p in pts]
        x0, x1 = min(c.x for c in co), max(c.x for c in co)
        y0, y1 = min(c.y for c in co), max(c.y for c in co)
        u = sum(c.z for c in co) / len(co)
        k = max((x1 - x0) / riempi_x, (y1 - y0) / riempi)
        m3 = cam.matrix_world.to_3x3()
        avanti = -(m3 @ Vector((0, 0, 1))).normalized()
        destra = (m3 @ Vector((1, 0, 0))).normalized()
        su = (m3 @ Vector((0, 1, 0))).normalized()
        cx, cy = (x0 + x1) / 2 - 0.5, (y0 + y1) / 2 - 0.5
        cam.location = cam.location + destra * cx * 2 * u * tx + su * cy * 2 * u * ty + avanti * u * (1 - k)
        if abs(k - 1) < 0.005 and abs(cx) < 0.003 and abs(cy) < 0.003:
            break
    bpy.context.view_layer.update()
    z = sorted(w2c(sc, cam, p).z for p in pts)
    vicino, lontano = z[0], z[-1]
    if fuoco_prof:
        lontano = min(lontano, vicino + fuoco_prof)
    fd = 2 * vicino * lontano / (vicino + lontano)
    L = cd.lens / 1000
    n = (lontano - vicino) * 1.15 * L * L / (2 * 0.02e-3 * fd * fd)   # profondità di campo che basta
    n = max(fstop_min, min(22.0, n))
    try:
        cd.dof.use_dof = True
        cd.dof.focus_distance = fd
        cd.dof.aperture_fstop = n
    except Exception:
        pass
    log('fuoco a %.0f mm, f/%.1f' % (fd * 1000, n))


def sistema_oggetti(cam):
    """un elemento tagliato dal bordo dell'immagine sembra un errore: lo avvicino al libro finché entra (senza
    toccarlo), se non entra lo rimpicciolisco, e se ancora non entra lo tolgo"""
    from bpy_extras.object_utils import world_to_camera_view as w2c
    if not OGGETTI_IN_SCENA:
        return
    m3 = cam.matrix_world.to_3x3()
    avanti = -(m3 @ Vector((0, 0, 1)))
    su = m3 @ Vector((0, 1, 0))
    rr = m3 @ Vector((1, 0, 0))
    r = Vector((rr.x, rr.y, 0)).normalized()
    bb = Vector((avanti.x, avanti.y, 0)) if Vector((avanti.x, avanti.y)).length > 0.2 else Vector((su.x, su.y, 0))
    b = bb.normalized()
    pp = punti_prodotto()
    pr0, pr1 = min(p.dot(r) for p in pp), max(p.dot(r) for p in pp)
    pb0, pb1 = min(p.dot(b) for p in pp), max(p.dot(b) for p in pp)
    centro = r * (pr0 + pr1) / 2 + b * (pb0 + pb1) / 2

    def box(root):
        bpy.context.view_layer.update()
        return [c.matrix_world @ Vector(v) for c in root.children_recursive if c.type == 'MESH' for v in c.bound_box]

    hull = _inviluppo([(c.x, c.y) for c in (w2c(sc, cam, p) for p in pp)])

    def dentro(q):
        segno = None
        for i in range(len(hull)):
            a, b_ = hull[i], hull[(i + 1) % len(hull)]
            cr = (b_[0] - a[0]) * (q[1] - a[1]) - (b_[1] - a[1]) * (q[0] - a[0])
            if cr != 0:
                if segno is None:
                    segno = cr > 0
                elif (cr > 0) != segno:
                    return False
        return True

    def coperto(co):           # quota dell'elemento (in immagine) che cade sul libro
        x0, x1 = min(c.x for c in co), max(c.x for c in co)
        y0, y1 = min(c.y for c in co), max(c.y for c in co)
        g = [(x0 + (x1 - x0) * (i + 0.5) / 8, y0 + (y1 - y0) * (j + 0.5) / 8) for i in range(8) for j in range(8)]
        return sum(dentro(q) for q in g) / len(g)

    def tocca(ps):
        m = 0.006
        return (min(p.dot(r) for p in ps) < pr1 + m and max(p.dot(r) for p in ps) > pr0 - m and
                min(p.dot(b) for p in ps) < pb1 + m and max(p.dot(b) for p in ps) > pb0 - m)
    for root in list(OGGETTI_IN_SCENA):
        ok = False
        # davanti non deve coprire il libro, dietro può sparirci al massimo per un terzo: lo allontano di lato
        fuori_ = r * (1 if root['posto'].endswith('dx') else -1)
        lim = 0.04 if root['posto'].startswith('lato') else 0.3
        for _ in range(12):
            if coperto([w2c(sc, cam, p) for p in box(root)]) <= lim:
                break
            root.location = root.location + fuori_ * 0.006
        for _ in range(12):
            ps = box(root)
            co = [w2c(sc, cam, p) for p in ps]
            if (min(c.x for c in co) > 0.03 and max(c.x for c in co) < 0.97 and
                    min(c.y for c in co) > 0.04 and max(c.y for c in co) < 0.96):
                ok = True
                break
            prima = root.location.copy()
            d = centro - Vector((root.location.x, root.location.y, 0))
            root.location = root.location + Vector((d.x, d.y, 0)) * 0.12
            if tocca(box(root)):
                root.location = prima
                root.scale = tuple(v * 0.88 for v in root.scale)
        if ok and coperto([w2c(sc, cam, p) for p in box(root)]) > lim + 0.05:
            ok = False
        if not ok:
            log('elemento fuori inquadratura o sopra il libro, lo tolgo:', root.name)
            OGGETTI_IN_SCENA.remove(root)
            togli(root)


def separa_libri():
    """se due libri (o il lettore) si compenetrano, sposta il secondo di lato quanto basta"""
    bpy.context.view_layer.update()
    capi = [o for o in sc.objects if o.parent is None and 'scena' not in o and
            (o.type == 'EMPTY' or o.name.startswith('Lettore')) and
            any(c.type == 'MESH' for c in [o] + list(o.children_recursive))]

    def box(o):
        pts = [c.matrix_world @ Vector(v) for c in [o] + list(o.children_recursive) if c.type == 'MESH'
               for v in c.bound_box]
        return (Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))),
                Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts))))
    for i in range(len(capi)):
        for j in range(i + 1, len(capi)):
            a0, a1 = box(capi[i])
            b0, b1 = box(capi[j])
            ov = [min(a1[k], b1[k]) - max(a0[k], b0[k]) for k in range(3)]
            if min(ov) > 0.0008:                    # si compenetrano (più di un capello)
                k = 0 if ov[0] <= ov[1] else 1
                segno = 1 if (b0[k] + b1[k]) >= (a0[k] + a1[k]) else -1
                capi[j].location[k] += segno * (ov[k] + 0.004)
                bpy.context.view_layer.update()



def pulisci_scena():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)


def ingombro():
    bpy.context.view_layer.update()
    pts = []
    for ob in sc.objects:
        if ob.type == 'MESH' and ob.name not in ('Fondale', 'Parete') and ob.visible_camera and 'scena' not in ob:
            pts += [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return (lo + hi) / 2, hi - lo


# ---------------------------------------------------------------- le scene
SCENA_ATTUALE = ['']


def scena(nome):
    pulisci_scena()
    OGGETTI_IN_SCENA.clear()           # riferimenti della scena prima: oggetti già cancellati
    SCENA_ATTUALE[0] = nome
    S = spessore_libro()
    rig = job.get('legatura') == 'rigida'
    # riempi: quota dell'altezza (riempi) o della larghezza (riempi_x) che il prodotto occupa; il diaframma lo
    # sceglie inquadra() perché tutto il libro sia a fuoco (fstop qui è il minimo)
    riempi, riempi_x, fstop, lente, fuoco_prof = 0.78, 0.8, 5.6, 100, None
    az_luce, el_luce = 62, 38          # finestra a destra della camera, un po' alta: ombre verso sinistra-dietro
    if nome == 'in_piedi':
        piazza(libro(), x=-W / 2, rz=28)
        az, el = -24, 10
    elif nome == 'dritto':
        piazza(libro(), x=-W / 2, rz=7)
        az, el = 0, 4
    elif nome == 'appoggiato':
        piazza(libro(), x=-W / 2, y=-H / 2, z=S / 2, rx=-90, rz=10)
        az, el, riempi = -8, 50, 0.8
    elif nome == 'dall_alto':          # flat lay: camera perpendicolare, libro un po' ruotato
        piazza(libro(), x=-W / 2, y=-H / 2, z=S / 2, rx=-90, rz=-8)
        az, el, riempi = 0, 89.5, 0.8
        az_luce, el_luce = 70, 42
    elif nome == 'pila':               # due copie sdraiate un po' sfalsate e una in piedi appoggiata dietro
        piazza(libro('Sotto'), x=-W / 2 + 4 * MM, y=-H / 2, z=S / 2, rx=-90, rz=6)
        piazza(libro('Sopra'), x=-W / 2 - 3 * MM, y=-H / 2 - 4 * MM, z=S * 1.5, rx=-90, rz=-5)
        piazza(libro('In piedi'), x=W * 0.15, y=H * 0.55, rz=-14)
        az, el = -16, 24
    elif nome == 'fronte_retro':
        piazza(libro('Fronte'), x=-W * 1.04, rz=10)
        piazza(libro('Quarta'), x=W * 1.1, y=W * 0.18, rz=168)
        az, el, riempi, riempi_x = 0, 6, 0.8, 0.86
    elif nome == 'dorso':              # tre copie coricate una sull'altra, i dorsi verso la camera: il dorso
        #                                si legge per tutta la larghezza dell'immagine (in piedi era una striscia)
        # sfalsate appena: con rotazioni più ampie il dorso di mezzo va in ombra e scopre la copertina sotto
        for k, (dx, rz) in enumerate(((0, 0), (3 * MM, -0.6), (-2 * MM, 0.5))):
            piazza(libro('Copia %d' % (k + 1)), x=H / 2 + dx, y=-W / 2,
                   z=S / 2 + k * (S + 0.2 * MM), rx=-90, rz=90 + rz)
        az, el, riempi, riempi_x = 0, 8, 0.8, 0.9
        fuoco_prof = 3 * S + 6 * MM     # a fuoco i dorsi (davanti), non le copertine che vanno verso il fondo
    elif nome == 'ebook':              # lettore appoggiato sul piano, accanto al libro sdraiato
        piazza(libro(), x=-W * 1.08, y=-H * 0.5, z=S / 2, rx=-90, rz=6)
        e, lw, lh, lt = lettore()
        piazza(e, x=lw / 2 + 12 * MM, y=-H * 0.02, z=0, rz=-8)
        az, el = -4, 55
    elif nome in ('aperto', 'aperto_alto', 'aperto_chiuso'):
        if not job.get('pagine_aperte'):
            log('scena', nome, 'senza interno: la salto')
            return False
        a = libro_aperto()
        if nome == 'aperto':           # aperto sul piano, visto da davanti e un po' dall'alto
            piazza(a, rz=4)
            az, el, riempi, riempi_x = -6, 42, 0.84, 0.84
        elif nome == 'aperto_alto':    # dall'alto, perpendicolare
            piazza(a, rz=-3)
            az, el, riempi, riempi_x = 0, 89.5, 0.86, 0.86
        else:                          # aperto e chiuso sullo stesso piano: il chiuso coricato in diagonale accanto
            piazza(a, x=-W * 0.62, y=0, rz=3)
            piazza(libro('Chiuso'), x=W * 0.62, y=-H * 0.5 + H * 0.04, z=S / 2, rx=-90, rz=-11)
            az, el, riempi, riempi_x = -4, 42, 0.82, 0.88
    elif nome == 'formati':            # brossura in piedi, rigida in piedi, lettore appoggiato davanti
        piazza(libro('Rigida', True), x=-W * 0.55, y=H * 0.32, rz=22)
        piazza(libro('Brossura', False), x=-W * 1.12, y=-H * 0.62, z=T / 2 + 0.32 * MM, rx=-90, rz=8)
        e, lw, lh, lt = lettore()
        piazza(e, x=lw * 0.62, y=-H * 0.18, z=0, rz=-10)
        az, el, riempi, riempi_x = -4, 34, 0.84, 0.86
    else:
        return False
    separa_libri()
    if nome != 'dorso':                # stretto sui dorsi: gli oggetti resterebbero tagliati ai bordi
        oggetti_di_scena(az, el > 40)
    centro, mis = ingombro()
    # muro dietro i libri: vicino per le scene in piedi (mensola contro la parete), lontano per quelle dall'alto
    bdir = Vector((-math.sin(math.radians(az)), math.cos(math.radians(az)), 0))
    dietro = max((ob.matrix_world @ Vector(c)).dot(bdir) for ob in sc.objects if ob.type == 'MESH'
                 for c in ob.bound_box)
    muro = dietro + 0.06 if el <= 40 else max(0.6, dietro + 0.4)
    dim = max(mis.z, mis.x, mis.y * (1.0 if el > 40 else 0.6)) * 1.02
    if MAP_HDRI is not None:
        MAP_HDRI.inputs['Rotation'].default_value[2] = math.radians(az + 30)
    rgb = [c ** 2.2 for c in (job['sfondo'] or [1, 1, 1])]    # sRGB → lineare
    fondale(az, job.get('superficie', 'liscia'), rgb, muro)
    finestra(centro, az + az_luce, el_luce, 1.4)
    cam = camera(centro, az, el, dim, lente=lente, riempi=riempi, fstop=fstop)
    inquadra(cam, riempi, riempi_x, fuoco_prof, fstop)
    sistema_oggetti(cam)
    sc.render.filepath = os.path.join(job['uscita'], nome + '.png')
    log('rendo', nome, 'ingombro mm', [round(v * 1000) for v in mis])
    bpy.ops.render.render(write_still=True)
    return True


for s in job['scene']:
    try:
        scena(s)
    except Exception as e:
        import traceback
        log('ERRORE', s, e)
        traceback.print_exc()
log('fine')
