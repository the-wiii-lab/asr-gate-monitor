//! One clip per input letter. This example assumes illustrative calibration bounds.
use asr_gate_monitor::{ClipCategory, FourCategoryBounds, FourCategoryEProcess};
fn main() {
    let input = std::env::args()
        .nth(1)
        .unwrap_or_else(|| "LBHLBH".repeat(6) + &"D".repeat(20));
    let bounds = FourCategoryBounds {
        l0: 0.9,
        v: 0.4,
        u: 0.6,
        u_h: 0.2,
    };
    let mut monitor = FourCategoryEProcess::try_new(bounds, 0.03).unwrap();
    println!("step,category,log_wealth,first_crossing,alarm");
    for c in input.chars() {
        let cat = match c {
            'L' => ClipCategory::L,
            'B' => ClipCategory::B,
            'D' => ClipCategory::D,
            'H' => ClipCategory::H,
            _ => {
                eprintln!("Use only L, B, D or H.");
                std::process::exit(2)
            }
        };
        let s = monitor.observe(cat);
        println!(
            "{},{c},{:.6},{},{}",
            s.step, s.log_wealth_mix, s.crossed_now, s.alarm_ville
        );
    }
}
