"""Audit of KL-robust chance constraints and quantiles (S2 scoped).

Question: how sensitive is an empirical loss quantile to misspecified scenario
probabilities? Existing project: finite-support robust expectation; this
companion develops chance constraints and robust quantiles, not another ES engine.

Derivation: let p=P(A), u=Q(A). Decompose the divergence into
D(Q||P)=d(u||p)+uD(Q|A||P|A)+(1-u)D(Q|Ac||P|Ac).
Both conditional terms are nonnegative, and the nominal conditional laws
achieve equality. Hence sup Q(A) solves d(u||p)<=rho for u>=p.
The largest achievable left VaR is the smallest support x with
sup Q(L>x)<=1-alpha. For p=P(L>x)>0 this is equivalent to p<=beta
and rho<=d(beta||p), beta=1-alpha. For p=0 it always holds.
Strict exceedance matters for tied discrete losses; no support expansion.

Nominal confidence alpha is interpreted as its shortest decimal representation
when calculating beta, avoiding complement-rounding errors at e.g. .9.
A first test failed (90 not 89); it now passes. Floating-point brackets are
diagnostics, not formal interval arithmetic. Very tiny radii may not be
resolved numerically (cancellation near p); no universal precision asserted.

Data application: the existing observed TES factor proxy, fixed last 301
intervals of the repository CSV (12 Aug 2025 to 6 Nov 2026 inclusive), no
filtering within the window. Source: Banco de la República, series 15274
https://suameca.banrep.gov.co/estadisticas-economicas/informacionSerie/220002/tasas_interes_cero_cupon_tes/
See the parent observed-colombian-tes-rate-proxy README for provenance:
raw BanRep JSON SHA-256 335739330f675690c418a06d464b97a39f8b7326a2d3c7b6711647e58cd33f1b.
Use the derived CSV byte-for-byte Git blob 7330c9148fe350b370e10c550c0e0da6355fe1b2.
Loss=factor change in bp, not a price/P&L. No investment recommendation.
Recent window is illustrative; dependent observations, irregular intervals,
unresolved historical quality alerts and uncalibrated rho mean no coverage
claim or institutional risk validation.

From the repository root:
python3 02-mathematics-statistics-and-quant/advanced-research/03-distributionally-robust-optimization/kl_chance_var_audit.py --test
python3 02-mathematics-statistics-and-quant/advanced-research/03-distributionally-robust-optimization/kl_chance_var_audit.py

Recorded execution: six tests OK; grid oracle enumerated 20,301 simplex points.
rho     VaR97.5%(bp)     nominal/robust probability of change >25 bp
0       28              2.990033%
.001    30              3.782306%
.005    32              4.842243%
.01     33              5.691412%
.025    33              7.506542%
.05     36              9.745563%
.10     36              13.232343%
Numbers reflect scenario reweighting, not an updated realized loss series.
"""
import math
from bisect import bisect_right
from decimal import Decimal

def binary_kl(q, p):
    if not 0 <= q <= 1 or not 0 <= p <= 1:
        raise ValueError("probabilities must be in [0,1]")
    if p == 0:
        return 0.0 if q == 0 else math.inf
    if p == 1:
        return 0.0 if q == 1 else math.inf
    return ((q * (math.log(q)-math.log(p)) if q else 0.0)
            + ((1-q)*(math.log1p(-q)-math.log1p(-p)) if q < 1 else 0.0))

def worst_exceedance(p, rho):
    """Lower/upper numerical brackets on sup q(A)."""
    if not 0 <= p <= 1 or not math.isfinite(rho) or rho < 0:
        raise ValueError("invalid p/rho")
    if p in (0,1) or rho == 0:
        return (p,p)
    if rho >= -math.log(p):
        return (1.0,1.0)
    lo,hi=p,1.0
    for _ in range(80):
        mid=(lo+hi)/2
        if mid in (lo,hi):
            break
        if binary_kl(mid,p) <= rho:
            lo=mid
        else:
            hi=mid
    return lo,hi

def robust_var(losses, alpha, rho):
    """Equiprobable finite support. Returns smallest x bounding every left VaR."""
    if not losses or not all(math.isfinite(x) for x in losses):
        raise ValueError("finite nonempty losses required")
    if not 0 < alpha < 1 or not math.isfinite(rho) or rho < 0:
        raise ValueError("invalid confidence/rho")
    xs=sorted(losses); n=len(xs)
    beta=float(Decimal(1)-Decimal(str(alpha)))
    def qualifies(x):
        p=(n-bisect_right(xs,x))/n
        return p == 0 or (p <= beta and rho <= binary_kl(beta,p))
    a,b=0,n-1
    while a<b:
        m=(a+b)//2
        if qualifies(xs[m]):
            b=m
        else:
            a=m+1
    return xs[a]

