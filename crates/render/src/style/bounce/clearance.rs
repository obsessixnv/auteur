//! Conservative coverage of stationary art. These immutable cells are
//! additional sight obstacles, never simulation bodies or material tests.
use kernel::Result;

type Vector = [f64; 3];
type Index = [usize; 3];
const MAX_BRICKS: usize = 350_000;
const MAX_TILES: usize = 131_072;
const VISITS: usize = 160_000_000;
const EDGE: f64 = 1e-6;

/// Each 8 x 8 x 6 brick uses 64 printable characters. Each character holds
/// the six Z bits for one XY column. The directory reserves zero for air.
struct Grid {
    size: Index,
    bricks: Index,
    data: Vec<[u8; 64]>,
    visits: usize,
}

impl Grid {
    fn new(size: Index) -> Result<Self> {
        if size.iter().any(|&n| !(1..=4096).contains(&n)) {
            return Err("use 1–4096 clearance cells on each axis".into());
        }
        let [x, y, z] = size;
        let bricks = [x.div_ceil(8), y.div_ceil(8), z.div_ceil(6)];
        let count = bricks.iter().product::<usize>();
        if count > MAX_BRICKS {
            return Err("clearance exceeds 350000 bricks of 8 × 8 × 6 cells".into());
        }
        Ok(Self {
            size,
            bricks,
            data: vec![[0; 64]; count],
            visits: VISITS,
        })
    }

    fn set(&mut self, [x, y, z]: Index) {
        let [nx, ny, _] = self.bricks;
        let page = x / 8 + nx * (y / 8 + ny * (z / 6));
        self.data[page][x % 8 + 8 * (y % 8)] |= 1 << (z % 6);
    }

    fn triangle(&mut self, points: [Vector; 3]) -> Result<()> {
        // Closed cells include both sides of a surface on a grid plane.
        let mut lo = [0; 3];
        let mut hi = self.size;
        for i in 0..3 {
            let [a, b, c] = points.map(|p| p[i]);
            lo[i] = (a.min(b).min(c) - EDGE).floor() as usize;
            hi[i] = hi[i].min((a.max(b).max(c) + EDGE).ceil() as usize);
            if lo[i] >= hi[i] {
                return Ok(());
            }
        }
        // The clipped range already tests the three cell face axes.
        // Test the triangle plane and the nine edge cross products too.
        let [a, b, c] = points;
        let edges = [sub(b, a), sub(c, b), sub(a, c)];
        let mut planes = [Plane::default(); 10];
        planes[0] = Plane::new(points, cross(edges[0], edges[1]));
        for (i, edge) in edges.into_iter().enumerate() {
            for j in 0..3 {
                let mut axis = [0.; 3];
                axis[j] = 1.;
                planes[1 + i * 3 + j] = Plane::new(points, cross(edge, axis));
            }
        }
        self.visit(&planes, lo, hi)
    }

    // Subdivide along the longest dimension. Testing whole boxes avoids
    // scanning the full 3D bounding volume of an oblique wall.
    fn visit(&mut self, planes: &[Plane; 10], lo: Index, hi: Index) -> Result<()> {
        self.visits = self
            .visits
            .checked_sub(1)
            .ok_or("clearance visit budget exceeded")?;
        let mut axis = 0;
        for i in 1..3 {
            if hi[i] - lo[i] > hi[axis] - lo[axis] {
                axis = i;
            }
        }
        let half = std::array::from_fn(|i| (hi[i] - lo[i]) as f64 * 0.5);
        let centre = std::array::from_fn(|i| lo[i] as f64 + half[i]);
        if planes.iter().any(|p| p.misses(centre, half)) {
            return Ok(());
        }
        if hi[axis] - lo[axis] == 1 {
            self.set(lo);
            return Ok(());
        }
        let mid = (lo[axis] + hi[axis]) / 2;
        let mut left = hi;
        let mut right = lo;
        left[axis] = mid;
        right[axis] = mid;
        self.visit(planes, lo, left)?;
        self.visit(planes, right, hi)
    }
}

fn sub(a: Vector, b: Vector) -> Vector {
    std::array::from_fn(|i| a[i] - b[i])
}

fn dot(a: Vector, b: Vector) -> f64 {
    a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
}

