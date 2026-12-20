//! Read lighting alternatives without re-importing the scene's assets.
use super::Lighting;
use crate::format::lines;
use kernel::Result;
use std::collections::{BTreeMap, BTreeSet};

impl Lighting {
    /// Replace existing environment, spotlight and mist records for one draw.
    /// The small world below contains no file references or physical bodies.
    pub fn relight(&self, changes: &str) -> Result<Self> {
        let mut environment = Vec::new();
        self.environment.records(&mut environment);
        let mut rows = BTreeMap::from_iter(environment);
        let mut put = |id, field: &str, value| {
            rows.insert(format!("{id}.{field}"), value);
        };
        for (&id, spot) in &self.spots {
            spot.records(id, &mut put);
        }
        for (&id, volume) in &self.mist_volumes {
            volume.records(id, &mut put);
        }

        let mut seen = BTreeSet::new();
        for (key, value, n) in lines(changes, "relight ")? {
            if !seen.insert(key) {
                return Err(format!("relight line {n}: duplicate {key}").into());
            }
            if matches!(
                key,
                "world.weather" | "world.particles" | "world.reflections" | "world.ripples"
            ) {
                return Err(format!("relight line {n}: cannot replace {key}").into());
            }
            let old = rows
                .get_mut(key)
                .ok_or_else(|| format!("relight line {n}: no matching lighting record {key}"))?;
            *old = value.to_owned();
        }
        if seen.is_empty() {
            return Err("relight needs at least one lighting record".into());
        }

        // Reuse the native bounds, distinct-target check and total shadow budget.
        let mut source = String::new();
        for (key, value) in rows {
            source.push_str(&format!("{key} {value}\n"));
        }
        source.push_str("world.complete\n");
        let patch = crate::parse(&source)?.lighting;
        Ok(Self {
            environment: patch.environment,
            spots: patch.spots,
            mist_volumes: patch.mist_volumes,
            ..self.clone()
        })
    }
}

#[cfg(test)]
mod tests {
    use crate::parse;
    const BASE: &str = "1.body static
1.shape box 1 1 1
1.position 3 2 1
1.emission 1 2 3
world.sun 1 .6 .5 1 .92 .73 4100
world.reflections stable
world.ambient .2 .3 .4 400
world.fog .6 .7 .8 .002
5.spot .9 .6 1 500 5 10 14 .2
5.position 1 2 3
5.target 4 5 6
6.mist_volume 1 .64 .39 .3 2 4 8 6
6.position 2 1 -7
world.complete\n";

    #[test]
    fn alternative_is_the_authored_light_without_edits_to_the_world() {
        let world = parse(BASE).unwrap();
        let other = world.lighting.relight(
            "# change the lamp and its pool\n5.target 2 4 5\n6.position 8 2 -7\nworld.ambient .23 .32 .57 645\n5.spot 1 .75 .34 200 4 5 42 .1 shadow .05",
        ).unwrap();
        let rebuilt = BASE
            .replace("4 5 6\n6.", "2 4 5\n6.")
            .replace("2 1 -7", "8 2 -7")
            .replace(".2 .3 .4 400", ".23 .32 .57 645")
            .replace(
                ".9 .6 1 500 5 10 14 .2",
                "1 .75 .34 200 4 5 42 .1 shadow .05",
            );
        assert_eq!(other, parse(&rebuilt).unwrap().lighting);
        assert_eq!(world, parse(BASE).unwrap());
    }

    #[test]
    fn a_take_cannot_move_a_body_or_supply_an_asset() {
        let light = parse(BASE).unwrap().lighting;
        for bad in [
            "",
            "# empty",
            "1.position 1 1 1",
            "1.emission 1 1 1",
            "world.sun 1",
            "world.horizon absent.png 360 0 0",
            "world.reflections on",
            "world.complete",
            "5.target 1 2 3",
            "5.position 2 3 4\n5.position 4 3 2",
            "5.target 1 NaN 2",
            "6.mist_volume 1 .64 .39 .3 2 4 800 6",
            "6.target 2 3 4",
            "7.position 2 1 1",
        ] {
            assert!(light.relight(bad).is_err(), "{bad}");
        }
    }
}
