"""Capital allocation under observed Banco de la República policy-rate shocks.

Observed input: TPM monthly (percent) as stored in the portfolio's frozen
macro_mensual.csv; BanRep series 59, shared source layer snapshot 2026-11-12.
Transformation: 12-month change in percentage points, not annual rate
of return or firm borrowing cost. 2005-01..2026-11, 263 raw monthly rows. November 2026 is potentially partial
(snapshot November 12); exclude it. 250 complete-month shocks through 2026-10.
Source and provenance: 00-proyectos-insignia/datos/README.md
See the associated procesados/manifiesto.json and construir_datos.py.
SHA256: 3a7199da44aa355a788ce9cdf2c0638bf4deb7c6f683873ddf6cc59d43df3a10.
Provider catalog endpoint referenced by manifest:
https://suameca.banrep.gov.co/estadisticas-economicas-back/rest/estadisticaEconomicaRestService/consultaInformacionSerieXTipoDato?idSerie=59&tipoDato=0&cantDatos=20000
Source JSON hash recorded by manifest: 435cfdf67e4b6411fe00041d44e724fdc03c9051cb54402a7f2ccacb7e22f053.
Do not treat the processed values as contemporaneous historical vintages.

All company/project variables below are explicitly hypothetical: NOPAT,
capital, WACC anchor, NOPAT transmission coefficients, liquidity reserve,
group caps and risk appetite. There are no real company financial statements.
The historical TPM changes are the empirical input, not empirical EVA.
We construct scenarios, not a calibrated macro-corporate causal model.

For annual rate change d_s (percentage points),
    w_s = .10 + b*d_s/100; b in {0, .5, 1};
    NOPAT_is = NOPAT_i(base) - g_i * c * d_s, c in {0,.5,1,2,4} (4 is an intentionally severe slope stress).
g_i is a hypothetical slope in COP million per pp. The slopes are
predeclared and NOT estimated: growth 2.5/1.8, efficiency .1/.1,
service .1/0. Positive d increases funding/opportunity cost and reduces
NOPAT, negative d reverses the assumed effect. Projection may be unrealistic
at extremes; no truncation hides it. EVA and loss/CVaR use the existing
allocation solver. The 12m horizon matches the annual EVA units but says
nothing about cash receipts within the year.

Train 2006-01..2017-12; embargo 2018 (to avoid overlap of the underlying
12-month windows at the cut); holdout 2019-01..2026-10. Equal empirical weights
within each set, NOT independent draws or inferred future probabilities.
Optimize a single fixed policy on training scenarios and evaluate it on
holdout scenarios; the per-scenario clairvoyant solution is reported ONLY
as a rate-shock decision-sensitivity measure, never a tradable backtest
or deployable policy. Compare with the zero-shock policy and the existing
three-state hypothetical fixture. No inference of optimal real investment.

Verified results (Python 3.12.16; eight unit tests initially):
- 250 observed shocks, 144 train; 12 embargo; 94 holdout. Train range
  -6.339 to +3.250 pp, holdout -3.500 to +9.016 pp.
- b=1,c=1: train policy Collections+Digital (same as zero-shock policy).
  Holdout mean hypothetical EVA 33.179, tail loss CVaR80=0,
  worst EVA 5.345; 7/94 hindsight changes (7.45%) vs zero policy.
  Existing synthetic three-scenario policy Automation+Collections+Treasury
  has holdout mean 16.253 and modeled CVaR80=0 under the same mapping.
  The higher synthetic caution is not evidence that either policy wins
  on actual corporate project outcomes.
- b=1,c=4 severe slope: Collections+Digital still selected in training
  under limit 12 (CVaR=.018). Holdout mean 26.708, CVaR80=37.345,
  worst EVA -64.981, 20.21% states destroy value; 28/94 hindsight decisions
  change (29.79%). This model fails the assumed tail appetite out of time.
  The three-scenario efficiency policy yields holdout mean 15.755, CVaR=0.
  At training cap zero, the frontier picks Automation+Collections+Retention
  with holdout CVaR .0043; even zero training risk fails to imply zero
  holdout risk. Results are conditional on constructed NOPAT sensitivity;
  the genuine observed rate shock series is the only empirical input.
- 15 b,c combinations and two 24-point reserve/cap frontiers emitted.
  --stdin allows exact CSV bytes from a connector; default from repo root.

"""
import argparse
import csv
import hashlib
import io
import json
import math
import sys
import unittest
from pathlib import Path