fn cross([x, y, z]: Vector, [u, v, w]: Vector) -> Vector {
    [y * w - z * v, z * u - x * w, x * v - y * u]
}

#[derive(Clone, Copy, Default)]
struct Plane {
    axis: Vector,
    lo: f64,
    hi: f64,
}
impl Plane {
    fn new(points: [Vector; 3], axis: Vector) -> Self {
        let [x, y, z] = points.map(|p| dot(p, axis));
        let pad = EDGE * axis.iter().map(|n| n.abs()).sum::<f64>();
        Self {
            axis,
            lo: x.min(y).min(z) - pad,
            hi: x.max(y).max(z) + pad,
        }
    }
    fn misses(&self, centre: Vector, half: Vector) -> bool {
        let p = dot(self.axis, centre);
        let r = dot(self.axis.map(f64::abs), half);
        p + r < self.lo || p - r > self.hi
    }
}

/// Numeric string constants are parsed once and indexed without allocating
/// a number array in each rules context. Skip the backslash in double quotes.
fn digit(n: u8) -> char {
    let v = b'0' + (n & 63);
    char::from(v + u8::from(v >= b'\\'))
}

#[derive(Debug)]
pub struct Bake {
    pub triangles: usize,
    pub cells: usize,
    pub occupied: usize,
    pub script: String,
}

impl Grid {
    fn encode(self, origin: Vector, cell: f64, triangles: usize) -> Result<Bake> {
        let mut directory = String::with_capacity(self.data.len() * 3);
        let mut tiles = String::new();
        let mut occupied = 0;
        for block in self.data {
            let page = if block == [0; 64] {
                0
            } else {
                if tiles.len() >= 64 * MAX_TILES {
                    return Err("more than 131072 occupied clearance bricks".into());
                }
                occupied += block.iter().map(|b| b.count_ones() as usize).sum::<usize>();
                tiles.extend(block.map(digit));
                tiles.len() / 64
            };
            for shift in [0, 6, 12] {
                directory.push(digit((page >> shift) as u8));
            }
        }
        if occupied == 0 {
            return Err("no opaque surfaces in the clearance volume".into());
        }
        let [x, y, z] = origin;
        let [nx, ny, nz] = self.size;
        let script = format!(
            "// Generated by eng clearance. Rebuild when stationary geometry changes.\n\
             const bakedClearance = {{\n    x:{x}, y:{y}, z:{z}, cell:{cell}, nx:{nx}, ny:{ny}, nz:{nz},\n    directory:\"{directory}\",\n    tiles:\"{tiles}\"\n}}\n"
        );
        Ok(Bake {
            triangles,
            cells: self.size.iter().product(),
            occupied,
            script,
        })
    }
}

