//! An axis-aligned volume where airborne weather and rain rings are absent.
//! Metres in world axes, independent of collision geometry or camera position.
use super::{Fields, Result, nums, read};

pub const MAX_SHELTERS: usize = 32;

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Shelter {
    /// Centre in world metres.
    pub position: [f32; 3],
    /// Full span of each axis, in X, Y, Z order.
    pub size: [f32; 3],
}

impl Shelter {
    pub(crate) fn parse(id: u64, definition: (&str, usize), mut fields: Fields) -> Result<Self> {
        let (text, line) = definition;
        let size = read(text, line, "shelter", [(0., 1_000_000.); 3])?;
        if size.iter().any(|&v| v <= 0.) {
            return Err(format!("line {line}: {id}.shelter needs three positive spans").into());
        }
        let (centre, at) = fields
            .remove("position")
            .ok_or_else(|| format!("line {line}: {id}.shelter needs {id}.position"))?;
        let position = read(
            centre,
            at,
            "shelter position",
            [(-1_000_000., 1_000_000.); 3],
        )?;
        if let Some((key, (_, n))) = fields.first_key_value() {
            return Err(format!("line {n}: {id}.{key} is not a property of a shelter").into());
        }
        Ok(Self { position, size })
    }

    pub(crate) fn records(&self, id: u64, put: &mut impl FnMut(u64, &str, String)) {
        put(id, "shelter", nums(&self.size));
        put(id, "position", nums(&self.position));
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{changes, edits, parse, parse_files, to_text};

    const OUTSIDE: &str = "1.body static\n1.shape box 4 .3 7\nworld.weather rain .7 3 -2\n";
    const INSIDE: &str = "87.shelter 4 3.2 7.5\n87.position 2 1.5 -4\n";

    fn scene(parts: &str) -> String {
        format!("{OUTSIDE}{parts}world.complete\n")
    }

    #[test]
    fn shelters_round_trip_and_edit_only_their_own_presentation_fields() {
        let wet = parse(&scene("")).unwrap();
        let source = scene(INSIDE);
        let dry = parse(&source).unwrap();
        assert_eq!(
            dry.lighting.shelters[&87],
            Shelter {
                size: [4., 3.2, 7.5],
                position: [2., 1.5, -4.]
            }
        );
        assert_eq!(parse(&to_text(&dry)).unwrap(), dry);
        assert_eq!(dry.scene, wet.scene);
        assert!(edits(&dry.scene, &wet.scene).is_empty());
        assert_eq!(changes(&wet, &dry).len(), 2);
        let larger = parse(&source.replace("4 3.2", "5 3.2")).unwrap();
        assert_eq!(changes(&dry, &larger)[0].key, "87.shelter");
        let moved = parse(&source.replace("2 1.5", "-3 1.5")).unwrap();
        assert_eq!(changes(&dry, &moved)[0].key, "87.position");
        parse_files(&source, "88.fixed 87.shelter 87.position\n").unwrap();
        parse_files(&source, "88.fixed 87\n").unwrap();
        assert!(parse_files(&source, "88.fixed 87.shape\n").is_err());
        assert!(parse_files(&source, "87.fixed 87.position\n").is_err());
    }

    #[test]
    fn shelters_reject_ambiguous_malformed_and_unbounded_input() {
        for bad in [
            "0 1 1",
            "3 0 2",
            "3 1 -0",
            "-1 2 3",
            "1000001 3 2",
            "NaN 3 2",
            "1 inf 2",
            "4 5",
            "2 4 8 1",
            "box 2 1 4",
        ] {
            assert!(
                parse(&scene(&INSIDE.replace("4 3.2 7.5", bad))).is_err(),
                "{bad}"
            );
        }
        for bad in [
            "",
            "87.position 0 -inf 2",
            "87.position 1 2 1e9",
            "87.position 1 2",
            "87.position 1 2 3 4",
            "87.position 1 2 3\n87.position 1 2 3",
        ] {
            assert!(
                parse(&scene(&INSIDE.replace("87.position 2 1.5 -4", bad))).is_err(),
                "{bad}"
            );
        }
        for other in [
            "body static",
            "rotation 0 0 0 1",
            "view 30",
            "show flag",
            "shelter 1 2 3",
        ] {
            assert!(
                parse(&scene(&format!("{INSIDE}87.{other}\n"))).is_err(),
                "{other}"
            );
        }
        let mut parts = String::new();
        for i in 0..MAX_SHELTERS {
            parts.push_str(&INSIDE.replace("87.", &format!("{}.", 100 + i)));
        }
        let full = parse(&scene(&parts)).unwrap();
        assert_eq!(full.lighting.shelters.len(), MAX_SHELTERS);
        assert_eq!(parse(&to_text(&full)).unwrap(), full);
        let error = parse(&scene(&(parts + INSIDE))).err().unwrap().to_string();
        assert!(error.contains("at most 32 shelters"), "{error}");
    }
}
