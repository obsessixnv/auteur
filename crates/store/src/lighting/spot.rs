//! A fixed cone of light with an authored position and target. A spotlight
//! has no mesh and never creates a physics body or a collision query hit.
use super::{Fields, POWER, RGB, Result, nums, read};

/// Stationary cones occupy clustered light slots. Only shadowed cones
/// allocate a separate depth map.
pub const MAX_SPOTS: usize = 64;
pub const MAX_SHADOW_SPOTS: usize = 2;

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Spot {
    pub position: [f32; 3],
    pub target: [f32; 3],
    pub colour: [f32; 3],
    /// Peak intensity along the axis. The angle controls coverage independently.
    pub candela: f32,
    pub range: f32,
    /// Degrees from the axis to the edge of the full-strength region.
    pub inner: f32,
    /// Degrees from the axis to the end of the fade.
    pub outer: f32,
    pub radius: f32,
    pub shadow_near: Option<f32>,
}

impl Spot {
    pub(crate) fn parse(id: u64, definition: (&str, usize), mut fields: Fields) -> Result<Self> {
        let (text, line) = definition;
        let mut at = |key| -> Result<_> {
            let (value, n) = fields
                .remove(key)
                .ok_or_else(|| format!("line {line}: {id}.spot needs {id}.{key}"))?;
            read(value, n, key, [(-1_000_000., 1_000_000.); 3])
        };
        let position = at("position")?;
        let target = at("target")?;
        if let Some((key, (_, n))) = fields.first_key_value() {
            return Err(format!("line {n}: {id}.{key} is not a property of a spotlight").into());
        }
        let length2: f32 = position
            .into_iter()
            .zip(target)
            .map(|(a, b)| (a - b) * (a - b))
            .sum();
        if length2 < 1e-8 {
            return Err(format!("line {line}: {id}.spot needs a distinct target").into());
        }
        let (spec, shadow_near) = match text.split_once(" shadow ") {
            Some((spec, near)) => {
                let [d] = read(near, line, "spot shadow", [(0.01, 1000.)])?;
                (spec, Some(d))
            }
            None => (text, None),
        };
        let [r, g, b, candela, range, inner, outer, radius] = read(
            spec,
            line,
            "spot",
            [
                RGB,
                RGB,
                RGB,
                POWER,
                (0.01, 1000.),
                (0., 89.),
                (1., 89.),
                (0., 1000.),
            ],
        )?;
        if inner >= outer {
            return Err(format!(
                "line {line}: {id}.spot inner angle must be below its outer angle"
            )
            .into());
        }
        if radius >= range || shadow_near.is_some_and(|x| x >= range) {
            return Err(format!(
                "line {line}: {id}.spot radius and shadow near must be inside the range"
            )
            .into());
        }
        Ok(Self {
            position,
            target,
            colour: [r, g, b],
            candela,
            range,
            inner,
            outer,
            radius,
            shadow_near,
        })
    }

    pub(crate) fn records(&self, id: u64, put: &mut impl FnMut(u64, &str, String)) {
        let [r, g, b] = self.colour;
        let mut spec = nums(&[
            r,
            g,
            b,
            self.candela,
            self.range,
            self.inner,
            self.outer,
            self.radius,
        ]);
        if let Some(near) = self.shadow_near {
            spec.push_str(&format!(" shadow {near}"));
        }
        put(id, "spot", spec);
        put(id, "position", nums(&self.position));
        put(id, "target", nums(&self.target));
    }
}

#[cfg(test)]
mod tests {
    use super::{MAX_SHADOW_SPOTS, MAX_SPOTS};
    use crate::{changes, edits, parse, parse_files, to_text};
    const BODY: &str = "1.body static\n1.shape box 6 3 .3\n";
    const LAMP: &str =
        "56.spot .8 .3 .1 60000 9 10 21 .062 shadow .08\n56.position -1 3 2\n56.target 1 0 0\n";
    fn scene(parts: &str) -> String {
        format!("{BODY}{parts}world.complete\n")
    }

    #[test]
    fn aiming_only_edits_the_look() {
        let base = parse(&scene("")).unwrap();
        let data = scene(LAMP);
        let lit = parse(&data).unwrap();
        let lamp = lit.lighting.spots[&56];
        assert_eq!(lamp.shadow_near, Some(0.08));
        assert_eq!(lamp.outer, 21.);
        assert_eq!(lamp.position, [-1., 3., 2.]);
        assert_eq!(lit, parse(&to_text(&lit)).unwrap());
        assert_eq!(lit.scene, base.scene);
        assert!(edits(&base.scene, &lit.scene).is_empty());
        assert_eq!(changes(&base, &lit).len(), 3);
        let moved = parse(&data.replace("target 1", "target -1")).unwrap();
        let diff = changes(&lit, &moved);
        assert_eq!(diff.len(), 1);
        assert_eq!(diff[0].key, "56.target");
        parse_files(&data, "88.fixed 56.spot 56.target 56.position\n").unwrap();
        for bad in [
            "88.fixed 56.light",
            "56.fixed 56.target",
            "88.fixed 56.body",
        ] {
            assert!(parse_files(&data, bad).is_err());
        }
    }

    #[test]
    fn cones_require_a_valid_axis_angles_radius_and_near_plane() {
        for (src, to) in [
            ("target 1 0 0", "target -1 3 2"),
            ("56.target 1 0 0\n", ""),
            ("56.position -1 3 2\n", ""),
            ("10 21", "21 10"),
            ("10 21", "20 20"),
            ("10 21", "10 90"),
            ("10 21", "-1 48"),
            ("10 21", "0 .5"),
            ("60000", "NaN"),
            ("60000", "-4000"),
            (".062 shadow", "9 shadow"),
            (".062 shadow", "-.1 shadow"),
            ("shadow .08", "shadow 9"),
            ("shadow .08", "shadow .08 .09"),
            (".062 shadow .08", ""),
            ("56.spot", "56.body static\n56.spot"),
            ("56.spot", "56.view 40\n56.spot"),
            ("56.spot", "56.model nope\n56.spot"),
            ("56.spot", "56.target 5 1 0\n56.spot"),
        ] {
            assert!(
                parse(&scene(&LAMP.replace(src, to))).is_err(),
                "{src} to {to}"
            );
        }
    }

    #[test]
    fn spot_budget_is_independent_of_cube_maps() {
        let room = |count: usize, shadow: usize| {
            let mut s = String::new();
            for i in 0..count {
                let row = LAMP.replace("56.", &format!("{}.", 1000 + i));
                if i < shadow {
                    s.push_str(&row);
                } else {
                    s.push_str(&row.replace(" shadow .08", ""));
                }
            }
            parse(&scene(&s))
        };
        let full = room(MAX_SPOTS, MAX_SHADOW_SPOTS).unwrap();
        assert_eq!(full.lighting.spots.len(), MAX_SPOTS);
        assert_eq!(full, parse(&to_text(&full)).unwrap());
        assert!(room(MAX_SPOTS + 1, 0).is_err());
        assert!(room(MAX_SPOTS, MAX_SHADOW_SPOTS + 1).is_err());
    }
}
