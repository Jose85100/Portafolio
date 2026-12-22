"""Exact binary capital-allocation laboratory (synthetic scenarios; no dependencies).

Monetary values are in COP million; NOPAT and EVA are annual flows.
Run: python3 robust_allocation.py [--test].

Preguntas para comité: ¿maximizar ROIC nominal equivale a crear valor
bajo estrés? ¿Qué sacrificio de EVA esperado reduce destrucción de valor?
Este companion extiende capital.py sin modificarlo.

Formulación:
    x_i in {0,1}; sum_i K_i*x_i <= B-R;
    sum_{i:group(i)=g} K_i*x_i <= C_g.
    EVA_s(x) = sum_i x_i * (NOPAT_{is} - w_s*K_i).
    L_s(x) = max(-EVA_s(x), 0).
    CVaR_a(L) = min_z [z + (1/(1-a))*sum_s p_s*max(L_s-z,0)].
    maximize sum_s p_s*EVA_s(x) - lambda*CVaR_a(L)
    subject to CVaR_a(L) <= Lmax (optional).
All cash, capital and flows use COP million; all results annual; x=0 is
always feasible. Exact enumeration O(2^n*n*S + 2^n*S*log S); at most n=20.
Shared scenarios induce correlated outcomes. No estimated distributions:
the loss limit 12, probabilities .65/.25/.10, annual WACC 10%/13%/17%,
budget 100 and reserve 15 are hypothetical. ROIC uses base NOPAT/K;
baselines observe the same reserve and group caps, but not the tail cap.
They are marked inadmissible when they violate the latter.

Observed computer run, synthetic fixture (eight unit tests):
                EVA-base  E[EVA]  CVaR80  Worst EVA  K used  Cash
Nominal/ROIC      36.00    19.44   15.00   -23.60     80     20
Risk-adjusted     17.00    15.685   0.00     9.10     70     30
Expected-EVA optimum coincides with nominal baseline for this fixture.
The risk-adjusted choice forgoes 3.755 million expected EVA while
eliminating modeled negative EVA and increasing retained cash 10 million.
Without risk cap, reserve 15 and lambda=0.25 retain Digital+Collections;
lambda=0.5 changes to Automation+Collections+Treasury. At fixed reserve,
a 300 bp WACC shock lowers risk-adjusted expected EVA to 13.585; moving
tail probability from 10% to 25% lowers it to 14.50. Both retain selection.
The initial low-return digital fixture made expected-EVA and risk-penalized
policies agree: iterating the illustrative base NOPAT revealed the tradeoff.
The fixture is constructed, not representative of a company.

Validation: analytic tail with fractional boundary and zero-probability
atom, translation and monotonicity, hand-checkable greedy counterexample,
bounds, infeasible inputs, nominal identity, and risk-aversion response.
No empirical WACC or NOPAT calibration: public macro rates alone do not
identify firm-specific borrowing risk, equity cost, project cash flows,
or scenario probabilities. EVA is single-period, not NPV or full DCF;
cash remaining is uncommitted budget, not an audited liquidity balance.
Before use in a real investment committee, request approved NOPAT and
invested capital forecasts, funding capacity, project dependencies,
probability calibration, liquidity forecasts and independent validation.
"""
from dataclasses import dataclass
from itertools import combinations
from math import fsum, isfinite
import json
import sys
import unittest


@dataclass(frozen=True)
class Investment:
    name: str
    group: str
    capital: int
    nopat: tuple


def cvar(losses, probs, alpha):
    """Upper expected shortfall; integrate fractional mass at boundary."""
    if not losses or len(losses) != len(probs) or not 0 <= alpha < 1:
        raise ValueError("invalid distribution or confidence")
    if (any(not isfinite(x) for x in losses) or
            any(not isfinite(p) or p < 0 for p in probs) or
            abs(fsum(probs) - 1) > 1e-10):
        raise ValueError("invalid probability distribution")
    left = 1 - alpha
    total_probability = fsum(probs)
    weighted = []
    for loss, prob in sorted(zip(losses, probs), reverse=True):
        if prob == 0:
            continue
        take = min(prob / total_probability, left)
        weighted.append(take * loss)
        left -= take
        if left <= 0:
            break
    return fsum(weighted) / (1 - alpha)


