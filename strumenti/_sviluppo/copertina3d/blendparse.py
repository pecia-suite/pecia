"""Lettore minimo di file .blend (anche compressi zstd) senza Blender: oggetti, genitori, matrici, mesh e
posizioni dei vertici. Serve a studiare gli asset di Poly Haven (misure, varianti, orientamento)."""
import ctypes, struct, sys, os
import numpy as np

_z = ctypes.CDLL('libzstd.so.1')


class _InBuf(ctypes.Structure):
    _fields_ = [('src', ctypes.c_void_p), ('size', ctypes.c_size_t), ('pos', ctypes.c_size_t)]


class _OutBuf(ctypes.Structure):
    _fields_ = [('dst', ctypes.c_void_p), ('size', ctypes.c_size_t), ('pos', ctypes.c_size_t)]


_z.ZSTD_createDStream.restype = ctypes.c_void_p
_z.ZSTD_decompressStream.restype = ctypes.c_size_t
_z.ZSTD_decompressStream.argtypes = [ctypes.c_void_p, ctypes.POINTER(_OutBuf), ctypes.POINTER(_InBuf)]
_z.ZSTD_isError.argtypes = [ctypes.c_size_t]
_z.ZSTD_initDStream.argtypes = [ctypes.c_void_p]


def unzstd(data):
    ds = _z.ZSTD_createDStream()
    _z.ZSTD_initDStream(ds)
    src = ctypes.create_string_buffer(data, len(data))
    inb = _InBuf(ctypes.cast(src, ctypes.c_void_p), len(data), 0)
    out = bytearray()
    chunk = 1 << 22
    dst = ctypes.create_string_buffer(chunk)
    while inb.pos < inb.size:
        ob = _OutBuf(ctypes.cast(dst, ctypes.c_void_p), chunk, 0)
        r = _z.ZSTD_decompressStream(ds, ctypes.byref(ob), ctypes.byref(inb))
        if _z.ZSTD_isError(r):
            raise RuntimeError('zstd error')
        out += dst.raw[:ob.pos]
    # svuota
    while True:
        ob = _OutBuf(ctypes.cast(dst, ctypes.c_void_p), chunk, 0)
        r = _z.ZSTD_decompressStream(ds, ctypes.byref(ob), ctypes.byref(inb))
        out += dst.raw[:ob.pos]
        if ob.pos == 0:
            break
    return bytes(out)


def leggi(path):
    d = open(path, 'rb').read()
    if d[:4] == b'\x28\xb5\x2f\xfd':
        d = unzstd(d)
    elif d[:2] == b'\x1f\x8b':
        import gzip
        d = gzip.decompress(d)
    return Blend(d)


