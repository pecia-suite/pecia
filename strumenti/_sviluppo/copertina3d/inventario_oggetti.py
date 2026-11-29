# Inventario degli elementi in «Oggetti»: per ogni .blend gli oggetti che contiene, con genitori, misure,
# vertici, modificatori e pezzi staccati. Serve a regolare misure, varianti e pose degli elementi naturali.
# Uso: Blender -b --factory-startup --python inventario_oggetti.py -- <cartella risorse> <file di uscita>
import bpy, bmesh, glob, os, sys
from mathutils import Vector

a = sys.argv[sys.argv.index('--') + 1:]
ris, uscita = a[0], a[1]
righe = []
for f in sorted(glob.glob(os.path.join(ris, 'Oggetti', '**', '*.blend'), recursive=True)):
    if not os.path.isfile(f):
        continue
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    try:
        with bpy.data.libraries.load(f, link=False) as (src, dst):
            dst.objects = list(src.objects)
    except Exception as e:
        righe.append('%s  ERRORE %s' % (os.path.basename(f), e))
        continue
    obs = [o for o in dst.objects if o is not None]
    for o in obs:
        bpy.context.collection.objects.link(o)
    bpy.context.view_layer.update()
    righe.append('== %s  (%d oggetti)' % (os.path.basename(f), len(obs)))
    for o in obs:
        r = '   %-34s %-6s genitore=%-24s' % (o.name[:34], o.type, (o.parent.name if o.parent else '-')[:24])
        if o.type == 'MESH':
            pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
            d = [max(p[k] for p in pts) - min(p[k] for p in pts) for k in range(3)]
            r += ' misure mm %5.0f %5.0f %5.0f  base z %6.0f  vertici %d' % (
                d[0] * 1000, d[1] * 1000, d[2] * 1000, min(p.z for p in pts) * 1000, len(o.data.vertices))
            if o.modifiers:
                r += '  mod: ' + ','.join(m.type for m in o.modifiers)
            if len(o.data.vertices) < 400000:
                bm = bmesh.new()
                bm.from_mesh(o.data)
                visti = [False] * len(bm.verts)
                n = 0
                bm.verts.ensure_lookup_table()
                for v in bm.verts:
                    if visti[v.index]:
                        continue
                    n += 1
                    pila = [v]
                    visti[v.index] = True
                    while pila:
                        x = pila.pop()
                        for e in x.link_edges:
                            y = e.other_vert(x)
                            if not visti[y.index]:
                                visti[y.index] = True
                                pila.append(y)
                bm.free()
                r += '  pezzi %d' % n
        righe.append(r)
open(uscita, 'w').write('\n'.join(righe) + '\n')
print('inventario scritto:', uscita)
