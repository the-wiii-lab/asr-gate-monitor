# Reproduction reports

A short, reproducible example is most useful. Include the Git revision, `rustc --version`, operating system, command, expected result and observed result. Identify whether the comparison concerns the static distribution test or a sequential alarm.

For a sequential discrepancy, supply a synthetic L/B/D/H sequence, the four calibration bounds, crossing budget and reset points. Include the first unexpected step. Remove personal paths and identifiers. Keep recordings, transcripts, participant data and credentials out of public reports.

Before proposing a code change, run `cargo fmt --all -- --check` and `cargo test --locked --offline --all-targets`. Explain the discrepancy and include a test that captures it. Discuss changes to mathematical assumptions separately from implementation fixes.
