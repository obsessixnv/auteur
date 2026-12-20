//! Light several versions of a selected picture on one resident stage.
use super::{Journey, Manifest, player, require_file_argument};
use kernel::Result;
use render::Renderer;
use std::fmt::Write as _;
use std::{fs::File, io::Read, path::Path};
use store::lighting::Lighting;

pub(super) struct Study {
    level: String,
    takes: Vec<(String, Lighting)>,
    ledger: String,
}

impl Study {
    pub fn load(path: &Path, map: &Manifest, mode: render::RenderMode) -> Result<Self> {
        if matches!(mode, render::RenderMode::Judge) {
            return Err("--relight needs --render balanced, pbr or rays".into());
        }
        require_file_argument(path)?;
        let mut text = String::new();
        File::open(path)?.take(65_537).read_to_string(&mut text)?;
        if text.len() > 65_536 {
            return Err("--relight plan exceeds 64 KiB".into());
        }
        let (level, blocks) = parse(&text)?;
        let source = map
            .levels
            .iter()
            .find(|l| l.name == level)
            .ok_or_else(|| format!("unknown --relight level {level}"))?;
        let mut takes = Vec::new();
        for (name, changes) in blocks {
            let alternative = source
                .world
                .lighting
                .relight(&changes)
                .map_err(|e| format!("--relight take {name}: {e}"))?;
            takes.push((name.to_owned(), alternative));
        }
        Ok(Self {
            level: level.to_owned(),
            takes,
            ledger: String::from(
                "tick\tlevel\tlocal\tstate\tview\ttake\tpixels\tchanged\tluma_delta\n",
            ),
        })
    }

    pub fn picture(
        &mut self,
        game: &mut Journey,
        renderer: &mut Renderer,
        out: &Path,
    ) -> Result<()> {
        let tick = game.now;
        if self.level != game.level().name {
            return Err(format!(
                "--relight expects level {} but picture {tick} is in {}",
                self.level,
                game.level().name
            )
            .into());
        }
        let view = game.view()?;
        let [x, y, z] = view.position;
        let [a, b, c] = view.target;
        let camera = format!("{} {x} {y} {z} {a} {b} {c} {}", view.id, view.fov);
        let before = player::draw(game, renderer)?;
        player::save(&out.join(format!("tick_{tick:06}.png")), &before.png()?)?;
        let pixels = before.rgba.len() / 4;
        for (name, light) in &self.takes {
            let after = player::draw_lit(game, renderer, Some(light))?;
            player::save(
                &out.join(format!("tick_{tick:06}_{name}.png")),
                &after.png()?,
            )?;
            let (changed, delta) = change(&before.rgba, &after.rgba);
            writeln!(
                self.ledger,
                "{tick}\t{}\t{}\t{:016x}\t{camera}\t{name}\t{pixels}\t{changed}\t{delta}",
                self.level,
                game.local(),
                game.hash
            )?;
            renderer.recycle(after);
        }
        renderer.recycle(before);
        Ok(())
    }

    pub fn finish(&self, out: &Path) -> Result<()> {
        player::save(&out.join("relight.tsv"), self.ledger.as_bytes())
    }
}

// Use the same rounded, encoded luma as the art direction survey.
fn change(before: &[u8], after: &[u8]) -> (usize, u64) {
    fn luma([r, g, b, _]: [u8; 4]) -> u32 {
        (2126 * u32::from(r) + 7152 * u32::from(g) + 722 * u32::from(b) + 5000) / 10000
    }
    let mut changed = 0;
    let mut delta = 0;
    for (&a, &b) in before
        .as_chunks::<4>()
        .0
        .iter()
        .zip(after.as_chunks::<4>().0)
    {
        let d = luma(a).abs_diff(luma(b));
        changed += usize::from(d >= 8);
        delta += u64::from(d);
    }
    (changed, delta)
}

type Blocks<'a> = Vec<(&'a str, String)>;

fn parse(text: &str) -> Result<(&str, Blocks<'_>)> {
    let mut lines = text.lines().enumerate().filter_map(|(i, raw)| {
        let line = raw.split('#').next()?.trim();
        (!line.is_empty()).then_some((i + 1, line))
    });
    let (_, header) = lines.next().ok_or("--relight needs a level and takes")?;
    let level = header
        .strip_prefix("level ")
        .map(str::trim)
        .filter(|s| kernel::is_name(s))
        .ok_or("--relight starts with level NAME")?;
    let mut takes = Blocks::new();
    for (n, line) in lines {
        if let Some(name) = line.strip_prefix("take ").map(str::trim) {
            if takes.len() == 16 {
                return Err("--relight accepts up to 16 takes".into());
            }
            if name.len() > 48
                || !kernel::is_name(name)
                || takes.iter().any(|(key, _)| *key == name)
            {
                return Err(
                    format!("--relight line {n}: invalid or duplicate take name {name}").into(),
                );
            }
            takes.push((name, String::new()));
        } else {
            let Some((_, block)) = takes.last_mut() else {
                return Err(format!("--relight line {n}: expected take NAME").into());
            };
            block.push_str(line);
            block.push('\n');
        }
    }
    if takes.is_empty() || takes.iter().any(|(_, block)| block.is_empty()) {
        return Err("--relight needs at least one take and a change in each take".into());
    }
    Ok((level, takes))
}

#[cfg(test)]
mod tests {
    use super::{change, parse};

    #[test]
    fn small_colour_changes_count_toward_mean_even_below_threshold() {
        let base = [0, 0, 0, 255, 0, 0, 0, 255, 0, 0, 0, 255];
        let shifted = [7, 7, 7, 255, 8, 8, 8, 255, 0, 255, 0, 255];
        assert_eq!(change(&base, &shifted), (2, 7 + 8 + 182));
    }

    #[test]
    fn take_names_are_distinct_safe_file_suffixes() {
        let (_, takes) = parse(
            "level pier\n# test\ntake one\n2.position 1 2 3\ntake two\n2.target 3 2 1 # light",
        )
        .unwrap();
        assert_eq!(takes[1], ("two", "2.target 3 2 1\n".into()));
        for invalid in [
            "",
            "level pier",
            "take one\n2.position 1 2 3",
            "level pier\ntake ../one\n2.position 1 2 3",
            "level pier\ntake one\n2.position 1 2 3\ntake one\n2.position 1 1 1",
            "level pier\ntake one\ntake two\n2.position 1 2 3",
            "level pier\n2.position 1 2 3",
        ] {
            assert!(parse(invalid).is_err(), "{invalid}");
        }
        let mut many = String::from("level pier\n");
        for i in 0..16 {
            many.push_str(&format!("take shot{i}\n2.target 3 2 1\n"));
        }
        assert_eq!(parse(&many).unwrap().1.len(), 16);
        many.push_str("take extra\n2.target 1 1 1\n");
        assert!(parse(&many).is_err());
    }
}
