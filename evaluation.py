"""Evaluate sealed decisions. See docs/experiment-protocol.md §§ 13–54."""
import csv
from datetime import date
import numpy as np
from source import save, require
from prepare import VARIANTS, DAYS, scenarios
from models import METHODS


def bounds(A, b, c, same):
    # For distinct backups enumerate completions of the three binary variables.
    low, high = np.ones(len(A),int), -np.ones(len(A),int)
    for a0 in (0,1):
        for b0 in (0,1):
            for c0 in (0,1):
                y = np.where(A<0,a0,A>0)*(np.where(b<0,b0,b>0)-np.where(c<0,c0,c>0))
                low, high = np.minimum(low,y), np.maximum(high,y)
    low[same] = high[same] = 0
    return low, high


def month_data(g, choice, cfg):
    x, (A,B,full,first), info = scenarios(g,cfg)
    require(all(np.array_equal(v, choice[n]) for n,v in x.items()), 'Scenario drift')
    idx = choice['indices']
    ids, dist = x['b'][idx], x['d'][idx]
    A = A[first]
    obs = B[idx]
    low, high = bounds(A,obs[3],obs[4],ids[3]==ids[4])
    t = g['times'][x['k'][first]]
    lengths = np.diff(np.r_[first,len(B)])
    all_b = np.full((len(first),3),-2,dtype='i1')
    all_ids = np.zeros_like(all_b,dtype='i4')
    row = np.repeat(np.arange(len(first)),lengths)
    pos = np.arange(len(B))-first[row]
    all_b[row,pos], all_ids[row,pos] = B,x['b']
    return dict(t=t,a=x['a'][first],A=A,full=full,low=low,high=high,ids=ids.T,dist=dist.T,
                B=obs.T,all_b=all_b,all_ids=all_ids,count=lengths)


def summary(z, mask=slice(None)):
    a, ok, B, ids, d, low, high = (z[k][mask] for k in ('A','full','B','ids','dist','low','high'))
    fail = ok & (a>0)
    y = (B>0) & fail[:,None]
    n, f = int(ok.sum()), int(fail.sum())
    counts = y.sum(0)
    same = ids[:,3]==ids[:,4]
    def per(x,den):
        return (x/den).tolist() if den else None
    return dict(eligible=len(ok),complete=n,primary=f,counts=counts.tolist(),
                identical=int((same&ok).sum()), same_all=int(same.sum()),
                wins5=int((y[:,3]&~y[:,4]).sum()),wins4=int((~y[:,3]&y[:,4]).sum()),
                rate=per(counts*1000,n),conditional=per(counts,f),metres=per(d[fail].sum(0),f),
                weighted=per(d[fail].sum(0),n),delta=float(1000*(counts[3]-counts[4])/n) if n else None,
                bounds=per(np.array([low.sum(),high.sum()])*1000,len(ok)),
                primary_closed=int((ok & (a==2)).sum()),
                backup_closed=((B==2)&fail[:,None]).sum(0).tolist())


def daily(z, dates):
    indices = np.searchsorted(np.array(dates,dtype='datetime64[D]'),z['t'].astype('datetime64[D]'))
    fail = (z['A']>0)&z['full']
    delta = (z['B'][:,3]>0).astype(int)-(z['B'][:,4]>0)
    gap = np.rint(1000*(z['dist'][:,4]-z['dist'][:,3])).astype('i8')
    return np.column_stack([np.bincount(indices,weights=w,minlength=len(dates)).astype('i8')
                            for w in (z['full'], fail*delta, fail, fail*gap)])


