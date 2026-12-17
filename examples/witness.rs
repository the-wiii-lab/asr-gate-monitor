//! Compare two laws with exactly the same admission probability.
use asr_gate_monitor::{ClipCategory, FourCategoryBounds};

fn main() {
    use ClipCategory::*;
    let bounds = FourCategoryBounds {
        l0: 0.9,
        v: 0.4,
        u: 0.6,
        u_h: 0.2,
    };
    bounds.validate().unwrap();
    for (label, d, expected) in [("reference", 0.040, true), ("A5", 0.140, false)] {
        let [l, b, d, h] = [0.104, 0.256, d, 0.640 - d];
        let mut means = [0.0; 5];
        for (category, mass) in [(L, l), (B, b), (D, d), (H, h)] {
            for (mean, g) in means.iter_mut().zip(bounds.raw_increments(category)) {
                *mean += mass * g;
            }
        }
        let feasible = bounds.is_feasible_checked(l, b, d, h).unwrap();
        assert_eq!(feasible, expected);
        for (index, g) in means.iter().enumerate() {
            assert_eq!(*g > 1e-12, !expected && index == 3);
        }
        println!(
            "{label:<9}  admitted={:.3}  G4={:+.6}  feasible={feasible}",
            d + h,
            means[3]
        );
    }
}
