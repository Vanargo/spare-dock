import unittest
from itertools import product
from pathlib import Path
import tempfile
import numpy as np
from source import save,sha
from prepare import scenarios,ready,candidates
from models import sigmoid, winners, choose, METHODS
from evaluation import summary,bounds,blocks,verdict
from independent import possible, independent_interval


class ProtocolTest(unittest.TestCase):
    def test_decisions(self):
        for scores,expected in [([150,250],0),([-2,-7],1),([.20,.10],1),
                                ([.04,.09],0),([.30,.12],1),([.1,.1],0)]:
            self.assertEqual(winners(np.array([0]),np.array(scores))[0],expected)
        np.testing.assert_allclose(sigmoid(np.array([0,np.log(3)])),[.5,.75],atol=1e-10)

    def test_future(self):
        g = dict(times=np.array(['2025-07-01 06:00:00'],dtype='S19'),ids=np.arange(4),
                 status=np.zeros((5,1,4),int),matrix=np.ones((4,4)),docks=np.ones((1,4)),
                 cap=np.ones((1,4))*3)
        model = dict(history={})
        for name,n in zip(METHODS[3:],[6,12,6,12]):
            model[name] = dict(columns=list(range(n)),mean=[0]*n,scale=[1]*n,beta=[.1]*n,intercept=0.)
        x, _, _ = scenarios(g,{})
        ref = choose(x,g['times'],model)
        current = {k:v for k,v in g.items() if k!='status'}
        current.update(current=g['status'][0],suspect=np.zeros((1,4),bool))
        chosen,_,_ = candidates(current,{})
        np.testing.assert_equal(choose(chosen,g['times'],model)['indices'],ref['indices'])
        for v in ([-1]*4, [1,-1,0,1], [1,0,-1,1]):
            g['status'][1:] = v
            y, _, _ = scenarios(g,{})
            trial = choose(y,g['times'],model)
            for k in x:
                np.testing.assert_equal(x[k],y[k])
            np.testing.assert_equal(ref['indices'],trial['indices'])

    def test_cases(self):
        for n in (4,5):
            z = dict(A=np.ones(n),B=np.zeros((n,7)),ids=np.zeros((n,7)),dist=np.zeros((n,7)),
                     full=np.ones(n,bool),low=np.zeros(n),high=np.zeros(n))
            z['B'][:4,3:5] = [[1,0],[0,1],[1,0],[0,0]]
            s = summary(z)
            self.assertEqual(s['delta'],1000/n)
            if n==4:
                self.assertEqual(s['rate'][3:5],[500,250])
            z['B'][:,[3,4]] = z['B'][:,[4,3]]
            self.assertEqual(summary(z)['delta'],-1000/n)

    def test_missing(self):
        for a,b,c in product(range(-1,3),repeat=3):
            for same in ([False,True] if b==c else [False]):
                lo,hi = bounds(*[np.array([v]) for v in (a,b,c,same)])
                self.assertEqual((lo[0],hi[0]), possible(a,b,c,same))

    def test_calendar(self):
        days=np.array([[1,1,1,100],[2,-1,1,200],[3,0,1,-1]])
        for n in (1,2,3,7):
            np.testing.assert_allclose(blocks(days,n),independent_interval(days,n),rtol=0,atol=1e-8)
        self.assertIsNone(blocks(days*0,1))
        self.assertEqual(verdict([[0,1],[0,0]],dict(wins4=1,wins5=0,primary=1)),'inconclusive')

    def test_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            p=d/'choices'
            p.write_bytes(b'a')
            save(d/'manifest.json',{'choices':sha(p)})
            ready(d,[p])
            (d/'INCOMPLETE').touch()
            with self.assertRaises(ValueError):
                ready(d,[p])
            (d/'INCOMPLETE').unlink()
            p.write_bytes(b'b')
            with self.assertRaises(ValueError):
                ready(d,[p])
