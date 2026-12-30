"""Experimento sintético reproducible con ATE conocido igual a 1."""
import json
import sys
from pathlib import Path
import numpy as np
from scipy.special import expit
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
from causal_ml import crossfit, aipw, policy_value


def main():
    rng = np.random.default_rng(20261230)
    x = rng.normal(size=(4000, 3))
    e = expit(0.5 * x[:, 0] - 0.3 * x[:, 1])
    d = rng.binomial(1, e)
    tau = 1 + 0.5 * x[:, 0]
    y = 0.8 * x[:, 0] + x[:, 1] + d * tau + rng.normal(size=len(d))
    ep, m0, m1, folds = crossfit(x, d, y)
    policy = (x[:, 0] > 0).astype(int)
    print(json.dumps({"data": "synthetic", "population_ate": 1.0,
                      "aipw": aipw(y, d, ep, m0, m1),
                      "fixed_policy_value": policy_value(y, d, ep, m0, m1, policy, cost=0.2),
                      "fold_counts": np.bincount(folds).tolist()}, indent=2))


if __name__ == "__main__":
    main()