from robust_allocation import Investment, allocate, evaluate, case

REL = "00-proyectos-insignia/datos/procesados/macro_mensual.csv"
HASH = "3a7199da44aa355a788ce9cdf2c0638bf4deb7c6f683873ddf6cc59d43df3a10"
SLOPES={"Digital":2.5,"MCA":1.8,"Collections":.1,
        "Automation":.1,"Retention":.1,"Treasury":0.}
ALPHA, LIMIT = .8, 12.0


def parse(raw):
    if hashlib.sha256(raw).hexdigest() != HASH:
        raise ValueError("snapshot changed: review provenance")
    rows=list(csv.DictReader(io.StringIO(raw.decode())))
    dates=[r["mes"] for r in rows]
    months=[int(d[:4])*12+int(d[5:]) for d in dates]
    if len(dates)!=263 or dates[0]!="2005-01" or dates[-1]!="2026-11":
        raise ValueError("unexpected TPM vintage")
    if any(b-a!=1 for a,b in zip(months,months[1:])):
        raise ValueError("missing or duplicate month")
    tpm=[float(r["tpm"]) for r in rows]
    if not all(math.isfinite(v) for v in tpm):
        raise ValueError("nonfinite TPM")
    return tuple((dates[i],tpm[i]-tpm[i-12]) for i in range(12,len(tpm)-1))


def scenario(shocks,b=1.,c=1.):
    if not shocks or not math.isfinite(b) or not math.isfinite(c) or min(b,c)<0:
        raise ValueError("invalid transmission")
    wacc=tuple(.10+b*d/100 for d in shocks)
    if any(not math.isfinite(w) or not 0<=w<=1 for w in wacc):
        raise ValueError("shock takes hypothetical WACC outside domain")
    old=case()
    units=[Investment(u.name,u.group,u.capital,
                      tuple(u.nopat[0]-SLOPES[u.name]*c*d for d in shocks))
           for u in old[0]]
    return units,tuple([1/len(shocks)]*len(shocks)),wacc,*old[3:]


def policy(args,limit=LIMIT):
    return allocate(*args,alpha=ALPHA,aversion=0,loss_limit=limit)["risk_adjusted"]


def realized_fixed(names,args):
    units=[u for u in args[0] if u.name in names]
    result=evaluate(units,args[1],args[2],ALPHA)
    e=result["scenario_eva"]
    return dict(names=result["names"],capital=result["capital"],
                mean_eva=result["mean_eva"],cvar=result["tail_loss"],
                worst_eva=min(e),destruction_share=sum(v<0 for v in e)/len(e))


def summarize(rows,b=1.,c=1.):
    train=tuple(d for t,d in rows if t<"2018-01")
    test=tuple(d for t,d in rows if t>="2019-01")
    if not train or not test:
        raise ValueError("empty train/holdout")
    a=scenario(train,b,c); h=scenario(test,b,c)
    historical=policy(a)["names"]
    zero=policy(scenario((0.,),b,c))["names"]
    synthetic=policy(case())["names"]
    switched=sum(policy(scenario((d,),b,c))["names"]!=zero for d in test)
    return dict(b=b,c=c,train_n=len(train),holdout_n=len(test),
                shock_training_range=[min(train),max(train)],
                shock_holdout_range=[min(test),max(test)],
                historical_train=realized_fixed(historical,a),
                historical_holdout=realized_fixed(historical,h),
                zero_holdout=realized_fixed(zero,h),
                three_scenario_holdout=realized_fixed(synthetic,h),
                hindsight_switches_vs_zero=switched,
                hindsight_switch_share=switched/len(test))


