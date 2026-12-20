//! Welding follows first use in the index stream. A duplicate position
//! connects parts across a normal or texture seam, but an unused source
//! index is still an error, even if a different index has the same point.
use kernel::Result;
use std::collections::HashMap;

pub(super) struct Connectivity {
    // Lookups only. No numbering or error selection depends on table order.
    points: HashMap<[u32; 3], u32>,
    representative: Vec<Option<u32>>,
    parent: Vec<usize>,
    rank: Vec<u8>,
    joins: usize,
}

impl Connectivity {
    pub fn new(vertices: usize) -> Self {
        Self {
            points: HashMap::with_capacity(vertices),
            representative: vec![None; vertices],
            parent: (0..vertices).collect(),
            rank: vec![0; vertices],
            joins: 0,
        }
    }

    pub fn weld(&mut self, positions: &[[f32; 3]], index: u32) -> Result<u32> {
        let i = index as usize;
        let cached = self
            .representative
            .get_mut(i)
            .ok_or_else(|| format!("glTF index {index} outside vertex range"))?;
        Ok(*cached.get_or_insert_with(|| {
            let key = positions[i].map(|v| if v == 0. { 0 } else { v.to_bits() });
            *self.points.entry(key).or_insert(index)
        }))
    }

    fn root(&mut self, mut i: usize) -> usize {
        while self.parent[i] != i {
            self.parent[i] = self.parent[self.parent[i]];
            i = self.parent[i];
        }
        i
    }

    // Only the component count is observable. Joining two edges of
    // each triangle avoids keeping adjacency lists for the whole mesh.
    pub fn join(&mut self, a: u32, b: u32) {
        let mut a = self.root(a as usize);
        let mut b = self.root(b as usize);
        if a == b {
            return;
        }
        if self.rank[a] < self.rank[b] {
            std::mem::swap(&mut a, &mut b);
        }
        self.parent[b] = a;
        if self.rank[a] == self.rank[b] {
            self.rank[a] += 1;
        }
        self.joins += 1;
    }

    pub fn counts(&self) -> (usize, usize) {
        let unused = self.representative.iter().filter(|v| v.is_none()).count();
        (self.points.len() - self.joins, unused)
    }
}

#[test]
fn welding_tracks_components_and_unused_indices_separately() {
    // All subsets, in both face orders. The last two triangles can
    // connect islands via points with duplicate indices and signed zeros.
    let faces = [
        [0, 1, 2],
        [3, 4, 5],
        [6, 7, 8],
        [0, 2, 9],
        [6, 8, 10],
        [11, 12, 13],
        [14, 15, 16],
        [11, 13, 17],
        [9, 14, 17],
    ];
    let ids = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 0, 2, 4, 5, 7, 8, 10];
    let mut positions = ids.map(|id| [id as f32, 0., 0.]);
    positions[11] = [-0., -0., 0.];
    for mask in 0..(1 << faces.len()) {
        for reverse in [false, true] {
            let mut mesh = Connectivity::new(positions.len());
            let mut used = [false; 18];
            let mut canonical = [None; 11];
            let mut reach = [0_u16; 11];
            for i in 0..faces.len() {
                let i = if reverse { faces.len() - 1 - i } else { i };
                if mask & (1 << i) == 0 {
                    continue;
                }
                let [a, b, c] = faces[i].map(|idx| {
                    let p = ids[idx];
                    used[idx] = true;
                    for v in faces[i] {
                        reach[p] |= 1 << ids[v];
                    }
                    let representative = mesh.weld(&positions, idx as u32).unwrap();
                    assert_eq!(representative, *canonical[p].get_or_insert(idx as u32));
                    representative
                });
                mesh.join(a, b);
                mesh.join(b, c);
            }
            // Independent reachability by transitive closure.
            for k in 0..reach.len() {
                for j in 0..reach.len() {
                    if reach[j] & (1 << k) != 0 {
                        reach[j] |= reach[k];
                    }
                }
            }
            reach.sort_unstable();
            let components = reach
                .iter()
                .enumerate()
                .filter(|&(i, &r)| r != 0 && (i == 0 || reach[i - 1] != r))
                .count();
            assert_eq!(
                mesh.counts(),
                (components, used.iter().filter(|v| !**v).count()),
                "mask {mask} reverse {reverse}"
            );
        }
    }
}

#[test]
fn a_bad_index_cannot_claim_a_representative() {
    let mut mesh = Connectivity::new(3);
    for i in [3, u32::MAX] {
        assert_eq!(
            mesh.weld(&[[1., 0., 0.]; 3], i).unwrap_err().to_string(),
            format!("glTF index {i} outside vertex range")
        );
    }
    assert_eq!(mesh.counts(), (0, 3));
}
