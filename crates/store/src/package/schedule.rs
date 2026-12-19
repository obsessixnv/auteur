//! Put independent mesh reads that refer to the same image next to
//! each other. The ordinary importer remains the only source of pixels.
use rmcp::serde_json::{self, Value};
use std::{cmp::Reverse, collections::BTreeMap, path::Path};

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
    // At entry the jobs still have their original ordinals. Keep the
    // order of first use between sets and owner order within a set.
    let mut first = BTreeMap::new();
    let starts: Vec<_> = jobs
        .iter()
        .map(|&(i, (file, _))| match hint(dir, file) {
            Some(key) => *first.entry(key).or_insert(i),
            None => i,
        })
        .collect();
    // Workers pop from the back.
    jobs.sort_unstable_by_key(|&(i, _)| Reverse((starts[i], i)));
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::fs;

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
