"""Previsualizzazione geometrica delle scene di Copertina 3D (senza Blender): libri e elementi naturali come
scatole, stessa camera, stessa inquadratura automatica e stesse regole di posizionamento dello script.
Disegna i contorni proiettati per controllare proporzioni, posizioni e inquadratura."""
import math, sys
import numpy as np
from PIL import Image, ImageDraw

MM = 0.001
RX, RY = 3200, 1922

# misure LOD0 lette dai file (mm) e regole come in NATURA
DIMS = {
    'stone_01': (147, 89, 72), 'rock_09': (74, 145, 33), 'rock_07': (169, 320, 144),
    'namaqualand_boulder_05': (1364, 748, 538), 'boulder_01': (1272, 1830, 1004),
    'moon_rock_01': (212, 112, 76), 'moon_rock_03': (112, 86, 59), 'moon_rock_04': (120, 174, 54),
    'moon_rock_06': (86, 92, 55), 'moon_rock_07': (97, 74, 60),
    'namaqualand_stones_01': (114, 83, 37), 'lambis_shell': (140, 75, 46),
    'dry_quiver_leaf': (141, 192, 425), 'dead_quiver_branch_01': (254, 227, 438),
    'dead_quiver_branch_02': (288, 201, 526), 'dry_branches_medium_01': (131, 778, 144),
    'bark_debris_01': (204, 466, 88), 'shrub_sorrel_01': (61, 49, 55), 'fern_02': (990, 894, 428),
}
NATURA = {
    'stone_01': dict(misura=0.36), 'rock_09': dict(misura=0.5), 'rock_07': dict(misura=0.5),
    'namaqualand_boulder_05': dict(misura=0.5), 'boulder_01': dict(misura=0.5),
    'moon_rock_01': dict(misura=0.48), 'moon_rock_03': dict(misura=0.34), 'moon_rock_04': dict(misura=0.48),
    'moon_rock_06': dict(misura=0.32), 'moon_rock_07': dict(misura=0.32),
    'namaqualand_stones_01': dict(misura=0.34), 'lambis_shell': dict(misura=0.55),
    'dry_quiver_leaf': dict(misura=0.7, posa='lungo'),
    'dead_quiver_branch_01': dict(misura=0.8, posa='lungo'), 'dead_quiver_branch_02': dict(misura=0.8, posa='lungo'),
    'dry_branches_medium_01': dict(misura=0.95, posa='lungo'), 'bark_debris_01': dict(misura=0.75),
    'shrub_sorrel_01': dict(misura=None), 'fern_02': dict(misura=0.9, posa='solo_in_piedi'),
}


def Rz(a):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def Rx(a):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def box(lo, hi):
    return np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])


EDGES = [(0, 1), (2, 3), (4, 5), (6, 7), (0, 2), (1, 3), (4, 6), (5, 7), (0, 4), (1, 5), (2, 6), (3, 7)]


def libro(W, H, S, x=0, y=0, z=0, rz=0, rx=0):
    p = box((0, -S / 2, 0), (W, S / 2, H))
    R = Rz(rz) @ Rx(rx)
    return p @ R.T + np.array([x, y, z])


class Cam:
    def __init__(self, target, az, el, dist, lens=100):
        self.lens = lens
        a, e = math.radians(az), math.radians(el)
        d = np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)])
        self.pos = np.array(target) + d * dist
        self.fwd = -d
        up0 = np.array([0, 0, 1.0]) if abs(d[2]) < 0.99 else np.array([0, 1.0, 0])
        self.right = np.cross(self.fwd, up0)
        self.right /= np.linalg.norm(self.right)
        self.up = np.cross(self.right, self.fwd)
        t = 18 / lens
        self.tx, self.ty = t, t * RY / RX

    def proj(self, p):
        v = p - self.pos
        z = v @ self.fwd
        x = (v @ self.right) / z / self.tx / 2 + 0.5
        y = (v @ self.up) / z / self.ty / 2 + 0.5
        return np.c_[x, y, z]


def inquadra(cam, pts, riempi, riempi_x):
    for _ in range(10):
        c = cam.proj(pts)
        x0, x1, y0, y1 = c[:, 0].min(), c[:, 0].max(), c[:, 1].min(), c[:, 1].max()
        u = c[:, 2].mean()
        k = max((x1 - x0) / riempi_x, (y1 - y0) / riempi)
        cx, cy = (x0 + x1) / 2 - 0.5, (y0 + y1) / 2 - 0.5
        cam.pos = cam.pos + cam.right * cx * 2 * u * cam.tx + cam.up * cy * 2 * u * cam.ty + cam.fwd * u * (1 - k)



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


