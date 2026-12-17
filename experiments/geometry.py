"""Compare the five inequalities with direct optimization over four noise masses."""
import numpy as np
from scipy.optimize import linprog

from synthetic import increments


def check():
    rng = np.random.Generator(np.random.PCG64(361216))
    l0, a, b, uh = rng.uniform(.01, .99, (4, 3000))
    low, high = np.minimum(a, b), np.maximum(a, b)
    mask = (high - low) < .0001
    high[mask] = np.minimum(.99, low[mask] + .02)
    points = rng.dirichlet(np.ones(4), 3000)
    count = 0
    for i, (x, l, v, u, h) in enumerate(zip(points, l0, low, high, uh)):
        # m0 is bounded by the observed masses. x - m0 is the speech component.
        mat = [[l - 1, l - 1, l, l], [-u, 1 - u, 0, 0], [v, v - 1, 0, 0],
               [h - 1, h - 1, h - 1, h]]
        rhs = [0, 0, 0, x[3] - (1 - h)]
        result = linprog(np.zeros(4), A_ub=mat, b_ub=rhs,
                         bounds=[(0, val) for val in x], method="highs")
        if result.status not in (0, 2):
            raise RuntimeError(result.message)
        feasible = max(x @ increments((l, v, u, h), .5)[:, 1:]) <= 1e-12
        if feasible != result.success:
            raise RuntimeError(f"Inconsistent feasibility at sample {i}")
        count += int(feasible)
    if count != 1650:
        raise RuntimeError(f"Unexpected feasible count: {count}")
    print(f"3000 linear programs, {count} feasible, 0 disagreements.")


if __name__ == "__main__":
    check()
