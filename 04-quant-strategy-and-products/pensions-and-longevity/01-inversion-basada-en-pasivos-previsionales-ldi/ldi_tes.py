"""LDI nominal, un factor TES; experimento reproducible, no backtest de cartera."""
import argparse, hashlib, json
from pathlib import Path
from datetime import datetime, timezone, timedelta
import numpy as np
from scipy.optimize import linprog

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[2] / "03-financial-risk/02-market-and-model-risk/weighted-expected-shortfall-audit/observed-colombian-tes-rate-proxy/data/raw/banrep_tes10_official.json"
SOURCE_HASH = "335739330f675690c418a06d464b97a39f8b7326a2d3c7b6711647e58cd33f1b"
ANCHOR = .10
MATS = np.array([2., 5., 10., 15., 20., 25., 30.])
LT = np.arange(8., 26.)
CF = np.full(len(LT), 100.) # unidades hipotéticas

def parse_source(raw):
    if hashlib.sha256(raw).hexdigest() != SOURCE_HASH:
        raise ValueError("Snapshot modificado: se requiere revisión del linaje")
    j = json.loads(raw)[0]
    if j["id"] != 15274 or j["unidadCorta"] != "%" or j["descripcionPeriodicidad"] != "Diaria":
        raise ValueError("Contrato de la serie")
    dates = [datetime.fromtimestamp(t / 1000, timezone(timedelta(hours=-5))).date().isoformat() for t,_ in j["data"]]
    y = np.array([v for _,v in j["data"]], dtype=float) / 100
    if len(y) != 5801 or not np.isfinite(y).all() or any(a >= b for a,b in zip(dates, dates[1:])):
        raise ValueError("Observaciones inválidas")
    if (dates[0],dates[-1]) != ("2003-01-02", "2026-11-06"):
        raise ValueError("Vintage inesperado")
    return np.array(dates[1:]), np.diff(y)

def pv(cash, times, y):
    if not np.isfinite(y) or y <= -1:
        raise ValueError("tasa fuera de dominio")
    return float(np.sum(np.asarray(cash) / (1+y)**np.asarray(times)))

def exposure(shocks, cash=CF, times=LT):
    shocks=np.asarray(shocks,dtype=float)
    if np.any(~np.isfinite(shocks)) or np.any(ANCHOR+shocks <= -1):
        raise ValueError("Shock inválido")
    r=(1+ANCHOR)/(1+ANCHOR+shocks)
    A=r[:,None]**MATS
    L=np.array([pv(cash,times,ANCHOR+s)/pv(CF,LT,ANCHOR) for s in shocks])
    return A,L

def duration_match():
    target=np.sum(LT*CF/(1+ANCHOR)**LT)/pv(CF,LT,ANCHOR)
    w=np.zeros(len(MATS))
    w[0]=(MATS[-1]-target)/(MATS[-1]-MATS[0])
    w[-1]=1-w[0]
    return w

def optimize(train):
    A,L=exposure(train)
    # minimize max absolute funded gap, with long-only weights and equal initial PV.
    n=len(MATS)
    B=np.block([[A,-np.ones((len(A),1))],[-A,-np.ones((len(A),1))]])
    result=linprog(np.r_[np.zeros(n),1.], A_ub=B, b_ub=np.r_[L,-L],
      A_eq=[np.r_[np.ones(n),0]],b_eq=[1.],bounds=[(0,1)]*n+[(0,None)],method="highs")
    if not result.success:
        raise RuntimeError(result.message)
    w=result.x[:-1]
    if np.min(w)<-1e-8 or abs(w.sum()-1)>1e-8 or np.max(np.abs(A@w-L))>result.x[-1]+1e-7:
        raise AssertionError("Solución no factible")
    return w

def metrics(w, shocks):
    A,L=exposure(shocks)
    ratio=A@w/L
    gaps=ratio-1
    return {"rmse_pct":100*float(np.sqrt(np.mean(gaps*gaps))),
            "worst_deficit_pct":100*float(max(0.,-gaps.min())),
            "max_abs_gap_pct":100*float(np.max(np.abs(gaps))),
            "deficit_share":float(np.mean(gaps< -1e-9))}

def payment_gap(weights):
    # Cash collected at maturity only; zero return on retained receipts and no sale.
    years=np.arange(1,31)
    initial=pv(CF,LT,ANCHOR)
    assets=np.array([sum(weights[MATS==t]*initial*(1+ANCHOR)**t) for t in years])
    liabilities=np.array([sum(CF[LT==t]) for t in years])
    cum=np.cumsum(assets-liabilities)
    return {"min_cumulative_cash":float(min(0,cum.min())),
            "first_shortage_year":int(years[np.argmax(cum< -1e-8)]) if np.any(cum< -1e-8) else None}

