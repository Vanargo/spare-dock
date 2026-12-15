"""Generate one self-contained bilingual HTML artifact from verified choices."""
import csv
import json
from datetime import date
from pathlib import Path
import numpy as np

from source import ROOT, HEADER, read, registry, require, validate
from prepare import scenarios, SKIP


def embedded(obj):
    s = json.dumps(obj,ensure_ascii=False,allow_nan=False,separators=(',',':'))
    return s.replace('&',r'\u0026').replace('<',r'\u003c').replace('>',r'\u003e')


def examples(folder):
    picks = {}
    with (folder/'paired.csv').open(encoding='utf-8') as f:
        for r in csv.DictReader(f):
            picks.setdefault(r['net'] or '?',[r['t'],int(r['a'])])
    return picks


def day_pack(args, day, trained):
    month = int(day[5:7])
    reg = registry()[month-1]
    path = args.data/reg['url'].split('/')[-1]
    validate(path,reg)
    records = {}
    with path.open(encoding='utf-8-sig',newline='') as f:
        reader = csv.reader(f)
        next(reader)
        for n,r in enumerate(reader,1):
            if r[1][:10]==day and '06:00'<=r[1][11:16]<'22:00' and r[1][14:16] in ('00','15','20','30','45','50'):
                records[r[1][11:16]+'/'+str(int(r[2]))] = [n,r]
    with np.load(args.prepared/f'{month}.npz') as raw:
        g = dict(raw)
    if trained:
        x, (_,_,_,first), _ = scenarios(g,{})
        c = dict(**x, first=first,times=g['times'])
    else:
        with np.load(args.choices/f'base-{month}.npz') as raw:
            c = dict(raw)
    rows = {}
    for j in np.flatnonzero(np.char.startswith(c['times'][c['k'][c['first']]],day.encode())):
        start = c['first'][j]
        end = c['first'][j+1] if j+1<len(c['first']) else len(c['a'])
        t = c['times'][c['k'][start]].decode()[11:16]
        a = int(c['a'][start])
        ids = c['b'][start:end].tolist()
        scores = c['raw'][:5,start:end].T.tolist() if not trained else []
        picks = c['b'][c['indices'][:5,j]].tolist() if not trained else []
        rows.setdefault(t,{})[a] = [ids,c['d'][start:end].tolist(),scores,picks]
    # Include available origins with zero/one candidate and a clear no-choice state.
    for k,t in enumerate(g['times'].astype(str)):
        if t[:10]==day:
            for a in g['ids'][g['status'][0,k]==0].tolist():
                rows.setdefault(t[11:16],{}).setdefault(a,[[],[],[],[]])
    return dict(rows=rows, records=records, training=trained, file=path.name, url=reg['url'],
                obtained=read(args.source/'audit.json')[month-1]['obtained'],sha256=reg['sha256'])


def export(args, months):
    picks = examples(args.results)
    if args.date:
        d = date.fromisoformat(args.date)
        require(d.year==2025 and (d.month<=6 or d.month in months),
                'Use the matching development or final run for this date')
        dates = [args.date]
        picks = {}
    else:
        dates = sorted({t[:10] for t,a in picks.values()})
    obj = dict(header=HEADER,picks=picks, custom=bool(args.date),final=args.final,
               days={day:day_pack(args,day,int(day[5:7])<=6) for day in dates},
               excluded=[d.isoformat() for d in SKIP if d.isoformat() in dates],
               source='Dublin City Council · Dublinbikes API DCC · CC BY 4.0',
               license='https://creativecommons.org/licenses/by/4.0/',
               link='https://data.smartdublin.ie/dataset/dublinbikes-api',
               changes='SD-01.1 · selected records, calculated distances, rankings and outcomes')
    template = (ROOT/'viewer.html').read_text(encoding='utf-8')
    (args.out/'spare-dock.html').write_text(template.replace('/*PACK*/',embedded(obj)),encoding='utf-8')
