//! Check the final screen-space vertices, independently of the layout code.
use super::*;
use crate::{
    Colours, Looks,
    dialogue::draw,
    subtitle::{Glyph, draw_line},
};
use std::collections::BTreeSet;
use store::dialogue::{MAX_CHOICES, MAX_LINE, MAX_REPLY, MAX_SPEAKER, base_letter, choice_rect};

pub(super) fn pixels(canvas: &Canvas, mut put: impl FnMut(usize, usize, u8, Ink)) {
    let (quads, tail) = canvas.indices.as_chunks::<6>();
    assert!(tail.is_empty(), "a partial rectangle evades the ink check");
    for indices in quads {
        let i = indices[0] as usize;
        let [left, top, z] = canvas.positions[i];
        let [right, bottom, _] = canvas.positions[indices[1] as usize];
        let x = (f32::from(WIDTH) / 2. + left) as usize;
        let y = (f32::from(HEIGHT) / 2. - top) as usize;
        for row in y..y + (top - bottom) as usize {
            for col in x..x + (right - left) as usize {
                put(col, row, z as u8, canvas.colors[i]);
            }
        }
    }
}

fn alphabet() -> Vec<char> {
    (' '..='~')
        .chain(('À'..='ſ').filter(|&c| base_letter(c).is_some()))
        .collect()
}

pub(super) fn shape(c: char) -> BTreeSet<(usize, usize)> {
    let mut canvas = Canvas::default();
    draw_line(&mut canvas, &[Glyph::accented(c)], 0, 6, 1., INK);
    let mut mask = BTreeSet::new();
    pixels(&canvas, |x, y, _, _| {
        assert!(x < 10 && (1..24).contains(&y), "outside the row for {c}");
        assert!(mask.insert((x, y)), "overlapping strokes in {c}");
    });
    mask
}

#[test]
fn every_letter_has_a_distinct_visible_shape_including_marks() {
    let mut seen = BTreeSet::new();
    for c in alphabet() {
        let mask = shape(c);
        assert_eq!(mask.is_empty(), c == ' ');
        if let Some((base, _)) = base_letter(c) {
            assert!(
                mask.difference(&shape(base)).count() >= 6,
                "faint accent on {c}"
            );
        }
        assert!(seen.insert(mask), "duplicate shape for {c}");
    }
    eprintln!("{} distinct glyphs including space", seen.len());
}

fn panel(seed: usize) -> Panel {
    let mut state = seed as u32;
    let alphabet = alphabet();
    let mut sample = |n: usize| {
        (0..n)
            .map(|i| {
                state = state.wrapping_mul(1664525).wrapping_add(1013904223);
                if i > 0 && state.is_multiple_of(9) {
                    ' '
                } else {
                    alphabet[1 + (state >> 16) as usize % (alphabet.len() - 1)]
                }
            })
            .collect()
    };
    let count = seed % MAX_CHOICES + 1;
    Panel {
        speaker: if seed == 0 {
            "Ů".repeat(MAX_SPEAKER)
        } else {
            sample(MAX_SPEAKER)
        },
        line: match seed {
            0 => "W".repeat(MAX_LINE),
            1 => "í".into(),
            2 => vec!["Š".repeat(26); 3].join(" "),
            3 => "Příliš žluťoučký kůň úpěl ďábelské ódy.".into(),
            _ => sample(MAX_LINE),
        },
        choices: (0..count)
            .map(|i| match (seed, i) {
                (0, _) => "W".repeat(MAX_REPLY),
                (2, 0) => "Å".repeat(MAX_REPLY),
                (2, 1) => "g".repeat(MAX_REPLY),
                _ => sample(MAX_REPLY),
            })
            .collect(),
        selected: (seed / MAX_CHOICES) % count,
    }
}

pub(super) fn contrast(a: Ink, b: Ink) -> f32 {
    let luma = |[r, g, b, _]: Ink| 0.2126 * r + 0.7152 * g + 0.0722 * b + 0.05;
    luma(a).max(luma(b)) / luma(a).min(luma(b))
}

