//! M5: the review surface.
//!
//! `eng review` turns a change to a world file into one page with a film of
//! the world before and after. Whether the film is enough to approve a change
//! from is for the director to say (docs/milestones/m5-report.md); these
//! tests check that what the page holds is true.

use std::{path::PathBuf, process::Command};

const WORLD: &str = "../../scenes/m4_handle.world";

fn tmp(name: &str) -> PathBuf {
    PathBuf::from(env!("CARGO_TARGET_TMPDIR")).join(name)
}

fn eng(args: &[&str]) -> String {
    let out = Command::new(env!("CARGO_BIN_EXE_eng"))
        .args(args)
        .output()
        .unwrap();
    assert!(
        out.status.success(),
        "eng {args:?}: {}",
        String::from_utf8_lossy(&out.stderr)
    );
    String::from_utf8(out.stdout).unwrap()
}

/// The JSON of the page, as text.
fn data(page: &str) -> &str {
    let start = page.find("const DATA = ").expect("the page has data") + 13;
    &page[start..start + page[start..].find(";\n").unwrap()]
}

#[test]
fn m5_a_review_page_holds_the_change_both_films_and_the_judges_numbers() {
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
        ]);
        (said, std::fs::read_to_string(out).unwrap())
    };
    let (said, page) = review("m5_review_a.html", "file");
    let (said_again, page_again) = review("m5_review_b.html", "file");
    // The same change gives the same page and the same review ID.
    assert_eq!(page, page_again);
    assert_eq!(said, said_again);
    let id = said.trim().strip_prefix("review ").unwrap();
    assert_eq!(id.len(), 16);

    let data = data(&page);
    assert!(
        data.starts_with(&format!(
            r#"{{"id":"{id}","ticks":240,"judgeFrom":120,"every":2,"ticksPerSecond":60,"#
        )),
        "{}",
        &data[..120]
    );
    // The change, and the bodies it belongs to: the hand and the handle.
    assert!(data.contains(r#""changes":["~ 22.anchor2 0 0.3 0 -> 0 0.03 0"],"changed":[4,5],"#));
    // Two films: 6 bodies, a frame every 2 ticks from tick 0 to 240.
    let sides: Vec<&str> = data.split(r#"{"name":"#).skip(1).collect();
    assert_eq!(sides.len(), 2);
    for (side, name) in sides.iter().zip(["Before", "After"]) {
        assert!(side.starts_with(&format!("\"{name}\"")));
        assert_eq!(
            side.matches(r#"{"id":"#).count(),
            6 + 1,
            "six bodies and one hold"
        );
        let frames = &side
            [side.find(r#""frames":[["#).unwrap() + 10..side.find(r#"]],"verdicts""#).unwrap()];
        let frames: Vec<&str> = frames.split("],[").collect();
        assert_eq!(frames.len(), 121);
        assert!(frames.iter().all(|f| f.split(',').count() == 6 * 7));
    }
    // The first frame is the file: the hand (body 4) starts at 0.3 1.8 0.675.
    assert!(sides[0].contains(r#""frames":[[0.0000,-0.5000,0.0000,0.0000,0.0000,0.0000,1.0000,"#));
    assert!(sides[0].contains("0.3000,1.8000,0.6750,0.0000,0.0000,0.0000,1.0000"));
    // The judges' lines are the ones `eng live` gives for the same ticks.
    assert_eq!(sides[0].matches(r#""pass":false"#).count(), 2);
    assert!(
        sides[0].contains("FAIL contact_distance 30: worst 0.26"),
        "{}",
        sides[0]
    );
    assert_eq!(sides[1].matches(r#""pass":false"#).count(), 0);
    assert!(sides[1].contains("pass contact_distance 30: worst 0.00"));

    // The page proper: a whole HTML file, or the part for inside another page.
    assert!(page.starts_with("<!doctype html>") && page.trim_end().ends_with("</html>"));
    let (_, fragment) = review("m5_review_c.html", "fragment");
    assert!(fragment.starts_with("<title>Change Review</title>") && page.contains(&fragment));
    // It loads nothing but fonts: the film plays from the file alone.
    assert_eq!(page.matches("src=").count(), 0);
    assert_eq!(page.matches("href=").count(), 1);
}
