//! A soft ellipsoid of illuminated mist. Its full spans follow world axes.
use super::{Fields, RGB, Result, nums, read};

/// Total after combining the local lighting of separate drawings.
/// Matches MIST_VOLUMES in the mist shader.
pub const MAX_MIST_VOLUMES: usize = 32;

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct MistVolume {
    pub position: [f32; 3],
    /// Full span of each axis in metres.
    pub size: [f32; 3],
    /// sRGB scattering colour, multiplied in linear space by radiance.
    pub colour: [f32; 3],
    /// Peak extinction per metre at the centre.
    pub density: f32,
    pub radiance: f32,
}

impl MistVolume {
    pub(crate) fn parse(id: u64, definition: (&str, usize), mut fields: Fields) -> Result<Self> {
        let (text, line) = definition;
        const SPAN: (f32, f32) = (0.02, 240.);
        let [r, g, b, density, radiance, w, h, d] = read(
            text,
            line,
            "mist_volume",
            [RGB, RGB, RGB, (0.0001, 8.), (0., 16.), SPAN, SPAN, SPAN],
        )?;
        let (at, n) = fields
            .remove("position")
            .ok_or_else(|| format!("line {line}: {id}.mist_volume needs {id}.position"))?;
        let position = read(at, n, "mist volume position", [(-10_000., 10_000.); 3])?;
        if let Some((field, (_, n))) = fields.first_key_value() {
            return Err(
                format!("line {n}: {id}.{field} is not a property of a mist volume").into(),
            );
        }
        Ok(Self {
            position,
            size: [w, h, d],
            colour: [r, g, b],
            density,
            radiance,
        })
    }

    pub(crate) fn records(&self, id: u64, put: &mut impl FnMut(u64, &str, String)) {
        let [r, g, b] = self.colour;
        let [w, h, d] = self.size;
        put(
            id,
            "mist_volume",
            nums(&[r, g, b, self.density, self.radiance, w, h, d]),
        );
        put(id, "position", nums(&self.position));
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{changes, edits, parse, parse_files, to_text};

    const VOLUME: &str = "81.mist_volume 1 .64 .39 .3 2 4 8 6\n81.position 2 1 -7\n";
    fn scene(parts: &str) -> String {
        format!("1.body static\n1.shape box 6 1 4\n{parts}world.complete\n")
    }

    #[test]
    fn bounded_atmosphere_has_no_physics_and_round_trips_as_one_owner() {
        let source = scene(VOLUME);
        let clear = parse(&scene("")).unwrap();
        let mist = parse(&source).unwrap();
        assert_eq!(
            mist.lighting.mist_volumes[&81],
            MistVolume {
                position: [2., 1., -7.],
                size: [4., 8., 6.],
                colour: [1., 0.64, 0.39],
                density: 0.3,
                radiance: 2.
            }
        );
        assert_eq!(parse(&to_text(&mist)).unwrap(), mist);
        assert_eq!(clear.scene, mist.scene);
        assert!(edits(&clear.scene, &mist.scene).is_empty());
        assert_eq!(changes(&clear, &mist).len(), 2);
        let shifted = parse(&source.replace("2 1 -7", "2 4 -7")).unwrap();
        assert_eq!(changes(&mist, &shifted)[0].key, "81.position");
        let dimmed = parse(&source.replace("2 4 8", "1 4 8")).unwrap();
        assert_eq!(changes(&mist, &dimmed)[0].key, "81.mist_volume");
        parse_files(&source, "82.fixed 81.mist_volume 81.position\n").unwrap();
        parse_files(&source, "82.fixed 81\n").unwrap();
        assert!(parse_files(&source, "82.fixed 81.target\n").is_err());
        assert!(parse_files(&source, "81.fixed 81.position\n").is_err());
    }

    #[test]
    fn invalid_or_duplicate_properties_and_extra_volumes_fail_before_commit() {
        for bad in [
            "-1 0 0 .4 1 2 3 4",
            "0 2 0 .4 1 2 3 4",
            "0 0 NaN .4 1 2 3 4",
            "0 0 1 0 1 2 3 4",
            "0 0 1 8.1 1 2 3 4",
            "0 0 1 .2 inf 2 3 4",
            "0 0 1 .2 -1 2 3 4",
            "0 0 1 .2 17 2 3 4",
            "0 0 1 .2 1 .01 3 4",
            "0 0 1 .2 1 2 -3 4",
            "0 0 1 .2 1 2 3 241",
            "0 0 1 .2 1 2 3",
            "0 0 1 .2 1 2 3 4 5",
        ] {
            let item = format!("81.mist_volume {bad}\n81.position 2 1 -7\n");
            assert!(parse(&scene(&item)).is_err(), "{bad}");
        }
        for extra in [
            "81.body static\n",
            "81.target 1 2 3\n",
            "81.view 44\n",
            "81.shelter 1 1 1\n",
            "81.position 0 1 2\n",
            VOLUME,
        ] {
            assert!(
                parse(&scene(&format!("{VOLUME}{extra}"))).is_err(),
                "{extra}"
            );
        }
        for centre in [
            "",
            "81.position 2 inf 1",
            "81.position 1 2",
            "81.position 1 0 3 4",
            "81.position 99999 0 0",
        ] {
            assert!(
                parse(&scene(&VOLUME.replace("81.position 2 1 -7", centre))).is_err(),
                "{centre}"
            );
        }
        let mut items = String::new();
        for n in 0..MAX_MIST_VOLUMES {
            items.push_str(&VOLUME.replace("81.", &format!("{}.", 100 + n)));
        }
        let world = parse(&scene(&items)).unwrap();
        assert_eq!(world.lighting.mist_volumes.len(), MAX_MIST_VOLUMES);
        assert_eq!(parse(&to_text(&world)).unwrap(), world);
        let err = parse(&scene(&(items + VOLUME))).unwrap_err().to_string();
        assert!(err.contains("mist volumes"), "{err}");
    }
}