/// Rasterise only the selected static bodies and their explicitly selected
/// fixed mounts. No lighting, texture, window or device input affects a bit.
pub fn bake(
    world: &store::World,
    ids: &[[u64; 2]],
    min: [f32; 3],
    max: [f32; 3],
    cell: f64,
) -> Result<Bake> {
    if !(0.01..=2.).contains(&cell) {
        return Err("clearance cell width must be 0.01–2 metres".into());
    }
    let origin = min.map(f64::from);
    let extent = sub(max.map(f64::from), origin);
    if !min
        .into_iter()
        .chain(max)
        .all(|p| (-100_000.0..=100_000.0).contains(&p))
        || extent.iter().any(|d| *d <= 0.)
    {
        return Err("expected increasing clearance bounds within ±100000 metres".into());
    }
    let mut grid = Grid::new(extent.map(|d| (d / cell).ceil() as usize))?;
    let faces = super::scene::surfaces(world, ids)?;
    for face in &faces {
        let p = face
            .corners()
            .map(|v| sub(v.map(f64::from), origin).map(|d| d / cell));
        grid.triangle(p)?;
    }
    grid.encode(origin, cell, faces.len())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn occupied(grid: &Grid, x: usize, y: usize, z: usize) -> bool {
        let [nx, ny, _] = grid.bricks;
        let col = grid.data[x / 8 + nx * (y / 8 + ny * (z / 6))][x % 8 + 8 * (y % 8)];
        col & (1 << (z % 6)) != 0
    }

    #[test]
    fn thin_oblique_sheet_hits_both_sides_of_the_plane_but_leaves_the_corner_clear() {
        let mut grid = Grid::new([21, 17, 14]).unwrap();
        let [a, b, c] = [[-3., 1.5, 0.1], [20.9, 1.5, 12.9], [0.2, 16.9, 6.9]];
        grid.triangle([a, b, c]).unwrap();
        let mut tested = 0;
        // An independent dense barycentric sample catches dropped steps at
        // directory boundaries as well as over-aggressive half-space tests.
        for u in 0..=200 {
            for v in 0..=(200 - u) {
                let p: Vector = std::array::from_fn(|i| {
                    a[i] + ((b[i] - a[i]) * u as f64 + (c[i] - a[i]) * v as f64) / 200.
                });
                if p[0] >= 0. {
                    let [x, y, z] = p.map(|x| x.floor() as usize);
                    assert!(occupied(&grid, x, y, z), "missed {p:?}");
                    tested += 1;
                }
            }
        }
        assert!(tested > 17_000);
        for z in 0..14 {
            assert!(!occupied(&grid, 20, 16, z));
        }
        let mut reverse = Grid::new([21, 17, 14]).unwrap();
        reverse.triangle([c, b, a]).unwrap();
        assert_eq!(reverse.data, grid.data);
        let mut seam = Grid::new([8, 8, 12]).unwrap();
        seam.triangle([[0., 0., 6.], [8., 0., 6.], [0., 8., 6.]])
            .unwrap();
        let row: Vec<_> = (0..12).filter(|&z| occupied(&seam, 2, 2, z)).collect();
        assert_eq!(row, [5, 6]);
    }

    #[test]
    fn bounds_work_and_printable_encoding_are_limited() {
        for size in [[0, 1, 1], [4097, 1, 1], [4096; 3]] {
            assert!(Grid::new(size).is_err());
        }
        let mut grid = Grid::new([2; 3]).unwrap();
        grid.visits = 1;
        assert!(
            grid.triangle([[0., 0., 0.], [1., 2., 0.], [0., 2., 1.]])
                .is_err()
        );
        let alphabet: std::collections::BTreeSet<_> = (0..64).map(digit).collect();
        assert_eq!(alphabet.len(), 64);
        assert!(
            alphabet
                .iter()
                .all(|&x| x.is_ascii_graphic() && x != '"' && x != '\\')
        );
    }

    #[test]
    fn static_coverage_ignores_paint_but_rejects_moving_or_omitted_surfaces() {
        let wall = |extra: &str| {
            store::parse(&format!("1.body static\n1.shape box 1 1 1\n1.position 0 0 0\n1.collision off\n{extra}world.complete\n")).unwrap()
        };
        let w = wall("");
        let ar = |w: &store::World, ids: &[[u64; 2]]| bake(w, ids, [-2.; 3], [2.; 3], 0.125);
        let ids = &[[1, 1]];
        let first = ar(&w, ids).unwrap();
        assert_eq!(first.occupied, 10 * 10 * 10 - 6 * 6 * 6);
        assert_eq!(first.triangles, 12);
        assert_eq!(
            first.script,
            ar(&wall("1.colour .1 .2 .3\n"), ids).unwrap().script
        );
        for invalid in [&[][..], &[[1, 1], [1, 1]], &[[3, 3]], &[[7, 4]]] {
            assert!(ar(&w, invalid).is_err());
        }
        assert!(ar(&wall("1.opacity fading\nvalue.fading 1\n"), ids).is_err());
        let dynamic = wall("2.body dynamic\n2.position 0 0 1\n2.shape box 1 1 1\n");
        assert!(ar(&dynamic, &[[1, 2]]).is_err());
        assert_eq!(first.script, ar(&dynamic, ids).unwrap().script);
        for cell in [0., f64::NAN, -1., 3., 0.0001] {
            assert!(bake(&w, ids, [-1.; 3], [1.; 3], cell).is_err());
        }
        for (min, max) in [
            ([1.; 3], [1.; 3]),
            ([-5.; 3], [-4.; 3]),
            ([f32::INFINITY; 3], [0.; 3]),
        ] {
            assert!(bake(&w, ids, min, max, 0.05).is_err());
        }
    }
}