def lift_event(p, mass, event):
    """Nominal strictly positive probabilities on an arbitrary finite support."""
    if len(p)!=len(event) or not p or any(x<=0 or not math.isfinite(x) for x in p) or not math.isclose(sum(p),1,abs_tol=1e-12):
        raise ValueError("invalid nominal distribution")
    if not 0<=mass<=1:
        raise ValueError("invalid target event mass")
    m=sum(x for x,e in zip(p,event) if e)
    if not 0<m<1:
        if mass != m: raise ValueError("unreachable target on fixed support")
        return p[:]
    return [x*(mass/m if e else (1-mass)/(1-m)) for x,e in zip(p,event)]

import unittest
class Tests(unittest.TestCase):
    def test_zero_and_saturation(self):
        self.assertEqual(worst_exceedance(.2,0),(.2,.2))
        self.assertEqual(worst_exceedance(0,1),(0,0))
        self.assertEqual(worst_exceedance(.2,math.log(5)),(1,1))
    def test_feasible_bracket_and_monotone(self):
        for p in (.001,.1,.5,.999):
            prev=p
            for rho in (.00001,.001,.01,.1,.5,2):
                lo,hi=worst_exceedance(p,rho)
                self.assertGreaterEqual(lo,prev-1e-14)
                self.assertLessEqual(hi-lo,2e-15)
                self.assertLessEqual(binary_kl(lo,p),rho+1e-12)
                prev=lo
    def test_lift_and_grid(self):
        ps=[.2,.3,.5]; event=[True,False,False]; rho=.1
        lo,hi=worst_exceedance(.2,rho)
        q=lift_event(ps,lo,event)
        self.assertAlmostEqual(sum(q),1)
        self.assertAlmostEqual(sum(x*math.log(x/y) for x,y in zip(q,ps) if x),binary_kl(lo,.2))
        # independent full three-atom grid, no binary reduction
        best=0.
        for i in range(201):
            for j in range(201-i):
                qs=[i/200,j/200,(200-i-j)/200]
                dd=sum(x*math.log(x/y) for x,y in zip(qs,ps) if x)
                if dd<=rho: best=max(best,qs[0])
        self.assertLessEqual(best,hi+1e-12)
        self.assertLess(lo-best,.01)
    def test_var_discrete(self):
        xs=[0,0,2,5,5]
        self.assertEqual(robust_var(xs,.5,0),2)
        self.assertEqual(robust_var(xs,.5,1),5)
        self.assertEqual(robust_var([3,3],.99,1),3)
        # Exact boundary convention: equality at nominal risk
        self.assertEqual(robust_var([0,1,2,3],.75,0),2)
    def test_var_monotone_and_independent_grid(self):
        xs=list(range(100))
        vals=[robust_var(xs,.9,r) for r in (0,.001,.01,.05,.1,1)]
        self.assertEqual(vals,sorted(vals))
        # Independent scan uses the analytical probability bracket
        for rho,v in zip((0,.001,.01,.05,.1,1),vals):
            check=[x for x in xs if worst_exceedance(sum(i>x for i in xs)/100,rho)[1] <= .1+1e-15]
            self.assertEqual(v,min(check))
    def test_bad_inputs(self):
        for p,r in ((-1,0),(.1,-1),(.2,float("nan"))):
            with self.assertRaises(ValueError): worst_exceedance(p,r)
        for xs in ([],[float("inf")]):
            with self.assertRaises(ValueError): robust_var(xs,.95,.1)

if __name__ == '__main__':
    import argparse, csv, hashlib, io
    from pathlib import Path
    parser=argparse.ArgumentParser()
    parser.add_argument('--test',action='store_true')
    parser.add_argument('--input',type=Path,default=Path(__file__).resolve().parents[3]/'03-financial-risk/02-market-and-model-risk/weighted-expected-shortfall-audit/observed-colombian-tes-rate-proxy/results/colombian_tes_daily_proxy.csv')
    args=parser.parse_args()
    if args.test:
        unittest.main(argv=['audit'],verbosity=2)
    else:
        raw=args.input.read_bytes()
        actual=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
        if actual!='7330c9148fe350b370e10c550c0e0da6355fe1b2':
            raise ValueError('input does not match frozen derived CSV')
        rows=list(csv.DictReader(io.StringIO(raw.decode())))
        window=rows[-301:]
        if len(rows)!=5800 or len(window)!=301 or window[0]['date']!='2025-08-12' or window[-1]['date']!='2026-11-06':
            raise ValueError('unexpected frozen window')
        xs=[float(x['yield_change_bp']) for x in window]
        p=sum(x>25 for x in xs)/len(xs)
        print('rho,var_975_bp,exceedance_lower,exceedance_upper')
        for rho in (0,.001,.005,.01,.025,.05,.1):
            lo,hi=worst_exceedance(p,rho)
            print(f'{rho},{robust_var(xs,.975,rho)},{lo:.15g},{hi:.15g}')
