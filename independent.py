"""Independent recount using station/time keys. No imports from evaluation."""
import csv
import sqlite3
from datetime import datetime, timedelta
from itertools import product
import numpy as np
from source import save, require, read


def possible(a,b,c,same):
    def states(v):
        return [0,1] if v<0 else [int(v>0)]
    vals = [x*(y-z) for x,y,z in product(states(a),states(b),states(c)) if not same or y==z]
    return min(vals),max(vals)


def independent_interval(days,span):
    n = len(days)
    rng = np.random.Generator(np.random.PCG64(20261215))
    draws = rng.integers(n,size=(10000,-(-n//span)))
    total = np.zeros((10000,4),dtype='i8')
    for day in range(n):
        total += days[(draws[:,day//span]+day%span)%n]
    if np.any(total[:,[0,2]]==0):
        return None
    samples = [total[:,1]*1000/total[:,0],total[:,3]/total[:,2]/1000]
    return np.percentile(samples,[2.5,97.5],axis=1).T.tolist()


def verify(args,months):
    summary = read(args.results/'summary.json')['base']
    conn = sqlite3.connect((args.source/'archive.db').resolve().as_uri()+'?mode=ro', uri=True)
    total = [0]*7
    lows = highs = rows = 0
    with (args.results/'daily.csv').open(encoding='utf-8') as f:
        daily = {r[0]:list(map(int,r[1:])) for r in list(csv.reader(f))[1:]}
    sums = {d:[0]*4 for d in daily}
    with (args.results/'paired.csv').open(encoding='utf-8') as f:
        reader = csv.reader(f)
        next(reader)
        for m in months:
            prefix = f'2025-{m:02}'
            sql = "SELECT t,i,status FROM obs WHERE t>=? AND t<? AND substr(t,15,2) IN ('15','20','45','50')"
            lookup = {(t,i):s for t,i,s in conn.execute(sql,(prefix,prefix+'~'))}
            with np.load(args.choices/f'base-{m}.npz') as raw:
                c = dict(raw)
            first = c['first'].tolist()
            end = first[1:]+[len(c['b'])]
            tt = c['times'].astype(str)[c['k'][c['first']]].tolist()
            origins = c['a'][c['first']].tolist()
            ids = c['b'].tolist()
            dist = np.rint(c['d']*1000).astype(int).tolist()
            indices = c['indices'].T.tolist()
            scores = c['score'].T.tolist()
            cache = {}
            for t,a,start,stop,picks in zip(tt,origins,first,end,indices,strict=True):
                if t not in cache:
                    dt = datetime.fromisoformat(t)
                    cache[t] = [str(dt+timedelta(minutes=i)) for i in (15,20)]
                p,q = cache[t]
                A = lookup.get((p,a),-1)
                B = [lookup.get((q,i),-1) for i in ids[start:stop]]
                for j,pick in enumerate(picks):
                    ref = min(range(start,stop),key=lambda i: (
                        -scores[i][j] if j==1 else scores[i][j],dist[i],ids[i]))
                    require(pick==ref,'Wrong candidate order')
                selected = [ids[i] for i in picks]
                b = [B[i-start] for i in picks]
                ok = min(A,*B)>=0
                low,high = possible(A,b[3],b[4],picks[3]==picks[4])
                lows += low
                highs += high
                rows += 1
                y = [int(ok and A>0 and x>0) for x in b]
                net = y[3]-y[4]
                r = next(reader)
                require(r[:2]==[t,str(a)] and int(r[2] or -1)==A and
                        list(map(int,r[3:6]))==[int(ok),low,high] and
                        list(map(int,r[6].split('|')))==ids[start:stop] and
                        [int(v or -1) for v in r[7].split('|')]==B and
                        list(map(int,r[8:15]))==selected and r[15]==(str(net) if ok else ''),
                        f'Row mismatch {t} {a}')
                day = sums[t[:10]]
                if ok:
                    day[0] += 1
                    day[1] += net
                    if A:
                        day[2] += 1
                        day[3] += dist[picks[4]]-dist[picks[3]]
                    for j,v in enumerate(y):
                        total[j] += v
        require(next(reader,None) is None,'Extra pair')
    conn.close()
    require(sums==daily and total==summary['counts'] and rows==summary['eligible'],'Recount mismatch')
    values = np.array(list(sums.values()))
    require(np.allclose(summary['bounds'], [1000*lows/rows,1000*highs/rows],rtol=0,atol=1e-8),
            'Bounds mismatch')
    for n in (1,7,14):
        result = independent_interval(values,n)
        ref = summary['intervals'][str(n)]
        require((ref is None and result is None) or np.allclose(result,ref,rtol=0,atol=1e-8),
                'Block mismatch')
    save(args.out/'verification.json',dict(rows=rows,counts=total,days=len(sums),
         check='base: keys, observations, ranks, bounds, counts, days and 1/7/14-day intervals'))
