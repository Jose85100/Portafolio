"""Independent MILP certificate and EVA/CVaR efficient frontier (synthetic).

Run from any working directory after installing scipy/numpy:
    python3 frontier_milp_audit.py --test
    python3 frontier_milp_audit.py --csv
    python3 frontier_milp_audit.py --summary

Verified run: Python 3.12.16, SciPy 1.17.0, numpy 2.3.5.
Eight tests passed, including 120 frontier MILP comparisons, 15
lambda/confidence combinations and 36 random-case perturbations with
seed 20261222, order/scale invariance and zero probability/budget.
All compared objective values agree to 1e-7; selected sets are allowed
to differ if tied. A reproducible excerpt (reserve=15):
tail p   CVaR cap   max E[EVA]   CVaR    chosen projects
.05       0          16.175       0      Automation, Collections, Retention
.05      12          22.420      10.7    Collections, Digital
.10      12          15.685       0      Automation, Collections, Treasury
.10      15          19.440      15.0    Collections, Digital
.20      30          14.895       0      Automation, Collections, Treasury
.25      30          14.500       0      Automation, Collections, Treasury
.35      30          13.710       0      Automation, Collections, Treasury
Interpretation: at p=.05 the risk cap of 12 allows the growth policy;
at p=.10 the same cap changes the recommendation; at p=.20 the growth
policy ceases to maximize expected EVA even when the cap is relaxed.
The project's recommendation is conditional, not a robust universal
ranking. --csv exports the entire 5x3x8 frontier for plotting.

All inputs are explicitly hypothetical, COP million and annual EVA. No
empirical WACC, project-level financial data or calibration is asserted.
This is a companion to robust_allocation.py; no shared code modified.

For binary selection x, scenario EVA e_s = sum_i (NOPAT_is-w_s*K_i)x_i.
The nonnegative loss is max(-e_s,0). Set z>=0, u_s>=0 and u_s+z+e_s>=0.
Then CVaR_alpha(L)=min_{z,u} z+sum_s p_s*u_s/(1-alpha). This formulation
is independently optimized using SciPy HiGHS mixed integer programming
rather than enumerating masks. For each candidate returned by HiGHS,
risk is recomputed by a distinct convex hinge finite-breakpoint formula
and hard bounds verified; the reported bound/gap comes from HiGHS.
For risk limit k we solve max E[EVA] s.t. CVaR<=k with lambda=0.
A reserve r applies sum_i K_i*x_i <= B-r; group caps are retained.
Sweeping k traces an epsilon-constraint efficient frontier. Unlike a
weighted-sum sweep it can reveal nonconvex discrete tradeoff points.
At a given k there may be equal-reward portfolios; no uniqueness claim.

Calibration absent: a zero CVaR in these three states does not identify
zero economic risk. The sensitivity to probability changes is scenario
reweighting, not a forecast or a confidence interval. The scenario
space is fixed; unmodeled tail events can overturn all decisions.
"""
import argparse
import csv
import itertools
import math
import sys
import unittest

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

from robust_allocation import Investment, allocate, case


def risk_oracle(eva, probs, alpha):
    # convex piecewise-linear objective minimized over its breakpoints.
    loss = np.maximum(-np.asarray(eva, dtype=float), 0)
    return min(float(z + np.dot(probs, np.maximum(loss-z, 0))/(1-alpha))
               for z in [0., *loss.tolist()])