def twist_metrics(weights):
    # Deterministic shape stress: +/- 100 bp at 30y, zero at 10y.
    ratios=[]
    for twist in [-.01,.01]:
        for parallel in [-.02,0,.02]:
            ya=ANCHOR+parallel+twist*(MATS-10)/20
            yl=ANCHOR+parallel+twist*(LT-10)/20
            av=np.sum(weights*((1+ANCHOR)/(1+ya))**MATS)
            lv=np.sum(CF/(1+yl)**LT)/pv(CF,LT,ANCHOR)
            ratios.append(av/lv)
    return {"max_abs_gap_pct":100*float(np.max(np.abs(np.array(ratios)-1))),
            "worst_deficit_pct":100*max(0.,1-min(ratios))}

def experiment(dates, shocks):
    train=shocks[dates < "2018-01-01"]
    test=shocks[dates >= "2018-01-01"]
    assert len(train) and len(test)
    o=optimize(train)
    policies={"short_2y": np.eye(len(MATS))[0],"duration":duration_match(),"minimax":o}
    results=[]
    sets={"train_all":train,"holdout_all":test,"holdout_le100bp_sensitivity":test[np.abs(test)<=.01],
      "deterministic_500bp":np.array([-.05,-.03,-.01,0,.01,.03,.05])}
    for name,w in policies.items():
        for sample,changes in sets.items():
            results.append({"policy":name,"sample":sample,"n":len(changes),**metrics(w,changes)})
    # Extra 3 annual pensions, same nominal amount; no mortality calibration.
    A,L=exposure([0],np.r_[CF,[100.]*3],np.arange(8.,29.))
    return {"weights":{k:dict(zip(MATS.tolist(),v.tolist())) for k,v in policies.items()},
        "results":results,"payment_gap":{k:payment_gap(v) for k,v in policies.items()},"twist_stress":{k:twist_metrics(v) for k,v in policies.items()},"train_n":len(train),"holdout_n":len(test),
        "flagged_train":int(np.sum(np.abs(train)>.01)),"flagged_holdout":int(np.sum(np.abs(test)>.01)),
        "longevity_extension_initial_ratio":float((A@o/L)[0]),
        "initial_liability_pv":pv(CF,LT,ANCHOR)}

def tests():
    import unittest
    class Test(unittest.TestCase):
        def test_base_and_moment(self):
            w=duration_match()
            self.assertAlmostEqual(w.sum(),1)
            A,L=exposure([0]); self.assertAlmostEqual(float((A@w-L)[0]),0)
            d=np.sum(LT*CF/(1+ANCHOR)**LT)/pv(CF,LT,ANCHOR)
            self.assertAlmostEqual(float(w@MATS),d)
        def test_minimax_feasible_and_dominates_duration(self):
            s=np.array([-.05,-.01,0.,.02,.05])
            A,L=exposure(s); w=optimize(s)
            self.assertGreaterEqual(float(w.min()),-1e-8)
            self.assertLessEqual(float(np.max(np.abs(A@w-L))),float(np.max(np.abs(A@duration_match()-L)))+1e-8)
        def test_domain(self):
            with self.assertRaises(ValueError): exposure([-1.2])
            with self.assertRaises(ValueError): exposure([float("nan")])
            with self.assertRaises(ValueError): parse_source(b"invalid")
        def test_monotone_exact(self):
            self.assertGreater(pv(CF,LT,.05),pv(CF,LT,.15))
            a,l=exposure([0]); self.assertTrue(np.allclose(a,1)); self.assertAlmostEqual(l[0],1)
            self.assertGreaterEqual(twist_metrics(duration_match())["max_abs_gap_pct"],0)
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(Test)
    if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful(): raise SystemExit(1)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",type=Path,default=SOURCE)
    p.add_argument("--test",action="store_true")
    p.add_argument("--output",type=Path,help="JSON opcional; stdout siempre.")
    args=p.parse_args()
    if args.test: tests()
    data=experiment(*parse_source(args.input.read_bytes()))
    out=json.dumps(data,ensure_ascii=False,indent=2)
    print(out)
    if args.output: args.output.write_text(out+"\\n",encoding="utf8")

if __name__=="__main__":
    main()
