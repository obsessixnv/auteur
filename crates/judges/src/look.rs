//! Read-only picture resemblance. Pixel conversion and frame timing live
//! in the caller, outside the simulation. See decision 0094 for units.
use kernel::Result;
use std::sync::LazyLock;

pub const WIDTH: usize = 256;
pub const HEIGHT: usize = 144;
pub const BYTES: usize = WIDTH * HEIGHT * 3;
pub const VERSION: &str = "look-1";
const SWATCHES: usize = 10;

static LINEAR: LazyLock<[f64; 256]> = LazyLock::new(|| {
    std::array::from_fn(|i| {
        let v = i as f64 / 255.;
        if v <= 0.04045 {
            v / 12.92
        } else {
            ((v + 0.055) / 1.055).powf(2.4)
        }
    })
});

/// Use Oklab for distances. It gives dark colours and perceptually
/// different blues a fairer weight than squared differences in sRGB.
fn lab([r, g, b]: [u8; 3]) -> [f64; 3] {
    let [r, g, b] = [r, g, b].map(|c| LINEAR[c as usize]);
    let l = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b).cbrt();
    let m = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b).cbrt();
    let s = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b).cbrt();
    [
        0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s,
        1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s,
        0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s,
    ]
}

fn distance(a: [f64; 3], b: [f64; 3]) -> f64 {
    a.into_iter()
        .zip(b)
        .map(|(x, y)| (x - y) * (x - y))
        .sum::<f64>()
        .sqrt()
}

#[derive(Clone, Debug)]
pub struct Swatch {
    pub rgb: [u8; 3],
    pub share: f64,
    lab: [f64; 3],
}

impl Swatch {
    pub fn hex(&self) -> String {
        let [r, g, b] = self.rgb;
        format!("#{r:02X}{g:02X}{b:02X}")
    }
}

#[derive(Clone, Copy, Default)]
struct Bin {
    n: u32,
    sum: [u32; 3],
}

impl Bin {
    fn add(&mut self, other: Self) {
        self.n += other.n;
        for (sum, c) in self.sum.iter_mut().zip(other.sum) {
            *sum += c;
        }
    }
    fn colour(self) -> Swatch {
        let rgb = self.sum.map(|s| ((s + self.n / 2) / self.n) as u8);
        Swatch {
            rgb,
            share: f64::from(self.n) / (WIDTH * HEIGHT) as f64,
            lab: lab(rgb),
        }
    }
}

/// Cover large areas first, then pick bright accents. Membership depends
/// on both area and distance from colours already represented.
fn reduce(bins: Vec<Bin>) -> Vec<Swatch> {
    let mut samples = bins
        .into_iter()
        .filter(|b| b.n != 0)
        .map(|b| (b, b.colour().lab, f64::INFINITY, 0))
        .collect::<Vec<_>>();
    let mut next = samples
        .iter()
        .enumerate()
        .max_by_key(|(_, s)| s.0.n)
        .unwrap()
        .0;
    let mut used = 0;
    for i in 0..SWATCHES {
        let centre = samples[next].1;
        let mut best = 0.;
        used += 1;
        for (id, (bin, lab, near, owner)) in samples.iter_mut().enumerate() {
            let d = distance(*lab, centre);
            if d < *near {
                *owner = i;
                *near = d;
            }
            let merit = *near * *near * f64::from(bin.n).sqrt();
            if merit > best {
                best = merit;
                next = id;
            }
        }
        if best < 1e-10 {
            break;
        }
    }
    let mut clusters = vec![Bin::default(); used];
    for (b, _, _, owner) in samples {
        clusters[owner].add(b);
    }
    let mut result = clusters.into_iter().map(Bin::colour).collect::<Vec<_>>();
    result.sort_by(|a, b| b.share.total_cmp(&a.share).then(a.rgb.cmp(&b.rgb)));
    result
}

#[derive(Clone, Debug)]
pub struct Frame {
    pub colours: Vec<Swatch>,
    pub exposure: f64,
    pub contrast: f64,
    pub detail: f64,
}

fn percentile(hist: &[usize; 256], percent: usize) -> f64 {
    let rank = (WIDTH * HEIGHT * percent).div_ceil(100);
    let mut n = 0;
    for (i, &count) in hist.iter().enumerate() {
        n += count;
        if n >= rank {
            return i as f64 / 255.;
        }
    }
    unreachable!()
}

