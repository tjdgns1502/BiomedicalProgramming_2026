use std::{env, fs, io::{BufWriter, Write}, thread, time::Instant};

#[link(name = "m")]
unsafe extern "C" { fn erfc(x: f64) -> f64; }

fn normal(x: f64) -> f64 { unsafe { 0.5 * erfc(-x / std::f64::consts::SQRT_2) } }
fn inverse(p: f64) -> f64 {
    let (mut lo, mut hi) = (-12.0, 12.0);
    for _ in 0..80 {
        let mid = (lo + hi) / 2.0;
        if normal(mid) < p { lo = mid; } else { hi = mid; }
    }
    (lo + hi) / 2.0
}

fn mean(xs: &[f64]) -> f64 { xs.iter().sum::<f64>() / xs.len() as f64 }

fn indexed_mean(row: &[u8], data: &[f64]) -> f64 {
    row.chunks_exact(4)
        .map(|id| data[u32::from_le_bytes(id.try_into().unwrap()) as usize])
        .sum::<f64>() / data.len() as f64
}

fn acceleration(c: &[f64], t: &[f64]) -> Result<f64, String> {
    let mut jack = Vec::with_capacity(c.len() + t.len());
    for (group, other, direction) in [(c, mean(t), -1.0), (t, mean(c), 1.0)] {
        for omit in 0..group.len() {
            let sum = group.iter().enumerate().filter(|(i, _)| *i != omit)
                .map(|(_, x)| x).sum::<f64>();
            jack.push(direction * (sum / (group.len() - 1) as f64 - other));
        }
    }
    let center = mean(&jack);
    let squares = jack.iter().map(|x| (center - x).powi(2)).sum::<f64>();
    let cubes = jack.iter().map(|x| (center - x).powi(3)).sum::<f64>();
    let a = cubes / (6.0 * squares.powf(1.5));
    if a.is_finite() { Ok(a) } else { Err("Degenerate jackknife acceleration".into()) }
}

fn endpoint(z0: f64, a: f64, alpha: f64, count: usize) -> Result<usize, String> {
    let z = z0 + inverse(alpha);
    let denominator = 1.0 - a * z;
    if denominator <= 0.0 || !denominator.is_finite() {
        return Err("Undefined BCa adjusted probability".into());
    }
    let p = normal(z0 + z / denominator);
    Ok(((p * count as f64).floor() as usize).min(count - 1))
}

fn run() -> Result<(), Box<dyn std::error::Error>> {
    let args: Vec<String> = env::args().collect();
    if !(args.len() == 5 || args.len() == 6) {
        return Err("Usage: bca groups.txt indices.bin resamples threads [distribution.csv]".into());
    }
    let groups = fs::read_to_string(&args[1])?;
    let groups: Vec<Vec<f64>> = groups.lines().map(|line| {
        line.split_whitespace().map(str::parse).collect()
    }).collect::<Result<_, _>>()?;
    if groups.len() != 2 || groups.iter().any(|g| g.len() < 2 || g.iter().any(|x| !x.is_finite())) {
        return Err("Expected two lines of finite group values with n >= 2 per group".into());
    }
    let (c, t) = (&groups[0][..], &groups[1][..]);
    let count: usize = args[3].parse()?;
    let workers: usize = args[4].parse()?;
    if count < 2 || workers == 0 { return Err("Need at least two draws and one thread".into()); }
    let stride = 4 * (c.len() + t.len());
    let mut raw = vec![0u8; count.checked_mul(stride).ok_or("Input size overflow")?];
    std::io::Read::read_exact(&mut fs::File::open(&args[2])?, &mut raw)?;
    for row in raw.chunks_exact(stride) {
        for (column, id) in row.chunks_exact(4).enumerate() {
            let limit = if column < c.len() { c.len() } else { t.len() };
            if u32::from_le_bytes(id.try_into().unwrap()) as usize >= limit {
                return Err("Resampling index exceeds its group length".into());
            }
        }
    }
    let start = Instant::now();
    let mut draws = vec![0.0; count];
    let chunk = count.div_ceil(workers.min(count));
    let fill = |output: &mut [f64], rows: &[u8]| {
        for (out, row) in output.iter_mut().zip(rows.chunks_exact(stride)) {
            let (ic, it) = row.split_at(c.len() * 4);
            *out = indexed_mean(it, t) - indexed_mean(ic, c);
        }
    };
    if workers == 1 {
        fill(&mut draws, &raw);
    } else {
        thread::scope(|scope| {
            for (out, rows) in draws.chunks_mut(chunk).zip(raw.chunks(chunk * stride)) {
                let fill = &fill;
                scope.spawn(move || fill(out, rows));
            }
        });
    }
    if draws.iter().any(|x| !x.is_finite()) { return Err("Non-finite bootstrap estimate".into()); }
    let estimate = mean(t) - mean(c);
    if !estimate.is_finite() { return Err("Non-finite estimate".into()); }
    let less = draws.iter().filter(|&&x| x < estimate).count();
    if less == 0 || less == count { return Err("Degenerate bootstrap bias correction".into()); }
    let bias = inverse(less as f64 / count as f64);
    let a = acceleration(c, t)?;
    let lo = endpoint(bias, a, 0.025, count)?;
    let hi = endpoint(bias, a, 0.975, count)?;
    if lo > hi { return Err("BCa endpoints are inverted".into()); }
    let mut sorted = draws.clone();
    sorted.sort_unstable_by(f64::total_cmp);
    let ms = start.elapsed().as_secs_f64() * 1000.0;
    println!("{count},{workers},{estimate:.17},{bias:.17},{a:.17},{lo},{hi},{:.17},{:.17},{ms:.6}", sorted[lo], sorted[hi]);
    if let Some(destination) = args.get(5) {
        let mut writer = BufWriter::new(fs::File::create(destination)?);
        for x in draws { writeln!(writer, "{x:.17}")?; }
        writer.flush()?;
    }
    Ok(())
}

fn main() {
    if let Err(error) = run() {
        eprintln!("{error}");
        std::process::exit(1);
    }
}
