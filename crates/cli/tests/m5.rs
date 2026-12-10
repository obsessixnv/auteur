//! M5: the review surface.
//!
//! `eng review` turns a change to a world file into one page with a film of
//! the world before and after, drawn by the engine's renderer (F2). Whether the film is enough to approve a change
//! from is for the director to say (docs/milestones/m5-report.md); these
//! tests check that what the page holds is true.

use std::{path::PathBuf, process::Command};

const WORLD: &str = "../../scenes/m4_handle.world";

fn tmp(name: &str) -> PathBuf {
    PathBuf::from(env!("CARGO_TARGET_TMPDIR")).join(name)
}

/// Runs `eng`. `None` if it said that this machine cannot draw.
fn eng(args: &[&str]) -> Option<String> {
    let out = Command::new(env!("CARGO_BIN_EXE_eng"))
        .args(args)
        .output()
        .unwrap();
    let err = String::from_utf8_lossy(&out.stderr);
    if err.contains("this machine cannot draw") {
        println!(
            "SKIPPED: no graphics adapter on this machine, no review page was made or checked"
        );
        return None;
    }
    assert!(out.status.success(), "eng {args:?}: {err}");
    Some(String::from_utf8(out.stdout).unwrap())
}

/// The JSON of the page, as text.
fn data(page: &str) -> &str {
    let start = page.find("const DATA = ").expect("the page has data") + 13;
    &page[start..start + page[start..].find(";\n").unwrap()]
}

#[test]
fn m5_a_review_page_holds_the_change_both_drawn_films_and_the_judges_numbers() {
    let fixed = tmp("m5_fixed.world");
    let text = std::fs::read_to_string(WORLD).unwrap();
    std::fs::write(
        &fixed,
        text.replace("22.anchor2 0 0.3 0", "22.anchor2 0 0.03 0"),
    )
    .unwrap();
    std::fs::copy(
        std::path::Path::new(WORLD).with_extension("director"),
        fixed.with_extension("director"),
    )
    .unwrap();
    let review = |out: &str, form: &str| {
        let out = tmp(out);
        let said = eng(&[
            "review",
            WORLD,
            fixed.to_str().unwrap(),
            "--ticks",
            "240",
            "--judge-from",
            "120",
            "--form",
            form,
            "--out",
            out.to_str().unwrap(),
        ])?;
        Some((said, std::fs::read_to_string(out).unwrap()))
    };
    let Some((said, page)) = review("m5_review_a.html", "file") else {
        return;
    };
    let (said_again, page_again) = review("m5_review_b.html", "file").unwrap();
    // The same change gives the same page and the same review ID.
    assert!(page == page_again, "two pages of one change differ");
    assert_eq!(said, said_again);
    let id = said.trim().strip_prefix("review ").unwrap();
    assert_eq!(id.len(), 16);

    let data = data(&page);
    assert!(
        data.starts_with(&format!(
            r#"{{"id":"{id}","ticks":240,"judgeFrom":120,"every":2,"ticksPerSecond":60,"width":640,"height":360,"view":"view 50, at 1.9 1.8 1.5, looking at 0.15 1.5 0.4, 35 degrees","changes":["~ 22.anchor2 0 0.3 0 -> 0 0.03 0"],"sides":["#
        )),
        "{}",
        &data[..300]
    );
    // Two films: a drawn picture every 2 ticks from tick 0 to 240.
    let sides: Vec<&str> = data.split(r#"{"name":"#).skip(1).collect();
    assert_eq!(sides.len(), 2);
    let mut films = Vec::new();
    for (side, name) in sides.iter().zip(["Before", "After"]) {
        assert!(side.starts_with(&format!("\"{name}\"")));
        let pictures: Vec<&str> = side.split(r#""data:image/png;base64,"#).skip(1).collect();
        assert_eq!(pictures.len(), 121);
        // "iVBORw0KGgo" is how the eight bytes that start a PNG file read in base64.
        assert!(
            pictures
                .iter()
                .all(|p| p.starts_with("iVBORw0KGgo") && p.len() > 2000)
        );
        films.push(pictures);
    }
    // Both films start from the same world but for one joint, and end apart.
    assert!(
        films[0][120] != films[1][120],
        "the last pictures of the two films are the same"
    );
    assert!(films[0][0] != films[0][120], "nothing moves in the film");
    // The judges' lines are the ones `eng live` gives for the same ticks.
    assert_eq!(sides[0].matches(r#""pass":false"#).count(), 2);
    assert!(
        sides[0].contains("FAIL contact_distance 30: worst 0.26"),
        "{}",
        &sides[0][..600]
    );
    assert_eq!(sides[1].matches(r#""pass":false"#).count(), 0);
    assert!(sides[1].contains("pass contact_distance 30: worst 0.00"));

    // The page proper: a whole HTML file, or the part for inside another page.
    assert!(page.starts_with("<!doctype html>") && page.trim_end().ends_with("</html>"));
    let (_, fragment) = review("m5_review_c.html", "fragment").unwrap();
    assert!(fragment.starts_with("<title>Change Review</title>") && page.contains(&fragment));
    // It loads nothing but fonts: the film plays from the file alone.
    assert_eq!(page.matches("src=").count(), 0);
    assert_eq!(page.matches("href=").count(), 1);
}
