//! Read one independent epoch per line: L0 v u UH categories. Zero denotes no crossing.
use asr_gate_monitor::{ClipCategory, FourCategoryBounds, FourCategoryEProcess};
use std::io::{self, BufRead};

fn replay(line: &str) -> Result<u64, &'static str> {
    let mut parts = line.split_whitespace();
    let mut next = || {
        parts
            .next()
            .and_then(|x| x.parse::<f64>().ok())
            .ok_or("expected four numeric bounds")
    };
    let bounds = FourCategoryBounds {
        l0: next()?,
        v: next()?,
        u: next()?,
        u_h: next()?,
    };
    let stream = parts.next().ok_or("missing stream")?;
    if parts.next().is_some() {
        return Err("unexpected extra field");
    }
    let mut m = FourCategoryEProcess::try_new(bounds, 0.03).map_err(|_| "invalid bounds")?;
    let mut first = 0;
    for c in stream.bytes() {
        let cat = match c {
            b'L' => ClipCategory::L,
            b'B' => ClipCategory::B,
            b'D' => ClipCategory::D,
            b'H' => ClipCategory::H,
            _ => return Err("expected L, B, D or H"),
        };
        let step = m.observe(cat);
        if step.crossed_now {
            first = step.step;
        }
    }
    Ok(first)
}

fn main() -> io::Result<()> {
    for (i, line) in io::stdin().lock().lines().enumerate() {
        let first = replay(&line?).map_err(|message| {
            io::Error::new(
                io::ErrorKind::InvalidInput,
                format!("line {}: {message}", i + 1),
            )
        })?;
        println!("{first}");
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn rejects_malformed_rows() {
        for row in [
            "",
            "0.9 0.4 0.6 0.2",
            "0.9 0.6 0.4 0.2 L",
            "0.9 0.4 0.6 0.2 DX",
            "0.9 0.4 0.6 0.2 D H",
        ] {
            assert!(replay(row).is_err());
        }
        assert_eq!(replay("0.9 0.4 0.6 0.2 H"), Ok(0));
    }
}
