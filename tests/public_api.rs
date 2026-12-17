use asr_gate_monitor::{ClipCategory, FourCategoryBounds, FourCategoryEProcess, FourCategoryError};

fn bounds() -> FourCategoryBounds {
    FourCategoryBounds {
        l0: 0.90,
        v: 0.40,
        u: 0.60,
        u_h: 0.20,
    }
}

#[test]
fn probability_vectors_and_joint_constraint() {
    let b = bounds();
    assert_eq!(b.is_feasible_checked(0.104, 0.256, 0.040, 0.600), Ok(true));
    assert_eq!(b.is_feasible_checked(0.104, 0.256, 0.140, 0.500), Ok(false));
    assert_eq!(
        b.is_feasible_checked(0.104, 0.256, 0.140, 0.600),
        Err(FourCategoryError::InvalidProbabilities)
    );
}

#[test]
fn default_stream_crosses_once_and_latches() {
    use ClipCategory::*;
    let mut monitor = FourCategoryEProcess::try_new(bounds(), 0.03).unwrap();
    for (i, c) in [L, B, H, L, B, H]
        .into_iter()
        .cycle()
        .take(36)
        .chain([D; 20])
        .enumerate()
    {
        let update = monitor.observe(c);
        assert_eq!(update.step as usize, i + 1);
        assert_eq!(update.crossed_now, i + 1 == 42);
        assert_eq!(update.alarm_ville, i + 1 >= 42);
    }
    monitor.reset();
    let fresh = monitor.observe(L);
    assert_eq!(fresh.step, 1);
    assert!(!fresh.alarm_ville && !fresh.crossed_now);
}