pub fn measure(raw: &[u8]) -> Result<Frame> {
    if raw.len() != BYTES {
        return Err(format!("expected {BYTES} RGB bytes, got {}", raw.len()).into());
    }
    let mut bins = vec![Bin::default(); 4096];
    let mut hist = [0; 256];
    let mut light = 0.;
    let mut y = Vec::with_capacity(WIDTH * HEIGHT);
    for &[r, g, b] in raw.as_chunks::<3>().0 {
        let [r, g, b] = [r, g, b].map(usize::from);
        let id = (r >> 4) * 256 + (g >> 4) * 16 + (b >> 4);
        bins[id].add(Bin {
            n: 1,
            sum: [r as u32, g as u32, b as u32],
        });
        light += 0.2126 * LINEAR[r] + 0.7152 * LINEAR[g] + 0.0722 * LINEAR[b];
        let luma = (54 * r + 183 * g + 19 * b + 128) >> 8;
        hist[luma] += 1;
        y.push(luma as i32);
    }
    let mut detail = 0;
    for row in 1..HEIGHT - 1 {
        for col in 1..WIDTH - 1 {
            let i = row * WIDTH + col;
            let peak = 4 * y[i] - y[i - 1] - y[i + 1] - y[i - WIDTH] - y[i + WIDTH];
            detail += usize::from(peak.abs() >= 36);
        }
    }
    Ok(Frame {
        colours: reduce(bins),
        exposure: (light / ((WIDTH * HEIGHT) as f64 * 0.18))
            .max(1. / 65536.)
            .log2(),
        contrast: percentile(&hist, 95) - percentile(&hist, 5),
        detail: 100. * detail as f64 / ((WIDTH - 2) * (HEIGHT - 2)) as f64,
    })
}

#[derive(Clone, Copy, Debug)]
pub struct Band(pub f64, pub f64);
impl Band {
    fn miss(self, v: f64) -> f64 {
        (v - self.1).max(self.0 - v).max(0.)
    }
}

#[derive(Clone, Debug)]
pub struct Target {
    pub colours: Vec<Swatch>,
    pub exposure: Band,
    pub contrast: Band,
    pub detail: Band,
    coverage: bool,
}

impl From<Frame> for Target {
    fn from(frame: Frame) -> Self {
        let point = |v| Band(v, v);
        Self {
            colours: frame.colours,
            exposure: point(frame.exposure),
            contrast: point(frame.contrast),
            detail: point(frame.detail),
            coverage: true,
        }
    }
}

fn nearest(a: &[Swatch], b: &[Swatch]) -> f64 {
    a.iter()
        .map(|x| {
            x.share
                * b.iter()
                    .map(|y| distance(x.lab, y.lab))
                    .fold(f64::INFINITY, f64::min)
        })
        .sum()
}

/// For image references, match actual areas. A tiny green square in a
/// blue frame should not match a green landscape with a sliver of sky.
fn coverage(a: &[Swatch], b: &[Swatch]) -> f64 {
    let mut costs = Vec::with_capacity(a.len() * b.len());
    for (i, x) in a.iter().enumerate() {
        for (j, y) in b.iter().enumerate() {
            costs.push((distance(x.lab, y.lab), i, j));
        }
    }
    costs.sort_by(|(x, i, j), (y, k, l)| x.total_cmp(y).then(i.cmp(k)).then(j.cmp(l)));
    let mut left = a.iter().map(|c| c.share).collect::<Vec<_>>();
    let mut right = b.iter().map(|c| c.share).collect::<Vec<_>>();
    let mut sum = 0.;
    for (d, i, j) in costs {
        let used = left[i].min(right[j]);
        sum += used * d;
        left[i] -= used;
        right[j] -= used;
    }
    sum
}

#[derive(Clone, Copy, Debug)]
pub struct Score {
    pub palette_distance: f64,
    pub components: [f64; 4],
    pub total: f64,
}

impl Target {
    pub fn written(
        palette: Vec<[u8; 3]>,
        exposure: Band,
        contrast: Band,
        detail: Band,
    ) -> Result<Self> {
        if !(2..=32).contains(&palette.len()) {
            return Err("give 2 to 32 proposed colours".into());
        }
        for (band, name, lo, hi) in [
            (exposure, "exposure", -16., 3.),
            (contrast, "contrast", 0., 1.),
            (detail, "detail", 0., 100.),
        ] {
            if !(lo..=hi).contains(&band.0) || !(band.0..=hi).contains(&band.1) {
                return Err(
                    format!("invalid {name} band, ordered numbers in {lo}..{hi} required").into(),
                );
            }
        }
        let share = 1. / palette.len() as f64;
        let colours = palette
            .into_iter()
            .map(|rgb| Swatch {
                rgb,
                share,
                lab: lab(rgb),
            })
            .collect();
        Ok(Self {
            colours,
            exposure,
            contrast,
            detail,
            coverage: false,
        })
    }

    pub fn compare(&self, f: &Frame) -> Score {
        let palette = if self.coverage {
            coverage(&self.colours, &f.colours)
        } else {
            // A written palette specifies no areas. The second direction
            // penalises unused accent colours even on an otherwise good fit.
            0.6 * nearest(&f.colours, &self.colours) + 0.4 * nearest(&self.colours, &f.colours)
        };
        let misses = [
            palette / 0.20,
            self.exposure.miss(f.exposure) / 1.8,
            self.contrast.miss(f.contrast) / 0.45,
            self.detail.miss(f.detail) / 20.,
        ];
        let components = misses.map(|err| 100. * (1. - err.min(1.)));
        let total = components
            .iter()
            .zip([0.4, 0.2, 0.2, 0.2])
            .map(|(v, w)| v * w)
            .sum();
        Score {
            palette_distance: palette,
            components,
            total,
        }
    }
}

