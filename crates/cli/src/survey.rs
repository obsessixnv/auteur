//! Pair sampled opaque geometry with the real rendered colours from the
//! very same replay. Geometry-only runs do not open a graphics adapter.
use crate::{Args, Session, levels::Journey};
use kernel::{BodyState, Kernel, Result, Scene, View};
use render::{
    Looks, Picture, RenderMode, Renderer,
    survey::{self, Grid, Subject, Survey},
};
use std::{
    fs::{self, File},
    io::{BufWriter, Write},
    path::Path,
};

pub(super) fn subjects(text: &str) -> Result<Vec<Subject>> {
    fn number(s: &str) -> Result<u64> {
        if s.is_empty() || !s.bytes().all(|c| c.is_ascii_digit()) {
            return Err("use decimal body IDs in --subjects".into());
        }
        Ok(s.parse()?)
    }
    let mut groups = Vec::new();
    let mut total = 0;
    for group in text.split('/') {
        if groups.len() >= 32 {
            return Err("--subjects supports up to 32 groups".into());
        }
        let mut spans = Vec::new();
        for part in group.split(',') {
            total += 1;
            if total > 256 {
                return Err("--subjects supports up to 256 ID intervals".into());
            }
            let (lo, hi) = part.split_once(':').unwrap_or((part, part));
            let (lo, hi) = (number(lo)?, number(hi)?);
            if lo > hi {
                return Err("use increasing ID intervals in --subjects".into());
            }
            spans.push([lo, hi]);
        }
        groups.push(spans);
    }
    Ok(groups)
}

struct Shot<'a> {
    tick: u64,
    local: u64,
    hash: u64,
    level: &'a str,
    world: &'a store::World,
    scene: &'a Scene,
    bodies: &'a [BodyState],
    view: View,
}

struct Writer<'a> {
    groups: Vec<Subject>,
    grid: Grid,
    out: &'a Path,
    separate_views: bool,
    faces: bool,
    mode: RenderMode,
    profile: &'a str,
    renderer: Option<Renderer>,
}

// Text fields are length-prefixed UTF-8. Never interpret a source path
// or a level name as a path to write. A slot of zero means background.
fn string(out: &mut Vec<u8>, value: &str) {
    out.extend((value.len() as u32).to_le_bytes());
    out.extend(value.as_bytes());
}

