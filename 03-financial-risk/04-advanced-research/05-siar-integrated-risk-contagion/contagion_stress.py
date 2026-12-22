"""Synthetic SIAR contagion audit: deterministic monthly accounting and reverse stress.

All balances/flows are synthetic monetary units (MU); pressure x is dimensionless.
For x=(credit, market, funding, operational), x[t]=A(lambda)x[t-1]+s[t].
A(lambda)=diag(A)+lambda*(A-diag(A)); lambda in [0,1]. The exogenous pulse is
a*[(1,.5,.7,.4), (.25,.1,.2,.1)] then zero. No calibrated probability.
Depictions: loans L, securities S, cash C, deposits D, wholesale W, emergency F,
equity E; L+S+C=D+W+F+E. Every loss is recorded once:
c=min(L,2*x_credit); m=min(S,1.2*x_market);
o=.7*x_op; f=.4*x_funding; d=min(D,4*x_funding).
L'=L-c; S'=S-m; C*=C+1.0-o-f-d; D'=D-d;
E'=E+1.0-c-m-o-f. F'=F+max(0,-C*); C'=max(0,C*).
Emergency F is illustrative balancing financing, NOT assumed available.
Liquidity criterion uses cash before financing; any draw is a failure.
Capital ratio proxy E/(.9*L+.25*S); RWA weights are fixed hypotheses, not
Basel/SFC calculations. Solvency/liquidity minima .12 and 5 MU are hypothetical.
No facility limits/interest, taxes, growth or actual PD/LGD/EAD; loan losses
are simplified book-value reductions (not actual IFRS9 provisions or cash).
No market-sale cash flow: marks are non-cash. Outflows settle deposits and are
not expenses. Earnings =1 MU cash income net of baseline expense.
MITIGATION is not optimized; sensitivity isolates network transmission.
Reverse stress locates first breach along one chosen nonnegative shock ray.
For this chosen ray, monotonicity is checked on a grid (not a global proof).
Run: python3 -B contagion_stress.py --test
     python3 -B contagion_stress.py --csv
     python3 -B contagion_stress.py --summary
Experiment log (12 months; amplitude=2):
coupling   min capital ratio   min pre-facility cash   first breach
0.00       12.3608%            10.933472 MU           none
0.25       11.5032%             9.467972 MU           month 3
0.50       10.4633%             7.458060 MU           month 2
0.75        8.8923%             4.753496 MU           month 2
1.00        6.5282%             0.865252 MU           month 2
Reverse stress boundary: 2.062749283 (isolated), 1.456259678 (integrated).
At amplitude=3, integrated facility draw cumulates to 12.066504 MU.
These results are mechanics of the hypothetical coupling matrix, not
empirical evidence of contagion, a probability forecast or regulatory capital.
Actual execution of --test: 9 tests passed. Re-run in each checkout.
No external data, dependencies, network or output writes.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict
import argparse, csv, math, sys, unittest

A=((.38,.08,.17,.09),(.07,.34,.11,.04),(.21,.10,.32,.12),(.08,.05,.09,.32))
SHOCK=((1.,.5,.7,.4),(.25,.1,.2,.1))

@dataclass(frozen=True)
class Balance:
    loans: float=100.
    securities: float=40.
    cash: float=20.
    deposits: float=115.
    wholesale: float=25.
    facility: float=0.
    equity: float=20.
    @property
    def residual(self):
        return self.loans+self.securities+self.cash-self.deposits-self.wholesale-self.facility-self.equity
    @property
    def rwa_proxy(self):
        return .9*self.loans+.25*self.securities
    @property
    def capital_ratio(self):
        if self.rwa_proxy==0: return None
        return self.equity/self.rwa_proxy

def matrix(coupling):
    if not math.isfinite(coupling) or not 0<=coupling<=1:
        raise ValueError("coupling must be finite in [0,1]")
    return tuple(tuple(v if i==j else coupling*v for j,v in enumerate(row)) for i,row in enumerate(A))

def run(amplitude, coupling, horizon=12, init=Balance()):
    if not math.isfinite(amplitude) or not 0<=amplitude<=20:
        raise ValueError("amplitude outside demonstrated numerical domain [0,20]")
    if type(horizon) is not int or horizon<1 or horizon>120:
        raise ValueError("invalid horizon")
    if not all(math.isfinite(v) for v in asdict(init).values()) or any(v<0 for k,v in asdict(init).items() if k!="equity") or abs(init.residual)>1e-8:
        raise ValueError("initial balance invalid")
    aa=matrix(coupling); x=(0.,)*4; b=init; rows=[]
    for t in range(horizon):
        pulse=SHOCK[t] if t<len(SHOCK) else (0.,)*4
        x=tuple(sum(aa[i][j]*x[j] for j in range(4))+amplitude*pulse[i] for i in range(4))
        c=min(b.loans,2*x[0]); m=min(b.securities,1.2*x[1])
        o=.7*x[3]; f=.4*x[2]; d=min(b.deposits,4*x[2])
        before=b.cash+1-o-f-d; draw=max(0.,-before)
        b=Balance(b.loans-c,b.securities-m,max(0.,before),b.deposits-d,b.wholesale,b.facility+draw,b.equity+1-c-m-o-f)
        capital=b.capital_ratio
        # Zero RWA is outside the ratio's domain, conservatively marked breach.
        breach_cap=capital is None or capital<.12
        breach_liq=before<5 or draw>0
        rows.append(dict(month=t+1,amplitude=amplitude,coupling=coupling,credit_pressure=x[0],market_pressure=x[1],funding_pressure=x[2],operational_pressure=x[3],credit_loss=c,market_loss=m,operational_loss=o,funding_expense=f,deposit_runoff=d,cash_pre_facility=before,facility_draw=draw,capital_ratio=capital,breach_capital=breach_cap,breach_liquidity=breach_liq,residual=b.residual,**asdict(b)))
    return rows

def fails(rows):
    return any(r["breach_capital"] or r["breach_liquidity"] for r in rows)

def reverse(coupling, horizon=12):
    # Before bisection, check actual pointwise failure predicate over 201 grid values.
    flags=[fails(run(i/10,coupling,horizon)) for i in range(201)]
    if flags[0] or not flags[-1] or any(a and not b for a,b in zip(flags,flags[1:])):
        raise ValueError("reverse-stress bracket or monotonic grid check failed")
    first=flags.index(True); lo=(first-1)/10; hi=first/10
    for _ in range(32):
        mid=(lo+hi)/2
        if fails(run(mid,coupling,horizon)): hi=mid
        else: lo=mid
    return lo,hi

def summary():
    print("coupling amplitude min_cap_ratio min_cash_pre_facility first_breach facility_end")
    for k in (0,.25,.5,.75,1):
        for a in (0,1,2,3):
            rs=run(a,k); cap=min(r["capital_ratio"] for r in rs if r["capital_ratio"] is not None)
            print(f"{k:.2f} {a:.2f} {cap:.6f} {min(r['cash_pre_facility'] for r in rs):.6f} {next((r['month'] for r in rs if r['breach_capital'] or r['breach_liquidity']),'-')} {rs[-1]['facility']:.6f}")
        lo,hi=reverse(k); print(f"reverse {k:.2f} {lo:.9f} {hi:.9f}")

class Audit(unittest.TestCase):
    def test_accounting(self):
        for a in (0,.5,2,3,8,20):
            for k in (0,.5,1):
                self.assertLess(max(abs(r["residual"]) for r in run(a,k,24)),1e-10)
    def test_zero_shock(self):
        a=run(0,0); b=run(0,1)
        self.assertEqual(a[-1]["equity"],32); self.assertEqual(a[-1]["cash"],32)
        self.assertEqual(a[-1]["equity"],b[-1]["equity"]); self.assertFalse(fails(a))
    def test_first_step_oracle(self):
        r=run(1,1)[0]
        # direct independent hand calculation from pulse, not simulator recurrence
        self.assertAlmostEqual(r["cash"],17.64)
        self.assertAlmostEqual(r["equity"],17.84)
        self.assertAlmostEqual(r["loans"],98.)
        self.assertAlmostEqual(r["deposits"],112.2)
        self.assertAlmostEqual(r["securities"],39.4)
    def test_no_double_count(self):
        b=Balance()
        for r in run(9,1,12):
            self.assertAlmostEqual(r["equity"]-b.equity,1-r["credit_loss"]-r["market_loss"]-r["operational_loss"]-r["funding_expense"])
            self.assertAlmostEqual(b.deposits-r["deposits"],r["deposit_runoff"])
            self.assertAlmostEqual(r["facility"]-b.facility,r["facility_draw"])
            self.assertGreaterEqual(r["cash"],0)
            b=Balance(**{k:r[k] for k in asdict(b)})
    def test_baseline_matrix(self):
        self.assertTrue(all(v==0 for i,row in enumerate(matrix(0)) for j,v in enumerate(row) if i!=j))
        self.assertLess(max(sum(row) for row in matrix(1)),1) # infinity norm sufficient
    def test_contagion(self):
        for a in (.2,1,2,3):
            base=run(a,0); cross=run(a,1)
            self.assertLessEqual(cross[-1]["equity"],base[-1]["equity"])
            self.assertLessEqual(min(r["cash_pre_facility"] for r in cross),min(r["cash_pre_facility"] for r in base))
    def test_reverse_bracket(self):
        last=20
        for k in (0,.5,1):
            lo,hi=reverse(k)
            self.assertFalse(fails(run(lo,k))); self.assertTrue(fails(run(hi,k)))
            self.assertLess(hi-lo,1e-8); self.assertLess(hi,last); last=hi
    def test_invalid(self):
        for a,k in ((-1,0),(float("nan"),1),(0,-1),(0,2),(21,1)):
            with self.assertRaises(ValueError): run(a,k)
        with self.assertRaises(ValueError): run(1,1,init=Balance(equity=10))
    def test_high_shock_no_negative_assets(self):
        rs=run(20,1,120)
        for r in rs:
            for p in ("loans","securities","deposits","cash"):
                self.assertGreaterEqual(r[p],0)
        self.assertTrue(fails(rs))
        self.assertGreater(rs[-1]["facility"],0)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    m=p.add_mutually_exclusive_group(required=True)
    for v in ("test","csv","summary"): m.add_argument("--"+v,action="store_true")
    args=p.parse_args()
    if args.test: unittest.main(argv=[sys.argv[0]],verbosity=2)
    elif args.summary: summary()
    else:
        rs=[r for k in (0,.25,.5,.75,1) for a in (0,1,2,3) for r in run(a,k)]
        writer=csv.DictWriter(sys.stdout,fieldnames=list(rs[0]))
        writer.writeheader(); writer.writerows(rs)
