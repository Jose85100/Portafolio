"""Caso sintético de caja y decisión bajo estrés."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
for path in (
    "04-quant-strategy-and-products/treasury-and-alm/06-liquidity-waterfall-stress/src",
    "06-strategy-innovation-and-leadership/22-decision-minimax-regret/src",
):
    sys.path.insert(0, str(ROOT / path))
from waterfall import liquidity_waterfall
from regret import minimax_regret


def evaluate():
    scenarios = {"normal": [10, 10], "tensión": [20, 15], "severo": [30, 20]}
    actions = {"expansión": (1.2, 0), "base": (1.0, 3), "defensa": (0.8, 11)}
    values, feasible, details = [], [], []
    for scenario, outflows in scenarios.items():
        row, allowed = [], []
        for action, (scale, cost) in actions.items():
            ledger = liquidity_waterfall([5, 5], [x * scale for x in outflows],
                                         initial_cash=20, buffer=5, facility_limit=20,
                                         annual_effective_rate=.12)
            gap = max(r["buffer_gap"] for r in ledger)
            value = ledger[-1]["cash"] - ledger[-1]["debt"] - cost
            row.append(value)
            allowed.append(gap <= 6)
            details.append(dict(scenario=scenario, action=action, max_gap=gap, value=value))
        values.append(row)
        feasible.append(allowed)
    decision = minimax_regret(values, feasible)
    return dict(actions=[list(actions)[i] for i in decision["actions"]],
                worst_regret=decision["worst_regret"], details=details)


if __name__ == "__main__":
    result = evaluate()
    print("Acciones elegidas:", result["actions"])
    print("Arrepentimiento máximo:", round(result["worst_regret"], 3))
    for row in result["details"]:
        print(row["scenario"], row["action"], "déficit", round(row["max_gap"], 3),
              "valor", round(row["value"], 3))