def evaluate(units, probs, wacc, alpha):
    cost = sum(u.capital for u in units)
    eva = tuple(fsum(u.nopat[t] - wacc[t] * u.capital for u in units)
                for t in range(len(probs)))
    return {"names": sorted(u.name for u in units), "capital": cost,
            "scenario_eva": eva,
            "mean_eva": fsum(a * p for a, p in zip(eva, probs)),
            "tail_loss": cvar([max(-a, 0) for a in eva], probs, alpha),
            "worst_eva": min(eva)}


def allocate(units, probs, wacc, budget, reserve, caps, alpha=.8, aversion=1.,
             loss_limit=None):
    """Enumerate all portfolios under absolute group caps and liquidity reserve."""
    if (not 0 < len(units) <= 20 or len({u.name for u in units}) != len(units)
            or not isinstance(budget, int) or not isinstance(reserve, int)
            or not 0 <= reserve <= budget
            or len(wacc) != len(probs) or any(not isfinite(x) or not 0 <= x <= 1 for x in wacc)
            or not isfinite(aversion) or aversion < 0
            or (loss_limit is not None and (not isfinite(loss_limit) or loss_limit < 0))
            or any(not isinstance(v, int) or v < 0 for v in caps.values())):
        raise ValueError("invalid allocation settings")
    cvar([0] * len(probs), probs, alpha)
    for u in units:
        if (not u.name or u.group not in caps or not isinstance(u.capital, int)
                or u.capital <= 0 or len(u.nopat) != len(probs)
                or any(not isfinite(x) for x in u.nopat)):
            raise ValueError("invalid project")
    def feasible(group):
        return (sum(u.capital for u in group) <= budget - reserve
                and all(sum(u.capital for u in group if u.group == g) <= v
                        for g, v in caps.items()))
    def key(r, score):
        return (-round(score(r), 10), r["capital"], tuple(r["names"]))
    candidates = []
    for n in range(len(units) + 1):
        for group in combinations(units, n):
            if feasible(group):
                candidates.append(evaluate(group, probs, wacc, alpha))
    risk_ok = [r for r in candidates if loss_limit is None or
               r["tail_loss"] <= loss_limit + 1e-10]
    score = lambda r: r["mean_eva"] - aversion * r["tail_loss"]
    nominal = min(candidates, key=lambda r: key(r, lambda a: a["scenario_eva"][0]))
    expected = min(candidates, key=lambda r: key(r, lambda a: a["mean_eva"]))
    robust = min(risk_ok, key=lambda r: key(r, score))
    greedy = []
    for u in sorted(units, key=lambda u: (-u.nopat[0] / u.capital, u.name)):
        if u.nopat[0] / u.capital > wacc[0] and feasible(greedy + [u]):
            greedy.append(u)
    baseline = evaluate(greedy, probs, wacc, alpha)
    outputs = {"roic_greedy": baseline, "nominal_eva": nominal,
               "expected_eva": expected, "risk_adjusted": robust}
    for r in outputs.values():
        r["objective"] = score(r)
        r["cash_remaining"] = budget - r["capital"]
        r["risk_limit_ok"] = loss_limit is None or r["tail_loss"] <= loss_limit + 1e-10
    return outputs


def case():
    # Scenario order: base, recession, tail. All values hypothetical.
    units = [Investment("Digital", "Growth", 50, (33, -7, -19)),
             Investment("MCA", "Growth", 35, (16, -3, -12)),
             Investment("Collections", "Efficiency", 30, (11, 11, 9)),
             Investment("Automation", "Efficiency", 25, (9, 8, 7)),
             Investment("Retention", "Service", 20, (5, 5, 4)),
             Investment("Treasury", "Service", 15, (4, 5, 5))]
    return units, (.65, .25, .10), (.10, .13, .17), 100, 15, {
        "Growth": 50, "Efficiency": 55, "Service": 35}