def seme(s):
    return sum(ord(c) for c in s)


def scena(nome, mood, W=0.140, H=0.210, T=0.0067, rig=False):
    S = T + 2 * (2.5 * MM if rig else 0.32 * MM)
    piatta = False
    if nome == 'in_piedi':
        books = [libro(W, H, S, x=-W / 2, rz=28)]
        az, el, riempi, rx_ = -24, 10, 0.78, 0.8
    elif nome == 'appoggiato':
        books = [libro(W, H, S, x=-W / 2, y=-H / 2, z=S / 2, rx=-90, rz=10)]
        az, el, riempi, rx_ = -8, 50, 0.8, 0.8
    elif nome == 'dall_alto':
        books = [libro(W, H, S, x=-W / 2, y=-H / 2, z=S / 2, rx=-90, rz=-8)]
        az, el, riempi, rx_ = 0, 89.5, 0.8, 0.8
    piatta = el > 40
    pts = np.vstack(books)
    r = np.array([math.cos(math.radians(az)), math.sin(math.radians(az)), 0])
    b = np.array([-math.sin(math.radians(az)), math.cos(math.radians(az)), 0])
    pr, pb = pts @ r, pts @ b
    r0, r1, b0, b1 = pr.min(), pr.max(), pb.min(), pb.max()
    props = []
    for n, voce in enumerate(mood):
        cand, posto = voce[0], voce[1]
        slug = None
        for c in cand:
            if piatta and NATURA.get(c, {}).get('posa') == 'solo_in_piedi':
                continue
            if c in DIMS:
                slug = c
                break
        if not slug:
            continue
        info = NATURA[slug]
        d = np.array(DIMS[slug], float) * MM
        if info.get('posa') == 'lungo' and d[2] > max(d[0], d[1]):
            d = np.array([d[0], d[2], d[1]]) if d[1] <= d[0] else np.array([d[2], d[1], d[0]])
        if info.get('misura'):
            d = d * (info['misura'] * W / d.max())
        rot = (seme(posto) * 37 + n * 61) % 360
        hmax = (0.55 if posto.startswith('dietro') else 0.32) * H
        if not piatta and d[2] > hmax:
            d = d * hmax / d[2]
        if piatta and d[2] > 0.3 * H:
            continue
        local = box((-d[0] / 2, -d[1] / 2, 0), (d[0] / 2, d[1] / 2, d[2]))
        local = local @ Rz(az + rot).T
        hw = max(d[0], d[1]) / 2
        gap = 0.01 + 0.05 * W
        poly = _inviluppo(list(zip(pr, pb)))
        dx_ = posto.endswith('dx')
        if piatta or posto.startswith('lato'):
            if piatta:
                pb_ = {'dietro_dx': b1 - (b1 - b0) * 0.22, 'dietro_sx': b1 - (b1 - b0) * 0.22,
                       'lato_dx': b0 + (b1 - b0) * 0.25, 'lato_sx': b0 + (b1 - b0) * 0.3}[posto]
            else:
                pb_ = b0 + hw * (1.1 if dx_ else 1.2)
            fr = _fascia(poly, 1, pb_ - hw, pb_ + hw) or (r0, r1)
            pr_ = fr[1] + gap + hw if dx_ else fr[0] - gap - hw
        else:
            pr_ = r1 + hw * 0.6 if dx_ else r0 - hw * 0.6
            fb = _fascia(poly, 0, pr_ - hw, pr_ + hw) or (b0, b1)
            pb_ = fb[1] + hw + 0.012
        pos = r * pr_ + b * pb_
        props.append([slug, posto, local, np.array([pos[0], pos[1], 0.0])])
    lo, hi = pts.min(0), pts.max(0)
    centro = (lo + hi) / 2
    dim = max(hi[2] - lo[2], hi[0] - lo[0], (hi[1] - lo[1]) * (1.0 if el > 40 else 0.6)) * 1.02
    fov = 2 * math.atan(18 / 100)
    fov_v = 2 * math.atan(math.tan(fov / 2) / (RX / RY))
    dist = (dim / 2) / math.tan(min(fov, fov_v) / 2) / riempi
    cam = Cam(centro, az, el, dist)
    inquadra(cam, pts, riempi, rx_)
    # sistema_oggetti
    tolti = []
    hull = _inviluppo([(c_[0], c_[1]) for c_ in cam.proj(pts)])

    def dentro(q, poly):
        n = len(poly)
        segno = None
        for i in range(n):
            a, b_ = poly[i], poly[(i + 1) % n]
            cr = (b_[0] - a[0]) * (q[1] - a[1]) - (b_[1] - a[1]) * (q[0] - a[0])
            if cr != 0:
                if segno is None:
                    segno = cr > 0
                elif (cr > 0) != segno:
                    return False
        return True

    def coperto(c):
        x0, x1, y0, y1 = c[:, 0].min(), c[:, 0].max(), c[:, 1].min(), c[:, 1].max()
        g = [(x0 + (x1 - x0) * (i + 0.5) / 8, y0 + (y1 - y0) * (j + 0.5) / 8) for i in range(8) for j in range(8)]
        return sum(dentro(q, hull) for q in g) / len(g)
    cen = r * (pr.min() + pr.max()) / 2 + b * (pb.min() + pb.max()) / 2
    for p in list(props):
        ok = False
        fuori_ = (1 if p[1].endswith('dx') else -1) * r
        lim = 0.04 if p[1].startswith('lato') else 0.3
        for _ in range(12):        # non deve coprire il libro: lo allontano di lato
            if coperto(cam.proj(p[2] + p[3])) <= lim:
                break
            p[3] = p[3] + fuori_ * 0.006
        for _ in range(12):
            w = p[2] + p[3]
            c = cam.proj(w)
            if c[:, 0].min() > 0.03 and c[:, 0].max() < 0.97 and c[:, 1].min() > 0.04 and c[:, 1].max() < 0.96:
                ok = True
                break
            prima = p[3].copy()
            dd = cen - p[3]
            dd[2] = 0
            p[3] = p[3] + dd * 0.12
            w = p[2] + p[3]
            m = 0.006
            if (w @ r).min() < r1 + m and (w @ r).max() > r0 - m and (w @ b).min() < b1 + m and (w @ b).max() > b0 - m:
                p[3] = prima
                p[2] = p[2] * 0.88
        if ok and coperto(cam.proj(p[2] + p[3])) > lim + 0.05:
            ok = False
        if not ok:
            props.remove(p)
            tolti.append(p[0])
    return cam, books, props, tolti


