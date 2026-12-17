"""Recreate the seven paired scenarios, independently of any speech data or logs."""
import argparse
import csv
import io
from pathlib import Path
import subprocess
import sys

import numpy as np
from scipy.stats import beta

ROOT = Path(__file__).resolve().parents[1]
STARTS = np.array([0, 15, 30, 50, 80, 120, 200, 320])
WEIGHTS = np.array([.30, .14, .14, .12, .10, .08, .06, .06])
ETA = 2 / (2 - np.log(3))
CASES = ("iid", "predictable", "A1", "A2", "A3", "A4", "A5")


def calibration():
    # r = 381, k = 190. M1 spends its entire 0.01 on the upper tail.
    l0 = beta.ppf(.005, 381, 20)
    v, u, upper_m1 = beta.ppf([.005, .995, .99], 191, 190)
    uh = beta.ppf(.995, 1, 600)
    return (l0, v, u, uh), upper_m1 + (1 - upper_m1) * uh / (uh + l0)


def increments(bounds, ceiling):
    """Rows are categories. Columns are the comparator, then five normalized witnesses."""
    l0, v, u, uh = bounds
    a, c = uh / (1 - uh), (1 - l0) / l0
    low, high, weak, anchor = np.eye(4)
    rejected = low + high
    up = (high - u * rejected) / (1 - u)
    down = (v * rejected - high) / v
    third = weak - c * rejected - a * anchor
    raw = np.stack([high - ceiling * rejected, up - a * anchor, down - a * anchor,
                    third, third + (1 + c) * up, third + (1 + c) * down])
    return (raw / (-raw.min(axis=1))[:, None]).T


def streams():
    rng = np.random.Generator(np.random.PCG64(36900))
    noise = np.array([.475, .475, .035, .015])
    speech = np.array([.002, .002, .002, .994])
    bounds, ceiling = calibration()
    for case, component in zip(CASES, [noise, None, [.35, .35, .28, .02],
                                      [.684, .266, .035, .015], [.35, .35, .25, .05],
                                      .70 * noise + .30 * speech, None]):
        if case == "predictable":
            avg = np.full(400, .5)
            prev = np.zeros(400, dtype=int)
            cats = np.empty((400, 400), dtype=int)
            for t in range(400):
                pi = np.select([prev == 3, prev == 1, prev == 2],
                               [np.clip(.95 - .5 * avg, .05, .98), .05, 1.0],
                               np.clip(.2 + .7 * avg, .05, .95))
                prob = (1 - pi[:, None]) * noise + pi[:, None] * speech
                prev = np.argmax(rng.random((400, 1)) <= prob.cumsum(axis=1), axis=1)
                cats[:, t] = prev
                avg = .9 * avg + .1 * (prev == 3)
        elif case == "A5":
            cats = rng.choice(4, size=(400, 1000), p=[.104, .256, .14, .50])
            bounds, ceiling = (.9, .4, .6, .2), .6 + .4 * .2 / 1.1
        else:
            cats = rng.choice(4, size=(400, 400), p=.5 * np.array(component) + .5 * speech)
        yield case, bounds, ceiling, cats


def simulate(cats, scores):
    """Finite-horizon reference in wealth space. Rust uses log space for long streams."""
    n = len(cats)
    wealth = np.ones((8, n, 6))
    bets = .06 * wealth
    scale = wealth.copy()
    hits = np.zeros((4, n), dtype=np.int64)
    with np.errstate(over="raise", invalid="raise"):
        for t, categories in enumerate(cats.T):
            k = int(np.count_nonzero(STARTS <= t))
            x = scores[categories][None]
            factor = 1 + bets[:k] * x
            wealth[:k] *= factor
            gradient = x / factor
            scale[:k] += gradient ** 2
            np.clip(bets[:k] + ETA * gradient / scale[:k], 0, .85, out=bets[:k])
            # Inactive offsets still contribute their initial wealth.
            z = np.einsum("ijk,i->kj", wealth, WEIGHTS)
            mix = np.stack([z[0], z[1:3].mean(0), z[1:4].mean(0), z[1:].mean(0)])
            hits[(hits == 0) & (mix >= 1 / .03)] = t + 1
    return hits


def compare_rust(lines, expected):
    run = subprocess.run(["cargo", "run", "--quiet", "--locked", "--offline", "--release",
                          "--example", "replay"], input="\n".join(lines) + "\n",
                         cwd=ROOT, text=True, stdout=subprocess.PIPE, check=True)
    observed = [int(l) for l in run.stdout.splitlines()]
    if observed != expected:
        raise RuntimeError("Rust first crossings disagree with the reference")
    print(f"Rust matched all {len(expected)} M4 first-crossing times, including misses.", file=sys.stderr)


def run(check_rust):
    output = io.StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(("scenario", "method", "streams", "alarms", "rate_pct", "median_hit", "restricted_mean"))
    records, expected = [], []
    for case, bounds, threshold, cats in streams():
        hits = simulate(cats, increments(bounds, threshold))
        for method, first in enumerate(hits, 1):
            count = int(np.count_nonzero(first))
            median = f"{np.median(first[first > 0]):.1f}" if count else ""
            restricted = np.where(first > 0, first, cats.shape[1]).mean()
            writer.writerow([case, f"M{method}", len(first), count, f"{100 * count / len(first):.2f}",
                             median, f"{restricted:.4f}"])
        if check_rust:
            prefix = " ".join(map(str, bounds)) + " "
            alphabet = np.frombuffer(b"LBDH", dtype=np.uint8)
            records.extend(prefix + seq.tobytes().decode("ascii") for seq in alphabet[cats])
            expected.extend(hits[-1].tolist())
    if check_rust:
        compare_rust(records, expected)
    return output.getvalue()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rust", action="store_true", help="compare M4 against the Rust crate")
    parser.add_argument("--check", action="store_true", help="compare all cells with the frozen summary")
    args = parser.parse_args()
    result = run(args.rust)
    if args.check:
        if result != (ROOT / "results/synthetic.csv").read_text(encoding="utf-8"):
            sys.exit("Mismatch with results/synthetic.csv")
        print("All 28 method/scenario rows match the reference.")
    else:
        sys.stdout.write(result)