impl Writer<'_> {
    fn write(&mut self, shot: Shot<'_>, looks: Looks<'_>) -> Result<()> {
        let map = survey::measure(
            shot.world,
            shot.scene,
            shot.bodies,
            &shot.view,
            self.grid,
            &self.groups,
            self.mode,
        )?;
        let picture = self
            .renderer
            .as_mut()
            .map(|renderer| {
                renderer.frame(
                    shot.scene,
                    shot.bodies,
                    &shot.view,
                    &shot.world.labels,
                    looks,
                )
            })
            .transpose()?;
        let file = format!("tick_{:06}", shot.tick);
        let name = if self.separate_views {
            self.out.join(format!("view_{}", shot.view.id)).join(file)
        } else {
            self.out.join(file)
        };
        if let Some(frame) = &picture {
            File::create_new(name.with_extension("png"))?.write_all(&frame.png()?)?;
        }
        let bytes = self.encode(&shot, &map, picture.as_ref());
        File::create_new(name.with_extension("survey"))?.write_all(&bytes)?;
        if let (Some(renderer), Some(frame)) = (&mut self.renderer, picture) {
            renderer.recycle(frame);
        }
        let seen = map.samples.iter().filter(|p| p.slot != 0).count();
        println!(
            "survey {} {:016x} level {} local {} view {} surfaces {} covered {}/{}",
            shot.tick,
            shot.hash,
            shot.level,
            shot.local,
            shot.view.id,
            map.owners.len(),
            seen,
            map.samples.len()
        );
        Ok(())
    }

    fn encode(&self, shot: &Shot<'_>, map: &Survey, image: Option<&Picture>) -> Vec<u8> {
        let g = self.grid;
        let stride = if self.faces { 36 } else { 32 };
        let mut bytes =
            Vec::with_capacity(map.samples.len() * stride + map.owners.len() * 96 + 128);
        bytes.extend(if self.faces {
            *b"AUTVIS02"
        } else {
            *b"AUTVIS01"
        });
        for n in [
            g.size.width,
            g.size.height,
            g.step,
            g.columns,
            g.rows,
            map.owners.len() as u32,
            self.groups.len() as u32,
            u32::from(image.is_some()),
        ] {
            bytes.extend(n.to_le_bytes());
        }
        for n in [shot.tick, shot.local, shot.hash, shot.view.id] {
            bytes.extend(n.to_le_bytes());
        }
        for n in shot
            .view
            .position
            .into_iter()
            .chain(shot.view.target)
            .chain([shot.view.fov])
        {
            bytes.extend(n.to_le_bytes());
        }
        string(&mut bytes, shot.level);
        string(&mut bytes, self.profile);
        for group in &self.groups {
            bytes.extend((group.len() as u32).to_le_bytes());
            for id in group.iter().flatten() {
                bytes.extend(id.to_le_bytes());
            }
        }
        for owner in &map.owners {
            bytes.extend(owner.id.to_le_bytes());
            bytes.extend(owner.revision.to_le_bytes());
            for n in [
                owner.triangles,
                owner.groups,
                u32::from(owner.coverage),
                u32::from(owner.reduced),
            ] {
                bytes.extend(n.to_le_bytes());
            }
            for n in owner.maps.into_iter().flatten() {
                bytes.extend(n.to_le_bytes());
            }
            string(&mut bytes, owner.kind);
            string(&mut bytes, &owner.source);
        }
        for (i, p) in map.samples.iter().enumerate() {
            bytes.extend(p.slot.to_le_bytes());
            bytes.extend(p.projected.to_le_bytes());
            bytes.extend(p.depth_m.to_le_bytes());
            for n in p.duv {
                bytes.extend(n.to_le_bytes());
            }
            let i = i as u32;
            bytes.extend(image.map_or([0; 4], |frame| {
                frame.pixel(g.x(i % g.columns), g.y(i / g.columns))
            }));
        }
        // Keep the entire version-one payload intact. The optional tail
        // follows the same row-major order, one index per cell.
        if self.faces {
            for p in &map.samples {
                bytes.extend(p.triangle.to_le_bytes());
            }
        }
        bytes
    }
}

/// Bound the total number of measurements as well as the number of ticks.
/// Check every requested lens before creating any part of the survey.
fn camera_ids(args: &Args, world: &store::World, pictures: usize) -> Result<Vec<u64>> {
    let Some(list) = args.opt("views") else {
        return Ok(vec![crate::view_of(world, args)?]);
    };
    let mut ids = Vec::new();
    for field in list.split(',') {
        let id = field
            .parse::<u64>()
            .ok()
            .filter(|_| field.bytes().all(|c| c.is_ascii_digit()))
            .ok_or("--views expects comma-separated decimal view IDs")?;
        if ids.contains(&id) {
            return Err(format!("--views repeats view {id}").into());
        }
        if !world.scene.views.iter().any(|v| v.id == id) {
            return Err(format!("the world file has no view {id}").into());
        }
        ids.push(id);
        if ids.len() * pictures > 6 {
            return Err("survey supports at most six pictures across all views".into());
        }
    }
    Ok(ids)
}

