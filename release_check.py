"""Recheck a clean run against the original before preparing release evidence."""
from pathlib import Path
import csv
import json
import shutil
import sys
import numpy as np
from source import sha, read, require, save, registry, validate, HEADER
from viewer import examples
from prepare import VARIANTS


def audit_viewer(html, data, result):
    raw = html.read_text(encoding='utf-8')
    payload, _ = json.JSONDecoder().raw_decode(raw.split('const data=',1)[1])
    require(payload['picks']==examples(result),'Unexpected case selection')
    total = observed = 0
    days = payload['days']
    for day,pack in days.items():
        path = data/pack['file']
        validate(path,registry()[int(day[5:7])-1])
        by_id = dict(pack['records'].values())
        with path.open(encoding='utf-8-sig',newline='') as f:
            reader = csv.reader(f)
            require(next(reader)==HEADER,'CSV header')
            for n,row in enumerate(reader,1):
                if n in by_id:
                    require(row==by_id.pop(n),'Viewer row differs from CSV')
                    observed += 1
        require(not by_id,'Missing records')
    with (result/'paired.csv').open(encoding='utf-8') as f:
        for row in csv.DictReader(f):
            day,t = row['t'].split()
            if day not in days:
                continue
            pack = days[day]
            ids,dist,scores,chosen = pack['rows'][t[:5]][row['a']]
            require(chosen==[int(row['M'+str(i)]) for i in range(1,6)],'Different choices')
            statuses = []
            for j,i in enumerate([int(row['a']),*ids]):
                key = t[:3]+str(int(t[3:5])+(20 if j else 15))+'/'+str(i)
                record = pack['records'].get(key)
                if record is None:
                    statuses.append('')
                else:
                    v=record[1]
                    statuses.append('2' if v[5]!='true' or v[7]!='true' else '1' if int(v[4])==0 else '0')
            require(statuses==[row['A'],*row['statuses'].split('|')],'Different outcomes')
            total += 1
    require(total==sum(bool(row[0]) for pack in days.values() for origins in pack['rows'].values()
                       for row in origins.values()),'Incomplete viewer')
    return dict(observations=observed,eligible=total,dates=sorted(days))


def location(base, stage):
    if (base/'dev3').exists():
        stage = stage.replace('dev/', 'dev3/').replace('grid/', 'current/')
    return base/stage


def compare(base,repeat):
    records = {}
    for stage in ['dev','final']:
        x,y = location(base,stage+'/'), repeat/stage
        for file in ['models/model.json','choices/choices.csv','results/paired.csv',
                     'results/daily.csv','results/summary.json','results/groups.json',
                     'results/origins.json','verified/verification.json','viewer/spare-dock.html']:
            require(sha(x/file)==sha(y/file),f'Different {stage}/{file}')
            records[stage+'/'+file] = sha(x/file)
        for file in (x/'choices').glob('*.npz'):
            require(sha(file)==sha(y/'choices'/file.name),f'Different scores {file.name}')
    return records


def collect(base,repeat,out,data):
    files = compare(base,repeat)
    checks = {stage:audit_viewer(location(base,stage+'/')/'viewer/spare-dock.html',data,location(base,stage+'/')/'results')
              for stage in ['dev','final']}
    out.mkdir()
    x = base/'final'
    for name in ['summary.json','daily.csv','groups.json','origins.json']:
        shutil.copyfile(x/'results'/name,out/name)
    shutil.copyfile(x/'viewer/spare-dock.html',out/'spare-dock.html')
    shutil.copyfile(x/'sealed/seal.json',out/'seal.json')
    shutil.copyfile(x/'verified/verification.json',out/'verification.json')
    shutil.copyfile(location(base,'dev/results/summary.json'),out/'development.json')
    shutil.copyfile(base/'input/audit.json',out/'audit.json')
    shutil.copyfile(location(base,'grid/profile.json'),out/'profile.json')
    stats = {}
    for name,folder in [('original',base),('repeat',repeat)]:
        stages = ['input','grid']+[f'{stage}/{op}' for stage in ['dev','final']
                  for op in ['models','choices','sealed','results','verified','viewer']]
        measures = [read(location(folder,s+'/resources.json')) for s in stages]
        measured = sum(m['bytes'] for m in measures)+sum(int(r['bytes']) for r in registry())
        require(measured<12*2**30 and max(m['peak_bytes'] for m in measures)<3*2**30,'Resource limit')
        stats[name] = dict(bytes_including_csv=measured,
            operations=[dict(stage=s,**{k:m[k] for k in ('action','seconds','peak_bytes','bytes')})
                        for s,m in zip(stages,measures)])
    save(out/'repeat.json',dict(identical=files,viewer=checks,resources=stats))


if __name__=='__main__':
    collect(*map(Path,sys.argv[1:]))
