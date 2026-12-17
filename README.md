<p align="center">
  <a href="https://github.com/the-wiii-lab"><img src="https://raw.githubusercontent.com/the-wiii-lab/.github/f2ad7365f5aa42e25504e4b049c7921bb5fe32af/profile/assets/avatar.png" width="68" height="68" alt="The Wiii Lab"></a>
</p>

<h1 align="center">ASR Gate Monitor</h1>

<p align="center">Monitoring speech recognition gates when the fraction of speech is unknown</p>

<p align="center">
  <a href="REPRODUCING.md">Reproduce the experiments</a> ·
  <a href="examples/stream.rs">Rust example</a> ·
  <a href="results/synthetic.csv">Results</a> ·
  <a href="CITATION.cff">Cite</a> ·
  <a href="LICENSE">MIT</a>
</p>

A speech gate admits 64% of clips in two streams. In the second stream, more of the admitted clips have weak speech evidence. Can the original calibration still explain both streams?

**M4** checks five constraints on the stream of gate decisions. It takes one outcome per clip, including rejections. The fraction of speech can change with the history of the stream. An alarm gives evidence against the calibration model. Identifying the cause takes additional measurements.

## Try it

Run these commands from the repository root with Rust and Cargo. The Rust crate has no third-party dependencies. The examples run offline with synthetic inputs.

```sh
cargo run --quiet --locked --offline --example witness
cargo run --quiet --locked --offline --example stream
```

The first example moves ten percentage points from strong to weak speech evidence. Both streams admit the same fraction of clips. The fourth constraint, G4, detects the difference at the distribution level.

| Distribution | Gate admission | Weak admissions (D) | Strong admissions (H) | Mean of G4 |
|:---|---:|---:|---:|---:|
| Reference | 64% | 4% | 60% | −0.038889 |
| Shifted (A5) | 64% | 14% | 50% | +0.086111 |

Percentages use all clips as the denominator. A positive mean violates the constraint.

The second example follows a single stream. It repeats `LBHLBH` six times, then supplies 20 consecutive `D` outcomes. M4 first raises an alarm at **clip 42**, the sixth consecutive `D`.

![Log wealth for the 56-clip example crosses the threshold of 3.507 at clip 42.](docs/stream.svg)

## Monitor your own stream

Your gate supplies the outcomes in chronological order. Use the same score, split, admission threshold and strong speech criterion that you used for calibration.

| Outcome | Gate decision | Meaning |
|:---:|:---|:---|
| L | Reject | Score below the lower split |
| B | Reject | Score at or above the split and below the admission threshold |
| D | Admit | Outside the strong speech anchor |
| H | Admit | Inside the strong speech anchor |

For a quick check, pass an uppercase sequence to the example.

```sh
cargo run --quiet --locked --offline --example stream -- LBHLBHDD
```

From a neighboring Rust project, run `cargo add asr-gate-monitor --path ../asr-gate-monitor-release`. Adjust the path if you cloned the repository elsewhere. Replace the illustrative bounds with [your calibration bounds](REPRODUCING.md#calibration-and-alarms).

```rust
use asr_gate_monitor::{ClipCategory, FourCategoryBounds, FourCategoryEProcess};

fn main() {
    let bounds = FourCategoryBounds { l0: 0.90, v: 0.40, u: 0.60, u_h: 0.20 };
    let mut monitor = FourCategoryEProcess::try_new(bounds, 0.03).unwrap();
    for clip in [ClipCategory::L, ClipCategory::B, ClipCategory::H] {
        let step = monitor.observe(clip);
        if step.crossed_now {
            println!("First alarm at clip {}", step.step);
        }
    }
}
```

`crossed_now` is true on the first crossing. `alarm_ville` stays true for the rest of that monitoring epoch. The false-alarm bound depends on the conditional distribution at every step. [Calibration and alarms](REPRODUCING.md#calibration-and-alarms) covers the assumptions and the effect of restarting.

## Reproduce the simulations

[Run the checks](REPRODUCING.md) to compare Rust and Python on **2,800 synthetic streams** and test feasibility against **3,000 linear programs**. The [reference CSV](results/synthetic.csv) contains four methods across seven scenarios. Speech recognition accuracy and timing experiments require separate recordings, models and session logs.

## Authors and citation

Thi Minh Hong Pham, Manh Hung Nguyen and Thi My Linh Nghiem · [The Wiii Lab](https://github.com/the-wiii-lab)

Please cite the [software version](CITATION.cff) you use. To report a discrepancy, follow the [contribution guide](CONTRIBUTING.md).

The authors used ChatGPT, Gemini, Codex and Antigravity to assist with research, proofs, code, testing and documentation. The simulation script generates the results from fixed seeds.

The software and accompanying documentation are available under the [MIT License](LICENSE). The linked lab logo is a separate brand asset.