pub(super) fn run(args: &Args) -> Result<()> {
    args.unique()?;
    let levels = args.opt("levels").is_some();
    let separate_views = args.opt("views").is_some();
    if separate_views && (levels || args.opt("view").is_some()) {
        return Err("use --views without --levels or --view".into());
    }
    args.allow(&[
        "pictures",
        "subjects",
        "faces",
        "step",
        "out",
        "size",
        "render",
        "blood",
        "inputs",
        "rules",
        "views",
        if levels { "levels" } else { "view" },
    ])?;
    let faces = match args.opt("faces").unwrap_or("off") {
        "on" => true,
        "off" => false,
        _ => return Err("use --faces on or off".into()),
    };
    let ticks = crate::levels::pictures(args.req("pictures")?)?;
    let last = *ticks.last().ok_or("missing survey picture")?;
    if last > 216_000 {
        return Err("survey supports pictures through 216000".into());
    }
    let groups = args
        .opt("subjects")
        .map(subjects)
        .transpose()?
        .unwrap_or_default();
    let grid = Grid::new(
        crate::size_of(args)?,
        args.opt("step").unwrap_or("3").parse()?,
    )?;
    let out = Path::new(args.req("out")?);
    let profile = args.opt("render").unwrap_or("geometry");
    let draw = profile != "geometry";
    if !draw && args.opt("blood").is_some() {
        return Err("omit --blood when requesting geometry".into());
    }
    let blood = args.blood()?;
    let mode = if draw {
        args.render_mode()?
    } else {
        RenderMode::Pbr(Default::default())
    };
    let path = args.file()?;
    if out.try_exists()? {
        return Err("survey needs a new output directory".into());
    }
    let start = |ids: &[u64]| -> Result<_> {
        let renderer = if draw {
            let mut renderer =
                Renderer::with_mode(grid.size, mode)?.ok_or("no graphics adapter for survey")?;
            renderer.set_blood(blood);
            Some(renderer)
        } else {
            None
        };
        fs::create_dir(out)?;
        if separate_views {
            for id in ids {
                fs::create_dir(out.join(format!("view_{id}")))?;
            }
        }
        let states = BufWriter::new(File::create_new(out.join("states.log"))?);
        Ok((
            Writer {
                groups,
                grid,
                out,
                separate_views,
                faces,
                mode,
                profile,
                renderer,
            },
            states,
        ))
    };
    if levels {
        let (mut game, _) = Journey::open(args)?;
        let (mut writer, mut states) = start(&[])?;
        loop {
            let tick = game.now;
            writeln!(states, "{tick} {:016x}", game.hash)?;
            if ticks.contains(&tick) {
                let view = game.view()?;
                let bodies = game.session.kernel.bodies();
                let level = game.level();
                let panel = game.panel();
                let looks = Looks::from(&level.world)
                    .with_subtitle(game.subtitle())
                    .with_dialogue(panel.as_ref())
                    .at_tick(game.local());
                writer.write(
                    Shot {
                        tick,
                        local: game.local(),
                        hash: game.hash,
                        level: &level.name,
                        world: &level.world,
                        scene: game.session.kernel.structure(),
                        bodies: &bodies,
                        view,
                    },
                    looks,
                )?;
            }
            if tick == last {
                break;
            }
            game.advance(game.input())?;
        }
        states.flush()?;
    } else {
        let world = store::load(&path)?;
        let ids = camera_ids(args, &world, ticks.len())?;
        let mut session =
            Session::new(Kernel::new(&world.scene), args, Some(world.sounds.clone()))?;
        let (mut writer, mut states) = start(&ids)?;
        for tick in 0..=last {
            if tick > 0 {
                session.step()?;
            }
            let hash = session.kernel.state_hash();
            writeln!(states, "{tick} {hash:016x}")?;
            if !ticks.contains(&tick) {
                continue;
            }
            let bodies = session.kernel.bodies();
            let scene = session.kernel.structure();
            // Rules can move the lens. Resolve each pose from this
            // tick while sharing the same bodies, materials and hash.
            for &id in &ids {
                let view = scene
                    .views
                    .iter()
                    .find(|v| v.id == id)
                    .ok_or("survey camera was removed")?
                    .clone();
                writer.write(
                    Shot {
                        tick,
                        local: tick,
                        hash,
                        level: "",
                        world: &world,
                        scene,
                        bodies: &bodies,
                        view,
                    },
                    Looks::from(&world).at_tick(tick),
                )?;
            }
        }
        states.flush()?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn bounded_intervals_keep_the_order_of_the_authors_subjects() {
        assert_eq!(
            subjects("9/7:10,21/9,12:12").unwrap(),
            vec![
                vec![[9, 9]],
                vec![[7, 10], [21, 21]],
                vec![[9, 9], [12, 12]]
            ]
        );
        for invalid in [
            "",
            "/",
            "1/",
            "01,,2",
            "6:3",
            "+5",
            "1:2:3",
            "9, 2",
            "18446744073709551616",
        ] {
            assert!(subjects(invalid).is_err(), "{invalid}");
        }
        for (limit, sep) in [(32, "/"), (256, ",")] {
            assert!(subjects(&vec!["5"; limit].join(sep)).is_ok());
            assert!(subjects(&vec!["5"; limit + 1].join(sep)).is_err());
        }
    }
}
