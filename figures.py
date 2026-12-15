"""Generate a small trace for each discordant outcome and an interval plot."""
from datetime import datetime,timedelta
from pathlib import Path
import csv
import sqlite3
import sys
from source import read, require, REG, registry, validate

NOTES = 'Dublin City Council · Dublinbikes API DCC · Sep–Dec 2025 · retrieved 2026-12-15 · SD-01.1 · CC BY 4.0'


def traces(base,out,data):
    db = sqlite3.connect((base/'input/archive.db').resolve().as_uri()+'?mode=ro',uri=True)
    records = []
    with (base/'final/results/paired.csv').open(encoding='utf-8') as f:
        for i,row in enumerate(csv.DictReader(f),2):
            if row['net'] not in ('1','-1'):
                continue
            t = datetime.fromisoformat(row['t'])
            reg = registry()[t.month-1]
            for label,delay in [('a',15),('M4',20),('M5',20)]:
                sid = int(row[label])
                u = str(t+timedelta(minutes=delay))
                n,d,s = db.execute('SELECT n,d,status FROM obs WHERE t=? AND i=?',(u,sid)).fetchone()
                records.append([i,str(t),int(row['net']),label,sid,u,n,d,s,reg['url']])
    db.close()
    for url in set(r[-1] for r in records):
        path = data/url.split('/')[-1]
        validate(path,next(r for r in registry() if r['url']==url))
        wanted = {r[6]:r for r in records if r[-1]==url}
        with path.open(encoding='utf-8-sig',newline='') as f:
            reader = csv.reader(f)
            next(reader)
            for n,row in enumerate(reader,1):
                if n in wanted:
                    r=wanted.pop(n)
                    require((r[4],r[5],r[7])==(int(row[2]),row[1],int(row[4])),'Trace mismatch')
        require(not wanted,'Missing trace')
    with (out/'differences.csv').open('x',encoding='utf-8',newline='') as f:
        w=csv.writer(f)
        w.writerow(['paired_line','choice_time','net','role','station','observed','record','free','status',
                    'source','credit','license'])
        for r in records:
            w.writerow([*r,NOTES,'https://creativecommons.org/licenses/by/4.0/'])


def chart(out):
    stats = read(out/'summary.json')
    names = dict(base='Main comparison',near='300 m radius',two='Two candidates',
                 early='10 and 15 min',late='20 and 25 min',omit='Omit May and August',
                 suspect='Omit suspect rows',open='Closed as unknown',weak='C = 10',strong='C = 0.1')
    x = lambda v: 375+1800*v
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="624" viewBox="0 0 960 624">',
             '<rect width="960" height="624" fill="#f3f5ef" rx="14"/>',
             '<g font-family="system-ui,sans-serif" fill="#112e32" font-size="16">',
             '<text x="30" y="46" font-weight="700" font-size="25">Double failures per 1,000 complete cases · M4 minus M5</text>',
             '<text x="30" y="78">Dublin · Sep–Dec 2025 · dots show estimates, lines span the middle 95% of calendar repeats</text>',
             '<rect x="17" y="132" width="926" height="40" rx="7" fill="#d4eadf"/>']
    for n in range(-1,6):
        a=x(n*.05)
        parts.append(f'<path d="M{a} 120v430" stroke="#6b8281" stroke-width="{2 if n==0 else .5}"/>')
        parts.append(f'<text x="{a}" y="111" text-anchor="middle">{n*.05:.2f}</text>')
    for i,(key,label) in enumerate(names.items()):
        s = stats[key]
        lo,hi=s['intervals']['7'][0]
        y=152+i*42
        parts += [f'<text x="30" y="{y+5}">{label}</text>',
                  f'<path d="M{x(lo)} {y}H{x(hi)}" stroke="#166756" stroke-width="4" stroke-linecap="round"/>',
                  f'<circle cx="{x(s["delta"])}" cy="{y}" r="7" fill="#102e32"/>',
                  f'<text x="928" y="{y+5}" text-anchor="end">{s["delta"]:+.3f}</text>']
    parts += ['<text x="30" y="572">Positive values favour M5. Candidate restrictions also change which cases are complete.</text>',
              f'<text x="30" y="602" font-size="13">{NOTES}</text></g></svg>']
    (out/'intervals.svg').write_text('\n'.join(parts),encoding='utf-8')


if __name__=='__main__':
    base,out,data=map(Path,sys.argv[1:])
    traces(base,out,data)
    chart(out)
