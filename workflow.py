"""Separate artifacts and immutable boundaries for SD-01, docs/architecture.md §17."""
import csv
from datetime import datetime, timezone
from pathlib import Path
import numpy as np

from source import save, sha, read, require, REG, ROOT
from prepare import VARIANTS, ready, candidates
from models import METHODS, choose, train


def fingerprint():
    files = [ROOT / f for f in ('source.py','spare_dock.py','prepare.py','models.py','workflow.py',
                                'evaluation.py','independent.py','requirements.txt')]
    files += [REG, *sorted((ROOT/'docs').glob('*.md'))]
    return {f.name:sha(f) for f in files if f.name != 'start-review.md'}


def opened(folder, stage, args):
    require(folder is not None, f'Missing input for {stage}')
    meta = read(folder/'manifest.json')
    require(meta['action']==stage and meta['final']==args.final and meta['code']==fingerprint(),
            f'Wrong stage, changed protocol or code for {stage}')
    ready(folder,[folder/k for k in meta['files']])
    return meta


def finish(args, **kw):
    files = {f.name:sha(f) for f in args.out.iterdir() if f.name != 'INCOMPLETE'}
    save(args.out/'manifest.json',dict(action=args.action, final=args.final, code=fingerprint(),
         protocol='SD-01.1', run=args.out.name, files=files, **kw))


def grid_check(args):
    ready(args.prepared, [REG, args.source/'audit.json', args.source/'archive.db',
                          *(args.prepared/f'{prefix}{m}.npz' for m in range(1,13) for prefix in ('','now-'))])
    return sha(args.prepared/'manifest.json')


def decisions(args, months):
    meta = opened(args.models,'fit',args)
    require(meta['grid']==grid_check(args),'Changed grid')
    models = read(args.models/'model.json')
    with (args.out/'choices.csv').open('x',encoding='utf-8',newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['t','a','method','b','metres','raw','score','protocol'])
        for m in months:
            with np.load(args.prepared/f'now-{m}.npz') as raw:
                g = dict(raw)
            for name,cfg in VARIANTS.items():
                if name=='omit' and m==8:
                    continue
                x, _, origins = candidates(g,cfg)
                prediction = choose(x,g['times'],models[name])
                np.savez(args.out/f'{name}-{m}.npz', **x, **prediction, times=g['times'],
                         origins=origins)
                if name=='base':
                    t = g['times'].astype('U19')[x['k']].tolist()
                    a,b,d = (x[n].tolist() for n in ('a','b','d'))
                    for j,method in enumerate(METHODS):
                        scores = prediction['score'][j].tolist()
                        raw = prediction['raw'][j].tolist()
                        writer.writerows((t[i],a[i],method,b[i],d[i],raw[i],scores[i],'SD-01.1')
                                         for i in prediction['indices'][j].tolist())
            print('Saved choices',m,flush=True)
    finish(args,grid=meta['grid'],models=sha(args.models/'manifest.json'))


def run(args):
    months = list(range(9,13) if args.final else range(7,9))
    if args.action=='fit':
        grid = grid_check(args)
        result = {}
        for name,cfg in VARIANTS.items():
            train_months = [m for m in range(1,months[0]) if not(cfg.get('omit') and m in (5,8))]
            result[name] = train(args.prepared,train_months,cfg)
            print('Fitted', name, train_months, flush=True)
        save(args.out/'model.json',result)
        finish(args,grid=grid)
        return
    if args.action=='choose':
        return decisions(args,months)
    choices = opened(args.choices,'choose',args)
    opened(args.models,'fit',args)
    require(choices['models']==sha(args.models/'manifest.json') and
            choices['grid']==grid_check(args), 'Inputs differ from choices')
    digest = sha(args.choices/'manifest.json')
    if args.action=='seal':
        save(args.out/'seal.json',dict(utc=datetime.now(timezone.utc).isoformat(),
                                       choices=digest, inventory=choices))
        finish(args)
        return
    opened(args.sealed,'seal',args)
    require(read(args.sealed/'seal.json')['choices']==digest,'Seal mismatch')
    if args.action=='evaluate':
        from evaluation import evaluate
        evaluate(args,months)
        finish(args,choices=digest)
        return
    require(opened(args.results,'evaluate',args)['choices']==digest, 'Wrong results')
    if args.action=='verify':
        from independent import verify
        verify(args, months)
        finish(args,results=sha(args.results/'manifest.json'))
        return
    require(opened(args.verified,'verify',args)['results']==sha(args.results/'manifest.json'),
            'Wrong verification')
    from viewer import export
    export(args,months)
    finish(args)
