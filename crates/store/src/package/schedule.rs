//! Keep mesh reads that share an image close together. The ordinary
//! importer remains the only source of pixels.
use rmcp::serde_json::{self, Value};
use std::{cmp::Reverse, collections::BTreeMap, path::Path};

pub(super) const CAMPAIGN: usize = 512;

/// An optional hint for the queue. Read only small, local documents.
/// Never open a URI here. A missing, malformed or stale hint can only
/// change worker order. Full validation still runs on every model.
fn hint<'a>(dir: &Path, file: &'a str) -> Option<(&'a Path, String)> {
    let path = Path::new(file);
    if path.extension()?.to_str()? != "gltf" {
        return None;
    }
    let bytes = crate::asset::bytes(dir, path, 16 * 1024).ok()?;
    let root: Value = serde_json::from_slice(&bytes).ok()?;
    let uri = root.get("images")?.get(0)?.get("uri")?.as_str()?;
    if uri.is_empty() || uri.len() > 256 || uri.starts_with("data:") {
        return None;
    }
    Some((path.parent()?, uri.to_owned()))
}

pub(super) fn group(dir: &Path, jobs: &mut [(usize, (&str, bool))]) {
    // On very large queues every worker can end up waiting for one PNG.
    // Alternate adjacent sets so a second decode can make progress
    // without spreading readers across the whole campaign.
    let width = if jobs.len() >= CAMPAIGN { 2 } else { 1 };
    let mut sets = BTreeMap::new();
    let mut counts = Vec::new();
    let mut order = Vec::with_capacity(jobs.len());
    for &(_, (file, _)) in jobs.iter() {
        let next = counts.len();
        let set = match hint(dir, file) {
            Some(key) => *sets.entry(key).or_insert(next),
            None => next,
        };
        if set == next {
            counts.push(0usize);
        }
        order.push((set / width, counts[set], set % width));
        counts[set] += 1;
    }
    // Workers pop from the back.
    jobs.sort_unstable_by_key(|&(i, _)| Reverse(order[i]));
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::fs;

    #[test]
    fn campaign_pairs_decode_sets_in_first_use_order_and_drain_the_longer_one() -> kernel::Result<()>
    {
        let root = std::env::temp_dir().join(format!("auteur-pairs-{}", std::process::id()));
        fs::create_dir_all(&root)?;
        let mut files = Vec::new();
        for (uri, count) in [("z", 300), ("a", 128), ("c", 2), ("", 1), ("b", 81)] {
            for i in 0..count {
                let file = format!("{uri}{i}.gltf");
                if !uri.is_empty() {
                    fs::write(
                        root.join(&file),
                        format!(r#"{{"images":[{{"uri":"{uri}.png"}}]}}"#),
                    )?;
                }
                files.push(file);
            }
        }
        let mut jobs: Vec<_> = files
            .iter()
            .map(|f| (f.as_str(), false))
            .enumerate()
            .collect();
        group(&root, &mut jobs);
        let order: Vec<_> = jobs.into_iter().rev().map(|(i, _)| i).collect();
        let expected: Vec<_> = (0..128)
            .flat_map(|i| [i, 300 + i])
            .chain(128..300)
            .chain([428, 430, 429])
            .chain(431..512)
            .collect();
        assert_eq!(order, expected);
        fs::remove_dir_all(root)?;
        Ok(())
    }

    #[test]
    fn workers_visit_shared_texture_sets_together_in_first_use_order() -> kernel::Result<()> {
        let root = std::env::temp_dir().join(format!("auteur-materials-{}", std::process::id()));
        fs::create_dir_all(root.join("gallery"))?;
        let uses = [
            ("a.gltf", "z.png"),
            ("b.gltf", "b.png"),
            ("gallery/c.gltf", "z.png"),
            ("d.gltf", "z.png"),
            ("e.gltf", "b.png"),
            ("f.gltf", "data:image/png;base64,abc"),
            ("gallery/g.gltf", "z.png"),
            ("h.gltf", "data:image/png;base64,abc"),
        ];
        for (file, uri) in uses {
            fs::write(
                root.join(file),
                format!(r#"{{"images":[{{"uri":"{uri}"}}]}}"#),
            )?;
        }
        let mut jobs: Vec<_> = uses.iter().map(|(f, _)| (*f, false)).enumerate().collect();
        // Even a well-formed file that would share the first map
        // must stay in its own place above the hint size limit.
        fs::write(
            root.join("huge.gltf"),
            format!(
                r#"{{"images":[{{"uri":"z.png"}}]}}{}"#,
                " ".repeat(20 * 1024)
            ),
        )?;
        fs::write(root.join("bad.gltf"), b"{")?;
        fs::write(
            root.join("long.gltf"),
            format!(r#"{{"images":[{{"uri":"{}"}}]}}"#, "x".repeat(257)),
        )?;
        jobs.extend([
            (8, ("huge.gltf", true)),
            (9, ("missing.gltf", false)),
            (10, ("b.gltf", true)),
            (11, ("bad.gltf", true)),
            (12, ("long.gltf", true)),
            (13, ("bad.gltf", false)),
            (14, ("long.gltf", false)),
        ]);
        group(&root, &mut jobs);
        let mut order = Vec::new();
        while let Some((i, _)) = jobs.pop() {
            order.push(i);
        }
        assert_eq!(order, [0, 3, 1, 4, 10, 2, 6, 5, 7, 8, 9, 11, 12, 13, 14]);
        fs::remove_dir_all(root)?;
        Ok(())
    }
}