class Blend:
    def __init__(self, d):
        self.d = d
        assert d[:7] == b'BLENDER', d[:12]
        if d[7:8] in (b'-', b'_'):           # formato classico: BLENDER-v405
            self.ptr = 8 if d[7:8] == b'-' else 4
            self.version = d[9:12].decode()
            off = 12
            self.nuovo = False
        else:                                # formato 5.x: BLENDER17-01v0500
            hl = int(d[7:9])
            self.version = d[12:16].decode()
            self.ptr = 8
            off = hl
            self.nuovo = True
        self.blocks = []
        while off < len(d):
            if self.nuovo:
                code = d[off:off + 4]
                sdna, old, ln, nr = struct.unpack_from('<iQqq', d, off + 4)
                off += 32
            else:
                code = d[off:off + 4]
                ln, old, sdna, nr = struct.unpack_from('<iQii', d, off + 4)
                off += 24
            self.blocks.append((code, ln, old, sdna, nr, off))
            if code == b'ENDB':
                break
            off += ln
        self.byold = {b[2]: b for b in self.blocks}
        dna = [b for b in self.blocks if b[0] == b'DNA1'][0]
        self._sdna(dna[5])

    def _sdna(self, o):
        d = self.d
        assert d[o:o + 4] == b'SDNA'
        o0 = o
        al = lambda x: o0 + ((x - o0 + 3) & ~3)
        o += 4

        def tag(o, t):
            assert d[o:o + 4] == t, (d[o:o + 4], t)
            return o + 4

        o = tag(o, b'NAME')
        n = struct.unpack_from('<i', d, o)[0]
        o += 4
        names = []
        for _ in range(n):
            e = d.index(b'\0', o)
            names.append(d[o:e].decode())
            o = e + 1
        o = al(o)
        o = tag(o, b'TYPE')
        n = struct.unpack_from('<i', d, o)[0]
        o += 4
        types = []
        for _ in range(n):
            e = d.index(b'\0', o)
            types.append(d[o:e].decode())
            o = e + 1
        o = al(o)
        o = tag(o, b'TLEN')
        tlen = list(struct.unpack_from('<%dh' % n, d, o))
        o += 2 * n
        o = al(o)
        o = tag(o, b'STRC')
        ns = struct.unpack_from('<i', d, o)[0]
        o += 4
        self.structs = []
        for _ in range(ns):
            t, nf = struct.unpack_from('<hh', d, o)
            o += 4
            fields = []
            for _ in range(nf):
                ft, fn = struct.unpack_from('<hh', d, o)
                o += 4
                fields.append((types[ft], names[fn]))
            self.structs.append((types[t], fields))
        self.names, self.types, self.tlen = names, types, tlen
        self.sidx = {s[0]: i for i, s in enumerate(self.structs)}

    def _fsize(self, tname, fname):
        if fname.startswith('*') or fname.startswith('(*'):
            base = self.ptr
        else:
            base = self.tlen[self.types.index(tname)]
        n = 1
        import re
        for m in re.findall(r'\[(\d+)\]', fname):
            n *= int(m)
        return base * n

    def layout(self, sname):
        """{campo: (offset, tipo, nome completo)}"""
        out = {}
        off = 0
        for t, f in self.structs[self.sidx[sname]][1]:
            key = f.lstrip('*').split('[')[0].replace('(', '').replace(')', '').lstrip('*')
            out[key] = (off, t, f)
            off += self._fsize(t, f)
        return out

    def struct_of(self, block):
        return self.structs[block[3]][0]

    def get(self, block, sname, field, base=0):
        lay = self.layout(sname)
        off, t, f = lay[field]
        o = block[5] + base + off
        if f.startswith('*'):
            return struct.unpack_from('<Q', self.d, o)[0]
        if t == 'char':
            if '[' in f:
                e = self.d.index(b'\0', o)
                return self.d[o:e].decode('utf8', 'replace')
            return self.d[o]
        fmt = {'float': 'f', 'int': 'i', 'short': 'h', 'double': 'd', 'uint64_t': 'Q', 'int64_t': 'q'}.get(t)
        if fmt is None:
            return o            # struttura annidata: restituisce l'offset assoluto
        import re
        n = 1
        for m in re.findall(r'\[(\d+)\]', f):
            n *= int(m)
        v = struct.unpack_from('<%d%s' % (n, fmt), self.d, o)
        return v if n > 1 else v[0]

    def blocks_of(self, code):
        return [b for b in self.blocks if b[0].rstrip(b'\0') == code]


