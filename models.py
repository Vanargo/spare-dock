"""SD-01 § Five rules (docs/methodology.md lines 32–62)."""
import warnings
import math
from collections import Counter
import numpy as np
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression

from prepare import scenarios, starts
from source import require

METHODS = ['M1','M2','M3','M4','M5','D1','D2']
FEATURES = ['log_free_b','share_b','log_size_b','sin','cos','weekend',
            'log_free_a','share_a','log_size_a','distance/600','share_a*share_b','share_b*distance/600']


def calendar(times):
    t = times.astype('U19').astype('datetime64[m]')
    return ((t.astype('i8') % 1440).astype(int),
            ((t.astype('datetime64[D]').astype('i8')+3)%7 >= 5).astype(int))


def features(x, times):
    m, w = calendar(times)
    k = x['k']
    angle = 2*np.pi*m[k]/1440
    ra, rb = x['da']/x['ca'], x['db']/x['cb']
    d = x['d']/600
    F = np.column_stack((np.log1p(x['db']),rb,np.log(x['cb']),np.sin(angle),
                         np.cos(angle),w[k],np.log1p(x['da']),ra,np.log(x['ca']),d,ra*rb,rb*d))
    groups = (x['b'].astype('i8')*24 + m[k]//60)*2 + w[k]
    return F, groups


def sigmoid(z):
    return np.exp(-np.logaddexp(0., -z))


def train(grid, months, cfg):
    chunks = []
    for m in months:
        with np.load(grid/f'{m}.npz') as raw:
            g = dict(raw)
        x, (A, B, full, first), _ = scenarios(g,cfg)
        keep = np.repeat(full, np.diff(np.r_[first, len(A)]))
        X, groups = features({n:v[keep] for n,v in x.items()}, g['times'])
        chunks.append((X,groups,A[keep]>0,B[keep]>0))
    X, groups, failed, y = [np.concatenate(p) for p in zip(*chunks)]
    del chunks
    totals, failures = Counter(groups.tolist()), Counter(groups[y].tolist())
    result = dict(months=months, history={str(g):[failures[g],n] for g,n in totals.items()})
    for name in METHODS[3:]:
        conditional = name in ('M5','D1')
        p = 12 if name in ('M5','D2') else 6
        f = X[failed,:p] if conditional else X[:,:p]
        label = y[failed] if conditional else y
        require(len(np.unique(label)) == 2, f'{name}: training needs both classes')
        mean, scale = f.mean(0), f.std(0)
        scale[np.ptp(f,axis=0)==0] = 1.
        v = (f-mean)/scale
        clf = LogisticRegression(C=cfg.get('C',1.), solver='lbfgs', penalty='l2',
                                 max_iter=2000, tol=1e-8)
        with warnings.catch_warnings():
            warnings.simplefilter('error', ConvergenceWarning)
            clf.fit(v, label)
        beta, intercept = clf.coef_[0], float(clf.intercept_[0])
        logits = v @ beta + intercept
        residual = sigmoid(logits)-label
        grad = np.r_[residual.sum(), v.T @ residual + beta/clf.C]/len(label)
        require(np.max(np.abs(grad)) < 1e-5, f'{name}: check convergence')
        result[name] = dict(columns=FEATURES[:p],mean=mean.tolist(),scale=scale.tolist(),
                            beta=beta.tolist(), intercept=intercept, rows=len(label),
                            positive=int(label.sum()), iterations=int(clf.n_iter_[0]),
                            C=clf.C, max_gradient=float(np.max(np.abs(grad))))
    return result


def rounded(p):
    require(np.isfinite(p).all(), 'Invalid score')
    return np.fromiter((round(v,12) for v in p.tolist()), dtype=float, count=len(p))


def winners(first, scores):
    # Input already sorted by distance then ID. Keep the first minimum per situation.
    lengths = np.diff(np.r_[first,len(scores)])
    best = np.minimum.reduceat(scores, first)
    return np.minimum.reduceat(np.where(scores == np.repeat(best, lengths),
                                        np.arange(len(scores)), len(scores)), first)


def choose(x, times, model):
    F, groups = features(x,times)
    history = {int(g):(k+1)/(n+2) for g,(k,n) in model['history'].items()}
    raw = [x['d'],x['db'].astype(float),
           np.fromiter((history.get(g,.5) for g in groups.tolist()),float)]
    for name in METHODS[3:]:
        rule = model[name]
        f = F[:,:len(rule['columns'])]
        beta = np.asarray(rule['beta'])
        v = (f-rule['mean'])/rule['scale']
        p = sigmoid(v @ beta + rule['intercept'])
        # Independent arithmetic route: fold normalization into coefficients.
        coef = beta/np.array(rule['scale'])
        z = np.full(len(p),rule['intercept']-math.fsum(coef*rule['mean']))
        for col, weight in zip(f.T,coef):
            z += col*weight
        ref = 1/(1+np.exp(-np.clip(z,-700,700)))
        require(np.all(np.abs(ref-p) <= 1e-10), 'Score disagreement')
        raw.append(p)
    first = starts(x['k'],x['a'])
    score = np.array([rounded(p) if j>=2 else p for j,p in enumerate(raw)])
    indices = np.array([winners(first,-s if j==1 else s) for j,s in enumerate(score)])
    return dict(first=first, score=score, raw=np.array(raw), indices=indices)