def experiment():
    args = case()
    base = allocate(*args, loss_limit=12)
    sensitivity = []
    for aversion in (0, .25, .5, 1, 2):
        for reserve in (0, 15, 30):
            varied = list(args)
            varied[4] = reserve
            best = allocate(*varied, aversion=aversion, loss_limit=None)["risk_adjusted"]
            sensitivity.append({"aversion": aversion, "reserve": reserve, **best})
    # Stress probabilities and WACC separately; probabilities remain normalized.
    scenarios = {
        "higher_tail_mass": (args[0], (.5, .25, .25), *args[2:]),
        "wacc_plus_300bp": (args[0], args[1], tuple(w + .03 for w in args[2]), *args[3:])}
    shocks = {k: allocate(*a, loss_limit=12)["risk_adjusted"]
              for k, a in scenarios.items()}
    return {"comparison": base, "sensitivity": sensitivity, "shocks": shocks}


class Checks(unittest.TestCase):
    def test_fractional_cvar(self):
        self.assertAlmostEqual(cvar([100, 0], [.01, .99], .975), 40)
        self.assertAlmostEqual(cvar([10, 0], [.1, .9], .8), 5)
        self.assertAlmostEqual(cvar([1000, 10, 0], [0, .1, .9], 1 - 1e-15), 10)

    def test_translation_and_monotonicity(self):
        p = [.2, .3, .5]
        self.assertAlmostEqual(cvar([3, 6, 8], p, .6) - 5, cvar([-2, 1, 3], p, .6))
        self.assertGreaterEqual(cvar([1, 2, 5], p, .9), cvar([1, 2, 5], p, .3))

    def test_invariants(self):
        args = case()
        r = allocate(*args, loss_limit=12)["risk_adjusted"]
        chosen = [u for u in args[0] if u.name in r["names"]]
        self.assertLessEqual(r["capital"], args[3] - args[4])
        for g, cap in args[-1].items():
            self.assertLessEqual(sum(u.capital for u in chosen if u.group == g), cap)
        self.assertTrue(r["risk_limit_ok"])
        self.assertGreaterEqual(r["tail_loss"], 0)

    def test_exhaustive_against_hand_counterexample(self):
        u = [Investment("A", "g", 6, (12, -10)),
             Investment("B", "g", 5, (9, 7)), Investment("C", "g", 5, (9, 7))]
        r = allocate(u, (.5, .5), (.1, .1), 10, 0, {"g": 10}, alpha=.5)
        self.assertEqual(r["risk_adjusted"]["names"], ["B", "C"])
        self.assertEqual(r["roic_greedy"]["names"], ["A"])
        self.assertAlmostEqual(r["risk_adjusted"]["mean_eva"], 15)

    def test_zero_budget(self):
        u = Investment("A", "g", 1, (2, 0))
        r = allocate([u], (.5, .5), (0, 0), 0, 0, {"g": 1})
        self.assertEqual(r["risk_adjusted"]["names"], [])

    def test_reject_bad_inputs(self):
        with self.assertRaises(ValueError):
            cvar([1, 2], [.2, .2], .8)
        u = Investment("A", "g", 1, (2, 0))
        with self.assertRaises(ValueError):
            allocate([u], (.5, .5), (0, 0), 10, 11, {"g": 1})

    def test_risk_aversion_and_budget(self):
        args = case()
        a = allocate(*args, aversion=0)["risk_adjusted"]
        b = allocate(*args, aversion=5)["risk_adjusted"]
        self.assertLessEqual(b["tail_loss"], a["tail_loss"] + 1e-10)
        self.assertGreaterEqual(a["mean_eva"], b["mean_eva"] - 1e-10)

    def test_nominal_matches_existing_formula(self):
        args = case()
        r = allocate(*args)["nominal_eva"]
        expected = sum(u.nopat[0] - .10 * u.capital
                       for u in args[0] if u.name in r["names"])
        self.assertAlmostEqual(expected, r["scenario_eva"][0])


if __name__ == "__main__":
    if "--test" in sys.argv:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    else:
        print(json.dumps(experiment(), indent=2))