def info(path):
    b = leggi(path)
    lay_ob = b.layout('Object')
    mat_field = 'object_to_world' if 'object_to_world' in lay_ob else 'obmat'
    obs = {}
    for blk in b.blocks_of(b'OB'):
        idoff = b.layout('Object')['id'][0]
        name = b.get(blk, 'ID', 'name', base=idoff)[2:]
        typ = b.get(blk, 'Object', 'type')
        par = b.get(blk, 'Object', 'parent')
        data = b.get(blk, 'Object', 'data')
        loc = b.get(blk, 'Object', 'loc')
        rot = b.get(blk, 'Object', 'rot')
        size = b.get(blk, 'Object', 'scale') if 'scale' in lay_ob else b.get(blk, 'Object', 'size')
        quat = b.get(blk, 'Object', 'quat')
        rotmode = b.get(blk, 'Object', 'rotmode')
        pinv = np.array(b.get(blk, 'Object', 'parentinv')).reshape(4, 4).T
        obs[blk[2]] = dict(name=name, type=typ, parent=par, data=data, loc=loc, rot=rot, size=size, quat=quat,
                           rotmode=rotmode, pinv=pinv)
    for k, o in obs.items():
        o['parent_name'] = obs[o['parent']]['name'] if o['parent'] in obs else None

    def locale(o):
        x, y, z = o['rot']
        cx, sx, cy, sy, cz, sz = np.cos(x), np.sin(x), np.cos(y), np.sin(y), np.cos(z), np.sin(z)
        Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
        Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
        Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
        if o['rotmode'] == 0:
            w, a, bb, c = o['quat']
            R = np.array([[1 - 2 * (bb * bb + c * c), 2 * (a * bb - c * w), 2 * (a * c + bb * w)],
                          [2 * (a * bb + c * w), 1 - 2 * (a * a + c * c), 2 * (bb * c - a * w)],
                          [2 * (a * c - bb * w), 2 * (bb * c + a * w), 1 - 2 * (a * a + bb * bb)]])
        else:
            R = Rz @ Ry @ Rx
        M = np.eye(4)
        M[:3, :3] = R * np.array(o['size'])
        M[:3, 3] = o['loc']
        return M

    def mondo(o):
        M = locale(o)
        if o['parent'] in obs:
            M = mondo(obs[o['parent']]) @ o['pinv'] @ M
        return M
    for o in obs.values():
        o['mw'] = mondo(o)
    return b, obs


def mesh_verts(b, meptr):
    blk = b.byold.get(meptr)
    if blk is None:
        return None
    lay = b.layout('Mesh')
    n = None
    for key in ('verts_num', 'totvert'):
        if key in lay:
            n = b.get(blk, 'Mesh', key)
            break
    vdoff = lay['vert_data'][0] if 'vert_data' in lay else lay['vdata'][0]
    cl = b.layout('CustomData')
    layers_ptr = struct.unpack_from('<Q', b.d, blk[5] + vdoff + cl['layers'][0])[0]
    totlayer = struct.unpack_from('<i', b.d, blk[5] + vdoff + cl['totlayer'][0])[0]
    lb = b.byold.get(layers_ptr)
    if lb is None:
        return None
    L = b.layout('CustomDataLayer')
    size = b.tlen[b.types.index('CustomDataLayer')]
    for i in range(totlayer):
        base = lb[5] + i * size
        typ = struct.unpack_from('<i', b.d, base + L['type'][0])[0]
        if typ == 0:                         # file vecchi (3.x): MVert {co[3], ...}
            dptr = struct.unpack_from('<Q', b.d, base + L['data'][0])[0]
            db = b.byold.get(dptr)
            if db is not None and db[4] >= n:
                stride = db[1] // db[4]
                raw = np.frombuffer(b.d, dtype=np.uint8, count=stride * n, offset=db[5]).reshape(n, stride)
                return raw[:, :12].copy().view('<f4').reshape(n, 3)
        nm_off = base + L['name'][0]
        e = b.d.index(b'\0', nm_off)
        nm = b.d[nm_off:e].decode()
        dptr = struct.unpack_from('<Q', b.d, base + L['data'][0])[0]
        if nm == 'position':
            db = b.byold.get(dptr)
            if db is None:
                continue
            arr = np.frombuffer(b.d, dtype='<f4', count=n * 3, offset=db[5]).reshape(n, 3)
            return arr
    return None


if __name__ == '__main__':
    for p in sys.argv[1:]:
        b, obs = info(p)
        print('==', os.path.basename(p), 'v', b.version, 'oggetti', len(obs))
        for o in obs.values():
            r = '  %-32s t=%-3d gen=%-20s' % (o['name'][:32], o['type'], (o['parent_name'] or '-')[:20])
            if o['type'] == 1:
                v = mesh_verts(b, o['data'])
                if v is not None and o['mw'] is not None:
                    w = (np.c_[v, np.ones(len(v))] @ o['mw'].T)[:, :3]
                    lo, hi = w.min(0), w.max(0)
                    r += ' n=%7d  mm x[%6.0f %6.0f] y[%6.0f %6.0f] z[%6.0f %6.0f]' % (
                        len(v), lo[0] * 1000, hi[0] * 1000, lo[1] * 1000, hi[1] * 1000, lo[2] * 1000, hi[2] * 1000)
            print(r)
