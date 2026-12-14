//! Twenty independent input streams, five camera starts per move.
//! Remove one dye at a time to check the actual contribution to the image.
use super::*;
use std::fmt::Write as _;
use std::fs;

pub(super) fn samples(game: &str, list: &str, folder: &str, mode: &str) -> Result<()> {
    let source = Path::new(game);
    let list = Path::new(list);
    let dest = Path::new(folder);
    fs::create_dir(dest)?;
    let mut world = store::load(&source.join("yard.world"))?;
    let track = Timeline::for_world(&source.join("show.timeline"), &world)?;
    let mut rules = RuleDir::open(Path::new("scenes/look/yard/rules"), &dest.join("rules"))?;
    let mode = match mode {
        "judge" => RenderMode::Judge,
        "pbr" => RenderMode::Pbr(Default::default()),
        _ => return Err("expected pbr or judge".into()),
    };
    let mut renderer = Renderer::with_mode(size("1280x720")?, mode)?.ok_or("no graphics device")?;
    let mut states = BTreeSet::new();
    let mut cameras = BTreeSet::new();
    let mut least = usize::MAX;
    let mut narrowest = usize::MAX;
    println!("seed tick image dye-pixels-1 2 3 4 edge-px");
    for line in fs::read_to_string(list)?.lines() {
        let (key, when) = line.split_once(' ').ok_or("need seed and tick")?;
        let seed: u64 = key.parse()?;
        let start: u64 = when.parse()?;
        let inputs = InputLog::load(&list.with_file_name(format!("{seed}.log")))?;
        let mut kernel = Kernel::new(&world.scene);
        let mut hashes = String::new();
        for tick in 0..=600 {
            if tick > 0 {
                let mut input = inputs.at(tick - 1);
                track.apply(tick - 1, &mut input);
                mcp::playback::step(
                    &mut kernel,
                    Some(&mut rules),
                    Some(&world.sounds),
                    input,
                    None,
                    |_, _| {},
                )?;
            }
            let bodies = kernel.bodies();
            let scene = kernel.structure();
            let state = scene.frame_hash_at(&bodies, tick);
            writeln!(&mut hashes, "{tick} {state:016x}")?;
            if tick != start {
                continue;
            }
            let view = track.view(tick, scene)?.ok_or("missing active camera")?;
            cameras.insert(view.position.map(f32::to_bits));
            let draw = |r: &mut Renderer, w: &store::World| {
                r.frame(
                    scene,
                    &bodies,
                    &view,
                    &w.labels,
                    Looks::from(w)
                        .with_subtitle(track.subtitle(tick))
                        .at_tick(tick),
                )
            };
            let original = draw(&mut renderer, &world)?;
            original.save(&dest.join(format!("{seed}.png")))?;
            let mut margin = usize::MAX;
            let mut counts = Vec::new();
            for id in [10, 110, 210, 310] {
                let dye = world.colours.insert(id, [0.; 3]).ok_or("missing dye")?;
                let black = draw(&mut renderer, &world)?;
                world.colours.insert(id, dye);
                let mut count = 0;
                for (i, (a, b)) in original
                    .rgba
                    .chunks_exact(4)
                    .zip(black.rgba.chunks_exact(4))
                    .enumerate()
                {
                    if a[..3].iter().zip(b).any(|(&u, &v)| u.abs_diff(v) >= 32) {
                        let (x, y) = (i % 1280, i / 1280);
                        margin = margin.min(x).min(y).min(1279 - x).min(719 - y);
                        count += 1;
                    }
                }
                least = least.min(count);
                counts.push(count);
                renderer.recycle(black);
            }
            let again = draw(&mut renderer, &world)?;
            if again.rgba != original.rgba || scene.frame_hash_at(&bodies, tick) != state {
                return Err(
                    format!("seed {seed} did not return to its original image and state").into(),
                );
            }
            println!(
                "{seed} {tick} {:016x} {} {} {} {} {margin}",
                digest(&original.rgba),
                counts[0],
                counts[1],
                counts[2],
                counts[3]
            );
            narrowest = narrowest.min(margin);
            renderer.recycle(again);
            renderer.recycle(original);
        }
        fs::write(dest.join(format!("{seed}.hashes")), &hashes)?;
        states.insert(hashes);
    }
    println!(
        "{} distinct runs, {} distinct starts, min dyed pixels {least}, min border {narrowest}",
        states.len(),
        cameras.len()
    );
    if states.len() != 20 || cameras.len() != 20 || least < 250 || narrowest < 4 {
        return Err(
            "need 20 different starts, each showing all four jackets clear of the border".into(),
        );
    }
    Ok(())
}