def disegna(cam, books, props, titolo, path):
    im = Image.new('RGB', (800, int(800 * RY / RX)), (235, 232, 226))
    dr = ImageDraw.Draw(im)
    Wp, Hp = im.size

    def P(c):
        return (c[0] * Wp, (1 - c[1]) * Hp)
    for bx in books:
        c = cam.proj(bx)
        for i, j in EDGES:
            dr.line([P(c[i]), P(c[j])], fill=(40, 60, 140), width=2)
    for slug, posto, local, pos in props:
        c = cam.proj(local + pos)
        for i, j in EDGES:
            dr.line([P(c[i]), P(c[j])], fill=(150, 90, 40), width=1)
        x0, y0 = P(c[c[:, 1].argmax()])
        dr.text((c[:, 0].min() * Wp, (1 - c[:, 1].max()) * Hp - 12), slug, fill=(120, 60, 20))
    dr.text((6, 4), titolo, fill=(0, 0, 0))
    im.save(path)


if __name__ == '__main__':
    import json
    moods = json.load(open(sys.argv[1]))
    casi = json.load(open(sys.argv[2]))
    for i, (mood, sc_, rig) in enumerate(casi):
        cam, books, props, tolti = scena(sc_, moods[mood], rig=rig)
        disegna(cam, books, props, '%s · %s%s  tolti: %s' % (mood, sc_, ' rigida' if rig else '', tolti),
                '/tmp/previs_%02d.png' % i)
        info = []
        for slug, posto, local, pos in props:
            w = local + pos
            c = cam.proj(w)
            info.append('%s %s alt %.0fmm larg %.0fmm' % (slug, posto, (w[:, 2].max()) * 1000,
                                                          (w.max(0) - w.min(0))[:2].max() * 1000))
        print(i, mood, sc_, '|', '; '.join(info), '| tolti', tolti)