def independent_milp(units, probs, wacc, budget, reserve, caps,
                     alpha=.8, aversion=0., loss_limit=None):
    probs = np.asarray(probs, dtype=float)
    wacc = np.asarray(wacc, dtype=float)
    assert 0 <= alpha < 1 and np.isclose(probs.sum(), 1)
    n, s = len(units), len(probs)
    cost = np.array([u.capital for u in units], dtype=float)
    e = np.array([u.nopat for u in units], dtype=float).T - wacc[:, None]*cost
    reward = probs @ e
    # ordering: x_0..x_{n-1}, z, u_0..u_{s-1}
    tail = np.r_[np.zeros(n), 1., probs/(1-alpha)]
    objective = -np.r_[reward, np.zeros(s+1)] + aversion*tail
    rows, upper = [], []
    rows.append(np.r_[cost, np.zeros(s+1)]); upper.append(budget-reserve)
    for g, cap in caps.items():
        rows.append(np.r_[[u.capital if u.group == g else 0 for u in units],
                          np.zeros(s+1)])
        upper.append(cap)
    for j in range(s):
        row = np.zeros(n+s+1); row[:n] = -e[j]; row[n] = -1
        row[n+1+j] = -1
        rows.append(row); upper.append(0.)
    if loss_limit is not None:
        rows.append(tail); upper.append(loss_limit)
    fit = milp(objective, integrality=np.r_[np.ones(n), np.zeros(s+1)],
               bounds=Bounds(np.zeros(n+s+1),
                             np.r_[np.ones(n), np.full(s+1,np.inf)]),
               constraints=LinearConstraint(np.array(rows), -np.inf, upper),
               options={"mip_rel_gap": 0.0})
    if not fit.success:
        raise RuntimeError(f"HiGHS did not prove optimality: {fit.message}")
    if fit.mip_gap is None or fit.mip_gap > 1e-7:
        raise RuntimeError(f"unexpected MILP gap: {fit.mip_gap}")
    x0 = fit.x[:n]
    x = np.rint(x0)
    if max(abs(x0-x)) > 1e-6:
        raise RuntimeError("solver returned a nonbinary portfolio")
    selected = [u for u,v in zip(units,x) if v]
    cap_used = float(cost @ x); es = e @ x
    mean = float(probs @ es); tail_risk = risk_oracle(es, probs, alpha)
    if cap_used > budget-reserve+1e-7 or any(
        sum(u.capital for u in selected if u.group == g) > v+1e-7
        for g,v in caps.items()) or (loss_limit is not None and
                                     tail_risk > loss_limit+1e-7):
        raise RuntimeError("MILP returned an inadmissible portfolio")
    # With lambda=0, epigraph variables may not be minimum; recompute tail.
    value = mean-aversion*tail_risk
    if not math.isclose(value, -float(fit.fun), rel_tol=1e-7, abs_tol=1e-7):
        raise RuntimeError("recomputed portfolio objective differs from solver")
    return dict(names=sorted(u.name for u in selected), capital=cap_used,
                mean_eva=mean, tail_loss=tail_risk, worst_eva=float(min(es)),
                objective=value, mip_gap=float(fit.mip_gap))


def crosscheck(args, alpha=.8, aversion=0., loss_limit=None):
    enum = allocate(*args, alpha=alpha, aversion=aversion,
                    loss_limit=loss_limit)["risk_adjusted"]
    sol = independent_milp(*args, alpha=alpha, aversion=aversion,
                           loss_limit=loss_limit)
    if not math.isclose(enum["objective"], sol["objective"], abs_tol=1e-7):
        raise AssertionError((enum,sol))
    # May differ under objective ties, but enum risk must be independently verifiable.
    if abs(enum["tail_loss"]-risk_oracle(enum["scenario_eva"], args[1], alpha))>1e-7:
        raise AssertionError("enumerator CVaR mismatch")
    return sol


def frontier():
    rows=[]
    base=case()
    for tail in (.05,.10,.20,.25,.35):
        # Preserve recession probability .25; transfer mass between base and tail.
        probs=(.75-tail,.25,tail)
        for reserve in (0,15,30):
            args=(base[0],probs,base[2],base[3],reserve,base[5])
            vals=[]
            for limit in (0,3,6,9,12,15,20,30):
                sol=crosscheck(args, loss_limit=limit)
                vals.append(sol["mean_eva"])
                rows.append(dict(tail_probability=tail,reserve=reserve,cvar_limit=limit,
                                 **sol))
            if any(b<a-1e-7 for a,b in zip(vals,vals[1:])):
                raise AssertionError("relaxing limit lowered optimum")
    return rows


