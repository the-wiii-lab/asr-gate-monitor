//! Count allocator calls during updates on the test thread.
//! Only this test binary installs the allocator. The library forbids unsafe code.
use asr_gate_monitor::{ClipCategory, FourCategoryBounds, FourCategoryEProcess};
use std::alloc::{GlobalAlloc, Layout, System};
use std::cell::Cell;
use std::hint::black_box;

thread_local! {
    static CALLS: Cell<usize> = const { Cell::new(0) };
}

struct CountCalls;

// SAFETY: System handles all storage. The thread-local counter needs no heap
// storage, tolerates teardown, and never touches the returned bytes.
unsafe impl GlobalAlloc for CountCalls {
    unsafe fn alloc(&self, layout: Layout) -> *mut u8 {
        let _ = CALLS.try_with(|c| c.set(c.get().wrapping_add(1)));
        // SAFETY: Forward the caller's layout without modification.
        unsafe { System.alloc(layout) }
    }

    unsafe fn dealloc(&self, ptr: *mut u8, layout: Layout) {
        // SAFETY: The pointer originated from System with the supplied layout.
        unsafe { System.dealloc(ptr, layout) }
    }
}

#[global_allocator]
static ALLOCATOR: CountCalls = CountCalls;

#[test]
fn m4_updates_do_not_allocate_on_the_test_thread() {
    let bounds = FourCategoryBounds {
        l0: 0.90,
        v: 0.40,
        u: 0.60,
        u_h: 0.20,
    };
    let mut monitor = FourCategoryEProcess::try_new(bounds, 0.03).unwrap();
    let before_control = CALLS.get();
    let control = black_box(Box::new(42_u64));
    assert!(
        CALLS.get() > before_control,
        "allocation counter is inactive"
    );
    drop(control);

    use ClipCategory::{B, D, H, L};
    let mut alarm = false;
    let before = CALLS.get();
    for i in 0..1024 {
        let category = if i < 512 { [L, B, D, H][i % 4] } else { D };
        let step = black_box(monitor.observe(black_box(category)));
        alarm |= step.crossed_now;
    }
    let after = CALLS.get();
    assert_eq!(before, after, "allocation during the M4 update loop");
    assert!(alarm, "the test must cover a threshold crossing");
}