def frontier(rows,b=1.,c=1.):
    train=tuple(d for t,d in rows if t<"2018-01")
    test=tuple(d for t,d in rows if t>="2019-01")
    out=[]
    for reserve in (0,15,30):
        a=list(scenario(train,b,c)); a[4]=reserve
        h=list(scenario(test,b,c)); h[4]=reserve
        prev=-math.inf
        for cap in (0,3,6,9,12,15,20,30):
            r=policy(a,cap)
            if r["mean_eva"]<prev-1e-8:
                raise AssertionError("relaxed CVaR bound cannot lower optimum")
            prev=r["mean_eva"]
            out.append(dict(reserve=reserve,cvar_limit=cap,
                            train=realized_fixed(r["names"],a),
                            holdout=realized_fixed(r["names"],h)))
    return out


class Tests(unittest.TestCase):
    def test_basis_points_and_nopat(self):
        a=scenario((5.,),1.,1.)
        self.assertAlmostEqual(a[2][0],.15)
        self.assertAlmostEqual(a[0][0].nopat[0],20.5)
        self.assertAlmostEqual(a[0][0].nopat[0]-a[0][0].capital*a[2][0],13.)
    
    def test_zero_transmission(self):
        a=scenario((-6.,0.,9.),0.,0.)
        self.assertTrue(all(u.nopat[0]==u.nopat[-1] for u in a[0]))
        self.assertEqual(policy(a)["names"],policy(scenario((0.,),0.,0.))["names"])

    def test_zero_shock(self):
        a=scenario((0.,),1.,2.)
        b=case()
        self.assertEqual(a[2][0],b[2][0])
        self.assertTrue(all(x.nopat[0]==y.nopat[0] for x,y in zip(a[0],b[0])))

    def test_split_no_leakage(self):
        a=(("2016-01",0.),("2017-01",3.),("2019-01",9.))
        b=a[:-1]+(("2019-01",-6.),("2021-01",1.))
        self.assertEqual(summarize(a)["historical_train"],
                         summarize(b)["historical_train"])

    def test_snapshot_rejection(self):
        with self.assertRaises(ValueError): parse(b"fabricated")

    def test_probability_reweighting_no_double_count(self):
        a=scenario((1.,2.))
        fixed=realized_fixed(["Digital"],a)
        self.assertAlmostEqual(fixed["mean_eva"],33-2.5*1.5-50*.115)

    def test_bad_shock(self):
        with self.assertRaises(ValueError): scenario((-20.,))
    
    def test_observed_frontier(self):
        rows=parse(SNAPSHOT)
        self.assertEqual(len(rows),250)
        self.assertEqual(rows[0][0],"2006-01")
        self.assertEqual(rows[-1][0],"2026-10")
        s=summarize(rows)
        self.assertEqual((s["train_n"],s["holdout_n"]),(144,94))
        self.assertEqual(len(frontier(rows)),24)
        severe=summarize(rows,b=1,c=4)
        self.assertLess(severe["historical_train"]["cvar"],LIMIT)
        self.assertGreater(severe["historical_holdout"]["cvar"],LIMIT)
        self.assertEqual(severe["hindsight_switches_vs_zero"],28)


def main(raw):
    global SNAPSHOT
    SNAPSHOT=raw
    if "--test" in sys.argv:
        unittest.main(argv=[sys.argv[0]],verbosity=2)
    else:
        rows=parse(raw)
        results=[summarize(rows,b,c) for b in (0,.5,1) for c in (0,.5,1,2,4)]
        print(json.dumps(dict(snapshot_hash=HASH,observed_shock_n=len(rows),
             sensitivity=results,frontier=frontier(rows),severe_slope_frontier=frontier(rows,c=4)),indent=2))

if __name__=="__main__":
    main(sys.stdin.buffer.read() if "--stdin" in sys.argv else Path(REL).read_bytes())