#[test]
fn twenty_four_layouts_keep_every_stroke_inside_its_hit_region() {
    let sizes: BTreeMap<_, _> = alphabet()
        .into_iter()
        .map(|c| (c, shape(c).len()))
        .collect();
    let ink = |text: &str| text.chars().map(|c| sizes[&c]).sum::<usize>();
    let mut lowest = f32::INFINITY;
    for seed in 0..24 {
        let panel = panel(seed);
        let mut canvas = Canvas::default();
        draw(&mut canvas, &panel);
        let mut screen = vec![(0, [0.; 4]); WIDTH as usize * HEIGHT as usize];
        pixels(&canvas, |x, y, depth, colour| {
            assert!(
                (32..608).contains(&x) && (128..350).contains(&y),
                "seed {seed}"
            );
            let cell = &mut screen[y * WIDTH as usize + x];
            assert_ne!(cell.0, depth, "overlap at {x},{y} on seed {seed}");
            if depth > cell.0 {
                *cell = (depth, colour);
            }
        });
        let at = |x, y| screen[y * WIDTH as usize + x];
        let count = panel.choices.len();
        let [x, first, w, _] = choice_rect(count, 0).map(usize::from);
        let navy = at(x - 1, first).1;
        let active = choice_rect(count, panel.selected)[1] as usize;
        let ivory = at(x + w - 1, active).1;
        let above = &screen[..first * WIDTH as usize];
        let area = |color| above.iter().filter(|&&c| c == color).count();
        assert_eq!(area((8, navy)), ink(&panel.speaker), "speaker seed {seed}");
        assert_eq!(area((6, ivory)), ink(&panel.line), "line seed {seed}");
        let tab = above.iter().find(|c| c.0 == 7).unwrap().1;
        lowest = lowest.min(contrast(navy, tab)).min(contrast(navy, ivory));
        for (i, caption) in panel.choices.iter().enumerate() {
            let [x, y, w, h] = choice_rect(count, i).map(usize::from);
            let bg = at(x + w - 1, y).1;
            let selected = i == panel.selected;
            assert_eq!(bg == ivory, selected);
            let fg = if selected { navy } else { ivory };
            lowest = lowest.min(contrast(bg, fg));
            let mut strokes = 0;
            for row in y..y + h {
                assert_eq!(at(x - 1, row).1, navy);
                assert_eq!(at(x + w, row).1, navy);
                assert_eq!(at(x, row).1 != bg, selected);
                for col in x + 24..x + w {
                    if at(col, row).1 != bg {
                        assert_eq!(at(col, row).1, fg);
                        assert!(row > y && row + 1 < y + h && col + 4 < x + w);
                        strokes += 1;
                    }
                }
            }
            assert_eq!(strokes, ink(caption), "reply {i} seed {seed}");
        }
    }
    assert!(lowest >= 9.);
    eprintln!("24/24 whole panels, minimum text contrast {lowest:.2}:1 before tone mapping");
}

#[test]
fn a_new_selection_translation_or_seek_updates_the_mesh() {
    let mut world = World::new();
    world.init_resource::<Assets<Mesh>>();
    world.init_resource::<Assets<StandardMaterial>>();
    let mut layer = Layer::new(&mut world);
    let view = View {
        id: 1,
        position: [0., 0., 2.],
        target: [0.; 3],
        fov: 40.,
    };
    let colours = Colours::new();
    let mut show = |panel: Option<&Panel>, cue: &str| {
        let looks = Looks::from(&colours)
            .with_subtitle(Some(cue))
            .with_dialogue(panel);
        layer.draw(
            &mut world,
            &Controls::new(),
            &view,
            Quat::IDENTITY,
            16. / 9.,
            looks.caption(),
        );
        let (id, ..) = layer.drawn.as_ref().unwrap();
        let handle = world.get::<Mesh3d>(*id).unwrap();
        (
            *id,
            world
                .resource::<Assets<Mesh>>()
                .get(handle)
                .unwrap()
                .clone(),
        )
    };
    let cue = show(None, "Wait!").1;
    let original = panel(2);
    let (id, mesh) = show(Some(&original), "Wait!");
    assert_ne!(cue, mesh);
    assert_eq!(show(Some(&original), "Hidden").0, id);
    let mut changed = original.clone();
    changed.selected = 1;
    assert_ne!(show(Some(&changed), "Wait!").1, mesh);
    changed.selected = 0;
    changed.line.push('á');
    changed.line.remove(0);
    assert_ne!(show(Some(&changed), "Wait!").1, mesh);
    assert_eq!(show(Some(&original), "Wait!").1, mesh);
    assert_eq!(show(None, "Wait!").1, cue);
}