def blocks(days, length):
    n = len(days)
    rng = np.random.Generator(np.random.PCG64(20261215))
    starts = rng.integers(0,n,(10000,(n+length-1)//length),dtype=np.int64)
    index = (starts[:,:,None] + np.arange(length)).reshape(10000,-1)[:,:n]%n
    count, delta, failures, gap = days[index].sum(1).T
    if not (count.all() and failures.all()):
        return None
    return np.quantile([1000*delta/count,gap/(1000*failures)],[.025,.975],
                       axis=1,method='linear').T.tolist()


def verdict(intervals, s):
    if intervals is None or s['wins4']+s['wins5']==0 or not s['primary']:
        return 'unavailable'
    lo, hi = intervals[0]
    return 'M5' if lo>0 else 'M4' if hi<0 else 'inconclusive'


def analyse(z, dates):
    s = summary(z)
    days = daily(z,dates)
    s['intervals'] = {str(n):blocks(days,n) for n in (1,7,14)}
    outcomes = [verdict(v,s) for v in s['intervals'].values()]
    s['decision'] = outcomes[1]
    s['sensitive'] = len(set(outcomes))>1
    months = z['t'].astype('datetime64[M]').astype(str)
    s['monthly'] = {m:summary(z,months==m) for m in sorted(set(months.tolist()))}
    s['without'] = {m:summary(z,months!=m)['delta'] for m in s['monthly'] if len(s['monthly'])>1}
    vals = [v for v in [*(p['delta'] for p in s['monthly'].values()),*s['without'].values()] if v is not None]
    s['mixed'] = bool(vals and min(vals)<0<max(vals))
    s['dominated'] = [METHODS[i] for i in range(3) if s['primary'] and
                      s['counts'][i]<=s['counts'][4] and s['metres'][i]<=s['metres'][4]]
    ci = s['intervals']['7']
    s['recommend'] = {str(h):bool(s['decision']=='M5' and not (s['sensitive'] or s['mixed']
                        or s['dominated']) and ci[0][0]>h and ci[1][1]<=0) for h in range(3)}
    s['weeks'] = [days[i:i+7].sum(0).tolist() for i in range(0,len(days),7)]
    return s,days


def tables(z, out, dates, days):
    with (out/'daily.csv').open('x',encoding='utf-8',newline='') as f:
        w = csv.writer(f)
        w.writerow(['date','complete','net','failures','gap_mm'])
        w.writerows([d,*row] for d,row in zip(dates,days.tolist()))
    with (out/'paired.csv').open('x',encoding='utf-8',newline='') as f:
        w = csv.writer(f)
        w.writerow(['t','a','A','complete','low','high','candidates','statuses',*METHODS,'net','reason'])
        def status(x):
            return '' if x<0 else str(x)
        for t,a,A,ok,l,h,ids,bs,choices,B in zip(z['t'].astype(str).tolist(),
               *(z[n].tolist() for n in ('a','A','full','low','high','all_ids','all_b','ids','B'))):
            w.writerow([t,a,status(A),int(ok),l,h,'|'.join(str(i) for i,b in zip(ids,bs) if b!=-2),
                        '|'.join(status(b) for b in bs if b!=-2),*choices,
                        int(A>0)*((B[3]>0)-(B[4]>0)) if ok else '',
                        '' if ok else 'missing observation'])
    hours = z['t'].astype('datetime64[h]').astype(int)%24
    weekends = (z['t'].astype('datetime64[D]').astype(int)+3)%7>=5
    cuts = {}
    for key,v in [('hour',hours),('weekend',weekends),('candidates',z['count']),
                  ('station',z['a']),('closed',z['A']==2)]:
        cuts[key] = {str(k):summary(z,v==k) for k in np.unique(v)}
    save(out/'groups.json',cuts)


def evaluate(args, months):
    result = {}
    origins_by = {}
    for month in months:
        with np.load(args.prepared/f'{month}.npz') as raw:
            k, a = np.nonzero(raw['status'][0]==0)
            for label, groups in [('hour',k%32//2+6),('station',raw['ids'][a]),('month',np.full(len(k),month))]:
                dest = origins_by.setdefault(label,{})
                for group,n in zip(*np.unique(groups,return_counts=True)):
                    dest[str(group)] = int(n)+dest.get(str(group),0)
    save(args.out/'origins.json',origins_by)
    for name,cfg in VARIANTS.items():
        subset = [m for m in months if not(m==8 and name=='omit')]
        dates = [d for d in DAYS if d.month in subset]
        chunks = []
        origins = 0
        for m in subset:
            with np.load(args.prepared/f'{m}.npz') as raw, np.load(args.choices/f'{name}-{m}.npz') as choices:
                chunks.append(month_data(dict(raw),dict(choices),cfg))
                origins += int(choices['origins'])
        z = {k:np.concatenate([chunk[k] for chunk in chunks]) for k in chunks[0]}
        s,days = analyse(z,dates)
        s['origins'] = origins
        result[name] = s
        if name=='base':
            tables(z,args.out,dates,days)
        print(name, s['complete'], s['decision'], s['delta'], flush=True)
    save(args.out/'summary.json',result)
