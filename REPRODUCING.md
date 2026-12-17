# Reproducing the simulations

Run the commands from the repository root. Rust and Cargo are enough for the monitor and the examples. The simulations use Python 3.13, NumPy and SciPy. All experiment inputs are synthetic.

## Check the Rust monitor

```sh
cargo test --locked --offline --all-targets
cargo run --quiet --locked --offline --example witness
cargo run --quiet --locked --offline --example stream
```

The [witness example](examples/witness.rs) evaluates the five constraints on two probability vectors. With the category order L, B, D, H, the first is (0.104, 0.256, 0.040, 0.600) and the second is (0.104, 0.256, 0.140, 0.500).

```text
reference  admitted=0.640  G4=-0.038889  feasible=true
A5         admitted=0.640  G4=+0.086111  feasible=false
```

The [stream example](examples/stream.rs) prints one CSV row per clip. At clip 42 the log wealth first exceeds the log threshold of about 3.507.

```csv
step,category,log_wealth,first_crossing,alarm
42,D,3.585738,true,true
```

The alarm stays true through clip 56. The first crossing flag returns to false on clip 43. The [integration test](tests/public_api.rs) checks this behavior and the reset. The [allocation test](tests/no_alloc.rs) counts allocations during 1,024 Rust updates on one thread, after initialization.

## Calibration and alarms

Use a fixed gate and an independent calibration sample. Let R denote rejection (L or B). The calibration bounds in [FourCategoryBounds](src/lib.rs) describe the noise and speech components.

| Field | Bound | Example |
|---|---|---:|
| `l0` | Lower bound on the probability of R for noise | 0.90 |
| `v` | Lower bound on the probability of B given R for noise | 0.40 |
| `u` | Upper bound on the probability of B given R for noise | 0.60 |
| `u_h` | Upper bound on the probability of an outcome outside H for speech | 0.20 |

The examples use illustrative values. For your gate, use finite bounds satisfying `0 < l0 < 1`, `0 < v < u < 1` and `0 <= u_h < 1`. The constructor accepts a crossing budget `delta_v` in (0, 0.5].

For the false-alarm guarantee, conditional on the past, the next outcome must follow a mixture of noise and speech distributions satisfying the calibrated bounds at every step. The mixture weight may depend on that past. Persistent noise can violate the assumption even if the overall category frequencies look reasonable.

With valid calibration bounds, M4 uses the threshold `1 / delta_v`. For example, four calibration error budgets of 0.005 each and a crossing budget of 0.03 give a total false-alarm bound of 0.05 for **one monitoring epoch**. Allocate a total error budget across restarts if you need a guarantee over multiple epochs. Calling `reset()` clears the monitor state.

### Replay category streams

Run `cargo run --quiet --locked --offline --example replay`. Supply one line per epoch on standard input, in the form `l0 v u u_h sequence`. The example fixes `delta_v` at 0.03. It prints the first crossing step, indexed from one, or zero if the stream ends without an alarm.

```text
0.90 0.40 0.60 0.20 LBHLBH
0.90 0.40 0.60 0.20 LBHLBHLBHLBHLBHLBHLBHLBHLBHLBHLBHLBHDDDDDDDDDDDDDDDDDDDD
```

The two output lines should contain `0` and `42`.

## Run the Python checks

Create a virtual environment with `python -m venv .venv` using Python 3.13.

| Shell | Activate the environment |
|---|---|
| Windows PowerShell | `.venv\Scripts\Activate.ps1` |
| macOS or Linux (bash or zsh) | `. .venv/bin/activate` |

Install the [pinned versions](experiments/requirements.txt) once. Subsequent checks run offline.

```sh
python -m pip install -r experiments/requirements.txt
python scripts/stream_figure.py --check
python experiments/synthetic.py --check --rust
python experiments/geometry.py
```

| Check | Expected result |
|---|---|
| [Stream chart](scripts/stream_figure.py) | The SVG matches all 56 Rust updates. |
| [Paired simulations](experiments/synthetic.py) | All 28 rows match the reference CSV. Rust and Python agree on the first crossing or absence of an alarm for all 2,800 M4 streams. |
| [Feasibility](experiments/geometry.py) | 1,650 of 3,000 linear programs are feasible. The five inequalities agree with the solver in every case. |

## Reading the results

Each scenario uses 400 streams. All four methods see the same sequences within a scenario. M1 uses a single upper-tail comparator. M2 combines the first two constraints. M3 adds a third, and M4 uses all five. The Rust implementation runs M4. Python supplies the four-way comparison.

[synthetic.py](experiments/synthetic.py) uses NumPy PCG64 with seed `36900`. The `iid` case uses a fixed mixture and `predictable` changes its speech weight using past outcomes. A1–A4 vary the component distribution. A5 uses the shifted vector from the witness example and runs for 1,000 clips per stream. All other scenarios run for 400 clips. The [linear programming comparison](experiments/geometry.py) uses seed `361216`.

In [synthetic.csv](results/synthetic.csv), `alarms` counts streams that cross by the horizon. `rate_pct` expresses that count as a percentage. `median_hit` uses streams that cross and is blank if none cross. `restricted_mean` uses the horizon for a stream with no crossing.

For example, in A5 the fourth constraint has a positive mean. M4 raises an alarm in 135 of 400 streams by clip 1,000. A distribution can violate a constraint while many individual streams finish without an alarm.

To generate a separate table, run `python experiments/synthetic.py > simulation.csv`. Include the revision, command and first difference in a [reproduction report](CONTRIBUTING.md).
