import json, struct, io, base64, sys
import numpy as np
from PIL import Image
SRC, OUT = sys.argv[1], sys.argv[2]
blob = bytearray()
def put(a):
    while len(blob) % 4: blob.append(0)
    off = len(blob); blob.extend(a.tobytes()); return [off, int(a.size)]
def load(n):
    b = open(f'{SRC}/Art/{n}.glb', 'rb').read(); L = struct.unpack('<I', b[12:16])[0]
    return json.loads(b[20:20+L]), b[28+L:]
def acc(j, bn, i):
    a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]
    t = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}[a['componentType']]
    k = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
    off = v.get('byteOffset', 0) + a.get('byteOffset', 0); st = v.get('byteStride', 0)
    size = np.dtype(t).itemsize * k
    if st and st != size:
        return np.stack([np.frombuffer(bn, t, k, off + n*st) for n in range(a['count'])])
    return np.frombuffer(bn, t, a['count']*k, off).reshape(a['count'], k)
def srgb(c): return [round(float(1.055*x**(1/2.4)-.055 if x > .0031308 else 12.92*x), 3) for x in c[:3]]
textures = []
def tex(j, bn, ti, size, alpha=False):
    im = j['images'][j['textures'][ti]['source']]; v = j['bufferViews'][im['bufferView']]
    img = Image.open(io.BytesIO(bn[v.get('byteOffset', 0):v.get('byteOffset', 0)+v['byteLength']]))
    img.thumbnail((size, size), Image.LANCZOS); f = io.BytesIO()
    if alpha: img.convert('RGBA').save(f, 'PNG', optimize=True); m = 'png'
    else: img.convert('RGB').save(f, 'JPEG', quality=80); m = 'jpeg'
    textures.append(f'data:image/{m};base64,' + base64.b64encode(f.getvalue()).decode()); return len(textures)-1
def cluster(P, UV, I, cell):
    key = np.round(P/cell).astype(np.int64)
    if UV is not None: key = np.concatenate([key, np.round(UV*512).astype(np.int64)], 1)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    I = inv.ravel()[I].reshape(-1, 3)
    I = I[(I[:, 0] != I[:, 1]) & (I[:, 1] != I[:, 2]) & (I[:, 0] != I[:, 2])]
    used, I = np.unique(I, return_inverse=True)
    P = P[first][used]; UV = None if UV is None else UV[first][used]
    return P, UV, I.ravel()
def mesh(n, cell, texsize=256):
    j, bn = load(n); out = []; tcache = {}
    for p in j['meshes'][0]['primitives']:
        m = j['materials'][p['material']]; pbr = m.get('pbrMetallicRoughness', {})
        P = acc(j, bn, p['attributes']['POSITION']).astype(np.float64)
        I = acc(j, bn, p['indices']).ravel().astype(np.int64) if 'indices' in p else np.arange(len(P))
        t = pbr.get('baseColorTexture'); alpha = m.get('alphaMode', 'OPAQUE') != 'OPAQUE'
        UV = acc(j, bn, p['attributes']['TEXCOORD_0']).astype(np.float64) if t else None
        P, UV, I = cluster(P, UV, I, cell)
        if not len(I): continue
        lo = P.min(0); sc = np.maximum(P.max(0)-lo, 1e-6)/65535
        e = {'c': srgb(pbr.get('baseColorFactor', [1, 1, 1])), 'lo': [round(float(x), 4) for x in lo], 'sc': [float(x) for x in sc],
             'p': put(np.round((P-lo)/sc).astype(np.uint16)), 'i': put(I.astype(np.uint16 if len(P) < 65536 else np.uint32)), 'w': 2 if len(P) < 65536 else 4}
        if t:
            if t['index'] not in tcache: tcache[t['index']] = tex(j, bn, t['index'], texsize, alpha)
            e['t'] = tcache[t['index']]; e['uv'] = put(UV.astype(np.float32))
            if alpha: e['a'] = 1
        out.append(e)
    return out

data = json.load(open(f'{SRC}/game_data.json'))
meshes = {g['mesh']: mesh(g['mesh'], .005) for g in data['guns']}
for n, c, s in [('SM_Soldier_Guard', .014, 256), ('SM_Soldier_Tarn', .014, 256), ('SM_Structures', .02, 256), ('SM_Water', .01, 64),
                ('SM_TreeTrunk', .16, 64), ('SM_TreeLeaves', .02, 256), ('SM_Rock0', .22, 64), ('SM_Rock1', .22, 64), ('SM_Rock2', .22, 64), ('SM_Grass', .01, 128)]:
    meshes[n] = mesh(n, c, s)
# terrain: a regular grid, so only the heights are needed
j, bn = load('SM_Terrain'); p = j['meshes'][0]['primitives'][0]
P = acc(j, bn, p['attributes']['POSITION']); UV = acc(j, bn, p['attributes']['TEXCOORD_0'])
xs = np.unique(P[:, 0].round(2)); zs = np.unique(P[:, 2].round(2)); N = len(xs)
assert len(zs) == N and N*N == len(np.unique(P[:, [0, 2]].round(2), axis=0)), (len(xs), len(zs), len(P))
H = np.zeros((N, N)); ix = np.searchsorted(xs, P[:, 0].round(2)); iz = np.searchsorted(zs, P[:, 2].round(2)); H[iz, ix] = P[:, 1]
a, b = np.argmin(P[:, 0]+P[:, 2]), np.argmax(P[:, 0]+P[:, 2])
terrain = {'n': N, 'half': float(xs[-1]), 'min': float(H.min()), 'step': float((H.max()-H.min())/65535),
           'h': put(np.round((H-H.min())/((H.max()-H.min())/65535)).astype(np.uint16)),
           'uv0': [float(x) for x in UV[a]], 'uv1': [float(x) for x in UV[b]], 't': tex(j, bn, j['materials'][0]['pbrMetallicRoughness']['baseColorTexture']['index'], 2048)}
def rnd(v, d=2): return [[round(float(x), d) for x in r] for r in v]
kit = {'meshes': meshes, 'tex': textures, 'terrain': terrain, 'trees': rnd(data['trees']), 'rocks': rnd(data['rocks']), 'grass': rnd(data['grass']),
       'arenas': data['arenas'], 'guns': data['guns']}
kit['bin'] = base64.b64encode(bytes(blob)).decode()
open(OUT, 'w').write('window.KIT=' + json.dumps(kit, separators=(',', ':')) + ';\n')
print('uv corners', UV[a], UV[b], P[a], P[b], 'bin', len(blob), 'tex', sum(map(len, textures)))