class Audit(unittest.TestCase):
    def test_hinge_oracle_known_boundary(self):
        self.assertAlmostEqual(risk_oracle([-100,0],[.01,.99],.975),40)
        self.assertAlmostEqual(risk_oracle([8,2,1],[.2,.3,.5],.8),0)

    def test_case_lambda(self):
        for aversion in (0,.25,.5,1,3):
            for alpha in (.5,.8,.95):
                crosscheck(case(),alpha=alpha,aversion=aversion,loss_limit=12)

    def test_frontier(self):
        self.assertEqual(len(frontier()),120)

    def test_perturbed_project_data(self):
        # Repeat across fixed-seed new joint NOPAT vectors, costs and group assignments.
        # Assertions concern an alternate solver, NOT exact original-case decisions.
        rng=np.random.default_rng(20261222)
        for j in range(12):
            n=6
            us=[Investment(str(i),str(i%2),int(rng.integers(5,30)),
                           tuple(float(t) for t in rng.integers(-15,31,3)))
                for i in range(n)]
            p=tuple(rng.dirichlet(np.ones(3)))
            args=(us,p,(.10,.14,.20),65,10,{"0":35,"1":45})
            for a in (0,.75,2):
                crosscheck(args,aversion=a,loss_limit=8 if j%2 else None)
    
    def test_project_permutation(self):
        a=case(); base=crosscheck(a, loss_limit=12)
        for ix in (list(reversed(a[0])),list(a[0][2:])+list(a[0][:2])):
            alt=crosscheck((ix,*a[1:]),loss_limit=12)
            self.assertAlmostEqual(base["objective"],alt["objective"])

    def test_scenario_permutation(self):
        a=case()
        ix=[2,0,1]
        changed=[Investment(u.name,u.group,u.capital,tuple(u.nopat[i] for i in ix))
                 for u in a[0]]
        b=(changed,tuple(a[1][i] for i in ix),tuple(a[2][i] for i in ix),*a[3:])
        self.assertAlmostEqual(crosscheck(a,aversion=1)["objective"],
                               crosscheck(b,aversion=1)["objective"])

    def test_scale_cash(self):
        a=case()
        factor=10
        us=[Investment(u.name,u.group,u.capital*factor,
                       tuple(v*factor for v in u.nopat)) for u in a[0]]
        b=(us,a[1],a[2],a[3]*factor,a[4]*factor,
           {g:v*factor for g,v in a[5].items()})
        x=crosscheck(a,loss_limit=12)
        y=crosscheck(b,loss_limit=120)
        self.assertAlmostEqual(y["objective"],factor*x["objective"])

    def test_zero_budget_and_zero_mass(self):
        u=[Investment("a","g",1,(2,-3))]
        args=(u,(1.,0.),(.1,.1),0,0,{"g":1})
        self.assertAlmostEqual(crosscheck(args,loss_limit=0)["objective"],0)
        args=(u,(1.,0.),(.1,.1),1,0,{"g":1})
        self.assertAlmostEqual(crosscheck(args,loss_limit=0)["objective"],1.9)


def main():
    p=argparse.ArgumentParser()
    m=p.add_mutually_exclusive_group(required=True)
    for v in ("test","csv","summary"): m.add_argument("--"+v,action="store_true")
    a=p.parse_args()
    if a.test:
        unittest.main(argv=[sys.argv[0]],verbosity=2)
    elif a.csv:
        rows=frontier()
        writer=csv.DictWriter(sys.stdout,fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)
    else:
        print("tail_p reserve cap mean_eva CVaR K projects")
        for r in frontier():
            if r["reserve"]==15 and r["cvar_limit"] in (0,12,15,30):
                print(r["tail_probability"],r["reserve"],r["cvar_limit"],
                      round(r["mean_eva"],4),round(r["tail_loss"],4),r["capital"],
                      ",".join(r["names"]))

if __name__=="__main__":
    main()
