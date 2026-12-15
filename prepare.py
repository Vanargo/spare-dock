"""SD-01 scenario construction. No outcomes in the candidate selection API."""
from datetime import date, timedelta
from math import asin, sin, cos, sqrt, radians, atan2, dist, hypot
import sqlite3

import numpy as np

from source import compare, read, registry, require, save, sha, REG

YEAR = date(2025, 1, 1)
DAYS = [YEAR + timedelta(days=k) for k in range(365)]
SKIP = {date(2025, 3, 30), date(2025, 10, 26)}
R = 6371000
VARIANTS = {
    'base': {}, 'near': dict(radius=300), 'two': dict(limit=2),
    'early': dict(offset=10), 'late': dict(offset=20),
    'omit': dict(omit=True), 'suspect': dict(clean=True),
    'open': dict(open_only=True), 'weak': dict(C=10.), 'strong': dict(C=.1)
}


def distance(a, b):
    p, q = map(radians, a)
    x, y = map(radians, b)
    h = sin((x-p)/2)**2 + cos(p)*cos(x)*sin((y-q)/2)**2
    raw = 2*R*asin(sqrt(min(1., max(0., h))))
    # Separate vector calculation for every station pair (V3).
    u, v, w = cos(p)*cos(q), cos(p)*sin(q), sin(p)
    i, j, k = cos(x)*cos(y), cos(x)*sin(y), sin(x)
    other = R*atan2(hypot(v*k-w*j, w*i-u*k, u*j-v*i), u*i+v*j+w*k)
    require(abs(raw-other) <= .001 and round(raw, 3) == round(other, 3),
            f"Distance mismatch {raw} / {other}")
    return round(raw, 3)


def gather(db, month):
    # Rows are mapped to the 32 daily decision times and their four future offsets.
    prefix = f'2025-{month:02}'
    sql = "SELECT DISTINCT i,lat,lon FROM obs WHERE t>=? AND t<? ORDER BY i"
    places = db.execute(sql, (prefix, prefix+'~')).fetchall()
    ids = np.array([s[0] for s in places], dtype='i4')
    coords = [s[1:] for s in places]
    matrix = np.array([[distance(p, q) for q in coords] for p in coords])
    lookup = {int(i): j for j, i in enumerate(ids)}
    days = [d for d in DAYS if d.month == month and d not in SKIP]
    times = [f'{d} {m//60:02}:{m%60:02}:00' for d in days for m in range(360, 1320, 30)]
    slots = {t[:14]+f'{int(t[14:16])+delta:02}:00': (k, h)
             for k, t in enumerate(times) for h, delta in enumerate([0,10,15,20,25])}
    shape = (len(times), len(ids))
    status = np.full((5,*shape), -1, dtype='i1')
    bad = np.zeros_like(status, dtype=bool)
    docks, cap = np.zeros((2,*shape), dtype='i4')
    sql = 'SELECT t,i,d,c,status,bad FROM obs WHERE t>=? AND t<?'
    for t, i, d, c, s, flag in db.execute(sql, (prefix, prefix+'~')):
        if t in slots:
            k, h = slots[t]
            j = lookup[i]
            status[h,k,j], bad[h,k,j] = s, flag
            if h == 0:
                docks[k,j], cap[k,j] = d, c
    return dict(times=np.array(times, dtype='S19'), ids=ids, matrix=matrix, docks=docks,
                cap=cap, status=status, bad=bad)


def select(now, matrix, radius=600, limit=3):
    # IDs are sorted numerically. Stable ordering preserves the tie rule.
    groups = []
    for a, distances in enumerate(matrix):
        order = np.argsort(distances, kind='stable')
        pool = order[(order != a) & (distances[order] <= radius)]
        if len(pool) < 2:
            continue
        usable = now[:,pool] & now[:,a,None]
        k = np.flatnonzero(usable.sum(1) >= 2)
        r, j = np.nonzero(usable[k] & (np.cumsum(usable[k], axis=1) <= limit))
        groups.append(np.column_stack((k[r], np.full(len(j), a), pool[j])))
    if not groups:
        return np.empty((3,0), dtype=int)
    rows = np.concatenate(groups)
    return rows[np.lexsort((rows[:,1], rows[:,0]))].T


def starts(k, a):
    return np.flatnonzero(np.r_[True, (k[1:] != k[:-1]) | (a[1:] != a[:-1])]) if len(k) else np.array([], int)


def candidates(g, config):
    now = g['current'] == 0
    if config.get('clean'):
        now &= ~g['suspect']
    k, a, b = select(now, g['matrix'], config.get('radius',600), config.get('limit',3))
    first = starts(k, a)
    x = dict(k=k.astype('i4'), a=g['ids'][a], b=g['ids'][b], d=g['matrix'][a,b],
             da=g['docks'][k,a], ca=g['cap'][k,a], db=g['docks'][k,b], cb=g['cap'][k,b])
    return x, first, int(now.sum())


def scenarios(g, config):
    status = g['status'].copy()
    if config.get('clean'):
        status[g['bad']] = -1
    x, first, origins = candidates(dict(g, current=status[0], suspect=status[0]<0), config)
    k = x['k']
    a, b = (np.searchsorted(g['ids'],x[n]) for n in ('a','b'))
    h = config.get('offset',15)//5 - 1
    if config.get('open_only'):
        status[status == 2] = -1
    A, B = status[h,k,a], status[h+1,k,b]
    full = np.logical_and.reduceat((A >= 0) & (B >= 0), first)
    info = dict(origins=origins, eligible=len(first), complete=int(full.sum()),
                days_complete=len(np.unique(k[first[full]]//32)))
    return x, (A, B, full, first), info


def ready(folder, files):
    require(not (folder/'INCOMPLETE').exists(), 'Unfinished input')
    manifest = read(folder/'manifest.json')
    manifest = manifest.get('files',manifest)
    for p in files:
        require(sha(p) == manifest[p.name], f'Changed input {p.name}')


def prepare(src, out):
    ready(src, [src/'archive.db', src/'audit.json', REG])
    db = sqlite3.connect((src/'archive.db').resolve().as_uri()+'?mode=ro', uri=True)
    profile = []
    for r in registry():
        m = int(r['month'])
        g = gather(db, m)
        _, (A, B, full, first), info = scenarios(g, {})
        if m <= 6:
            info['training_primary_failures'] = int((A[first[full]] > 0).sum())
            mask = np.repeat(full, np.diff(np.r_[first, len(A)]))
            info['training_pair_failures'] = int((mask & (A > 0) & (B > 0)).sum())
        compare(info, r)
        np.savez(out/f'{m}.npz', **g)
        only_now = {k:v for k,v in g.items() if k not in ('status','bad')}
        np.savez(out/f'now-{m}.npz', **only_now,current=g['status'][0],suspect=g['bad'][0])
        profile.append(dict(month=m, **info))
        print(m, info, flush=True)
    db.close()
    save(out/'profile.json', profile)
    save(out/'manifest.json', {p.name:sha(p) for p in [*out.glob('*.npz'),REG,src/'audit.json',src/'archive.db']})
