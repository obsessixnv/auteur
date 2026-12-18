//! A body marks a joint pivot, with no expectation about human proportions.
//! We never infer a shape, hinge, direction, mass or control from the mesh.
use crate::{
    World,
    model::{DeformMesh, load_deform},
};
use kernel::Result;
use std::{
    collections::{BTreeMap, BTreeSet},
    path::Path,
    sync::Arc,
};

pub type Deforms = BTreeMap<u64, Arc<Deform>>;

#[derive(Clone, Debug, PartialEq)]
pub struct Deform {
    /// Index in this list is the glTF skin's joint index.
    pub parts: Vec<u64>,
    pub asset: Arc<DeformMesh>,
}

impl Deform {
    pub(crate) fn text(&self) -> String {
        let ids = self.parts[1..]
            .iter()
            .map(u64::to_string)
            .collect::<Vec<_>>()
            .join(" ");
        format!("{} {ids}", self.asset.mesh.file)
    }
}

pub(crate) fn attach(dir: &Path, world: &mut World, rows: Vec<(u64, &str, usize)>) -> Result<()> {
    if rows.is_empty() {
        return Ok(());
    }
    let bodies: BTreeSet<_> = world.scene.bodies.iter().map(|b| b.id).collect();
    let mut occupied: BTreeSet<_> = world.skins.values().flat_map(|h| h.parts).collect();
    let mut loaded = BTreeMap::new();
    for (owner, row, line) in rows {
        let field = format!("line {line}: {owner}.deform");
        let mut words = row.split_whitespace();
        let file = words.next().unwrap_or_default();
        if !file.ends_with(".gltf") || !(1..64).contains(&words.clone().count()) {
            return Err(format!("{field} expects a .gltf file and 1 to 63 other body IDs").into());
        }
        let mut parts = vec![owner];
        for word in words {
            parts.push(
                word.parse()
                    .map_err(|_| format!("{field} expects a body ID, got {word}"))?,
            );
        }
        for &id in &parts {
            if !bodies.contains(&id) {
                return Err(format!("{field} needs body {id}").into());
            }
            if !occupied.insert(id) {
                return Err(
                    format!("{field} uses body {id} twice or shares it with another skin").into(),
                );
            }
            if world.models.contains_key(&id) {
                return Err(format!(
                    "{field} conflicts with {id}.model, use a mount for an accessory"
                )
                .into());
            }
            if id != owner && (world.colours.contains_key(&id) || world.roughness.contains_key(&id))
            {
                return Err(format!(
                    "{field} takes colour and roughness on body {owner} only, found on {id}"
                )
                .into());
            }
            if world.lighting.bodies.contains_key(&id) || world.lighting.opacities.contains_key(&id)
            {
                return Err(format!(
                    "{field} cannot use rigid surface or lamp settings on body {id}"
                )
                .into());
            }
        }
        if let std::collections::btree_map::Entry::Vacant(slot) = loaded.entry(file) {
            let mesh = load_deform(dir, file).map_err(|e| format!("{field} {file}: {e}"))?;
            slot.insert(Arc::new(mesh));
        }
        let asset = loaded[file].clone();
        if asset.inverse.len() != parts.len() {
            return Err(format!(
                "{field} {file} needs {} bodies including {owner}, got {}",
                asset.inverse.len(),
                parts.len()
            )
            .into());
        }
        world
            .deforms
            .insert(owner, Arc::new(Deform { parts, asset }));
    }
    Ok(())
}