pub struct Summary {
    pub mean: f64,
    pub tail: f64,
    pub tail_count: usize,
    pub measured: f64,
    pub worst: usize,
    pub best: usize,
}

pub fn summarize(scores: &[Score]) -> Result<Summary> {
    if scores.is_empty() {
        return Err("no film frames to judge".into());
    }
    let mut order: Vec<usize> = (0..scores.len()).collect();
    order.sort_by(|&a, &b| scores[a].total.total_cmp(&scores[b].total).then(a.cmp(&b)));
    let mean = scores.iter().map(|s| s.total).sum::<f64>() / scores.len() as f64;
    let tail_count = order.len().div_ceil(20);
    let tail = order[..tail_count]
        .iter()
        .map(|&i| scores[i].total)
        .sum::<f64>()
        / tail_count as f64;
    Ok(Summary {
        mean,
        tail,
        tail_count,
        measured: 0.8 * mean + 0.2 * tail,
        worst: order[0],
        best: *order.last().unwrap(),
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    fn paint(mut f: impl FnMut(usize, usize) -> [u8; 3]) -> Vec<u8> {
        let mut v = Vec::with_capacity(BYTES);
        for y in 0..HEIGHT {
            for x in 0..WIDTH {
                v.extend(f(x, y));
            }
        }
        v
    }

    #[test]
    fn all_four_measurements_respond_on_twenty_different_images() {
        for seed in 1..=20 {
            let w = 7 + seed * 3;
            let h = 6 + seed % 9;
            let pattern = |x: usize, y: usize| {
                if (x / w + y / h).is_multiple_of(2) {
                    [210, (120 + seed * 2) as u8, 49]
                } else {
                    [20, 62, (22 + seed) as u8]
                }
            };
            let pixels = paint(pattern);
            let source = measure(&pixels).unwrap();
            let target = Target::from(source.clone());
            assert_eq!(target.compare(&source).total, 100.);
            let colours = paint(|x, y| {
                let [r, g, b] = pattern(x, y);
                [b, g, r]
            });
            let exposure = paint(|x, y| pattern(x, y).map(|p| p / 2));
            let contrast = paint(|x, y| pattern(x, y).map(|p| p / 4 + 96));
            let detail = paint(|x, y| {
                pattern(x / 2 * 2, y / 2 * 2)
                    .map(|p| if (x + y) % 2 == 0 { p + 20 } else { p - 20 })
            });
            for (i, p) in [colours, exposure, contrast, detail]
                .into_iter()
                .enumerate()
            {
                let altered = measure(&p).unwrap();
                let score = target.compare(&altered);
                assert!(
                    score.components[i] < 90. && score.total < 99.,
                    "seed {seed} feature {i}: {score:?}"
                );
                match i {
                    1 => assert!(altered.exposure < source.exposure),
                    2 => assert!(altered.contrast < source.contrast),
                    3 => assert!(altered.detail > source.detail),
                    _ => assert!(score.palette_distance > 0.05),
                }
            }
        }
        println!("20/20 exact, all 80 deliberate changes lowered the intended component");
    }

    #[test]
    fn repeated_swatches_must_have_the_right_area_and_a_flash_must_be_named() {
        let frame = |cut| {
            measure(&paint(|x, _| {
                if x < cut {
                    [170, 25, 8]
                } else {
                    [21, 130, 198]
                }
            }))
            .unwrap()
        };
        for seed in 0..20 {
            let left = frame(16 + seed);
            let target = Target::from(left.clone());
            let wrong = target.compare(&frame(WIDTH - 16 - seed));
            assert!(wrong.components[0] < 50.);
            let mut film = vec![target.compare(&left); 41 + seed];
            film[5 + seed] = wrong;
            let totals = summarize(&film).unwrap();
            assert_eq!(totals.worst, 5 + seed);
            assert!(totals.measured < totals.mean && totals.tail < totals.measured);
        }
        assert!(summarize(&[]).is_err());
        assert!(measure(&[0; BYTES - 1]).is_err());
    }

    #[test]
    fn black_is_finite_and_linear_grey_uses_eighteen_percent_as_zero() {
        let black = measure(&vec![0; BYTES]).unwrap();
        assert_eq!(
            (black.exposure, black.contrast, black.detail),
            (-16., 0., 0.)
        );
        let grey = measure(&vec![118; BYTES]).unwrap();
        assert!(grey.exposure.abs() < 0.02);
        let all = measure(&vec![255; BYTES]).unwrap();
        assert!((all.exposure - 2.47393).abs() < 0.001);
    }
}
