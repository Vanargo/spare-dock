"""Acceptance checks on the actual frozen release and a copy of the metadata."""
import json
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path
import numpy as np
from source import sha, save, read
from workflow import opened
from evaluation import analyse, bounds, month_data
from prepare import scenarios
from viewer import embedded


class Acceptance(unittest.TestCase):
    def test_strict_threshold(self):
        n = 1000
        z = dict(t=np.repeat(b'2025-09-01 06:00:00',n),A=np.ones(n),B=np.zeros((n,7)),
                 ids=np.tile(np.arange(7),(n,1)), dist=np.full((n,7),100.),
                 full=np.ones(n,bool),low=np.zeros(n),high=np.zeros(n))
        z['B'][0,:4] = 1
        z['dist'][:,4] = 90
        s,_=analyse(z,['2025-09-01'])
        self.assertEqual(s['intervals']['7'][0],[1.,1.])
        self.assertEqual(s['recommend'],{'0':True,'1':False,'2':False})

    def test_example_limits(self):
        lo,hi = bounds(np.ones(3),np.array([1,-1,-1]),np.array([0,-1,1]),np.array([False,True,False]))
        self.assertEqual((lo.sum(),hi.sum()),(0,1))

    def test_third_missing(self):
        g = dict(times=np.array(['2025-07-01 06:00:00'],dtype='S19'),ids=np.arange(4),
                 status=np.zeros((5,1,4),int),matrix=np.ones((4,4)),docks=np.ones((1,4)),
                 cap=np.ones((1,4))*3)
        g['status'][3,0,3] = -1
        x,(_,_,ok,first),_ = scenarios(g,{})
        self.assertFalse(ok[0])
        self.assertEqual(x['b'][:3].tolist(),[1,2,3])
        self.assertTrue(ok[3])

    def test_inert_html(self):
        s='</script><em>α & β</em>'
        self.assertNotIn('<',embedded(s))
        self.assertEqual(json.loads(embedded(s)),s)

    def test_actual_inventory(self):
        p = Path('evidence/seal.json')
        if not p.exists():
            self.skipTest('Release inventory not built')
        meta=read(p)['inventory']
        for k,v in meta['code'].items():
            f=Path(k) if Path(k).exists() else Path('docs')/k
            self.assertEqual(sha(f),v,k)
        with tempfile.TemporaryDirectory() as name:
            folder=Path(name)
            save(folder/'manifest.json',meta)
            (folder/'base-10.npz').write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'Changed input'):
                opened(folder,'choose',Namespace(final=True))
